import json
import subprocess
import sys
import unittest
from pathlib import Path
from bench import run


class BenchTests(unittest.TestCase):
    def test_sensed_load_completes(self):
        result = run(jam=False)
        self.assertEqual(result["outcome"], "complete")
        events = result["events"]
        names = [event["type"] for event in events]
        self.assertLess(names.index("sensor.detected"), names.index("load.complete"))
        self.assertTrue(events[-1]["state"]["filament_detected"])

    def test_missing_signal_pauses_and_never_completes(self):
        result = run(jam=True)
        names = [event["type"] for event in result["events"]]
        self.assertEqual(names.count("load.retry"), 1)
        self.assertEqual(names.count("sensor.timeout"), 2)
        self.assertEqual(names[-1], "printer.paused")
        self.assertNotIn("load.complete", names)
        self.assertEqual(result["reason"], "sensor_not_triggered")

    def test_replay_is_deterministic(self):
        self.assertEqual(run(jam=True), run(jam=True))

    def test_entry_point(self):
        for flags, code, label in [([], 0, "complete"), (["--jam"], 2, "paused")]:
            result = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("bench.py")), "--json", *flags],
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(json.loads(result.stdout)["outcome"], label)


if __name__ == "__main__":
    unittest.main()
