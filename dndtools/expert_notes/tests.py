import copy
from io import StringIO
import json
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings

from dnd.editorial import source_digest
from spell_workflow.tests import Fixture
from .models import ExpertNote, ExpertNoteOperation
from .service import save_note, validate_content


@override_settings(EXPERT_NOTES_ENABLED=True)
class ExpertNoteTests(Fixture, TestCase):
    def packet(self):
        return {'operation_id': str(uuid4()), 'actor': 'Codex', 'resource': 'Spell',
            'target_pk': self.spell.pk, 'locale': 'pt-br', 'status': 'published',
            'source_digest': source_digest(self.spell), 'expected_revision': 0,
            'content': {'title': 'Contexto de teste', 'body': 'Texto fictício.', 'byline': 'Revisor fictício',
                'kind': 'context', 'applied': None, 'change': None, 'media': [],
                'sources': [{'label': 'Livro fictício, p. 1', 'url': 'https://example.test/source'}]}}

    def page(self):
        return self.client.get('/pt-br' + self.spell.get_absolute_url())

    def test_real_command_publishes_attributed_note_and_hides_after_withdrawal(self):
        self.assertNotContains(self.page(), 'expert-notes-heading')
        packet = self.packet()
        packet['content']['summary'] = 'Resumo editorial ficticio.'
        with patch('sys.stdin', StringIO(json.dumps(packet))):
            call_command('expert_note', stdout=StringIO())
        response = self.page()
        self.assertContains(response, 'Notas dos Especialistas')
        self.assertContains(response, 'Revisor fictício')
        self.assertContains(response, 'https://example.test/source')
        self.assertContains(response, 'Resumo editorial ficticio.')
        self.assertContains(response, '<details class="expert-note-details">')
        self.assertNotContains(response, '<details class="expert-note-details" open')
        mobile = self.client.get('/pt-br' + self.spell.get_absolute_url_mobile(), follow=True)
        self.assertContains(mobile, 'Notas dos Especialistas')
        note = ExpertNote.objects.get()
        self.assertEqual(ExpertNoteOperation.objects.get().actor_id, self.actor.pk)
        packet.update(id=note.pk, expected_revision=1, status='withdrawn', operation_id=str(uuid4()))
        save_note(self.actor, packet)
        self.assertNotContains(self.page(), 'expert-notes-heading')

    def test_draft_and_other_language_are_not_public(self):
        packet = self.packet()
        packet['status'] = 'draft'
        save_note(self.actor, packet)
        self.assertNotContains(self.page(), 'expert-notes-heading')
        packet.update(operation_id=str(uuid4()), locale='en', status='published')
        save_note(self.actor, packet)
        self.assertNotContains(self.page(), 'expert-notes-heading')

    def test_idempotency_revision_conflict_and_rollback_after_real_ledger_write(self):
        packet = self.packet()
        original_save = ExpertNoteOperation.save

        def fail_after_write(operation, *args, **kwargs):
            original_save(operation, *args, **kwargs)
            raise RuntimeError('Injected after actual operation ledger write')

        with patch.object(ExpertNoteOperation, 'save', fail_after_write):
            with self.assertRaises(RuntimeError):
                save_note(self.actor, packet)
        self.assertFalse(ExpertNote.objects.exists())
        self.assertFalse(ExpertNoteOperation.objects.exists())
        first = save_note(self.actor, packet)
        self.assertEqual(save_note(self.actor, packet), first)
        self.assertEqual(ExpertNote.objects.count(), 1)
        self.assertEqual(ExpertNoteOperation.objects.count(), 1)
        update = copy.deepcopy(packet)
        update.update(operation_id=str(uuid4()), id=first['id'], expected_revision=1)
        update['content']['body'] = 'Changed fictional note'
        with patch.object(ExpertNoteOperation, 'save', fail_after_write):
            with self.assertRaises(RuntimeError):
                save_note(self.actor, update)
        self.assertEqual(ExpertNote.objects.get().content, packet['content'])
        self.assertEqual(ExpertNote.objects.get().revision, 1)
        self.assertEqual(ExpertNoteOperation.objects.count(), 1)
        bad = dict(packet, operation_id=str(uuid4()), id=first['id'], expected_revision=0)
        with self.assertRaises(ValidationError):
            save_note(self.actor, bad)
        self.assertEqual(ExpertNote.objects.get().revision, 1)
        self.assertEqual(ExpertNoteOperation.objects.count(), 1)

    def test_untrusted_markup_is_escaped_and_media_urls_are_validated(self):
        packet = self.packet()
        packet['content']['body'] = '<script>alert(1)</script><iframe src="https://example.test"></iframe>'
        packet['content']['media'] = [
            {'kind': 'image', 'url': '/media/qa.png', 'caption': 'Imagem fictícia', 'alt': 'Diagrama fictício', 'source': 'QA'},
            {'kind': 'video', 'url': '/media/qa.webm', 'caption': 'Vídeo fictício', 'alt': '', 'source': 'QA'},
        ]
        save_note(self.actor, packet)
        response = self.page()
        self.assertNotContains(response, '<script>alert')
        self.assertNotContains(response, '<iframe src="https://example.test')
        self.assertContains(response, '&lt;script&gt;')
        self.assertContains(response, '<video controls preload="none"')
        self.assertContains(response, 'alt="Diagrama fictício"')
        self.assertContains(response, 'href="/media/qa.png" target="_blank" rel="noopener noreferrer"')
        for summary in ['', 'x' * 321, 123]:
            content = dict(packet['content'], summary=summary)
            with self.subTest(summary=summary), self.assertRaises(ValidationError):
                validate_content(content)
        for url in ['javascript:alert(1)', '//evil.test/x.png', '/media/../x.png', '/media/%2e%2e/x.png', '/media/x.svg']:
            content = copy.deepcopy(packet['content'])
            content['media'][0]['url'] = url
            with self.subTest(url=url), self.assertRaises(ValidationError):
                validate_content(content)

    def test_source_change_and_nonowner_block_writes(self):
        from django.contrib.auth.models import User
        packet = self.packet()
        with self.assertRaises(PermissionError):
            save_note(User.objects.create_user('outsider'), packet)
        self.spell.description = 'Changed fictional source'
        self.spell.save()
        with self.assertRaises(ValidationError):
            save_note(self.actor, packet)
        self.assertFalse(ExpertNote.objects.exists())
        self.assertFalse(ExpertNoteOperation.objects.exists())

    def test_translated_page_does_not_falsely_mark_source_changed(self):
        from dnd.models import PublishedTranslation
        save_note(self.actor, self.packet())
        PublishedTranslation.objects.create(resource='Spell', target_pk=self.spell.pk, locale='pt-br',
            payload=self.payload, source_digest=source_digest(self.spell, translation=True),
            author=self.actor, reviewer=self.actor)
        self.assertNotContains(self.page(), 'O registro mudou após')
        self.spell.description = 'Source changed after note approval'
        self.spell.save()
        self.assertContains(self.page(), 'O registro mudou após')
