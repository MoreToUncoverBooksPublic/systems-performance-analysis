"""Replay two logical read paths against a verified local file. No SAN device is required."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import perf_counter_ns, sleep
import argparse
import json
import platform

BLOCK = bytes(range(256)) * 16
EXPECTED = sha256(BLOCK).hexdigest()


def phase(path, name):
    lanes = [Queue(), Queue()]
    workers = []
    clock = perf_counter_ns
    epoch = clock()
    def now():
        return clock() - epoch
    def target(lane):
        with path.open("rb") as f:
            while True:
                item = lanes[lane].get()
                if item is None:
                    return
                row, event = item
                row["target_start"] = now()
                sleep(.004)  # injected target occupancy, including a service delay
                f.seek(0)
                row["data"] = f.read(len(BLOCK))
                row["target_end"] = now()
                event.set()
    for i in range(2):
        t = Thread(target=target, args=(i,))
        t.start()
        workers.append(t)
    rows = []
    for i in range(16):
        lane = i % 2 if name in ("healthy", "restored") else 1
        r = dict(id=i, lane=lane, issue=now())
        if name == "transition" and i == 0:
            r["failed_lane"] = 0
            r["failure_observed"] = now()
            sleep(.065)  # deliberately pause dispatch before selecting the surviving path
            r["retry_ready"] = now()
        r["enqueued"] = now()
        done = Event()
        lanes[lane].put((r, done))
        rows.append((r, done))
    def complete(pair):
        r, event = pair
        event.wait()
        r["valid"] = sha256(r.pop("data")).hexdigest() == EXPECTED
        r["verified"] = now()
    with ThreadPoolExecutor(16) as finish:
        list(finish.map(complete, rows))
    for q in lanes:
        q.put(None)
    for t in workers:
        t.join()
    result = [r for r, _ in rows]
    assert all(r["valid"] for r in result)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    with TemporaryDirectory() as d:
        path = Path(d) / "test.bin"
        path.write_bytes(BLOCK)
        output = dict(platform=platform.platform(), bytes=len(BLOCK), expected_sha256=EXPECTED,
                      time_unit="ns; same process monotonic clock, reset per phase",
                      phases={n:phase(path,n) for n in ("healthy", "transition", "degraded", "restored")})
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(output,f,indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
