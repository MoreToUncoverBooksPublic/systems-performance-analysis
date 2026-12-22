"""Chapters 24–27: capacity, release decisions and verifying an assistant."""

import itertools
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import fmean


from .checks import require


def backlog_recovery():
    # Queue grows during a capacity loss, then drains under foreground traffic.
    arrivals_per_s, reduced_service_per_s = 20, 12
    reduced_seconds, recovery_service_per_s = 30, 26
    backlog = (arrivals_per_s - reduced_service_per_s) * reduced_seconds
    drain_s = backlog / (recovery_service_per_s - arrivals_per_s)
    replay = [max(0, backlog - second * (recovery_service_per_s - arrivals_per_s))
              for second in range(0, 41, 10)]
    require(backlog == 240 and drain_s == 40 and replay[-1] == 0, 'backlog == 240 and drain_s == 40 and replay[-1] == 0')
    return {"arrival_rate_s": arrivals_per_s, "backlog_at_recovery": backlog,
            "drain_seconds": drain_s, "queued_jobs_at_0_10_20_30_40_s": replay}


def paired_canary():
    """Use an exact sign-flip test when matched block labels are exchangeable."""
    deltas_ms = (-4, -3, -5, -2, -6, -4)
    observed = fmean(deltas_ms)
    null = [fmean(sign * value for sign, value in zip(signs, deltas_ms))
            for signs in itertools.product((-1, 1), repeat=len(deltas_ms))]
    p_value = sum(abs(mean) >= abs(observed) for mean in null) / len(null)
    baseline_miss, candidate_miss, max_miss = 12, 21, 15
    require(p_value == 2 / 64 and baseline_miss <= max_miss < candidate_miss, 'p_value == 2 / 64 and baseline_miss <= max_miss < candidate_miss')
    return {"matched_block_differences_ms": deltas_ms, "mean_difference_ms": observed,
            "sign_flip_two_sided_p": p_value, "intents_per_arm": 1000,
            "baseline_deadline_misses": baseline_miss, "candidate_deadline_misses": candidate_miss,
            "candidate_miss_limit": max_miss, "decision": "hold"}


def factorial_architecture():
    # Compare four controlled cells at the same request mix and objective.
    wall_ms = {"neither": 200, "cache_only": 150, "isolation_only": 180, "both": 105}
    cache_effect = wall_ms["cache_only"] - wall_ms["neither"]
    isolation_effect = wall_ms["isolation_only"] - wall_ms["neither"]
    combined_effect = wall_ms["both"] - wall_ms["neither"]
    interaction = combined_effect - cache_effect - isolation_effect
    require(interaction == -25, 'interaction == -25')
    return {"median_wall_ms_at_fixed_mix": wall_ms, "cache_only_change_ms": cache_effect,
            "isolation_only_change_ms": isolation_effect, "combined_change_ms": combined_effect,
            "interaction_ms": interaction}


def assistant_denominator():
    worksheet = Path(__file__).resolve().parents[1] / "book-labs" / "ai_incident.sql"
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(worksheet.read_text(encoding="utf-8"))
        rows = db.execute("SELECT build,timely,late,expired FROM outcomes ORDER BY window_id").fetchall()
    correct = {}
    for build, timely, late, expired in rows:
        correct[build] = {"eligible": timely + late + expired, "timely": timely,
                          "timely_pct": 100 * timely / (timely + late + expired),
                          "reported_pct_excluding_expiry": 100 * timely / (timely + late)}
    require(correct["New"]["timely_pct"] < correct["Old"]["timely_pct"], 'correct["New"]["timely_pct"] < correct["Old"]["timely_pct"]')
    require(correct["New"]["reported_pct_excluding_expiry"] > correct["Old"]["reported_pct_excluding_expiry"], 'correct["New"]["reported_pct_excluding_expiry"] > correct["Old"]["reported_pct_excluding_expiry"]')
    return {"cohorts": correct, "assistant_claim": "New improves timely rate",
            "verdict": "reject for the eligible-intent objective", "evidence": worksheet.name}
