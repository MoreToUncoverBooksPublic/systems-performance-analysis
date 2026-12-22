"""Compare two publication contracts on the same verified in-memory records."""
import hashlib
import json
import platform
import random
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns


def replay(records, expected, policy):
    start = perf_counter_ns()
    first = None
    visible = 0
    for i, data in enumerate(records):
        if hashlib.sha256(data).digest() != expected[i]:
            return {"first_ns": first, "finish_ns": perf_counter_ns() - start,
                    "visible": visible, "failed_index": i}
        if policy == "individual":
            visible += 1
            if i == 0:
                first = perf_counter_ns() - start
    if policy == "folder":
        visible = len(records)
        first = perf_counter_ns() - start
    return {"first_ns": first, "finish_ns": perf_counter_ns() - start,
            "visible": visible, "failed_index": None}


def main():
    rng = random.Random(7026)
    records = [rng.randbytes(32768) for _ in range(128)]
    expected = [hashlib.sha256(data).digest() for data in records]
    modes = ["folder", "individual"]
    for mode in modes:
        replay(records, expected, mode)
    rows = []
    for pair in range(1, 12):
        order = rng.sample(modes, k=2)
        for mode in order:
            result = replay(records, expected, mode)
            assert result["failed_index"] is None and result["visible"] == len(records)
            rows.append(dict(pair=pair, policy=mode, **result))
    corrupted = records[:-1] + [bytes(32768)]
    failure = {mode: replay(corrupted, expected, mode) for mode in modes}
    assert [failure[m]["visible"] for m in modes] == [0, 127]
    assert all(f["failed_index"] == 127 for f in failure.values())
    medians = {mode: {metric.removesuffix("_ns") + "_ms": statistics.median(row[metric] for row in rows if row["policy"] == mode)/1e6
                      for metric in ("first_ns", "finish_ns")} for mode in modes}
    report = {"platform": platform.platform(), "python": platform.python_version(), "seed": 7026,
              "records": 128, "bytes_per_record": 32768, "pairs": rows,
              "median_ms": medians, "corrupt_last": failure}
    with Path(sys.argv[1]).open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2)
    print(medians)


if __name__ == "__main__":
    main()
