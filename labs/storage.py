"""Chapters 14–18: attribute file, block, cloud and database work."""

import errno
import hashlib
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns


from .checks import require


def metadata_budget():
    protocols = {
        "nfs": {"metadata_calls": 4, "metadata_ms_each": 8, "data_reads": 3, "data_ms_each": 4},
        "smb": {"metadata_calls": 2, "metadata_ms_each": 10, "data_reads": 3, "data_ms_each": 4},
    }
    # This calculation describes a serial trace, so the waits do not overlap.
    rows = {name: {"metadata_ms": r["metadata_calls"] * r["metadata_ms_each"],
                   "data_ms": r["data_reads"] * r["data_ms_each"]} for name, r in protocols.items()}
    for r in rows.values():
        r["serial_wall_ms"] = r["metadata_ms"] + r["data_ms"]
    require(rows["nfs"]["serial_wall_ms"] == 44 and rows["smb"]["serial_wall_ms"] == 32, 'rows["nfs"]["serial_wall_ms"] == 44 and rows["smb"]["serial_wall_ms"] == 32')
    return {"synthetic_operation_counts": protocols, "serial_trace_ms": rows}


# fsync answers with one of these when the filesystem cannot sync a directory at all.
UNSUPPORTED_SYNC = {errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP}


def sync_directory(folder, platform=None):
    """Sync a directory once and report every outcome.

    state is skipped (not POSIX, nothing was tried), unsupported, failed or succeeded.
    phase and errno belong to the open or the sync. close_errno stands apart, so that
    a second fault during cleanup never replaces the first.
    """
    report = {"state": "skipped", "phase": None, "errno": None, "close_errno": None}
    if (platform or os.name) != "posix":
        return report
    try:
        descriptor = os.open(folder, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    except OSError as error:
        report.update(state="failed", phase="open", errno=error.errno)
        return report
    try:
        os.fsync(descriptor)
        report["state"] = "succeeded"
    except OSError as error:
        report.update(state="unsupported" if error.errno in UNSUPPORTED_SYNC else "failed",
                      phase="sync", errno=error.errno)
    try:
        os.close(descriptor)  # Once only: after an error the number may belong to another file.
    except OSError as error:
        report["close_errno"] = error.errno
    return report


def require_directory_sync(report):
    """Stop the lab on a failed sync or a failed close, and name both when both failed."""
    def name(number):
        return f"errno {number} ({errno.errorcode.get(number, 'unknown')})"
    faults = []
    if report["state"] == "failed":
        faults.append(f"directory {report['phase']} failed with {name(report['errno'])}")
    elif report["close_errno"] is not None:
        faults.append(f"directory sync {report['state']}")
    if report["close_errno"] is not None:
        faults.append(f"closing the directory failed with {name(report['close_errno'])}")
    if faults:
        raise RuntimeError("; ".join(faults))


def publication_boundaries():
    """Measure file sync and replacement on a disposable local directory."""
    payload = b"restore-record\n" * 512
    with TemporaryDirectory(prefix="spa-publication-") as folder:
        root = Path(folder)
        live, staged = root / "live.bin", root / "stage.bin"
        live.write_bytes(b"previous generation")
        t0 = perf_counter_ns()
        with staged.open("wb") as stream:
            stream.write(payload)
            stream.flush()
            t1 = perf_counter_ns()
            os.fsync(stream.fileno())
            t2 = perf_counter_ns()
        os.replace(staged, live)
        t3 = perf_counter_ns()
        directory = sync_directory(root)
        t4 = perf_counter_ns()
        # Report a failed sync now. The readback below could fail too and hide it.
        require_directory_sync(directory)
        # Only a sync that succeeded has a duration.
        directory_sync_ns = t4 - t3 if directory["state"] == "succeeded" else None
        # A matching readback shows what this process can see, not what would survive a crash.
        verified = live.read_bytes() == payload
    require(verified, 'verified')
    return {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest(),
            "write_and_flush_ns": t1 - t0, "file_fsync_ns": t2 - t1,
            "close_and_replace_ns": t3 - t2, "directory_fsync_ns": directory_sync_ns,
            "directory_sync": directory["state"], "directory_sync_errno": directory["errno"],
            "directory_close_errno": directory["close_errno"],
            "readback_verified": verified, "power_loss_tested": False}


def block_queue_depth():
    observations = [(1, 4200, 0.8, 0), (4, 15000, 1.2, 0), (16, 31000, 2.8, 0),
                    (32, 32000, 6.4, 0), (64, 35000, 11.0, 15)]
    candidates = [row for row in observations if row[2] <= 3 and row[3] == 0]
    best = max(candidates, key=lambda row: row[1])
    require(best == (16, 31000, 2.8, 0), 'best == (16, 31000, 2.8, 0)')
    return {"columns": ["depth", "verified_operations_s", "p99_ms", "errors"],
            "synthetic_observations": observations, "p99_limit_ms": 3,
            "selected_depth": best[0]}


def cloud_storage_budget():
    # Throughput in MiB/s, with one 64 KiB I/O per logical attempt.
    iops = 6000
    kib_per_attempt = 64
    instance_mib_per_s, volume_mib_per_s = 300, 400
    operation_limit_mib_per_s = iops * kib_per_attempt / 1024
    cap_mib_per_s = min(operation_limit_mib_per_s, instance_mib_per_s, volume_mib_per_s)
    foreground_mib_per_s, reserve_mib_per_s = 235, 25
    recovery_mib_per_s = cap_mib_per_s - foreground_mib_per_s - reserve_mib_per_s
    # Three requests succeed: one at first attempt, two after retry.
    attempts_per_success = (1, 2, 2)
    require(recovery_mib_per_s == 40 and sum(attempts_per_success) == 5, 'recovery_mib_per_s == 40 and sum(attempts_per_success) == 5')
    return {"limit_from_iops_mib_s": operation_limit_mib_per_s, "effective_ceiling_mib_s": cap_mib_per_s,
            "recovery_budget_mib_s": recovery_mib_per_s,
            "attempts": sum(attempts_per_success), "logical_successes": len(attempts_per_success)}


def sqlite_plans():
    """Execute both plans locally and use ordered results as the correctness control."""
    with closing(sqlite3.connect(":memory:", cached_statements=0)) as db:
        db.execute("CREATE TABLE builds (id INTEGER PRIMARY KEY, tenant TEXT, score INTEGER)")
        db.executemany("INSERT INTO builds VALUES (?, ?, ?)",
                       [(i, "east" if i % 2 else "west", i % 23) for i in range(1, 2001)])
        sql = "SELECT id, score FROM builds WHERE tenant = ? ORDER BY score DESC, id LIMIT 5"
        args = ("east",)
        before = list(db.execute("EXPLAIN QUERY PLAN " + sql, args))
        rows_before = list(db.execute(sql, args))
        db.execute("CREATE INDEX tenant_score ON builds (tenant, score DESC, id)")
        after = list(db.execute("EXPLAIN QUERY PLAN " + sql, args))
        rows_after = list(db.execute(sql, args))
    require(rows_before == rows_after and len(rows_after) == 5, 'rows_before == rows_after and len(rows_after) == 5')
    return {"sqlite_version": sqlite3.sqlite_version, "before_plan": before, "after_plan": after,
            "ordered_rows": rows_after, "equal_results": True}
