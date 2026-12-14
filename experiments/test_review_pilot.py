"""Check verdict accounting, including false positives and malformed responses."""
import unittest
from experiments.review_pilot import EXPECTED, score


class VerdictChecks(unittest.TestCase):
    def test_known_answers_and_every_single_verdict_mutation(self):
        rows = [{'id': key, 'verdict': value} for key, value in EXPECTED.items()]
        self.assertEqual(score({'results': rows})['passed'], 5)
        for index, row in enumerate(rows):
            for wrong in set(EXPECTED.values()) - {row['verdict']}:
                with self.subTest(case=row['id'], wrong=wrong):
                    changed = [dict(item) for item in rows]
                    changed[index]['verdict'] = wrong
                    self.assertEqual(score({'results': changed})['passed'], 4)

    def test_duplicate_missing_and_non_object_answers_fail(self):
        good = [{'id': key, 'verdict': value} for key, value in EXPECTED.items()]
        for rows in (good[:-1], good+[good[0]], [None], 'wrong', [{'id': []}]):
            with self.subTest(rows=rows):
                self.assertEqual(score({'results': rows})['passed'], 0)
        self.assertEqual(score(None)['passed'], 0)

    def test_open_review_does_not_report_a_correctness_score(self):
        result = score({'findings': []}, {})
        self.assertTrue(result['format_valid'])
        self.assertNotIn('passed', result)

    def test_selected_case_set_controls_scoring(self):
        answer = {'results': [{'id': 'new-case', 'verdict': 'bug'}]}
        result = score(answer, {'new-case': 'bug'})
        self.assertEqual((result['passed'], result['total']), (1, 1))
        self.assertFalse(score(answer)['format_valid'])


if __name__ == '__main__':
    unittest.main()
