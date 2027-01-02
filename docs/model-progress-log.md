# Model Progress Log

Dated investigation log tracking Augur's ML forecasting model performance, diagnosed issues, and improvements.

---

## 2027-01-02 — German load and onshore wind are missing since 1 January; two live arms read them

- **What is missing.** EDH's files have no German load forecast after 04:15 Dutch time on 1 January, and no German onshore wind forecast for 1 January or later. Offshore wind is there, so a check on timestamps sees nothing wrong.
- **Effect.** `WM` (EXP-054) and `T_WM` (EXP-056) read both series for the past 56 days. In the night of `t0` 2027-01-02 22:00 UTC the last 47 hours of both are empty; the night before, the last 23. (`wind_power_de` also lacks 24 older hours, 10 to 11 December.) A missing total stays empty; offshore wind isn't used in its place.
- **The nights count.** EXP-054's Method: a dead feed is reported, not replaced. `context_hours` in the night's file holds the number of hours per series. What the gap does to the error is unknown, and isn't looked at before the read.
- **The other arms and the dashboard** don't read German series.

## 2027-01-01 — EXP-057: knowing which plants are out of service doesn't lower the price error (augur#57)

- **Result.** On 314 nights, Chronos-3 with regional weather and market data has MAE 22.1 EUR/MWh over three days with outages added (`T_WMO`) and 22.0 without (95% interval of the change: 0.7% lower to 2.0% higher). With the outages of another night it is 22.1 too, so their content adds nothing.
- **Chronos-2** gets 1.4% worse with them (23.0 against 22.7).
- **Spikes.** Above 300 EUR/MWh: MAE 110.1 against 110.6. Outages are not the answer there.
- **One difference.** The forecasts are less too low on average (1.9 EUR/MWh, was 3.6), but no more accurate.
- **The input.** MW out of service at thermal and nuclear plants in NL, BE and DE_LU, one total per zone, from reports published by 19:30 the evening before (`scripts/build_asof_outages.py`).
- **Consequence.** No live arm. energyDataHub collects outages anyway (energydatahub#112), on the engineer's wish.

---

Entries of 2026-12-31: `docs/archive/model-progress-log-2026-12-31.md` (verbatim). Entries of 2026-12-30: `docs/archive/model-progress-log-2026-12-30.md` (verbatim). Entries 2026-12-19..2026-12-29: `docs/archive/model-progress-log-2026-12-19-to-12-29.md` (verbatim). Entries 2026-10-28..2026-12-13: `docs/archive/model-progress-log-2026-10-28-to-12-13.md` (verbatim). 2026-08-29..2026-09-14: `docs/archive/model-progress-log-2026-08-29-to-09-14.md` (verbatim). Earlier: `docs/archive/model-progress-log-2026-03-to-08-28.md`.
