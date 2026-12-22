"""Chapters 1–4: request populations, distributions, load and tracing."""

from collections import Counter
from math import ceil
from statistics import fmean


from .checks import require


def request_boundaries():
    """Count every scheduled intent once, even when the observer lacks an answer."""
    scheduled = [f"tap-{i}" for i in range(1, 9)]
    terminal_evidence = {
        "tap-1": (True, 170),
        "tap-2": (True, 200),
        "tap-3": (True, 220),
        "tap-4": (False, 50),
        "tap-5": (True, 180),
        "tap-6": (True, 80),
    }
    unsent = {"tap-7"}
    require(set(terminal_evidence).isdisjoint(unsent), 'set(terminal_evidence).isdisjoint(unsent)')
    statuses = Counter()
    for key in scheduled:
        if key in unsent:
            statuses["unsent"] += 1
        elif key not in terminal_evidence:
            statuses["unknown"] += 1
        else:
            successful, elapsed_ms = terminal_evidence[key]
            status = "timely" if elapsed_ms <= 200 else "late"
            statuses[status if successful else "failed"] += 1
    population = len(scheduled)
    require(sum(statuses.values()) == population and statuses["timely"] == 4, 'sum(statuses.values()) == population and statuses["timely"] == 4')
    return {"deadline_ms": 200, "scheduled_intents": population, "status": dict(statuses),
            "timely_fraction_bounds": [statuses["timely"] / population,
                                       (statuses["timely"] + statuses["unknown"]) / population]}


def nearest_rank_ms(counts, quantile):
    """Compute the nearest-rank quantile from exact value counts."""
    rank = ceil(sum(counts.values()) * quantile)
    for elapsed_ms, count in sorted(counts.items()):
        rank -= count
        if rank <= 0:
            return elapsed_ms
    raise ValueError("The population must contain observations")


def aggregate_latency():
    large = Counter({10: 9900})
    small = Counter({1000: 100})
    cohort_p99 = [nearest_rank_ms(cohort, 0.99) for cohort in (large, small)]
    fleet_p99 = nearest_rank_ms(large + small, 0.99)
    # Inclusive upper bounds of 100 and 200 ms bracket a 150 ms deadline.
    bucket_observations = 100 - 93
    require(fleet_p99 == 10 and cohort_p99 == [10, 1000], 'fleet_p99 == 10 and cohort_p99 == [10, 1000]')
    return {"cohort_counts": [sum(large.values()), sum(small.values())],
            "cohort_p99_ms": cohort_p99, "mean_of_cohort_p99_ms": fmean(cohort_p99),
            "fleet_p99_ms": fleet_p99,
            "timely_count_bounds_at_150_ms": [93, 93 + bucket_observations]}


def load_populations():
    """Replay a single-server gate. Work reaching the gate waits from 30 to 90 ms."""
    available_ms = 0
    open_rows = []
    for scheduled_ms in range(0, 120, 10):
        start = max(scheduled_ms, available_ms)
        if 30 <= start < 90:
            start = 90
        available_ms = start + 6
        open_rows.append((scheduled_ms, start, available_ms))

    closed_rows = []
    ready = 0
    while ready < 120:
        start = 90 if 30 <= ready < 90 else ready
        closed_rows.append((ready, start, start + 6))
        ready = start + 6 + 4

    def summary(rows):
        return {"scheduled": len(rows),
                "finished_by_window_end": sum(end <= 120 for _, _, end in rows),
                "max_arrival_to_finish_ms": max(end - arrival for arrival, _, end in rows)}

    result = {"open": summary(open_rows), "closed": summary(closed_rows),
              "max_open_service_only_ms": max(end - start for _, start, end in open_rows)}
    require(result["open"]["scheduled"] == 12 and result["closed"]["scheduled"] < 12, 'result["open"]["scheduled"] == 12 and result["closed"]["scheduled"] < 12')
    require(result["open"]["max_arrival_to_finish_ms"] == 66, 'result["open"]["max_arrival_to_finish_ms"] == 66')
    return result


def trace_dependencies():
    """Separate overlap from the chain that holds up the 420 ms photo."""
    spans = [("admit", 0, 12, ()), ("queue", 12, 332, ("admit",)),
             ("read", 332, 392, ("queue",)), ("cache_lookup", 332, 387, ("queue",)),
             ("callback_wait", 392, 402, ("read", "cache_lookup")),
             ("check_and_show", 402, 420, ("callback_wait",))]
    best = {}
    for name, start, end, dependencies in spans:
        upstream = max((best[parent] for parent in dependencies), default=(0, ()))
        best[name] = (upstream[0] + end - start, upstream[1] + (name,))
    longest_ms, path = best["check_and_show"]
    observed_ms = max(end for _, _, end, _ in spans)
    sum_ms = sum(end - start for _, start, end, _ in spans)
    require(observed_ms == longest_ms == 420 and sum_ms == 475, 'observed_ms == longest_ms == 420 and sum_ms == 475')
    return {"client_wall_ms": observed_ms, "sum_including_overlaps_ms": sum_ms,
            "longest_dependency_chain_ms": longest_ms, "chain": path,
            "queue_fraction_of_wall": 320 / observed_ms}
