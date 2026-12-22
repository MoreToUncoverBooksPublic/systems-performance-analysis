"""Regression checks for the companion outputs and measured boundaries."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import run_cpu_compare
import run_restore
import run_wal
from run_lab import LABS, run


class CompanionTests(unittest.TestCase):
    def test_every_chapter_runs(self):
        self.assertEqual(list(LABS), list(range(1, 28)))
        for n in LABS:
            with self.subTest(chapter=n):
                self.assertTrue(run(n)["result"])

    def test_sample_populations_and_path(self):
        self.assertEqual(run(1)["result"]["timely_fraction_bounds"], [0.5, 0.625])
        self.assertEqual(run(2)["result"]["fleet_p99_ms"], 10)
        self.assertEqual(run(4)["result"]["longest_dependency_chain_ms"], 420)
        self.assertEqual(run(4)["result"]["chain"],
                         ("admit", "queue", "read", "callback_wait", "check_and_show"))

    def test_new_result_gate_and_cohorts(self):
        self.assertEqual(run(25)["result"]["sign_flip_two_sided_p"], 0.03125)
        self.assertEqual(run(25)["result"]["decision"], "hold")
        cohorts = run(27)["result"]["cohorts"]
        self.assertEqual([cohorts["Old"]["timely_pct"], cohorts["New"]["timely_pct"]], [95, 92])

    def test_local_restore(self):
        with TemporaryDirectory() as folder:
            result = run_restore.capture(Path(folder), requests=8, workers=2, delay_ms=0)
        rows = result["events"]
        self.assertEqual({row["intent_id"] for row in rows}, set(range(8)))
        self.assertTrue(all(row["verified"] for row in rows))

    def test_local_cpu_pairs(self):
        result = run_cpu_compare.capture()
        self.assertEqual(len(result["pairs"]), 8)
        self.assertEqual(set(result["pairs"][1]["times"]), {"linear_scan", "hash_membership"})
        zeros = result["zero_cpu_intervals"]
        self.assertEqual(set(zeros), {"linear_scan", "hash_membership"})
        self.assertEqual(result["timing_warning"] is not None, any(zeros.values()))

    def test_local_wal_releases_checkpoint(self):
        with TemporaryDirectory() as folder:
            result = run_wal.capture(Path(folder) / "test.sqlite")
        self.assertGreater(result["while_held"]["remaining_frames"], 0)
        self.assertEqual(result["after_release"]["remaining_frames"], 0)


if __name__ == "__main__":
    unittest.main()
