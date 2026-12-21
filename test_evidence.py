import json
import tempfile
import unittest
from pathlib import Path
from bench import evidence_summary, run

class EvidenceTests(unittest.TestCase):
    def test_summary_preserves_file_and_does_not_change_simulation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'report.json'
            original = json.dumps({'format_version': 1, 'findings': {'log_errors': [{'type': 'sensor_range'}], 'pin_alias_errors': [{}]}})
            p.write_text(original)
            result = evidence_summary(p)
            self.assertEqual(result['log_error_types'], ['sensor_range'])
            self.assertEqual(result['pin_alias_error_count'], 1)
            self.assertFalse(result['simulation_uses_evidence'])
            self.assertEqual(p.read_text(), original)
            self.assertEqual(run(jam=False)['outcome'], 'complete')
    def test_rejects_wrong_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'bad.json'; p.write_text('{}')
            with self.assertRaises(ValueError): evidence_summary(p)
