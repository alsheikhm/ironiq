# Forecast selection

From backend with the virtual environment active, run `PYTHONPATH=. python tests/test_edges.py`. The generator uses seed 42. Each full series has 32 observations, with one observation per workout for the selected exercise. Duplicate lift entries within a workout contribute to one best estimate, total volume and mean set effort.

A three-session window first exists at index 2. That row predicts the change at index 3. The last row has no known target, so 29 labeled examples remain. The scaler and Ridge model (alpha 5) fit the first 22. Each of the final seven predictions adds a predicted change to the best known value at that time. The baseline adds zero. Both use the same seven actual next-session values. Historical inputs advance one session at a time while the fitted parameters stay fixed.

| Synthetic history | Ridge MAE / RMSE (lb) | Last MAE / RMSE (lb) | Selected |
| --- | --- | --- | --- |
| Increasing | 0 / 0 | 1 / 1 | Ridge |
| Flat | 0 / 0 | 0 / 0 | Last |
| Declining | 0 / 0 | 1 / 1 | Ridge |
| Noisy | 5.53 / 6.18 | 6.86 / 7.11 | Ridge |
| Irregular dates, linear gain | 0 / 0 | 1 / 1 | Ridge |
| Single 100 lb spike | 28.57 / 53.45 | 29.29 / 53.46 | Ridge |
| Short (19 sessions) | — | — | Last |

MAE averages absolute misses. RMSE squares misses before averaging and taking the square root. One spike can dominate it. Selection uses unrounded MAE and requires a strict improvement. A winner is refit on all labeled examples for the live forecast. At 20 sessions, only 12 training and five comparison rows exist. This threshold is a minimum sample heuristic. Even a small difference can change the winner.

Constant changes are easy for a fitted intercept. These controlled examples exercise the implementation and do not establish predictive accuracy on real athletes. An independent study would freeze the selection policy and score future sessions that were never used to choose it. High-rep estimates, logging mistakes, illness and changes in training can distort the target.
