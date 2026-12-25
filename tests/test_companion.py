"""Regression checks for the companion outputs and measured boundaries."""

import errno
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from labs import storage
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

    @staticmethod
    def directory_faults(opened=None, synced=None, closed=None):
        """Inject faults into the real directory sync only. Every other file call stays real."""
        real_sync, real_open, real_fsync, real_close = storage.sync_directory, os.open, os.fsync, os.close

        def fault(call, number, after=False):
            def run(*args):
                if after or not number:
                    result = call(*args)
                if number:
                    raise OSError(number, "injected")
                return result
            return run

        def sync(folder):
            with mock.patch.multiple(storage.os, open=fault(real_open, opened),
                                     fsync=fault(real_fsync, synced),
                                     close=fault(real_close, closed, after=True)):
                return real_sync(folder)

        return mock.patch.object(storage, "sync_directory", sync)

    def test_directory_sync_states(self):
        with mock.patch.object(storage.os, "open") as opened:
            skipped = storage.sync_directory("unused", platform="nt")
        self.assertEqual(skipped, {"state": "skipped", "phase": None, "errno": None, "close_errno": None})
        opened.assert_not_called()
        cases = [(None, "succeeded", None, None),
                 (errno.EINVAL, "unsupported", "sync", errno.EINVAL),
                 (errno.ENOTSUP, "unsupported", "sync", errno.ENOTSUP),
                 (errno.EACCES, "failed", "sync", errno.EACCES),
                 (errno.EIO, "failed", "sync", errno.EIO)]
        for injected, state, phase, number in cases:
            for bad_close in (None, errno.EBADF):
                with self.subTest(state=state, close=bad_close), \
                        mock.patch.object(storage.os, "open", return_value=99), \
                        mock.patch.object(storage.os, "fsync",
                                          side_effect=OSError(injected, "x") if injected else None), \
                        mock.patch.object(storage.os, "close",
                                          side_effect=OSError(bad_close, "x") if bad_close else None) as close:
                    result = storage.sync_directory("unused", platform="posix")
                self.assertEqual(result, {"state": state, "phase": phase, "errno": number,
                                          "close_errno": bad_close})
                close.assert_called_once_with(99)
        with mock.patch.object(storage.os, "open", side_effect=OSError(errno.EACCES, "denied")):
            result = storage.sync_directory("unused", platform="posix")
        self.assertEqual(result, {"state": "failed", "phase": "open", "errno": errno.EACCES,
                                  "close_errno": None})

    def test_skipped_and_unsupported_are_not_successes(self):
        for state, number in (("skipped", None), ("unsupported", errno.EINVAL)):
            report = {"state": state, "phase": None, "errno": number, "close_errno": None}
            with self.subTest(state=state), mock.patch.object(storage, "sync_directory", return_value=report):
                result = storage.publication_boundaries()
            self.assertTrue(result["readback_verified"])
            self.assertEqual(result["directory_sync"], state)
            self.assertIsNone(result["directory_fsync_ns"])
            self.assertFalse(result["power_loss_tested"])

    @unittest.skipUnless(os.name == "posix", "directory sync needs a POSIX system")
    def test_directory_faults_stop_the_lab(self):
        cases = [(dict(opened=errno.EACCES), ["directory open failed", "EACCES"]),
                 (dict(synced=errno.EIO), ["directory sync failed", "EIO"]),
                 (dict(synced=errno.EIO, closed=errno.EBADF), ["EIO", "closing the directory failed", "EBADF"]),
                 (dict(synced=errno.EINVAL, closed=errno.EBADF), ["directory sync unsupported", "EBADF"]),
                 (dict(closed=errno.EBADF), ["directory sync succeeded", "closing the directory failed", "EBADF"])]
        for faults, words in cases:
            with self.subTest(**faults), self.directory_faults(**faults), \
                    self.assertRaises(RuntimeError) as caught:
                storage.publication_boundaries()
            for word in words:
                self.assertIn(word, str(caught.exception))
        # A bad readback must not hide the sync error that came before it.
        for wrong in (dict(return_value=b"wrong"), dict(side_effect=OSError(errno.EIO, "unreadable"))):
            with self.directory_faults(synced=errno.EIO), \
                    mock.patch.object(Path, "read_bytes", **wrong), \
                    self.assertRaisesRegex(RuntimeError, "directory sync failed"):
                storage.publication_boundaries()


if __name__ == "__main__":
    unittest.main()
