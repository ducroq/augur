# Model Progress Log

Dated investigation log tracking Augur's ML forecasting model performance, diagnosed issues, and improvements.

---

## 2027-01-01 — EXP-057: knowing which plants are out of service doesn't lower the price error (augur#57)

- **Result.** On 314 nights, Chronos-3 with regional weather and market data has MAE 22.1 EUR/MWh over three days with outages added (`T_WMO`) and 22.0 without (95% interval of the change: 0.7% lower to 2.0% higher). With the outages of another night it is 22.1 too, so their content adds nothing.
- **Chronos-2** gets 1.4% worse with them (23.0 against 22.7).
- **Spikes.** Above 300 EUR/MWh: MAE 110.1 against 110.6. Outages are not the answer there.
- **One difference.** The forecasts are less too low on average (1.9 EUR/MWh, was 3.6), but no more accurate.
- **The input.** MW out of service at thermal and nuclear plants in NL, BE and DE_LU, one total per zone, from reports published by 19:30 the evening before (`scripts/build_asof_outages.py`).
- **Consequence.** No live arm. energyDataHub collects outages anyway (energydatahub#112), on the engineer's wish.

## 2026-12-31 — EXP-056: Chronos-3 with `WM`'s inputs, the nightly step

- **New step** `ml/shadow/update_c3_wm.py`, after the regional one and on the inputs both earlier steps stored. It writes to `ml/shadow/exp056_live/`. A failure costs only this arm's night, and alarms as `[ALARM: combined arm failed exit N]`. The dashboard doesn't change.
- **Same forecasts as offline.** On three past nights (March, July, November) the step gives exactly EXP-055's forecasts (`scripts/exp056_check.py`).
- **Cost.** A trial on sadalsuud took 11 seconds and 1.5 GB.
- **Start.** Approved, reviewed and merged on 2026-12-31. The night of 2026-12-31 was run by hand that day, before `t0`, from the inputs stored at 05:00, so it counts. The first nightly run is that of 2027-01-01.
- **Time limits.** Chronos-Bolt's went from 15 to 8 minutes (it took 10 seconds on 2026-12-31), and the new step got 5. All limits together leave 2 of the 90 minutes.

## 2026-12-31 — EXP-055: Chronos-3 with `WM`'s inputs is 5% better than `WM`, but not in autumn

- **Result.** On 208 nights from January to August, Chronos-3-small with regional weather and market data (`T_WM`) has MAE 17.4 EUR/MWh over three days, `WM` 18.3 (95% interval of the gain: 2% to 8%; DM p below 0.001). The gain is 6% on day 1 and 5% on days 2 and 3. All three gates pass.
- **Autumn: no measurable gain.** On the 106 nights from 25 August to 8 December it is 30.9 against 31.3, 1% lower (p 0.31). In October `T_WM` is worse (28.2 against 26.7).
- **The gains add up.** Against `C_all` on the 208 nights: the inputs alone give 14%, the newer model alone 6%, both together 18%.
- **Spikes stay unsolved.** Above 300 EUR/MWh in autumn: MAE 96 against 97.
- **Next**: a live arm, in a new entry with its own review and go. The dashboard doesn't change.

## 2026-12-31 — ENTSO-E still gives past outage reports as they were published (augur#57)

- **Result.** Yes, for plant outages. Twelve read-only requests with EDH's key. A search by zone and period (`documentType=A80`, `BiddingZone_Domain`) gives only the last version of each report. The same request with the report's id (`mRID`) gives all versions, each with its publish time (`createdDateTime`). Checked on one Dutch report (4 versions) and one German (5 versions), both of March 2026.
- **The period must cover the whole report.** With one day as the period, versions 1 and 2 of the Dutch report were missing, because their expected end lay before that day.
- **Consequence.** What was known on a past night can be rebuilt: first a list of ids per zone, then one request per id. `periodStartUpdate` filters on the last version only when no id is given, so it can't replace that.
- **Cross-border capacity: not usable this way.** `documentType=A61` gives day-ahead values for NL-GB and NL-DE, but its `createdDateTime` is the time of the request. When a value was published, or whether it was changed, can't be seen.
- **Size.** 13,499 reports overlap December 2025 to December 2026 in six zones (Germany 9,157); 10,066 have more than one version. A request by id may span at most a year.
- **Withdrawn reports** keep their earlier versions, but a request by id leaves out the withdrawal itself; the search with `docStatus=A13` has it.
- **Open.** ENTSO-E's bulk files were not checked: their guide refused automated reading.

---

Entries of 2026-12-30: `docs/archive/model-progress-log-2026-12-30.md` (verbatim). Entries 2026-12-19..2026-12-29: `docs/archive/model-progress-log-2026-12-19-to-12-29.md` (verbatim). Entries 2026-10-28..2026-12-13: `docs/archive/model-progress-log-2026-10-28-to-12-13.md` (verbatim). 2026-08-29..2026-09-14: `docs/archive/model-progress-log-2026-08-29-to-09-14.md` (verbatim). Earlier: `docs/archive/model-progress-log-2026-03-to-08-28.md`.
