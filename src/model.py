"""Discrete-event simulation of an emergency department, built with SimPy.

Patient journey: arrive -> triage -> wait for a physician (by CTAS priority)
-> first assessment -> (tests, then reassessment) -> leave.
Low-acuity patients (CTAS 4-5) may leave without being seen if the wait is long.
"""
import math

import numpy as np
import pandas as pd
import simpy

import config as C

OFF_DUTY = -1  # priority used to hold a physician slot while that physician is off shift


def lognormal(rng, mean):
    s = C.SERVICE_SPREAD
    return rng.lognormal(math.log(mean) - s * s / 2, s)


def simulate(starts, days=28, seed=0):
    """Simulate `days` days with physician shifts starting at hours `starts`.
    Returns one row per patient. Separate random streams for arrivals and for
    care times, so every schedule sees exactly the same patients (common random numbers).
    """
    env = simpy.Environment()
    arrivals_rng = np.random.default_rng([seed, 1])
    care_rng = np.random.default_rng([seed, 2])
    cover = C.shift_coverage(starts)
    max_docs = max(cover)

    triage = simpy.Resource(env, C.TRIAGE_NURSES)
    doctors = simpy.PriorityResource(env, max_docs)
    records = []

    def staffing():
        """Hold physician slots for doctors who are off duty. A doctor whose shift
        ends finishes the current patient before leaving."""
        held = []
        while True:
            hour = int(env.now // 60) % 24
            target_off = max_docs - cover[hour]
            while len(held) < target_off:
                req = doctors.request(priority=OFF_DUTY)
                held.append(req)
            while len(held) > target_off:
                req = held.pop()
                if req.triggered:
                    doctors.release(req)
                else:
                    req.cancel()
            yield env.timeout(60 - env.now % 60)

    def patient(pid, ctas):
        _, assess_min, p_tests, p_admit = C.CTAS[ctas]
        # Draw every random number up front so all schedules see the same patient.
        triage_t = lognormal(care_rng, C.TRIAGE_MINUTES)
        assess_t = lognormal(care_rng, assess_min)
        needs_tests = care_rng.random() < p_tests
        test_t = lognormal(care_rng, C.TEST_TURNAROUND_MINUTES)
        reassess_t = lognormal(care_rng, C.REASSESS_MINUTES)
        admitted = care_rng.random() < p_admit
        patience = care_rng.exponential(C.LWBS_PATIENCE_MINUTES) if ctas >= 4 else math.inf

        rec = {"patient_id": pid, "ctas": ctas, "arrival": env.now, "admitted": admitted,
               "left_without_being_seen": False}
        with triage.request() as req:
            yield req
            yield env.timeout(triage_t)
        rec["triaged"] = env.now

        req = doctors.request(priority=ctas)
        result = yield req | env.timeout(patience)
        if req not in result:
            req.cancel()
            rec["left_without_being_seen"] = True
            rec["departure"] = env.now
            records.append(rec)
            return
        rec["seen_by_physician"] = env.now
        yield env.timeout(assess_t)
        doctors.release(req)

        if needs_tests:
            yield env.timeout(test_t)
            with doctors.request(priority=ctas) as req2:
                yield req2
                yield env.timeout(reassess_t)
        rec["departure"] = env.now
        records.append(rec)

    def arrivals():
        """Arrivals that follow the hourly profile (non-homogeneous Poisson, by thinning)."""
        mean_profile = sum(C.HOURLY_PROFILE) / 24
        rates = [C.VISITS_PER_DAY / 24 * p / mean_profile / 60 for p in C.HOURLY_PROFILE]
        lam_max = max(rates)
        shares = np.array([v[0] for v in C.CTAS.values()])
        pid = 0
        while True:
            yield env.timeout(arrivals_rng.exponential(1 / lam_max))
            hour = int(env.now // 60) % 24
            if arrivals_rng.random() < rates[hour] / lam_max:
                pid += 1
                ctas = int(arrivals_rng.choice(list(C.CTAS), p=shares))
                env.process(patient(pid, ctas))

    env.process(staffing())
    env.process(arrivals())
    env.run(until=days * 24 * 60)
    return pd.DataFrame(records)
