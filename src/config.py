"""Inputs for the emergency department model.

Numbers are typical of a mid-sized Ontario community hospital ED
(about 140 visits a day). They are assumptions for a portfolio case study,
not data from a real hospital.
"""
VISITS_PER_DAY = 140

# Relative arrival rate for each hour of the day (0 = midnight to 1 am).
# Quiet overnight, climbing from 8 am, busiest late morning to early evening.
HOURLY_PROFILE = [
    0.55, 0.45, 0.38, 0.33, 0.30, 0.32, 0.40, 0.60, 0.90, 1.20, 1.40, 1.48,
    1.45, 1.40, 1.38, 1.35, 1.32, 1.30, 1.28, 1.25, 1.15, 1.00, 0.85, 0.70,
]

# Canadian Triage and Acuity Scale (CTAS): 1 = resuscitation ... 5 = non-urgent.
#        share, physician minutes for first assessment, chance of needing tests, chance of admission
CTAS = {
    1: (0.01, 45, 0.95, 0.70),
    2: (0.14, 30, 0.85, 0.45),
    3: (0.45, 25, 0.65, 0.15),
    4: (0.30, 15, 0.25, 0.03),
    5: (0.10, 10, 0.05, 0.01),
}

TRIAGE_NURSES = 2
TRIAGE_MINUTES = 6
TEST_TURNAROUND_MINUTES = 90      # labs and imaging, mean; no physician needed while waiting
REASSESS_MINUTES = 10             # physician reviews results and decides: admit or discharge
SERVICE_SPREAD = 0.5              # lognormal sigma for all service times
LWBS_PATIENCE_MINUTES = 180       # CTAS 4-5 patients leave without being seen after this, on average

SHIFT_HOURS = 8
PHYSICIAN_SHIFTS = 9              # 9 eight-hour shifts = 72 physician hours a day

# Ontario ED targets (time from triage to leaving the ED, 90% of patients):
LOS_TARGET_HOURS = {"low acuity (CTAS 4-5)": 4, "high acuity (CTAS 1-3)": 8}


def shift_coverage(starts):
    """Physicians on duty in each hour of the day, for 8-hour shifts starting at `starts`."""
    cover = [0] * 24
    for s in starts:
        for h in range(SHIFT_HOURS):
            cover[(s + h) % 24] += 1
    return cover


SCENARIOS = {
    # Today: three physicians around the clock, shift changes at midnight, 8 am and 4 pm.
    "Current schedule (72 h)": [0, 0, 0, 8, 8, 8, 16, 16, 16],
    # The hospital's request: add a fourth physician on a noon-to-8 pm shift.
    "Add a physician (80 h)": [0, 0, 0, 8, 8, 8, 16, 16, 16, 12],
    # Filled in by staffing.best_schedule(): same 9 shifts, start times moved.
}
