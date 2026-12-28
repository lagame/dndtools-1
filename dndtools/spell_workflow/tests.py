from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
import threading
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from dnd.editorial import approve, source_digest, translatable_fields
from dnd.models import DndEdition, EditorialProposal, PublishedTranslation, Rulebook, Spell, SpellSchool
from . import service
from .models import TranslationWorkItem


class Fixture:
    def setUp(self):
        super().setUp()
        self.actor = User.objects.create_superuser(settings.ADMINS[0][0], settings.ADMINS[0][1], 'fictional-password')
        ed = DndEdition.objects.create(name='QA 3.5', slug='qa35', system='DnD 3.5', core=True)
        self.book = Rulebook.objects.create(name='Fictional QA', abbr='QA', slug='fictional-qa', dnd_edition=ed)
        self.school = SpellSchool.objects.create(name='Evocation', slug='evocation')
        self.spell = self.make_spell('Fictional Ray')
        self.payload = {'name': 'Raio de Teste', 'description': 'Causa 1d6 de dano de fogo.'}

    def make_spell(self, name):
        return Spell.objects.create(name=name, slug=name.lower().replace(' ', '-'), rulebook=self.book,
            school=self.school, description='Deals 1d6 fire damage.', verbal_component=True,
            somatic_component=True, material_component=False, arcane_focus_component=False,
            divine_focus_component=False, xp_component=False, meta_breath_component=False,
            true_name_component=False)

    def prepare(self, spell=None):
        spell = spell or self.spell
        reserved = service.reserve(spell.pk, self.actor)
        evidence = {'unresolved': [], 'fields': {
            key: {'comparison': 'match', 'pdf_page': 1, 'printed_page': 1,
                  'source_file_digest': '0' * 64} for key in self.payload},
            'review': {'verdict': 'pass', 'checks': sorted(service.CHECKS),
                'translator_run': 'fictional-translator', 'reviewer_run': 'fictional-reviewer',
                'source_digest': service.digest(reserved['snapshot']['source']),
                'candidate_digest': service.digest(self.payload)}}
        service.review(spell.pk, self.actor, reserved['claim'], self.payload, evidence)
        return reserved['claim']

    def proposal(self, spell=None, payload=None):
        spell = spell or self.spell
        return EditorialProposal.objects.create(resource='Spell', action='translate', target_pk=spell.pk,
            locale='pt-br', author=self.actor, payload=payload or self.payload,
            source_digest=source_digest(spell, translation=True), source_reference='Fictional isolated QA')

    def runtime(self):
        scope = {}
        base = Path(__file__).resolve().parents[2] / 'scripts' / 'catalog_translations'
        if not base.is_dir():
            base = Path('/workspace/scripts/catalog_translations')
        exec((base / 'validation.py').read_text(encoding='utf8'), scope)
        exec((base / 'remote_runtime.py').read_text(encoding='utf8'), scope)
        return scope

    def packet(self, spell, claim):
        runtime = self.runtime()
        entry = runtime['record'](spell, None)
        entry.update(payload=self.payload, review_note='Fictional QA', work_claim=claim)
        return entry


