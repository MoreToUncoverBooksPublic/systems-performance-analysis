"""List or run chapter labs from the public companion checkout."""

import argparse
import json

from labs import application, cpu, memory, network, release, storage


LABS = {
    1: ("Request outcome accounting", "synthetic", application.request_boundaries),
    2: ("Fleet latency and deadline bounds", "synthetic", application.aggregate_latency),
    3: ("Open versus closed arrivals at a stall", "simulation", application.load_populations),
    4: ("Overlapping spans and the critical path", "synthetic", application.trace_dependencies),
    5: ("Self and inclusive CPU samples", "synthetic", cpu.profile_mix),
    6: ("Counters per verified result", "synthetic", cpu.normalize_counters),
    7: ("Blocked versus runnable", "synthetic", cpu.scheduler_timeline),
    8: ("Probe overhead by paired comparison", "synthetic", cpu.probe_overhead),
    9: ("Shared pages, PSS and cgroup headroom", "synthetic", memory.shared_memory),
    10: ("Retained objects versus allocator residency", "synthetic", memory.retention_cycles),
    11: ("Pause overlap and request boundaries", "synthetic", memory.pause_overlap),
    12: ("Pressure signals and memory admission", "synthetic", memory.pressure_admission),
    13: ("Locality and replication crossover", "model", memory.numa_placement),
    14: ("Remote metadata and read budgets", "synthetic", storage.metadata_budget),
    15: ("File sync, replacement and readback", "local measurement", storage.publication_boundaries),
    16: ("Block queue-depth knee under a deadline", "synthetic", storage.block_queue_depth),
    17: ("Cloud storage ceilings and retry accounting", "model", storage.cloud_storage_budget),
    18: ("SQLite query plan and result check", "local SQLite experiment", storage.sqlite_plans),
    19: ("Cold and reused connection waterfall", "synthetic", network.connection_lifecycle),
    20: ("Receive queue versus socket drops", "synthetic", network.receive_queue_deltas),
    21: ("Fan-out misses by parent", "synthetic", network.fanout_deadlines),
    22: ("CPU throttling and replica readiness", "synthetic", network.throttle_and_ready),
    23: ("Copy-engine and compute overlap", "simulation", network.gpu_pipeline),
    24: ("Capacity loss and backlog drain", "model", release.backlog_recovery),
    25: ("Paired release test with a deadline guardrail", "synthetic", release.paired_canary),
    26: ("Cache and isolation factorial replay", "synthetic", release.factorial_architecture),
    27: ("Auditing an assistant's denominator", "local SQLite experiment", release.assistant_denominator),
}


def run(number):
    name, method, experiment = LABS[number]
    return {"chapter": number, "lab": name, "method": method, "result": experiment()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapter", nargs="?", default="list", choices=["list", "all", *map(str, LABS)])
    args = parser.parse_args()
    if args.chapter == "list":
        for number, (name, method, _) in LABS.items():
            print(f"{number:02}  {name} [{method}]")
        return
    results = [run(number) for number in LABS] if args.chapter == "all" else run(int(args.chapter))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
