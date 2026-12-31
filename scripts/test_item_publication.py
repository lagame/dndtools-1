from copy import deepcopy
import unittest

from item_publication_review import digest, require_review
from verify_item_publication import compare
from run_item_publication import remote_script
import hashlib


class PublicationVerificationTests(unittest.TestCase):
    def setUp(self):
        self.expected = {'name': 'Anel', 'description_html': '<p>' + 'texto ' * 20 + 'dano 2d8.</p>',
                         'notes': [{'title': 'Correção', 'body': 'O dano correto é 2d8.'}]}

    def page(self, rules=None, note='O dano correto é 2d8.'):
        return '<h1>Anel</h1><div class="nice-textile item-rules">' + (rules or self.expected['description_html']) + '</div><aside>Correção<p>' + note + '</p></aside>'

    def test_change_after_first_sixty_characters_fails(self):
        self.assertEqual(compare(self.page(), self.expected), [])
        self.assertIn('full_description', compare(self.page(self.expected['description_html'].replace('2d8', '2d10')), self.expected))

    def test_note_body_is_checked_not_only_title(self):
        self.assertIn('note:body', compare(self.page(note='Outro texto.'), self.expected))

    def test_print_page_must_match_source_header(self):
        expected = {**self.expected, 'source_page': 42}
        page = '<p class="item-source">Livro, p. 42</p>' + self.page()
        self.assertEqual(compare(page, expected), [])
        wrong = page.replace('Livro, p. 42', 'Livro, p. 43') + '<p>Outra referência: p. 42</p>'
        self.assertIn('source_page', compare(wrong, expected))
        self.assertIn('source_page', compare(page.replace('p. 42', 'p. 420'), expected))

    def test_links_and_table_cells_are_checked(self):
        expected = {'name': 'Anel', 'description_html': '<table><tr><td><a href="/items/a--1/">A</a></td><td>B</td></tr></table>'}
        changed = '<table><tr><td><a href="/items/b--2/">A</a> B</td></tr></table>'
        failures = compare(self.page(changed), expected)
        self.assertIn('links', failures)
        self.assertIn('structure', failures)

    def test_statistics_must_match_the_card_even_if_old_value_appears_in_rules(self):
        expected = {**self.expected, 'statistics_html': '<dl><dt>Price:</dt><dd>55,000 gp</dd></dl>',
                    'text_fields': {'visual_description': 'Gold chain.'}}
        page = '<dl class="item-statistics"><dt>Price:</dt><dd>55,000 gp</dd></dl><i>Gold chain.</i>' + self.page()
        self.assertEqual(compare(page, expected), [])
        wrong = page.replace('<dd>55,000 gp</dd>', '<dd>2,000 gp</dd>') + '<p>55,000 gp</p>'
        self.assertIn('statistics', compare(wrong, expected))
        self.assertIn('field:visual_description', compare(page.replace('Gold chain.', 'Silver chain.'), expected))

    def test_em_dash_penalty_and_exposed_link_fail_even_if_in_snapshot(self):
        source = '<p>CA 20 (—1 tamanho). "Anel":/items/a—1/</p>'
        failures = compare(self.page(source), {'name': 'Anel', 'description_html': source})
        self.assertIn('legacy_negative_penalty', failures)
        self.assertIn('exposed_textile_link', failures)


class FinalReviewTests(unittest.TestCase):
    def setUp(self):
        self.packet = {'author': 'Writer', 'items': [{'id': 1, 'payload': {'description': 'Original'}}], 'notes': []}
        self.review = {'decision': 'approved', 'reviewer': 'Reviewer', 'packet_sha256': digest(self.packet),
                       'item_ids': [1], 'reviewed_at': '2026-12-28T12:00:00Z', 'evidence': 'PDF comparison'}

    def test_exact_packet_passes(self):
        self.assertTrue(require_review(self.packet, self.review))

    def test_coordinator_edit_or_note_edit_invalidates_review(self):
        for key, value in [('items', [{'id': 1, 'payload': {'description': 'Changed'}}]), ('notes', ['Changed'])]:
            packet = deepcopy(self.packet)
            packet[key] = value
            with self.assertRaises(ValueError):
                require_review(packet, self.review)

    def test_same_author_or_missing_coverage_is_rejected(self):
        for patch in [{'reviewer': 'writer'}, {'item_ids': []}, {'decision': 'pending'}]:
            with self.assertRaises(ValueError):
                require_review(self.packet, {**self.review, **patch})

    def test_transport_checks_publisher_and_repeats_review_gate(self):
        template = "DRY_RUN = __DRY_RUN__\nPACKAGE = '__CHANGES__'"
        self.packet['publisher_sha256'] = hashlib.sha256(template.encode()).hexdigest()
        self.review['packet_sha256'] = digest(self.packet)
        script = remote_script(self.packet, self.review, template)
        self.assertIn('DRY_RUN = True', script)
        self.assertLess(script.index('require_review(json.loads'), script.index('DRY_RUN = True'))
        with self.assertRaises(ValueError):
            remote_script(self.packet, self.review, template + '\n# Changed')


if __name__ == '__main__':
    unittest.main()
