# Emergency Department Flow Simulation

**Portfolio case study, simulated data.** An Ontario community hospital's emergency department (about 140 visits a day) asked for a fourth physician on a noon-to-8 pm shift, at about **$642,000 a year**. A discrete-event simulation shows that moving the start times of the **existing 72 physician hours** gets almost the same result for **$0**.

**Stack:** Python · SimPy (discrete-event simulation) · NumPy · pandas · SciPy · pytest · Matplotlib

![Coverage vs workload](docs/images/coverage_vs_workload.png)

## The answer

Averages over 20 simulated months, with 95% confidence intervals.

| Schedule | Physician hours a day | 90th percentile time to physician | Left without being seen | 90th percentile stay, low acuity (target 4 h) | Extra cost a year |
|---|---|---|---|---|---|
| Current: 3 physicians around the clock | 72 | 1.63 h (± 0.11) | 17.4% (± 0.5) | 4.8 h, **misses target** | $0 |
| Add a physician, noon to 8 pm | 80 | 0.75 h (± 0.04) | 8.0% (± 0.4) | 3.1 h | **$642,400** |
| **Reshaped: same 9 shifts, new start times** | 72 | **0.78 h (± 0.04)** | **8.3% (± 0.4)** | **3.2 h** | **$0** |

The reshaped schedule is only about 2 minutes behind the new hire on the 90th percentile wait (paired difference +0.03 h, 95% CI +0.02 to +0.04), at no extra cost.

**Why:** arrivals peak between 10 am and 8 pm, but today's schedule puts 3 physicians on duty every hour. Overnight, 3 physicians cover about 1 physician-hour of work; in the afternoon, 3 physicians face about 4. The reshaped schedule moves one overnight physician into the day:

```
Hour:        0  2  4  6  8 10 12 14 16 18 20 22
Current:     3  3  3  3  3  3  3  3  3  3  3  3
Reshaped:    2  2  2  2  2  3  4  4  5  4  3  3
```

Shift starts: 00:00, 05:00, 08:00, 09:00, 12:00, 13:00, 16:00, 16:00, 21:00. At least 2 physicians are always on duty.

**The trade-off:** patients arriving between midnight and 8 am wait a little longer (about 9 minutes on average instead of about 3). See the [decision memo](docs/decision_memo.md).

![Wait by arrival hour](docs/images/wait_by_arrival_hour.png)

## How the model works

```
arrive (hourly profile, ~140/day) → triage (2 nurses) → wait for a physician, most urgent first
   → first assessment → tests if needed (~90 min, no physician) → reassessment → admit or discharge
CTAS 4-5 patients may leave without being seen if the wait runs long
```

- **Patients:** 5 triage levels (CTAS 1-5), each with its own physician time, chance of tests and chance of admission (`src/config.py`).
- **Shifts:** 8-hour shifts. A physician whose shift ends finishes the current patient before leaving.
- **Search (`src/staffing.py`):** local search moves each shift earlier or later and keeps any move that reduces total patient-hours waiting, with the rule that at least 2 physicians are on duty.
- **Fair comparison:** every schedule sees exactly the same simulated patients (common random numbers), so differences come from the schedule, not luck.
- **No overfitting:** the search uses one set of random seeds; the final comparison uses 20 different ones.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python -m pytest -q               # 6 tests
python src/run_scenarios.py       # about a minute: search, then compare on 20 fresh months
```

Writes `docs/results.csv` and the two charts.

## Tests

- Shift coverage adds up and wraps past midnight
- Same seed gives the same result
- Every schedule sees the same patients (common random numbers)
- More physicians give shorter waits; CTAS 2 patients wait less than CTAS 4

## Limits

- Inputs are typical values, not one hospital's data. With real triage and timestamp data, the arrival profile and care times would be fitted from records first.
- Physicians are the only bottleneck modelled. Beds, nurses and admitted patients waiting for a ward bed also drive ED waits; adding them is the next step.
- The physician cost ($220 an hour, all-in) is an assumption. The comparison holds at any cost above zero.
