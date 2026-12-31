import json

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase

from dnd.editorial import approve, editable_form, serialize_form, source_digest
from dnd.editorial_import import preview_digest, publish_rows, validated_rows
from dnd.item_requirements import active_row, publish_requirements, validate_submission
from dnd.models import DndEdition, EditorialProposal, Feat, FeatCategory, Item, Rulebook


class ItemGeneralFeatPrerequisitesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(settings.ADMINS[0][0], settings.ADMINS[0][1])
        edition = DndEdition.objects.create(name='Core 3.5', slug='core-35', system='DnD 3.5', core=True)
        cls.book = Rulebook.objects.create(name='Test Guide', slug='test-guide', abbr='TG', dnd_edition=edition)
        category = FeatCategory.objects.create(name='Item Creation', slug='item-creation')
        cls.craft = Feat.objects.create(name='Craft Equipment', slug='craft-equipment', rulebook=cls.book,
                                       page=92, description='A creation feat.', benefit='Create equipment.')
        cls.craft.feat_categories.add(category)
        cls.general = Feat.objects.create(name='General Prerequisite', slug='general-prerequisite',
                                         rulebook=cls.book, page=96, description='A general feat.', benefit='Use a technique.')

    def test_trusted_import_and_requirement_tree_preserve_both_feat_categories(self):
        content = json.dumps([dict(resource='Item', name='Specific Sword', rulebook=self.book.pk,
            page=228, type='MAG', description='Requires both feats.',
            source_reference='Test Guide, p. 228',
            required_feats=[self.craft.pk, self.general.pk])])
        rows = validated_rows(content, 'Item', None, json_file=True)
        publish_rows(content, 'Item', None, self.owner, json_file=True, expected_digest=preview_digest(rows))
        item = Item.objects.get(name='Specific Sword')
        self.assertEqual(set(item.required_feats.values_list('pk', flat=True)), {self.craft.pk, self.general.pk})
        requirements = {'op': 'all', 'children': [dict(kind='feat', original_name=feat.name,
            target_id=feat.pk, reference=dict(rulebook_id=self.book.pk, page=feat.page))
            for feat in (self.craft, self.general)]}
        envelope, _ = validate_submission(dict(resource='ItemCreationRequirements', version=1, items=[
            dict(item_id=item.pk, original_name=item.name, rulebook_id=self.book.pk, page=item.page,
                 source=dict(rulebook_id=self.book.pk, pages=[228]), requirements=requirements)]))
        proposal = EditorialProposal.objects.create(resource='Item', action='item_reqs', author=self.owner,
            reviewer=self.owner, status='approved', payload=envelope)
        publish_requirements(envelope, proposal)
        item.refresh_from_db()
        self.assertEqual(active_row(item)['requirements'], requirements)
        for prefix in ('', '/pt-br'):
            response = self.client.get(prefix + item.get_absolute_url())
            self.assertContains(response, self.craft.get_absolute_url())
            self.assertContains(response, self.general.get_absolute_url())

    def test_correction_keeps_existing_general_and_creation_links(self):
        item = Item.objects.create(name='Existing Sword', slug='existing-sword', rulebook=self.book,
                                   page=227, type='MAG', description='Existing rule.')
        item.required_feats.add(self.craft, self.general)
        payload = {}
        for name in editable_form('Item').base_fields:
            field = Item._meta.get_field(name)
            value = field.value_from_object(item)
            payload[name] = [obj.pk for obj in value] if field.many_to_many else value
        payload['description'] = 'Corrected rule with both prerequisites.'
        form = editable_form('Item')(payload, instance=item)
        self.assertTrue(form.is_valid(), form.errors)
        proposal = EditorialProposal.objects.create(resource='Item', action='correct', target_pk=item.pk,
            author=self.owner, source_digest=source_digest(Item.objects.get(pk=item.pk)), payload=serialize_form(form))
        approve(proposal, self.owner)
        item.refresh_from_db()
        self.assertEqual(item.description, payload['description'])
        self.assertEqual(set(item.required_feats.values_list('pk', flat=True)), {self.craft.pk, self.general.pk})
