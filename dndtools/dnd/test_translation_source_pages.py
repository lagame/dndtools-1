from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase

from dnd.editorial import approve, serialize_form, source_digest, translation_form
from dnd.models import DndEdition, EditorialProposal, Item, PublishedTranslation, Rulebook


class TranslationSourcePagesTests(TestCase):
    def setUp(self):
        edition = DndEdition.objects.create(name='Core 3.5', system='DnD 3.5', slug='page-35', core=True)
        book = Rulebook.objects.create(name='Source', slug='page-source', abbr='PS', dnd_edition=edition)
        self.item = Item.objects.create(name='Equipment', slug='page-equipment', type='MUN',
                                        rulebook=book, page=10, description='Complete original rules.')
        self.owner = User.objects.create_superuser(settings.ADMINS[0][0], settings.ADMINS[0][1], 'test-only-password')
        self.data = {'name': 'Equipamento', 'description': 'Regras completas em português.'}

    def test_first_translation_can_cite_the_portuguese_print_page(self):
        form = translation_form(self.item)(dict(self.data, page=23))
        self.assertTrue(form.is_valid(), form.errors)
        proposal = EditorialProposal.objects.create(resource='Item', action='translate', target_pk=self.item.pk,
            payload=serialize_form(form), source_digest=source_digest(self.item, translation=True), author=self.owner)
        approve(proposal, self.owner)
        self.assertEqual(self.client.get('/pt-br' + self.item.get_absolute_url()).context['item'].page, 23)
        self.assertEqual(self.client.get(self.item.get_absolute_url()).context['item'].page, 10)
        self.item.refresh_from_db()
        self.assertEqual(self.item.page, 10)

    def test_older_clients_preserve_published_page_and_do_not_invent_an_override(self):
        form = translation_form(self.item)(self.data)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertNotIn('page', serialize_form(form))
        PublishedTranslation.objects.create(resource='Item', target_pk=self.item.pk, locale='pt-br',
            payload=dict(self.data, page=23), source_digest=source_digest(self.item, translation=True),
            author=self.owner, reviewer=self.owner)
        retained = translation_form(self.item)(self.data)
        self.assertTrue(retained.is_valid(), retained.errors)
        self.assertEqual(serialize_form(retained)['page'], 23)
        invalid = translation_form(self.item)(dict(self.data, page='not a printed page'))
        self.assertFalse(invalid.is_valid())
