"""Measure one payload retained by two owners, in both release orders."""
import argparse
import gc
import hashlib
import json
import platform
import tracemalloc
from pathlib import Path


def trial(order):
    registry, queue = {}, {}
    live_job = bytearray(b"file still required")
    queue["live"] = live_job
    digest = hashlib.sha256(live_job).hexdigest()
    owners = {"registry": registry, "queue": queue}
    snapshots = []
    tracemalloc.start()
    try:
        gc.collect()
        baseline = tracemalloc.get_traced_memory()[0]
        registry["cancelled"] = bytearray(2**20)
        queue["cancelled"] = registry["cancelled"]
        for label in ("both present", *order):
            if label in owners:
                del owners[label]["cancelled"]
            gc.collect()
            snapshots.append(tracemalloc.get_traced_memory()[0] - baseline)
        assert hashlib.sha256(queue.pop("live")).hexdigest() == digest
        assert snapshots[0] >= 2**20 and snapshots[1] >= 2**20 and snapshots[2] < 4096
    finally:
        tracemalloc.stop()
    return {"release_order": order, "traced_delta_bytes": snapshots, "live_job_verified": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = {"python": platform.python_version(), "platform": platform.platform(), "payload_bytes": 2**20,
              "trials": [trial(order) for order in (["registry","queue"], ["queue","registry"])]}
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
