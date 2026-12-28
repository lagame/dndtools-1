import copy
import unittest

from spell_translations.issue_lifecycle import digest, issue_id, reconcile


class IssueLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.payload = {'name': 'Teste'}
        self.snapshot = {'source': {'components': ['V']}}
        self.original = ['Conferir remissão.', 'Pesquisar errata.']
        self.event = {
            'id': 'REF-1', 'spell_id': 1, 'issue_id': issue_id(1, self.original[0]),
            'actor': 'Revisor', 'reason': 'Remissão conferida na edição correta.',
            'evidence_references': ['parecer.json#REF-1'], 'remaining_issue': None,
            'payload_sha256': digest(self.payload), 'snapshot_sha256': digest(self.snapshot),
        }

    def run_case(self, events=(), blockers=(), payload=None, snapshot=None):
        return reconcile(1, self.original, blockers, events,
                         self.payload if payload is None else payload,
                         self.snapshot if snapshot is None else snapshot)

    def test_clean_review_does_not_close_unresearched_errata(self):
        self.assertEqual(self.run_case()['issues'], self.original)

    def test_only_explicit_resolution_closes_question(self):
        result = self.run_case([self.event], ['Novo achado.'])
        self.assertEqual(result['issues'], ['Pesquisar errata.', 'Novo achado.'])
        self.assertEqual(result['issue_records'][0]['resolutions'][0]['id'], 'REF-1')

    def test_partial_resolution_keeps_residual_with_original_identity(self):
        self.event['remaining_issue'] = 'Nome ainda pendente.'
        result = self.run_case([self.event])
        self.assertEqual(result['issues'], ['Nome ainda pendente.', 'Pesquisar errata.'])
        self.assertEqual(result['issue_records'][0]['id'], self.event['issue_id'])
        self.assertEqual(result['issue_records'][0]['state'], 'partial')

    def test_changed_candidate_or_dependency_reopens_question(self):
        for kw in ({'payload': {'name': 'Alterado'}},
                   {'snapshot': {'source': {'components': ['V', 'M']}}}):
            with self.subTest(kw=kw):
                result = self.run_case([self.event], **kw)
                self.assertEqual(result['issues'], self.original)
                self.assertEqual(result['stale_resolution_events'], ['REF-1'])

    def test_missing_evidence_or_unknown_issue_is_rejected(self):
        for change in ({'evidence_references': []}, {'issue_id': 'unknown'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_case([dict(self.event, **change)])

    def test_rebuild_is_repeatable_and_does_not_mutate_inputs(self):
        before = copy.deepcopy((self.original, self.event))
        self.assertEqual(self.run_case([self.event]), self.run_case([self.event]))
        self.assertEqual(before, (self.original, self.event))

    def test_reviewer_can_reopen_question_without_erasing_resolution_history(self):
        result = self.run_case([self.event], [self.original[0]])
        self.assertIn(self.original[0], result['issues'])
        self.assertEqual(result['issue_records'][0]['resolutions'][0]['id'], 'REF-1')


if __name__ == '__main__':
    unittest.main()
