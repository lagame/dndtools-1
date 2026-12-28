from django.test import TestCase
from dnd import test_tools
from dnd.models import Rulebook


class DiscoveryTests(TestCase):
    setUpTestData = classmethod(test_tools.ToolPagesTest.setUpTestData.__func__)

    def test_fireball_never_appears_as_potion_but_scroll_and_wand_do(self):
        for language in ('', '/pt-br'):
            page = self.client.get(language + '/tools/discover/', {'kind': 'potion'})
            self.assertEqual(page.context['page'].paginator.count, 0)
            page = self.client.get(language + '/tools/discover/', {'kind': 'wand', 'q': 'Fireball'})
            self.assertEqual(page.context['page'].paginator.count, 2)
            self.assertEqual(page.context['page'][0]['amount'], 11250)
            self.assertEqual(page.context['page'][1]['amount'], 13500)

    def test_budget_crafting_and_published_translation_search(self):
        page = self.client.get('/pt-br/tools/discover/', {'kind': 'wand', 'q': 'Bola de Fogo', 'budget': 6000})
        self.assertEqual(page.context['page'].paginator.count, 0)
        page = self.client.get('/pt-br/tools/discover/', {'kind': 'wand', 'q': 'Bola de Fogo', 'budget': 6000, 'basis': 'create'})
        self.assertEqual(page.context['page'].paginator.count, 1)
        self.assertEqual(page.context['page'][0]['amount'], 5625)
        self.assertContains(page, '?spell=%s&amp;cls=wizard' % self.fireball.pk)

    def test_components_unknown_targets_and_creator_level(self):
        self.shield.range = 'Touch'
        self.shield.target = 'Creature touched'
        self.shield.save()
        page = self.client.get('/tools/discover/', {'kind': 'potion', 'creator_cl': 1})
        self.assertEqual(page.context['page'].paginator.count, 0)
        page = self.client.get('/tools/discover/', {'kind': 'potion', 'creator_cl': 3})
        self.assertEqual(page.context['page'].paginator.count, 2)
        self.shield.material_component = True
        self.shield.save()
        self.assertEqual(self.client.get('/tools/discover/').context['page'].paginator.count, 0)
        page = self.client.get('/tools/discover/', {'components': 'yes'})
        self.assertEqual(page.context['page'].paginator.count, 2)
        self.assertContains(page, 'Base price only:')
        self.shield.target = ''
        self.shield.save()
        self.assertEqual(self.client.get('/tools/discover/', {'components': 'yes'}).context['page'].paginator.count, 0)

    def test_books_and_class_versions_are_not_combined(self):
        other = Rulebook.objects.create(name='Other', slug='other', dnd_edition=self.book.dnd_edition)
        page = self.client.get('/tools/discover/', {'kind': 'scroll', 'books': other.pk})
        self.assertEqual(page.context['page'].paginator.count, 0)
        page = self.client.get('/tools/discover/', {'kind': 'scroll', 'books': self.book.pk, 'cls': 'sorcerer', 'q': 'Fireball'})
        self.assertEqual(page.context['page'].paginator.count, 1)
        self.assertEqual(page.context['page'][0]['cl'], 6)
