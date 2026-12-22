"""Compare two membership lookups with paired timing and identical query outcomes."""

import json
import platform
from random import Random
from statistics import median
from time import perf_counter_ns, process_time_ns


def measure(container, queries):
    wall_start = perf_counter_ns()
    cpu_start = process_time_ns()
    outcomes = tuple(query in container for query in queries)
    cpu_ns = process_time_ns() - cpu_start
    return outcomes, {"elapsed_ns": perf_counter_ns() - wall_start, "process_cpu_ns": cpu_ns}


def capture():
    keys = tuple(range(4000))
    indexes = {"linear_scan": keys, "hash_membership": frozenset(keys)}
    rng = Random(41)
    queries = tuple(rng.randrange(8000) for _ in range(1200))
    expected = tuple(query < len(keys) for query in queries)
    results = []
    for name, index in indexes.items():
        if measure(index, queries)[0] != expected:
            raise RuntimeError(f"{name} failed the warm-up correctness check")

    for pair in range(8):
        order = list(indexes)
        if pair % 2:
            order.reverse()
        times = {}
        for name in order:
            answers, times[name] = measure(indexes[name], queries)
            if answers != expected:
                raise RuntimeError(f"{name} changed at least one result")
        results.append({"pair": pair + 1, "access_order": order, "times": times})
    normalized = {name: median(row["times"][name]["process_cpu_ns"] for row in results) / len(queries)
                  for name in indexes}
    zeros = {name: sum(r["times"][name]["process_cpu_ns"] == 0 for r in results)
             for name in indexes}
    warning = ("A zero CPU delta can reflect timer granularity. Do not infer free work "
               "or divide by a zero median. Increase the batch size and verify again."
               if any(zeros.values()) else None)
    return {"zero_cpu_intervals": zeros, "timing_warning": warning,
            "python": platform.python_version(), "os": platform.system(),
            "inputs": {"query_count": len(queries), "found_count": sum(expected), "key_count": len(keys),
                       "index_build_timed": False},
            "median_process_cpu_ns_per_verified_lookup": normalized, "pairs": results}


if __name__ == "__main__":
    print(json.dumps(capture(), indent=2))
