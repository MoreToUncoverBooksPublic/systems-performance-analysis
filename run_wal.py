"""Observe a SQLite WAL checkpoint while a reader holds an older snapshot."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def checkpoint(connection):
    busy, pages_in_log, pages_checkpointed = connection.execute(
        "PRAGMA wal_checkpoint(PASSIVE)"
    ).fetchone()
    if pages_in_log < 0:
        raise RuntimeError("The disposable database is not using WAL")
    return {"busy_flag": busy, "log_frames": pages_in_log,
            "checkpointed_frames": pages_checkpointed,
            "remaining_frames": pages_in_log - pages_checkpointed}


def capture(path):
    with closing(sqlite3.connect(path, isolation_level=None)) as writer:
        mode = writer.execute("PRAGMA journal_mode=WAL").fetchone()[0]
        if mode.lower() != "wal":
            raise RuntimeError(f"WAL is unavailable for this file: {mode}")
        writer.execute("PRAGMA wal_autocheckpoint=0")
        writer.execute("CREATE TABLE objects (id INTEGER PRIMARY KEY, value INTEGER)")
        writer.execute("INSERT INTO objects VALUES (1, 0)")
        writer.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()

        with closing(sqlite3.connect(path, isolation_level=None)) as reader:
            reader.execute("BEGIN")
            first = reader.execute("SELECT value FROM objects WHERE id=1").fetchone()[0]
            for value in range(1, 9):
                writer.execute("UPDATE objects SET value=? WHERE id=1", (value,))
            latest = writer.execute("SELECT value FROM objects WHERE id=1").fetchone()[0]
            old_snapshot = reader.execute("SELECT value FROM objects WHERE id=1").fetchone()[0]
            held = checkpoint(writer)
            reader.execute("COMMIT")
            released = checkpoint(writer)
            fresh_snapshot = reader.execute("SELECT value FROM objects WHERE id=1").fetchone()[0]
    if not (first == old_snapshot == 0 and latest == fresh_snapshot == 8
            and held["remaining_frames"] > 0 and released["remaining_frames"] == 0):
        raise RuntimeError(f"Unexpected checkpoint/snapshot state: {held}, {released}")
    return {"sqlite_version": sqlite3.sqlite_version, "reader_while_held": old_snapshot,
            "writer_after_updates": latest, "reader_after_commit": fresh_snapshot,
            "while_held": held, "after_release": released}


if __name__ == "__main__":
    with TemporaryDirectory(prefix="spa-wal-") as folder:
        result = capture(Path(folder) / "example.sqlite")
    print(json.dumps(result, indent=2))
