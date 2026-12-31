from django.core.exceptions import ValidationError
from django.test import TestCase

from dnd.equipment_publication import validate_book_scope, validate_item_description_source
from dnd.models import DndEdition, Rulebook


class EquipmentPublicationScopeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        edition=DndEdition.objects.create(name='Equipment sources',slug='equipment-sources',system='DnD 3.5',core=False)
        cls.first=Rulebook.objects.create(name='First source',slug='first-source',abbr='ONE',dnd_edition=edition)
        cls.second=Rulebook.objects.create(name='Second source',slug='second-source',abbr='TWO',dnd_edition=edition)

    def test_explicit_sources_are_verified_and_lock_in_primary_key_order(self):
        package={'book_scope':[{'id':self.second.pk,'slug':self.second.slug},
                               {'id':self.first.pk,'slug':self.first.slug}]}
        self.assertEqual(validate_book_scope(package,[999]),sorted([self.first.pk,self.second.pk]))

    def test_matching_id_with_another_edition_slug_is_rejected(self):
        with self.assertRaisesMessage(ValidationError,'identity changed'):
            validate_book_scope({'book_scope':[{'id':self.first.pk,'slug':self.second.slug}]},[])

    def test_missing_and_repeated_sources_are_rejected(self):
        for scope in [[{'id':999999,'slug':'missing'}],
                      [{'id':self.first.pk,'slug':self.first.slug}]*2,[]]:
            with self.subTest(scope=scope),self.assertRaises(ValidationError):
                validate_book_scope({'book_scope':scope},[])

    def test_invalid_source_identifiers_cannot_be_coerced_to_existing_records(self):
        for value in [True,str(self.first.pk),0,-1]:
            with self.subTest(value=value),self.assertRaises(ValidationError):
                validate_book_scope({'book_scope':[{'id':value,'slug':self.first.slug}]},[])

    def test_legacy_packages_keep_their_existing_scope(self):
        self.assertEqual(validate_book_scope({},[55,56]),[55,56])

    def test_source_typography_is_checked_before_a_correction_can_be_committed(self):
        original='<p>A reviewed source paragraph.</p>'
        with self.assertRaisesMessage(ValidationError,'Normalize the English source typography'):
            validate_item_description_source(original+'\n\nRange: —. Table 4–6.')
        validate_item_description_source(original+'\n\nRange: --. Table 4--6.')

    def test_derived_cache_is_returned_for_source_preserving_relation_corrections(self):
        html=validate_item_description_source('The shield deals *2d6* damage.')
        self.assertIn('<strong>2d6</strong>',html)
        self.assertIn('The shield deals',html)
