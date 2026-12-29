from types import SimpleNamespace

from django.test import SimpleTestCase

from dnd.utilities import normalize_legacy_negative_penalties, update_html_cache_attributes


class CatalogNegativeNumbersTests(SimpleTestCase):
    def test_portuguese_weapon_penalty_keeps_a_minus_in_rendered_rules(self):
        source = 'Uma única mão: sofre –4 de penalidade nas jogadas de ataque.'
        record = SimpleNamespace(description=source)
        update_html_cache_attributes(record, 'description')
        self.assertIn('-4 de penalidade', record.description_html)
        self.assertNotIn('—4', record.description_html)
        self.assertIn('--4 de penalidade', record.description)  # Canonical Textile source is preserved.

    def test_only_numeric_penalty_context_is_changed(self):
        source = '--4 penalty; --2 de penalidade; --1 size; --3 tamanho; range 01--80; prose -- next; /item--123/'
        expected = '-4 penalty; -2 de penalidade; -1 size; -3 tamanho; range 01--80; prose -- next; /item--123/'
        self.assertEqual(normalize_legacy_negative_penalties(source), expected)
