"""Real Textile rendering regressions; no database or publication writes."""
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('catalog_utilities_real', ROOT / 'dndtools/dnd/utilities.py')
utilities = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(utilities)


class TableCells(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.table, self.row, self.cell = [], None, None, None

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.table = []; self.tables.append(self.table)
        elif tag == 'tr' and self.table is not None:
            self.row = []; self.table.append(self.row)
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = [tag, '']; self.row.append(self.cell)

    def handle_data(self, data):
        if self.cell is not None: self.cell[1] += data

    def handle_endtag(self, tag):
        if tag in ('td', 'th'):
            if self.cell is not None: self.cell[1] = self.cell[1].strip()
            self.cell = None
        if tag == 'tr': self.row = None
        if tag == 'table': self.table = None


TABLE = '| Head A | Head B |\n| --- | --- |\n| 1d6 | -2 |\n| 3 | text |\n'


def render(source):
    obj = SimpleNamespace(description=source)
    utilities.update_html_cache_attributes(obj, 'description', normalize_source=False)
    parsed = TableCells(); parsed.feed(obj.description_html)
    return obj, parsed.tables


def baseline(source):
    return utilities.textile.textile(utilities.create_links(utilities.create_hr(utilities.escape(source))))


def baseline_cell_text(value):
    """Preserve pre-existing Textile typography, e.g. numeric x becoming ×."""
    parsed = TableCells(); parsed.feed(baseline('|' + value + '|\n'))
    return parsed.tables[0][0][0][1]


def markdown_tables(source):
    """Fixture extraction only, independent of the production recognizer."""
    result, rows = [], []
    for line in source.splitlines() + ['']:
        if line.startswith('|') and line.endswith('|'):
            rows.append([x.strip() for x in line[1:-1].split('|')])
        elif rows:
            result.append(rows); rows = []
    return result


class MarkdownTableRenderingTests(unittest.TestCase):
    def test_header_is_th_separator_removed_all_cells_preserved(self):
        obj, tables = render(TABLE)
        self.assertEqual(tables, [
            [[['th', 'Head A'], ['th', 'Head B']],
             [['td', '1d6'], ['td', '-2']], [['td', '3'], ['td', 'text']]]])
        self.assertNotIn('---', obj.description_html)
        self.assertEqual(obj.description, TABLE)

    def test_actual_three_spell_payloads_all_four_tables(self):
        artifact = ROOT / '_artefatos-agentes/magias/2026-12-25/orquestracao/preparacao/release-candidates.json'
        if not artifact.exists(): self.skipTest('Local frozen editorial artifact not present')
        entries = {e['id']:e for e in json.loads(artifact.read_text(encoding='utf8'))['entries']}
        count = 0
        for pk in (1157, 1529, 1539):
            with self.subTest(spell=pk):
                payload = entries[pk]['candidate_payload']
                before = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode('utf8')
                source = payload['description']
                expected = markdown_tables(source)
                obj, tables = render(source)
                self.assertEqual(len(tables), len(expected))
                for actual, raw in zip(tables, expected):
                    self.assertEqual([cell[0] for cell in actual[0]], ['th'] * len(raw[0]))
                    expected_cells = [[baseline_cell_text(cell) for cell in row] for row in [raw[0]] + raw[2:]]
                    self.assertEqual([[cell[1] for cell in row] for row in actual], expected_cells)
                    self.assertTrue(all(cell[0]=='td' for row in actual[1:] for cell in row))
                    count += 1
                self.assertEqual(obj.description.encode('utf8'), source.encode('utf8'))
                self.assertEqual(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode('utf8'), before)
        self.assertEqual(count, 4)

    def test_unicode_crlf_and_source_bytes_unchanged(self):
        source = '“ﬁ” — ç & <tag>\r\n\r\n' + TABLE.replace('\n', '\r\n')
        obj, tables = render(source)
        self.assertEqual(obj.description.encode('utf8'), source.encode('utf8'))
        self.assertEqual(len(tables), 1)
        self.assertNotIn('<tag>', obj.description_html)
        self.assertIn('&lt;tag&gt;', obj.description_html)

    def test_alignment_separator_and_idempotence(self):
        source = '| A | B |\n| :--- | ---: |\n| -3 | +4 |\n'
        normalized = utilities.normalize_markdown_table_headers(source)
        self.assertEqual(utilities.normalize_markdown_table_headers(normalized), normalized)
        self.assertEqual(render(source)[1][0][1], [['td', '-3'], ['td', '+4']])

    def test_existing_textile_headers_and_grouped_cells_unchanged(self):
        for source in ('|_. A|_. B|\n|---|---|\n|-|3|\n',
                       '|_\\2. Group |\n|_. A|_. B|\n|1|2|\n',
                       '|A|B|\n|data|more|\n'):
            with self.subTest(source=source):
                self.assertEqual(utilities.normalize_markdown_table_headers(source), source)
                self.assertEqual(render(source)[0].description_html, baseline(source))

    def test_single_dash_and_non_table_separators_unchanged(self):
        for source in ('|A|B|\n|-|-|\n|1|2|\n', 'Texto\n\n---\n\nOutro texto',
                       '|A|B|\n|--|--|\n|1|2|\n'):
            with self.subTest(source=source):
                self.assertEqual(utilities.normalize_markdown_table_headers(source), source)
                self.assertEqual(render(source)[0].description_html, baseline(source))

    def test_bc_single_block_preserved(self):
        for source in ('bc. ' + TABLE, 'bc. sample\n' + TABLE, 'bc(example). sample\n' + TABLE):
            with self.subTest(source=source):
                self.assertEqual(utilities.normalize_markdown_table_headers(source), source)
                self.assertEqual(render(source)[0].description_html, baseline(source))
                self.assertEqual(render(source)[1], [])

    def test_extended_code_blocks_preserved_and_exit_restores_table(self):
        for marker in ('bc..', 'pre..', 'notextile..'):
            with self.subTest(marker=marker):
                code = marker + '\n\n' + TABLE + '\n'
                self.assertEqual(utilities.normalize_markdown_table_headers(code), code)
                self.assertEqual(render(code)[0].description_html, baseline(code))
                source = code + 'p. Back\n\n' + TABLE
                normalized = utilities.normalize_markdown_table_headers(source)
                self.assertTrue(normalized.startswith(code + 'p. Back\n\n'))
                self.assertEqual(normalized.count('|_. Head A|_. Head B|'), 1)

    def test_attributed_extended_code_and_dots_in_attributes_preserved(self):
        markers = ('bc(example).. sample', 'bc{color:red}.. sample',
                   'pre(example).. sample', 'bc(example.name#code.id).. sample',
                   'bc{font-size:1.2em}[pt].. sample', 'bc>.. sample')
        for marker in markers:
            with self.subTest(marker=marker):
                source = marker + '\n\n' + TABLE
                self.assertEqual(utilities.normalize_markdown_table_headers(source), source)
                self.assertEqual(render(source)[0].description_html, baseline(source))

    def test_paragraph_marker_inside_code_is_literal_without_blank_boundary(self):
        for marker in ('bc.', 'bc..', 'pre..', 'notextile..'):
            with self.subTest(marker=marker):
                gap = '\n' if marker == 'bc.' else '\n\n'
                source = marker + ' sample\np. literal code' + gap + TABLE
                self.assertEqual(utilities.normalize_markdown_table_headers(source), source)
                self.assertEqual(render(source)[0].description_html, baseline(source))

    def test_table_immediately_after_paragraph_still_converts(self):
        source = 'O dano básico depende do tamanho:\n' + TABLE
        obj, tables = render(source)
        self.assertEqual([c[0] for c in tables[0][0]], ['th', 'th'])
        self.assertNotIn('---', obj.description_html)
        self.assertEqual(obj.description, source)

    def test_first_data_column_mismatch_is_untouched(self):
        source = '|A|B|\n|---|---|\n|1|2|3|\n'
        self.assertEqual(utilities.normalize_markdown_table_headers(source), source)
        self.assertEqual(render(source)[0].description_html, baseline(source))

    def test_later_data_column_mismatch_is_untouched(self):
        source = '|A|B|\n|---|---|\n|1|2|\n|3|4|5|\n'
        self.assertEqual(utilities.normalize_markdown_table_headers(source), source)
        self.assertEqual(render(source)[0].description_html, baseline(source))

    def test_no_data_row_or_empty_header_is_not_converted(self):
        for source in ('|A|B|\n|---|---|\n', '|A||\n|---|---|\n|1|2|\n'):
            with self.subTest(source=source):
                self.assertEqual(utilities.normalize_markdown_table_headers(source), source)


if __name__ == '__main__': unittest.main(verbosity=2)
