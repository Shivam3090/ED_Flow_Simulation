import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import config as C  # noqa: E402
from model import simulate  # noqa: E402

CURRENT = C.SCENARIOS["Current schedule (72 h)"]


def test_shift_coverage_counts_every_hour():
    cover = C.shift_coverage(CURRENT)
    assert cover == [3] * 24
    assert sum(cover) == C.PHYSICIAN_SHIFTS * C.SHIFT_HOURS


def test_shift_wraps_past_midnight():
    assert C.shift_coverage([20])[:4] == [1, 1, 1, 1]


def test_same_seed_gives_same_result():
    a = simulate(CURRENT, days=3, seed=5)
    b = simulate(CURRENT, days=3, seed=5)
    assert a.equals(b)


def test_every_schedule_sees_the_same_patients():
    # Common random numbers: patients who have left by day 3 differ, but arrivals do not.
    a = simulate(CURRENT, days=3, seed=5).set_index("patient_id")
    b = simulate(C.SCENARIOS["Add a physician (80 h)"], days=3, seed=5).set_index("patient_id")
    common = a.index.intersection(b.index)
    assert len(common) > 0.9 * len(a)
    assert (a.loc[common, "arrival"] == b.loc[common, "arrival"]).all()
    assert (a.loc[common, "ctas"] == b.loc[common, "ctas"]).all()


def test_more_physicians_means_shorter_waits():
    def mean_wait(starts):
        df = simulate(starts, days=7, seed=3)
        seen = df[~df.left_without_being_seen]
        return (seen.seen_by_physician - seen.triaged).mean()
    assert mean_wait(CURRENT + [8, 12]) < mean_wait(CURRENT)


def test_urgent_patients_wait_less_than_non_urgent():
    df = simulate(CURRENT, days=7, seed=3)
    seen = df[~df.left_without_being_seen]
    wait = (seen.seen_by_physician - seen.triaged).groupby(seen.ctas).mean()
    assert wait[2] < wait[4]
