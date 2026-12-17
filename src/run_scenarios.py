"""Compare physician schedules for the emergency department.

Run from the repo root:  python src/run_scenarios.py
Takes about a minute. Searches for the best placement of the current 72 hours,
then tests every schedule on 20 fresh simulated months (different random seeds
from the search, so the winner is not just lucky on the data it was tuned on).
Writes docs/results.csv and two charts to docs/images/.
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import config as C  # noqa: E402
from model import simulate  # noqa: E402
from staffing import WARMUP_DAYS, best_schedule  # noqa: E402

EVAL_REPS = 20
EVAL_DAYS = 28
PHYSICIAN_COST_PER_HOUR = 220   # assumption: Ontario ED physician, all-in, per hour


def metrics(df):
    df = df[df.arrival >= WARMUP_DAYS * 1440]
    seen = df[~df.left_without_being_seen]
    pia = (seen.seen_by_physician - seen.triaged) / 60
    stay = (seen.departure - seen.arrival) / 60
    low = seen.ctas >= 4
    discharged = ~seen.admitted
    return {
        "median_hours_to_physician": pia.median(),
        "p90_hours_to_physician": pia.quantile(0.9),
        "left_without_being_seen_pct": 100 * df.left_without_being_seen.mean(),
        "p90_stay_low_acuity_hours": stay[low & discharged].quantile(0.9),
        "p90_stay_high_acuity_hours": stay[~low & discharged].quantile(0.9),
    }


def evaluate(starts):
    runs = [metrics(simulate(starts, EVAL_DAYS, seed=r)) for r in range(EVAL_REPS)]
    return pd.DataFrame(runs)


def wait_by_hour(starts):
    frames = []
    for r in range(EVAL_REPS):
        df = simulate(starts, EVAL_DAYS, seed=r)
        df = df[(df.arrival >= WARMUP_DAYS * 1440) & ~df.left_without_being_seen]
        frames.append(pd.DataFrame({
            "hour": (df.arrival // 60 % 24).astype(int),
            "wait": (df.seen_by_physician - df.triaged) / 60,
        }))
    return pd.concat(frames).groupby("hour").wait.mean()


def main():
    print("1. Searching for the best start times for the same 9 shifts (72 hours)...")
    reshaped, _ = best_schedule(C.SCENARIOS["Current schedule (72 h)"])
    scenarios = dict(C.SCENARIOS)
    scenarios["Reshaped schedule (72 h)"] = reshaped

    print(f"\n2. Testing each schedule on {EVAL_REPS} fresh simulated months")
    rows, raw = [], {}
    for name, starts in scenarios.items():
        runs = evaluate(starts)
        raw[name] = runs
        row = {"scenario": name, "shift_starts": " ".join(f"{s:02d}:00" for s in sorted(starts)),
               "physician_hours_per_day": len(starts) * C.SHIFT_HOURS,
               "extra_cost_per_year": (len(starts) - C.PHYSICIAN_SHIFTS) * C.SHIFT_HOURS * 365
               * PHYSICIAN_COST_PER_HOUR}
        for col in runs.columns:
            m = runs[col].mean()
            half = stats.t.ppf(0.975, len(runs) - 1) * runs[col].std(ddof=1) / np.sqrt(len(runs))
            row[col] = round(m, 2)
            row[col + "_ci"] = round(half, 2)
        rows.append(row)
    res = pd.DataFrame(rows)

    for r in res.itertuples():
        print(f"\n   {r.scenario}: shifts start {r.shift_starts}")
        print(f"     on duty by hour: {C.shift_coverage(scenarios[r.scenario])}")
        print(f"     time to physician: median {r.median_hours_to_physician:.2f} h, "
              f"90th percentile {r.p90_hours_to_physician:.2f} h (± {r.p90_hours_to_physician_ci:.2f})")
        print(f"     left without being seen: {r.left_without_being_seen_pct:.1f}% "
              f"(± {r.left_without_being_seen_pct_ci:.1f})")
        print(f"     90th percentile stay: low acuity {r.p90_stay_low_acuity_hours:.1f} h "
              f"(target 4), high acuity {r.p90_stay_high_acuity_hours:.1f} h (target 8)")
        print(f"     extra cost: ${r.extra_cost_per_year:,.0f} a year")

    # Paired comparison on the same simulated months (common random numbers).
    a = raw["Reshaped schedule (72 h)"].p90_hours_to_physician
    b = raw["Add a physician (80 h)"].p90_hours_to_physician
    d = a - b
    half = stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))
    print(f"\n3. Reshaped vs add a physician, 90th percentile time to physician: "
          f"{d.mean():+.2f} h (95% CI {d.mean() - half:+.2f} to {d.mean() + half:+.2f})")

    Path("docs/images").mkdir(parents=True, exist_ok=True)
    res.to_csv("docs/results.csv", index=False)
    charts(scenarios)
    print("\nWrote docs/results.csv and docs/images/*.png")


def charts(scenarios):
    colors = {"Current schedule (72 h)": "#8c959f", "Add a physician (80 h)": "#d29922",
              "Reshaped schedule (72 h)": "#1f6feb"}
    hours = range(24)

    # Who is on duty vs the work arriving.
    mean_profile = sum(C.HOURLY_PROFILE) / 24
    shares = [v[0] for v in C.CTAS.values()]
    minutes = sum(s * (v[1] + v[2] * C.REASSESS_MINUTES) for s, v in zip(shares, C.CTAS.values()))
    workload = [C.VISITS_PER_DAY / 24 * p / mean_profile * minutes / 60 for p in C.HOURLY_PROFILE]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.bar(hours, workload, color="#d0d7de", label="Physician workload arriving (hours of work per hour)")
    for name, starts in scenarios.items():
        style = "--" if name.startswith("Current") else "-"
        ax.step(hours, C.shift_coverage(starts), where="mid", color=colors[name], lw=2,
                ls=style, label=name, zorder=3 if style == "--" else 2)
    ax.set_xticks(range(0, 24, 2))
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Physicians")
    ax.set_title("Today's flat schedule leaves the busiest hours short-staffed", loc="left")
    ax.legend(fontsize=8, loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig("docs/images/coverage_vs_workload.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.8))
    for name, starts in scenarios.items():
        w = wait_by_hour(starts)
        ax.plot(w.index, w.values, color=colors[name], lw=2, marker="o", ms=3, label=name)
    ax.set_xticks(range(0, 24, 2))
    ax.set_xlabel("Hour of arrival")
    ax.set_ylabel("Average hours to see a physician")
    ax.set_title("Moving shifts cuts afternoon and evening waits as much as a new hire", loc="left")
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig("docs/images/wait_by_arrival_hour.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
