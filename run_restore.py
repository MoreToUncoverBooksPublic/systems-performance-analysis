"""Send repeated reads of one small test photo through a queue of workers.

The photo is a temporary local file of made-up bytes. Each read waits for a
worker, includes the same added delay, and ends when its checksum is verified.
"""

import argparse
import hashlib
import json
import platform
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns, sleep


def process(path, intent_id, admit_ns, checksum, injected_wait_s):
    worker_start = perf_counter_ns()
    # Include a labeled synthetic delay in the read stage for comparisons.
    sleep(injected_wait_s)
    payload = path.read_bytes()
    read_end = perf_counter_ns()
    verified = hashlib.sha256(payload).digest() == checksum
    verify_end = perf_counter_ns()
    return {"intent_id": intent_id, "queue_ns": worker_start - admit_ns,
            "read_stage_ns": read_end - worker_start, "verify_ns": verify_end - read_end,
            "admit_to_verified_ns": verify_end - admit_ns, "verified": verified}


def capture(root, requests, workers, delay_ms):
    payload = b"synthetic restore payload\n" * 128
    fixture = root / "object.bin"
    fixture.write_bytes(payload)
    checksum = hashlib.sha256(payload).digest()

    with ThreadPoolExecutor(max_workers=workers) as executor:
        tasks = [executor.submit(process, fixture, i, perf_counter_ns(), checksum, delay_ms / 1000)
                 for i in range(requests)]
    rows = [task.result() for task in tasks]
    if any(not row["verified"] or row["admit_to_verified_ns"] !=
           sum(row[field] for field in ("queue_ns", "read_stage_ns", "verify_ns")) for row in rows):
        raise RuntimeError("A photo read or its interval accounting failed verification")
    if {row["intent_id"] for row in rows} != set(range(requests)):
        raise RuntimeError("A scheduled intent was duplicated or missing")
    return {"requests": requests, "workers": workers, "injected_delay_ms": delay_ms,
            "scope": "single process, local file, admission through verified read",
            "host_os": platform.system(), "python": platform.python_version(),
            "sha256": checksum.hex(), "events": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, choices=(1, 2, 4), default=1)
    parser.add_argument("--requests", type=int, choices=range(1, 65), metavar="1..64", default=16)
    parser.add_argument("--delay-ms", type=int, choices=range(0, 51), metavar="0..50", default=8)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="spa-restore-") as folder:
        result = capture(Path(folder), args.requests, args.workers, args.delay_ms)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
