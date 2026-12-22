"""Count SQLite progress callbacks for a five-row query and a forty-row update."""
import hashlib
import json
import platform
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def count_steps(db, statement, parameters=()):
    steps = 0

    def visit():
        nonlocal steps
        steps += 1
        return 0

    db.set_progress_handler(visit, 1)
    try:
        result = db.execute(statement, parameters).fetchall()
    finally:
        db.set_progress_handler(None, 0)
    return steps, result


def inspect(index_columns):
    with closing(sqlite3.connect(":memory:", cached_statements=0)) as db:
        db.execute("CREATE TABLE version(id INTEGER PRIMARY KEY, tenant INTEGER, rev INTEGER)")
        db.executemany("INSERT INTO version VALUES(?, ?, ?)",
                       [(rev * 8 + tenant, tenant, rev) for rev in range(250) for tenant in range(8)])
        if index_columns:
            db.execute("CREATE INDEX ix ON version(" + index_columns + ")")
        db.commit()
        query = "SELECT rev FROM version WHERE tenant=? ORDER BY rev DESC LIMIT 5"
        plan = [row[3] for row in db.execute("EXPLAIN QUERY PLAN " + query, (3,))]
        read_steps, result = count_steps(db, query, (3,))
        assert result == [(n,) for n in range(249, 244, -1)]
        db.execute("BEGIN")
        update_steps, _ = count_steps(db, "UPDATE version SET rev=rev+1000 WHERE id BETWEEN 0 AND 39")
        db.commit()
        logical_rows = list(db.execute("SELECT id,tenant,rev FROM version ORDER BY id"))
        digest = hashlib.sha256(json.dumps(logical_rows).encode("ascii")).hexdigest()
        return {"plan": plan, "answer": [row[0] for row in result], "select_steps": read_steps,
                "update_steps": update_steps, "post_update_sha256": digest}


def main():
    report = {"sqlite": sqlite3.sqlite_version, "python": platform.python_version(), "platform": platform.platform(),
              "rows": 2000, "updated_rows": 40, "configurations": {}}
    for name, columns in [("table", None), ("tenant", "tenant"), ("ordered", "tenant, rev")]:
        report["configurations"][name] = inspect(columns)
    assert len({v["post_update_sha256"] for v in report["configurations"].values()}) == 1
    with Path(sys.argv[1]).open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2)
    for name, row in report["configurations"].items():
        print(name, row["select_steps"], row["update_steps"], row["plan"])


if __name__ == "__main__":
    main()
