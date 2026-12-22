"""Measure a verified lookup in a local synthetic 40,000-entry archive."""
import argparse
import hashlib
import json
import platform
import random
import sqlite3
import statistics
import sys
import tempfile
import time
from pathlib import Path


def measure(output):
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory() as folder:
        db = sqlite3.connect(str(Path(folder) / "restore.db"))
        db.execute("CREATE TABLE files(name TEXT, payload BLOB, digest BLOB)")
        db.execute("CREATE INDEX by_name ON files(name)")
        for i in range(40000):
            name = f"folder/{i:05d}.art"
            payload = hashlib.sha256(name.encode()).digest() * 4
            db.execute("INSERT INTO files VALUES (?,?,?)",
                       (name, payload, hashlib.sha256(payload).digest()))
        db.commit()
        paths = {"scan": "NOT INDEXED", "index": "INDEXED BY by_name"}
        rng = random.Random(410)
        keys = [f"folder/{rng.randrange(40000):05d}.art" for _ in range(120)]
        def run(mode, target):
            query = f"SELECT payload,digest FROM files {paths[mode]} WHERE name=?"
            result = db.execute(query, (target,)).fetchall()
            assert len(result) == 1
            value, expected = result[0]
            assert hashlib.sha256(value).digest() == expected
            return value
        for mode in paths:
            for key in keys[:10]:
                run(mode, key)
        records = []
        for pair in range(9):
            order = list(paths)
            rng.shuffle(order)
            for mode in order:
                start = time.perf_counter_ns()
                for key in keys:
                    run(mode, key)
                records.append({"pair":pair+1, "mode":mode,
                                "duration_ns":time.perf_counter_ns()-start})
        plans = {m:db.execute(f"EXPLAIN QUERY PLAN SELECT payload,digest FROM files {v} WHERE name=?", (keys[0],)).fetchall() for m,v in paths.items()}
        db.close()
    data = {"platform":platform.system()+" "+platform.release(),"python":sys.version.split()[0],
            "sqlite":sqlite3.sqlite_version,"records":40000,"batch_size":len(keys),
            "warmup_per_mode":10,"pairs":9,"seed":410,"lookup_plans":plans,"observations":records,
            "median_ms_per_batch":{m:statistics.median(r["duration_ns"] for r in records if r["mode"]==m)/1e6 for m in paths}}
    output.write_text(json.dumps(data,indent=2)+"\n", encoding="utf-8")
    print(data["median_ms_per_batch"])

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    measure(parser.parse_args().output)