class ApprovalTests(Fixture, TestCase):
    def test_coordinated_publisher_preserves_reviewed_typography_and_renders_html(self):
        from html import unescape
        from types import SimpleNamespace
        from dnd.localization import localize_record
        self.payload['description'] = 'Uma  chama — descrita como “brilhante” — causa 1d6 de dano de fogo.\n'
        claim = self.prepare()
        runtime = self.runtime()
        entry = self.packet(self.spell, claim)
        original = dict(entry['payload'])
        before = runtime['preview']([entry])
        first = runtime['publish']({'batch_id': 'typography-qa', 'entries': [entry]})
        row = PublishedTranslation.objects.get()
        self.assertEqual(row.payload, original)
        self.assertEqual(entry['payload'], original)
        self.assertEqual(EditorialProposal.objects.get().payload, original)
        self.assertEqual(TranslationWorkItem.objects.get().candidate_digest, service.digest(original))
        fresh = Spell.objects.get(pk=self.spell.pk)
        self.assertFalse(localize_record(SimpleNamespace(LANGUAGE_CODE='pt-br'), fresh))
        rendered = unescape(fresh.description_html)
        self.assertIn('"brilhante"', rendered)
        self.assertIn('—', rendered)
        self.assertIn('1d6', rendered)
        self.assertIn('<p>', rendered)
        second = runtime['publish']({'batch_id': 'typography-qa', 'entries': [entry]})
        self.assertTrue(second['records'][0]['unchanged'])
        self.assertFalse(first['records'][0]['unchanged'])
        self.assertEqual(EditorialProposal.objects.count(), 1)
        runtime['restore']({'before': before, 'receipt': first,
                            'work_claims': {str(self.spell.pk): claim}})
        self.assertFalse(PublishedTranslation.objects.exists())

    def test_coordinated_publisher_keeps_typographic_candidate_guard(self):
        self.payload['description'] = 'Uma chama — brilhante — causa 1d6 de dano de fogo.'
        claim = self.prepare()
        runtime = self.runtime()
        entry = self.packet(self.spell, claim)
        entry['payload'] = dict(entry['payload'], description=self.payload['description'].replace('—', '–'))
        with self.assertRaises(ValidationError):
            runtime['publish']({'batch_id': 'tampered-typography-qa', 'entries': [entry]})
        self.assertFalse(PublishedTranslation.objects.exists())
        self.assertFalse(EditorialProposal.objects.exists())
        self.assertEqual(TranslationWorkItem.objects.get().state, 'reviewed')

    def test_coordinated_publisher_rejects_unreviewed_whitespace_change(self):
        claim = self.prepare()
        runtime = self.runtime()
        entry = self.packet(self.spell, claim)
        entry['payload'] = dict(entry['payload'], description=self.payload['description'] + '\n')
        with self.assertRaises(ValidationError):
            runtime['publish']({'batch_id': 'tampered-whitespace-qa', 'entries': [entry]})
        self.assertFalse(PublishedTranslation.objects.exists())
        self.assertFalse(EditorialProposal.objects.exists())
        self.assertEqual(TranslationWorkItem.objects.get().state, 'reviewed')

    @override_settings(SPELL_TRANSLATION_WORKFLOW_ENABLED=False)
    def test_unclaimed_legacy_publisher_keeps_historical_normalization(self):
        from dnd.utilities import remove_special_chars
        self.payload['description'] = 'Uma  chama — descrita como “brilhante” — causa 1d6 de dano de fogo.\n'
        runtime = self.runtime()
        entry = runtime['record'](self.spell, None)
        entry.update(payload=self.payload, review_note='Fictional legacy typography QA')
        runtime['publish']({'batch_id': 'legacy-typography-qa', 'entries': [entry]})
        expected = dict(self.payload, description=remove_special_chars(self.payload['description'], strict=True).strip())
        self.assertEqual(PublishedTranslation.objects.get().payload, expected)
        self.assertFalse(TranslationWorkItem.objects.exists())

    @override_settings(SPELL_TRANSLATION_WORKFLOW_ENABLED=False)
    def test_disabled_workflow_keeps_legacy_publisher_call_signature(self):
        runtime = self.runtime()
        entry = runtime['record'](self.spell, None)
        entry.update(payload=self.payload, review_note='Fictional legacy QA')
        runtime['approve'] = lambda proposal, actor: approve(proposal, actor)
        before = runtime['preview']([entry])
        receipt = runtime['publish']({'batch_id': 'fictional-qa', 'entries': [entry]})
        self.assertEqual(PublishedTranslation.objects.count(), 1)
        self.assertFalse(TranslationWorkItem.objects.exists())
        with patch.object(runtime['apps'], 'is_installed', return_value=False):
            runtime['restore']({'before': before, 'receipt': receipt})
        self.assertFalse(PublishedTranslation.objects.exists())

    def test_canonical_approval_rejects_unclaimed_translation(self):
        p = self.proposal()
        with self.assertRaises(ValidationError):
            approve(p, self.actor)
        self.assertFalse(PublishedTranslation.objects.exists())
        p.refresh_from_db()
        self.assertEqual(p.status, 'pending')

    def test_component_change_invalidates_review_without_text_digest_change(self):
        claim = self.prepare()
        before = source_digest(self.spell, translation=True)
        self.spell.material_component = True
        self.spell.save()
        self.assertEqual(before, source_digest(self.spell, translation=True))
        with self.assertRaises(ValidationError):
            approve(self.proposal(), self.actor, work_claim=claim)
        self.assertFalse(PublishedTranslation.objects.exists())
        self.assertEqual(TranslationWorkItem.objects.get().state, 'reviewed')

    def test_translation_written_by_another_path_is_not_overwritten(self):
        claim = self.prepare()
        other = PublishedTranslation.objects.create(resource='Spell', target_pk=self.spell.pk,
            locale='pt-br', payload={'name': 'Existing', 'description': 'Existing text'},
            source_digest=source_digest(self.spell, translation=True), author=self.actor, reviewer=self.actor)
        with self.assertRaises(ValidationError):
            approve(self.proposal(), self.actor, work_claim=claim)
        other.refresh_from_db()
        self.assertEqual(other.payload['name'], 'Existing')

    def test_expired_and_reacquired_claim_rejects_old_generation(self):
        first = self.prepare()
        TranslationWorkItem.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        second = service.reserve(self.spell.pk, self.actor)['claim']
        self.assertGreater(second['generation'], first['generation'])
        with self.assertRaises(ValidationError):
            service.renew(self.spell.pk, self.actor, first)
        self.assertEqual(service.renew(self.spell.pk, self.actor, second), second)

    def test_review_must_be_independent_and_bound_to_candidate(self):
        reserved = service.reserve(self.spell.pk, self.actor)
        with self.assertRaises(ValidationError):
            service.review(self.spell.pk, self.actor, reserved['claim'], self.payload,
                {'unresolved': [], 'review': {'verdict': 'pass', 'translator_run': 'same', 'reviewer_run': 'same'}})
        self.assertEqual(TranslationWorkItem.objects.get().state, 'reserved')

    def test_both_lanes_must_acknowledge_before_reservation(self):
        with override_settings(SPELL_TRANSLATION_COORDINATION_ACK=('magias',)):
            with self.assertRaises(ValidationError):
                service.reserve(self.spell.pk, self.actor)
        self.assertFalse(TranslationWorkItem.objects.exists())

    def test_current_translation_is_not_reserved(self):
        claim = self.prepare()
        approve(self.proposal(), self.actor, work_claim=claim)
        with self.assertRaises(ValidationError):
            service.reserve(self.spell.pk, self.actor)

    def test_rollback_after_first_real_approval_and_idempotent_retry(self):
        other = self.make_spell('Second Fictional Ray')
        claims = [self.prepare(), self.prepare(other)]
        entries = [self.packet(s, c) for s, c in zip([self.spell, other], claims)]
        runtime = self.runtime()
        original = runtime['approve']
        calls = []

        def fail_after_first(p, actor, **kwargs):
            result = original(p, actor, **kwargs)
            calls.append(p.target_pk)
            if len(calls) == 2:
                raise RuntimeError('Injected after second real approval')
            return result

        runtime['approve'] = fail_after_first
        with self.assertRaises(RuntimeError):
            runtime['publish']({'batch_id': 'fictional-qa', 'entries': entries})
        self.assertEqual(len(calls), 2)
        self.assertEqual(PublishedTranslation.objects.count(), 0)
        self.assertEqual(EditorialProposal.objects.count(), 0)
        self.assertEqual(list(TranslationWorkItem.objects.values_list('state', flat=True)), ['reviewed', 'reviewed'])
        self.assertFalse(any(TranslationWorkItem.objects.values_list('result', flat=True)))
        for spell in (self.spell, other):
            spell.refresh_from_db()
            self.assertEqual(translatable_fields(spell)['description'], 'Deals 1d6 fire damage.')
        runtime['approve'] = original
        first = runtime['publish']({'batch_id': 'fictional-qa', 'entries': entries})
        second = runtime['publish']({'batch_id': 'fictional-qa', 'entries': entries})
        self.assertTrue(all(not r['unchanged'] for r in first['records']))
        self.assertTrue(all(r['unchanged'] for r in second['records']))
        self.assertEqual(PublishedTranslation.objects.count(), 2)
        self.assertEqual(EditorialProposal.objects.count(), 2)
        self.assertEqual(TranslationWorkItem.objects.filter(state='published').count(), 2)

    def test_restore_uses_claim_and_preserves_later_edit(self):
        claim = self.prepare()
        runtime = self.runtime()
        entry = self.packet(self.spell, claim)
        before = runtime['preview']([entry])
        receipt = runtime['publish']({'batch_id': 'fictional-qa', 'entries': [entry]})
        data = {'before': before, 'receipt': receipt, 'work_claims': {str(self.spell.pk): claim}}
        row = PublishedTranslation.objects.get()
        row.payload['name'] = 'Later edit'
        row.save()
        with self.assertRaises(ValidationError):
            runtime['restore'](data)
        self.assertEqual(PublishedTranslation.objects.get().payload['name'], 'Later edit')
        self.assertEqual(TranslationWorkItem.objects.get().state, 'published')

    def test_restore_preserves_prior_page_after_expired_claim_recovery(self):
        prior = PublishedTranslation.objects.create(resource='Spell', target_pk=self.spell.pk,
            locale='pt-br', payload={'name': 'Old', 'description': 'Old', 'page': 42},
            source_digest='stale', author=self.actor, reviewer=self.actor)
        with self.assertRaises(ValidationError):
            service.reserve(self.spell.pk, self.actor)
        runtime = self.runtime()
        entry = runtime['record'](self.spell, prior)
        entry.update(payload=self.payload, review_note='Fictional historical publication')
        before = runtime['preview']([entry])
        # Historical receipt fixture: restoration remains supported without admitting
        # an existing translation to the missing-only reservation/review policy.
        snapshot = {'source': service.source_snapshot(self.spell),
                    'translation': service.translation_snapshot(self.spell)}
        with override_settings(SPELL_TRANSLATION_WORKFLOW_ENABLED=False):
            receipt = runtime['publish']({'batch_id': 'fictional-qa', 'entries': [entry]})
        work = TranslationWorkItem.objects.create(resource='Spell', target_pk=self.spell.pk,
            lane=service.LANE, state='published', snapshot=snapshot,
            expires_at=timezone.now() - timedelta(seconds=1),
            result={'translation': service.translation_snapshot(self.spell)})
        claim = service.handle(work)
        self.assertEqual(PublishedTranslation.objects.get().payload['page'], 42)
        TranslationWorkItem.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        renewed = service.recover_claim(self.spell.pk, self.actor, claim)
        self.assertGreater(renewed['generation'], claim['generation'])
        data = {'before': before, 'receipt': receipt, 'work_claims': {str(self.spell.pk): renewed}}
        runtime['restore'](data)
        runtime['restore'](data)
        self.assertEqual(PublishedTranslation.objects.get().payload, prior.payload)
        self.assertEqual(TranslationWorkItem.objects.get().state, 'restored')

    def test_restore_removes_new_translation_and_replays(self):
        claim = self.prepare()
        runtime = self.runtime()
        entry = self.packet(self.spell, claim)
        before = runtime['preview']([entry])
        receipt = runtime['publish']({'batch_id': 'fictional-qa', 'entries': [entry]})
        data = {'before': before, 'receipt': receipt, 'work_claims': {str(self.spell.pk): claim}}
        runtime['restore'](data)
        runtime['restore'](data)
        self.assertFalse(PublishedTranslation.objects.exists())
        self.assertEqual(EditorialProposal.objects.count(), 1)
        self.assertEqual(TranslationWorkItem.objects.get().state, 'restored')

    def test_descriptor_change_invalidates_review(self):
        from dnd.models import SpellDescriptor
        claim = self.prepare()
        self.spell.descriptors.add(SpellDescriptor.objects.create(name='Fire', slug='fire'))
        with self.assertRaises(ValidationError):
            approve(self.proposal(), self.actor, work_claim=claim)
        self.assertFalse(PublishedTranslation.objects.exists())

    def test_nonspell_lane_is_excluded(self):
        self.school.name = 'Desert Wind'
        self.school.save()
        with self.assertRaises(ValidationError):
            service.reserve(self.spell.pk, self.actor)
        self.assertFalse(TranslationWorkItem.objects.exists())
        approve(self.proposal(), self.actor)
        self.assertEqual(PublishedTranslation.objects.count(), 1)

    def test_source_correction_blocked_while_reserved(self):
        self.prepare()
        proposal = self.proposal()
        proposal.action = 'correct'
        proposal.source_digest = source_digest(self.spell)
        proposal.save()
        with self.assertRaises(ValidationError):
            approve(proposal, self.actor)
        self.spell.refresh_from_db()
        self.assertEqual(self.spell.name, 'Fictional Ray')

    def test_non_owner_cannot_reserve(self):
        outsider = User.objects.create_user('outsider', 'outsider@example.test')
        with self.assertRaises(PermissionError):
            service.reserve(self.spell.pk, outsider)

    def test_guard_regression_detects_bypass(self):
        # Equivalent injected broken implementation: only this deliberate bypass publishes.
        with patch('spell_workflow.service.guard_approval'), patch('spell_workflow.service.record_publication'):
            approve(self.proposal(), self.actor)
        self.assertEqual(PublishedTranslation.objects.count(), 1)


class ClaimConcurrencyTests(Fixture, TransactionTestCase):
    def test_two_sessions_cannot_reserve_same_record(self):
        barrier = threading.Barrier(2)
        actor_id, spell_id = self.actor.pk, self.spell.pk

        def attempt():
            close_old_connections()
            try:
                actor = User.objects.get(pk=actor_id)
                barrier.wait(timeout=10)
                try:
                    service.reserve(spell_id, actor)
                    return 'reserved'
                except ValidationError:
                    return 'rejected'
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: attempt(), range(2)))
        self.assertEqual(sorted(results), ['rejected', 'reserved'])
        self.assertEqual(TranslationWorkItem.objects.count(), 1)
