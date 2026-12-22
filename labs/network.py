"""Chapters 19–23: transfer paths, fan-out and shared compute."""

from .checks import require


def connection_lifecycle():
    # The baseline client's instrumentation gives adjacent, nonoverlapping intervals.
    cold = {"dns": 15, "connect": 35, "tls": 40, "wait_for_response": 50, "read": 20}
    warm = {"dns": 0, "connect": 0, "tls": 0, "wait_for_response": 50, "read": 20}
    cold_ms, warm_ms = sum(cold.values()), sum(warm.values())
    require(cold_ms - warm_ms == 90, 'cold_ms - warm_ms == 90')
    return {"cold_ms": cold, "reused_ms": warm, "cold_wall_ms": cold_ms,
            "reused_wall_ms": warm_ms, "removed_setup_ms": cold_ms - warm_ms}


def receive_queue_deltas():
    # Comparable synthetic cumulative counters bracket one observation window.
    before = {"queue_0_drop": 10, "queue_1_drop": 3, "socket_overflow": 5}
    after = {"queue_0_drop": 42, "queue_1_drop": 4, "socket_overflow": 5}
    deltas = {name: after[name] - before[name] for name in before}
    require(deltas["queue_0_drop"] > deltas["queue_1_drop"] and deltas["socket_overflow"] == 0, 'deltas["queue_0_drop"] > deltas["queue_1_drop"] and deltas["socket_overflow"] == 0')
    return {"counter_delta": deltas,
            "next_check": "Match local receive queue and traffic partition to affected flows"}


def fanout_deadlines():
    # Each row belongs to a parent. Flat marginal rates lose that grouping.
    dispersed = {"p1": (80, 130, 75), "p2": (80, 85, 130), "p3": (130, 80, 75), "p4": (80, 85, 75)}
    clustered = {"p1": (130, 130, 130), "p2": (80, 85, 75), "p3": (80, 80, 75), "p4": (80, 85, 75)}

    def counts(parents):
        shard_misses = sum(t > 100 for times in parents.values() for t in times)
        parent_misses = sum(max(times) > 100 for times in parents.values())
        return {"shard_misses": shard_misses, "parent_misses": parent_misses,
                "parent_count": len(parents)}

    a, b = counts(dispersed), counts(clustered)
    require(a["shard_misses"] == b["shard_misses"] and a["parent_misses"] == 3 and b["parent_misses"] == 1, 'a["shard_misses"] == b["shard_misses"] and a["parent_misses"] == 3 and b["parent_misses"] == 1')
    return {"deadline_ms": 100, "dispersed_misses": a, "clustered_misses": b}


def throttle_and_ready():
    # The two intervals below bracket a synthetic scale-out event.
    timeline = [
        {"second": 0, "requested": 2, "ready": 2, "serving": 2, "throttled_periods": 22, "periods": 50},
        {"second": 30, "requested": 4, "ready": 2, "serving": 2, "throttled_periods": 21, "periods": 50},
        {"second": 60, "requested": 4, "ready": 4, "serving": 3, "throttled_periods": 11, "periods": 50},
        {"second": 75, "requested": 4, "ready": 4, "serving": 4, "throttled_periods": 5, "periods": 50},
    ]
    first_request = next(row["second"] for row in timeline if row["requested"] == 4)
    first_serving = next(row["second"] for row in timeline if row["serving"] == 4)
    require(all(row["serving"] <= row["ready"] <= row["requested"] for row in timeline), 'all(row["serving"] <= row["ready"] <= row["requested"] for row in timeline)')
    require(first_serving - first_request == 45, 'first_serving - first_request == 45')
    return {"synthetic_timeline": timeline, "request_to_four_serving_s": first_serving - first_request,
            "initial_throttled_fraction_of_periods": timeline[0]["throttled_periods"] / timeline[0]["periods"]}


def gpu_pipeline():
    """Model one copy engine and one compute engine under explicit dependencies."""
    copy_ready, compute_ready = 0, 0
    stages = []
    for job in range(1, 5):
        transfer = (copy_ready, copy_ready + 6)
        copy_ready = transfer[1]
        compute_start = max(copy_ready, compute_ready)
        compute = (compute_start, compute_start + 8)
        compute_ready = compute[1]
        stages.append({"job": job, "copy_ms": transfer, "kernel_ms": compute})
    serial_ms = 4 * (6 + 8)
    require(compute_ready == 38 and serial_ms == 56, 'compute_ready == 38 and serial_ms == 56')
    return {"stages": stages, "pipeline_completion_ms": compute_ready,
            "serial_completion_ms": serial_ms, "first_result_ms": stages[0]["kernel_ms"][1],
            "streaming_comparison": streaming_service()}


def streaming_service():
    # Each cohort uses the same 10-second observation window and 100 eligible intents.
    # Each row groups synthetic requests with equal observed first-content time and gap.
    cohorts = {
        "A": [(88, 160, 40, 90), (12, 230, 40, 90)],
        "B": [(73, 190, 40, 110), (27, 260, 70, 110)],
    }
    rows = {}
    for label, groups in cohorts.items():
        eligible = sum(count for count, _, _, _ in groups)
        timely = sum(count for count, first_ms, gap_ms, _ in groups if first_ms <= 200 and gap_ms <= 60)
        tokens = sum(count * tokens_per_request for count, _, _, tokens_per_request in groups)
        rows[label] = {"eligible": eligible, "meeting_both_limits": timely,
                       "requests_meeting_both_per_s": timely / 10, "output_tokens_per_s": tokens / 10}
    require(rows["A"]["meeting_both_limits"] == 88 and rows["B"]["meeting_both_limits"] == 73,
            "the two workloads have the expected SLO-qualified populations")
    return rows
