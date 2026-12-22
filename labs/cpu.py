"""Chapters 5–8: profile interpretation and scheduler and probe scopes."""


from .checks import require


def profile_mix():
    """Translate a changed sample share using an independent per-result CPU total."""
    before = {"request;decode": 40, "request;decode;copy": 20, "request;write": 140}
    after = {"request;decode": 35, "request;decode;copy": 15, "request;write": 75}
    rows = []
    for stacks, total_cpu_ms in ((before, 200), (after, 125)):
        total = sum(stacks.values())
        inclusive = sum(n for stack, n in stacks.items() if "decode" in stack.split(";"))
        self_samples = sum(n for stack, n in stacks.items() if stack.split(";")[-1] == "decode")
        rows.append({"samples": total, "decode_self": self_samples,
                     "decode_inclusive": inclusive, "decode_share": inclusive / total,
                     "estimated_decode_cpu_ms_per_result": total_cpu_ms * inclusive / total})
    require(rows[1]["decode_share"] > rows[0]["decode_share"], 'rows[1]["decode_share"] > rows[0]["decode_share"]')
    require(rows[1]["estimated_decode_cpu_ms_per_result"] < rows[0]["estimated_decode_cpu_ms_per_result"], 'rows[1]["estimated_decode_cpu_ms_per_result"] < rows[0]["estimated_decode_cpu_ms_per_result"]')
    return {"before": rows[0], "after": rows[1]}


def normalize_counters():
    cases = [(1200, 840000, 420000), (700, 630000, 350000)]
    rows = [{"verified_results": n, "instructions": instructions, "cycles": cycles,
             "instructions_per_result": instructions / n, "cycles_per_result": cycles / n,
             "ipc": instructions / cycles} for n, instructions, cycles in cases]
    require(rows[1]["cycles"] < rows[0]["cycles"], 'rows[1]["cycles"] < rows[0]["cycles"]')
    require(rows[1]["cycles_per_result"] > rows[0]["cycles_per_result"], 'rows[1]["cycles_per_result"] > rows[0]["cycles_per_result"]')
    return {"before": rows[0], "after": rows[1]}


def scheduler_timeline():
    # All timestamps belong to one monotonic timeline. The holder resumes at 6 ms.
    lock_attempt, holder_resumed, lock_released, waiter_ran = 2, 6, 9, 13
    blocked = lock_released - lock_attempt
    runnable = waiter_ran - lock_released
    owner_delay = holder_resumed - lock_attempt
    require(blocked + runnable == waiter_ran - lock_attempt, 'blocked + runnable == waiter_ran - lock_attempt')
    return {"waiter_blocked_ms": blocked, "waiter_runnable_ms": runnable,
            "holder_runnable_inside_blocked_ms": owner_delay,
            "total_waiter_delay_ms": waiter_ran - lock_attempt}


def probe_overhead():
    """Use alternating synthetic runs to expose observer cost."""
    baseline = (100, 104, 102)
    sampled = (103, 108, 104)
    full = (135, 143, 139)
    pairs = {label: [(probe - base) * 100 / base for base, probe in zip(baseline, values)]
             for label, values in (("sampled", sampled), ("full", full))}
    threshold_percent = 5
    qualifying = [probe for probe, values in pairs.items() if max(values) <= threshold_percent]
    require(qualifying == ["sampled"], 'qualifying == ["sampled"]')
    return {"baseline_ms": baseline, "sampled_ms": sampled, "full_ms": full,
            "paired_overhead_percent": pairs, "budget_percent": threshold_percent,
            "within_budget": qualifying}
