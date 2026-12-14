from html.parser import HTMLParser
from types import SimpleNamespace

from django.test import SimpleTestCase

from dnd.utilities import normalize_legacy_class_tables, update_html_cache_attributes
from dnd.templatetags.catalog_html import safe_catalog_html


class TableStructure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.row = []
            self.rows.append(self.row)
        elif tag in ('th', 'td') and self.row is not None:
            self.row.append((tag, dict(attrs)))


class ClassTableRenderingTests(SimpleTestCase):
    def table(self, value):
        obj = SimpleNamespace(advancement=value)
        update_html_cache_attributes(obj, 'advancement')
        parser = TableStructure()
        parser.feed(str(safe_catalog_html(obj.advancement_html)))
        return obj, parser.rows

    def test_legacy_grouped_headers_do_not_merge_with_first_level(self):
        source = '|_\\6. |_\\10=. Magias por Nível |_.\n |_. Nível |_. BBA |_. Fort |_. Ref |_. Von |_. Especial |_. 0 |_. 1º |_. 2º |_. 3º |_. 4º |_. 5º |_. 6º |_. 7º |_. 8º |_. 9º |_.\n'
        source += ''.join('| %dº | +0 | +2 | +0 | +2 | Companheiro animal | 3 | 1 | -- | -- | -- | -- | -- | -- | -- | -- |\n' % level for level in range(1, 21))
        obj, rows = self.table(source)
        self.assertEqual(len(rows), 22)
        self.assertEqual([len(row) for row in rows], [2] + [16] * 21)
        self.assertEqual([cell[1]['colspan'] for cell in rows[0]], ['6', '10'])
        self.assertTrue(all(cell[0] == 'th' for cell in rows[1]))
        self.assertTrue(all(cell[0] == 'td' for cell in rows[2]))
        self.assertEqual(obj.advancement, source)
        self.assertNotIn('_.<br', obj.advancement_html)

    def test_modern_tables_and_non_table_text_remain_unchanged(self):
        source = 'p. Texto com |_. fora de uma tabela.\n\n|_. Nível|_. Especial|\n|1º|Uma habilidade|\n'
        self.assertEqual(normalize_legacy_class_tables(source), source)

    def test_rendering_does_not_change_signed_bonuses_or_slots(self):
        source = '|_. Nível |_. BBA |_. Penalidade |_. Magias |_.\n| 8º | +6/+1 | -2 | 4 |\n'
        obj, rows = self.table(source)
        self.assertEqual([len(row) for row in rows], [4, 4])
        self.assertIn('+6/+1', obj.advancement_html)
        self.assertIn('-2', obj.advancement_html)

    def test_class_features_tables_use_the_same_legacy_fix(self):
        source = '|_. Nível |_. Especial |_.\n | 1º | Uma habilidade |\n'
        obj = SimpleNamespace(class_features=source)
        update_html_cache_attributes(obj, 'class_features')
        parser = TableStructure(); parser.feed(obj.class_features_html)
        self.assertEqual([len(row) for row in parser.rows], [2, 2])
        self.assertEqual(obj.class_features, source)

    def test_spaced_header_markers_and_trailing_tabs_are_rendered_as_rows(self):
        source = ' | _. Nível | _. Especial |_.\t\t\n| 1º | Uma habilidade | \t\t\n| 2º | Outra habilidade | \t\n'
        obj, rows = self.table(source)
        self.assertEqual([len(row) for row in rows], [2, 2, 2])
        self.assertTrue(all(cell[0] == 'th' for cell in rows[0]))
        self.assertEqual(obj.advancement, source)
