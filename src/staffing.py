"""Search for the best placement of a fixed number of physician shifts.

Same 9 eight-hour shifts (72 physician hours), only the start times move.
Each candidate is scored by simulation, using the same simulated patients for
every candidate (common random numbers), so differences come from the schedule.
"""
import numpy as np

import config as C
from model import simulate

MIN_ON_DUTY = 2           # safety rule: never fewer than 2 physicians on duty
SEARCH_DAYS = 14
SEARCH_REPS = 3
WARMUP_DAYS = 2


def score(starts, reps=SEARCH_REPS, days=SEARCH_DAYS):
    """Patient-hours spent waiting for a physician, per day (lower is better).
    Patients who leave without being seen count the time they waited."""
    totals = []
    for r in range(reps):
        df = simulate(starts, days=days, seed=1000 + r)
        df = df[df.arrival >= WARMUP_DAYS * 1440]
        end = df.seen_by_physician.fillna(df.departure)
        totals.append(((end - df.triaged) / 60).sum() / (days - WARMUP_DAYS))
    return float(np.mean(totals))


def feasible(starts):
    return min(C.shift_coverage(starts)) >= MIN_ON_DUTY


def best_schedule(start, moves=(-3, -2, -1, 1, 2, 3), max_passes=8, verbose=True):
    """Local search: try moving each shift earlier or later; keep any move that
    lowers waiting; stop when no single move helps."""
    current = sorted(start)
    best = score(current)
    if verbose:
        print(f"  start   {current}  {best:6.1f} patient-hours waiting a day")
    for p in range(max_passes):
        improved = False
        for i in range(len(current)):
            for m in moves:
                cand = current.copy()
                cand[i] = (cand[i] + m) % 24
                cand = sorted(cand)
                if cand == current or not feasible(cand):
                    continue
                s = score(cand)
                if s < best - 0.05:
                    current, best, improved = cand, s, True
        if verbose:
            print(f"  pass {p + 1}  {current}  {best:6.1f}")
        if not improved:
            break
    return current, best
