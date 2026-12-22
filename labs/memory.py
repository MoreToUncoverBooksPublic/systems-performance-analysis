"""Chapters 9–13: memory scope, ownership, pressure and placement."""


from .checks import require


def shared_memory():
    # Both processes map the same 160 MiB; each also has private pages.
    shared_mib = 160
    private_mib = (80, 40)
    rss_mib = [private + shared_mib for private in private_mib]
    pss_mib = [private + shared_mib / len(private_mib) for private in private_mib]
    cgroup_current_mib = 320
    memory_limit_mib = 350
    require(sum(pss_mib) == 280 and sum(rss_mib) == 440, 'sum(pss_mib) == 280 and sum(rss_mib) == 440')
    return {"rss_mib": rss_mib, "pss_mib": pss_mib, "group_charge_mib": cgroup_current_mib,
            "group_headroom_mib": memory_limit_mib - cgroup_current_mib}


def retention_cycles():
    # Each tuple is sampled after a completed workload cycle and quiescence.
    cases = {
        "growing_live_set": {"traced_live_mib": (16, 24, 32), "rss_mib": (60, 69, 78)},
        "retained_allocator_pages_candidate": {"traced_live_mib": (16, 16, 16), "rss_mib": (60, 76, 76)},
        "release_control": {"traced_live_mib": (16, 16, 16), "rss_mib": (60, 61, 60)},
    }
    deltas = {name: values["traced_live_mib"][-1] - values["traced_live_mib"][0]
              for name, values in cases.items()}
    require(deltas == {"growing_live_set": 16, "retained_allocator_pages_candidate": 0, "release_control": 0}, 'deltas == {"growing_live_set": 16, "retained_allocator_pages_candidate": 0, "release_control": 0}')
    return {"samples": cases, "traced_live_growth_mib": deltas,
            "next_evidence": "Compare retained allocations and allocator or native mappings at quiescence"}


def pause_overlap():
    flags = (("request_a", 10, 40), ("request_b", 35, 70), ("request_c", 0, 20))
    pause = (30, 55)
    overlap = {key: max(0, min(end, pause[1]) - max(start, pause[0]))
               for key, start, end in flags}
    require(overlap == {"request_a": 10, "request_b": 20, "request_c": 0}, 'overlap == {"request_a": 10, "request_b": 20, "request_c": 0}')
    return {"pause_interval_ms": pause, "request_overlap_ms": overlap,
            "interpretation": "Overlap is a bound. Attribute delay only with an on-path dependency."}


def pressure_admission():
    # Synthetic deltas of Linux PSI total counters over the same 2-second interval.
    elapsed_us = 2_000_000
    some_us, full_us = 480_000, 100_000
    safe_limit_mib, charged_mib = 1000, 820
    requests_mib = (120, 90, 60)
    accepted = []
    for request in requests_mib:
        accept = charged_mib + request <= safe_limit_mib
        accepted.append(accept)
        if accept:
            charged_mib += request
    require(full_us <= some_us <= elapsed_us and accepted == [True, False, True], 'full_us <= some_us <= elapsed_us and accepted == [True, False, True]')
    return {"memory_some_percent": 100 * some_us / elapsed_us,
            "memory_full_percent": 100 * full_us / elapsed_us,
            "requests_mib": requests_mib, "accepted": accepted, "charge_after_mib": charged_mib}


def numa_placement():
    """Compare two linear cost models using time demand per second."""
    reads_per_s, extra_ns_per_remote_read = 800_000, 50
    replicated_update_ns = 50_000
    remote_cost_ns_s = reads_per_s * extra_ns_per_remote_read
    break_even_rate = remote_cost_ns_s / replicated_update_ns
    rates = (400, 800, 1600)
    rows = [{"updates_per_s": rate, "replication_time_ns_per_s": rate * replicated_update_ns}
            for rate in rates]
    require(break_even_rate == 800, 'break_even_rate == 800')
    return {"remote_access_time_ns_per_s": remote_cost_ns_s, "break_even_updates_per_s": break_even_rate,
            "replication_candidates": rows}
