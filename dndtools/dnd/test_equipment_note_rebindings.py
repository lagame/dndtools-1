from copy import deepcopy
from uuid import uuid4

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.test import TestCase, override_settings

from dnd.editorial import source_digest
from dnd.equipment_publication import rebind_reviewed_notes, validate_note_rebindings
from dnd.models import DndEdition, Item, Rulebook
from expert_notes.models import ExpertNote, ExpertNoteOperation
from expert_notes.service import save_note


@override_settings(ADMINS=[('equipment-owner', 'owner@example.test')])
class EquipmentNoteRebindingTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create(username='equipment-owner', email='owner@example.test',
                                         is_superuser=True, is_staff=True)
        self.other = User.objects.create(username='another-editor')
        edition = DndEdition.objects.create(name='Equipment', slug='equipment', system='DnD 3.5', core=False)
        book = Rulebook.objects.create(name='Source', slug='source', abbr='SRC', dnd_edition=edition)
        self.item = Item.objects.create(name='Shield', slug='shield', rulebook=book,
                                       type='MAG', description='Full shield rules.', price_gp=100)
        self.original_operations = []
        for locale in ('en', 'pt-br'):
            content = dict(title='Source difference', body='Complete explanation of the source difference.',
                           byline='Original reviewer', kind='context', applied=None, change=None,
                           sources=[{'label': 'Source p. 221', 'url': ''}], media=[])
            operation = str(uuid4())
            self.original_operations.append(operation)
            save_note(self.owner, dict(operation_id=operation, actor='original source review',
                resource='Item', target_pk=self.item.pk, expected_revision=0, locale=locale,
                status='published', content=content, source_digest=source_digest(self.item)))

    def existing(self):
        return list(ExpertNote.objects.filter(resource='Item', target_pk=self.item.pk).order_by('pk').values())

    def plans(self):
        return [dict(id=row['id'], locale=row['locale'], status=row['status'],
                     content=deepcopy(row['content']), expected_revision=row['revision'],
                     operation_id=str(uuid4())) for row in self.existing()]

    def test_source_correction_keeps_complete_notes_and_records_new_binding(self):
        before = self.existing()
        self.item.price_gp = 120
        self.item.save()
        results = rebind_reviewed_notes(self.owner, self.item, self.plans())
        self.assertEqual(len(results), 2)
        for old, new in zip(before, self.existing()):
            self.assertEqual(new['content'], old['content'])
            self.assertEqual(new['locale'], old['locale'])
            self.assertEqual(new['status'], old['status'])
            self.assertEqual(new['revision'], old['revision'] + 1)
            self.assertNotEqual(new['source_digest'], old['source_digest'])
            self.assertEqual(new['source_digest'], source_digest(self.item))
        self.assertEqual(ExpertNoteOperation.objects.count(), 4)

    def test_uses_current_locked_source_instead_of_a_stale_instance(self):
        stale = Item.objects.get(pk=self.item.pk)
        self.item.description = 'Revised full shield rules.'
        self.item.save()
        rebind_reviewed_notes(self.owner, stale, self.plans())
        self.assertEqual(self.existing()[0]['source_digest'], source_digest(self.item))

    def test_missing_extra_and_repeated_notes_are_rejected(self):
        plans = self.plans()
        bad = [plans[:1], plans + [deepcopy(plans[0])], [plans[0], deepcopy(plans[0])]]
        unknown = deepcopy(plans)
        unknown[1]['id'] = 999999
        bad.append(unknown)
        for candidate in bad:
            with self.subTest(candidate=candidate), self.assertRaises(ValidationError):
                validate_note_rebindings(self.existing(), candidate)

    def test_text_authorship_sources_state_locale_and_revision_cannot_change(self):
        for field, value in [('locale', 'fr'), ('status', 'withdrawn'),
                             ('expected_revision', 999), ('expected_revision', True),
                             ('id', True)]:
            plans = self.plans()
            plans[0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValidationError):
                validate_note_rebindings(self.existing(), plans)
        for field, value in [('body', 'Shortened text'), ('byline', 'Another reviewer'),
                             ('sources', [{'label': 'Another source', 'url': ''}])]:
            plans = self.plans()
            plans[0]['content'][field] = value
            with self.subTest(field=field), self.assertRaises(ValidationError):
                validate_note_rebindings(self.existing(), plans)

    def test_invalid_and_repeated_operation_ids_are_rejected(self):
        for value in [None, True, {}, 42, 'invalid']:
            plans = self.plans()
            plans[0]['operation_id'] = value
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_note_rebindings(self.existing(), plans)
        plans = self.plans()
        plans[1]['operation_id'] = plans[0]['operation_id'].upper()
        with self.assertRaises(ValidationError):
            validate_note_rebindings(self.existing(), plans)

    def test_canonical_failure_rolls_back_prior_note_and_item_changes(self):
        before = self.existing()
        plans = self.plans()
        plans[1]['operation_id'] = self.original_operations[1]
        with self.assertRaises(ValidationError), transaction.atomic():
            self.item.description = 'Source correction that must roll back.'
            self.item.save()
            rebind_reviewed_notes(self.owner, self.item, plans)
        self.item.refresh_from_db()
        self.assertEqual(self.item.description, 'Full shield rules.')
        self.assertEqual(self.existing(), before)
        self.assertEqual(ExpertNoteOperation.objects.count(), 2)

    def test_non_owner_cannot_rebind_even_an_empty_note_list(self):
        with self.assertRaises(PermissionError):
            rebind_reviewed_notes(self.other, self.item, self.plans())
        empty = Item.objects.create(name='Empty', slug='empty', type='MUN', rulebook=self.item.rulebook)
        with self.assertRaises(PermissionError):
            rebind_reviewed_notes(self.other, empty, [])

    def test_item_without_notes_needs_no_placeholder_or_new_note(self):
        empty = Item.objects.create(name='Empty', slug='empty', type='MUN', rulebook=self.item.rulebook)
        self.assertEqual(rebind_reviewed_notes(self.owner, empty, []), [])
        self.assertEqual(ExpertNote.objects.count(), 2)

    def test_rebinding_rechecks_revision_before_any_write(self):
        plans = self.plans()
        rebind_reviewed_notes(self.owner, self.item, self.plans())
        before = self.existing()
        with self.assertRaises(ValidationError):
            rebind_reviewed_notes(self.owner, self.item, plans)
        self.assertEqual(self.existing(), before)

    def test_draft_and_withdrawn_states_stay_unpublished(self):
        for row, status in zip(self.existing(), ('draft', 'withdrawn')):
            save_note(self.owner, dict(id=row['id'], locale=row['locale'], status=status,
                content=row['content'], expected_revision=row['revision'], operation_id=str(uuid4()),
                actor='review state', resource='Item', target_pk=self.item.pk,
                source_digest=source_digest(self.item)))
        rebind_reviewed_notes(self.owner, self.item, self.plans())
        self.assertEqual([r['status'] for r in self.existing()], ['draft', 'withdrawn'])

    def test_existing_correction_keeps_authorship_and_full_change_record(self):
        row = self.existing()[0]
        content = deepcopy(row['content'])
        content.update(kind='independent_review', applied=True,
                       change={'before': 'Original value.', 'after': 'Correct value.',
                               'reason': 'Original source review.'})
        save_note(self.owner, dict(id=row['id'], locale=row['locale'], status=row['status'],
            content=content, expected_revision=row['revision'], operation_id=str(uuid4()),
            actor='original correction', resource='Item', target_pk=self.item.pk,
            source_digest=source_digest(self.item)))
        rebind_reviewed_notes(self.owner, self.item, self.plans())
        self.assertEqual(self.existing()[0]['content'], content)
