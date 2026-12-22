"""Reproduce the three local experiments in the diagnostic workflows. Python standard library."""
import argparse
import cProfile
from concurrent.futures import ThreadPoolExecutor
import json
import platform
import queue
import sqlite3
import sys
import threading
import time
from pathlib import Path


def exporter(reverse):
    pending = queue.Queue(maxsize=8)
    rows = []
    for burst in range(10):
        events = [("fast", i) for i in range(6)] + [("slow", i) for i in range(4)]
        if reverse:
            events.reverse()
        for cohort, index in events:
            item = {"id": [burst, cohort, index], "cohort": cohort}
            rows.append(item)
            try:
                pending.put_nowait(item)
                item["state"] = "queued"
            except queue.Full:
                item["state"] = "refused"
        while not pending.empty():
            pending.get_nowait()["state"] = "delivered"
    return rows


def shard_burst(policy):
    keys = ["hot"] * 12 + ["east"] * 6 + ["west"] * 6
    inbox = [queue.Queue(), queue.Queue()]
    barrier = threading.Barrier(len(keys) + 3)
    pool = threading.Semaphore(len(keys))
    stamp = time.perf_counter_ns
    rows = [{} for key in keys]
    def serve(shard):
        with sqlite3.connect(":memory:") as db:
            db.execute("create table objects (id integer primary key, payload text)")
            db.executemany("insert into objects values (?,?)", [(i, f"object-{i}") for i in range(len(keys))])
            barrier.wait()
            while True:
                job = inbox[shard].get()
                if job is None:
                    return
                i, ready = job
                r = rows[i]
                r["start_ns"] = stamp()
                time.sleep(.003)  # fixed service occupancy, deliberately injected
                r["valid"] = db.execute("select payload from objects where id=?", (i,)).fetchone() == (f"object-{i}",)
                r["done_ns"] = stamp()
                ready.set()
    def client(i):
        barrier.wait()
        start = stamp()
        with pool:
            acquired = stamp()
            tenant = keys[i]
            target = int(tenant == "west")
            if tenant == "hot":
                target = 1 if policy == "move" else i % 2 if policy == "split" else 0
            done = threading.Event()
            rows[i].update(id=i, tenant=tenant, shard=target, offered_ns=start,
                           acquired_ns=acquired, submitted_ns=stamp())
            inbox[target].put((i, done))
            done.wait()
            rows[i]["usable_ns"] = stamp()
    workers = [threading.Thread(target=serve, args=(s,)) for s in range(2)]
    for t in workers:
        t.start()
    with ThreadPoolExecutor(len(keys)) as executor:
        fs = [executor.submit(client, i) for i in range(len(keys))]
        barrier.wait()
        for f in fs:
            f.result()
    for q in inbox:
        q.put(None)
    for t in workers:
        t.join()
    assert all(r["valid"] for r in rows)
    return rows


def checksum(n):
    v = 0
    for i in range(n):
        v = (v * 33 + i) & 0xffffffff
    return v


def cpu_trial(count, profile=False):
    gate = threading.Barrier(count)
    def worker(index):
        gate.wait()
        profiler = cProfile.Profile()
        begin = time.thread_time_ns()
        if profile == "worker" and index == 0:
            profiler.enable()
        result = sum(checksum(1_000_000) for _ in range(2 // count))
        if profile == "worker" and index == 0:
            profiler.disable()
        cpu = time.thread_time_ns() - begin
        calls = sum(x.callcount for x in profiler.getstats() if getattr(x.code, "co_name", "") == "checksum")
        return {"cpu_ns": cpu, "result": result, "worker_checksum_calls": calls}
    with ThreadPoolExecutor(count) as ex:
        main_profiler = cProfile.Profile()
        if profile == "caller":
            main_profiler.enable()
        t = time.perf_counter_ns()
        workers = list(ex.map(worker, range(count)))
        wall = time.perf_counter_ns() - t
        if profile == "caller":
            main_profiler.disable()
    main_calls = sum(x.callcount for x in main_profiler.getstats() if getattr(x.code, "co_name", "") == "checksum")
    return dict(threads=count, profiled=profile, wall_ns=wall, workers=workers, caller_checksum_calls=main_calls)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    exporter_runs = {order: exporter(order == "reverse") for order in ("original", "reverse")}
    shard_runs = [{p: shard_burst(p) for p in order} for order in
                  [("base","move","split"),("split","base","move"),("move","split","base")]]
    cpu_trial(1)
    cpu_runs = [cpu_trial(n) for n in (1,2,2,1,1,2)] + [cpu_trial(2,"caller"),cpu_trial(2,"worker")]
    out = dict(platform=platform.platform(), python=sys.version, sqlite=sqlite3.sqlite_version,
               gil=getattr(sys, "_is_gil_enabled", lambda: None)(), export=exporter_runs,
               shard=shard_runs, cpu=cpu_runs)
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
