# Decision memo: emergency department physician schedule

**To:** VP Clinical Operations and ED Chief · **From:** Shivam Joshi, Analytics · **Data:** discrete-event simulation, 20 simulated months per option (portfolio case study)

## Recommendation

**Do not fund a fourth physician yet.** Move the start times of the existing nine 8-hour shifts to match when patients arrive. It achieves almost the same improvement as a new physician, at no extra cost.

| | Current | Add a physician | Reshaped |
|---|---|---|---|
| 90th percentile time to physician | 1.63 h | 0.75 h | 0.78 h |
| Left without being seen | 17.4% | 8.0% | 8.3% |
| 90th percentile stay, low acuity (target 4 h) | 4.8 h | 3.1 h | 3.2 h |
| Extra cost a year | $0 | $642,400 | $0 |

## Why

Patients arrive mostly between 10 am and 8 pm, but we staff 3 physicians every hour. At night they cover about 1 physician-hour of work; in the afternoon about 4. Moving one overnight physician into the day puts doctors where the patients are. At least 2 physicians remain on duty at all times.

## Risks

- **Overnight waits rise** for patients arriving between midnight and 8 am, from about 3 minutes to about 9 on average. Still well inside targets.
- **Physician acceptance.** Shifts starting at 05:00, 09:00, 13:00 and 21:00 are new. Agree the rota with the physician group before changing it, and keep the 2-physician overnight minimum.
- **Model limits.** The model treats physicians as the only bottleneck. If beds or nursing run short, the gain will be smaller.

## Next steps

1. Pilot the new schedule for 8 weeks.
2. Track weekly: 90th percentile time to physician, left-without-being-seen rate, and 90th percentile stay against Ontario's 4 h and 8 h targets.
3. Revisit the fourth physician only if the pilot does not reach the 4-hour low-acuity target.
