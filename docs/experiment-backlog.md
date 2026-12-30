# Experiment Backlog

Designed-but-not-run experiments, each written as a **pre-commitment under ADR-007**: Position, Alternatives with falsification signals, Method with gates fixed *before* the data is seen, and cost.

**The rule: a Method is never edited after its data is seen.** If a Method needs changing before its run, that is a new dated entry or a dated addendum, never an edit. Pre-commitment is evidenced by the section's pin in `PRECOMMIT_REV_BY_ID` (`scripts/audit_registry.py`; check 5 verifies each pinned section by sha256), or by copying the entry verbatim into `docs/hypothesis-log.md` `## Open` before the run, adding only the run date. A batch run pinned this way gets a dated entry in `docs/archive/hypothesis-log-resolved.md` once its arc closes. An id is fixed when its entry is drafted (`docs/experiment-drafts.md` holds drafts until the engineer approves them); take the next id free in the registry, the backlog files and the drafts. Neighbours, the promotion rule and its 2026-08-30 amendment → `docs/archive/experiment-backlog-preamble-2026-12-12.md`.

**An entry lives in exactly one of three files**, and check 5 covers all three:

- here, while it is next;
- `docs/archive/experiment-backlog-parked.md`, while it is pre-committed but not next. Parking is a move, not a decision: the Method stays fixed and pinned. To pick one up, move its section back here unedited (with any addendum, in the same order);
- `docs/archive/experiment-backlog-run.md`, once it has a registry row, also while its live arm still runs. Read it there before touching that arm.

Every move is the whole section, bytes unchanged, made with `scripts/move_backlog_section.py`; never keep a copy in two files.

**Open entries:**

| Entry | Cost | Runs on | Status |
|---|---|---|---|
| EXP-034 fragility-conditioned bands | minutes | CPU | Parked file. Not run; parked 2026-10-28 with the LightGBM tuning |
| EXP-040 TabPFN-2/3 (with its 2026-10-29 addendum) | GPU min–h (unverified) | b650-gpu | Parked file. Not run; license and feasibility checks first |
| EXP-045 LightGBM ordering blended with the profile | minutes | CPU, situla | Parked file. Pinned, not run; it tests cheap-hour ranking, and the criterion is price error now |
| EXP-046 hourly wind and sun correction of the profile | minutes | CPU, situla | Parked file. As EXP-045 |
| EXP-047 Chronos-2 with weather and calendar | minutes to an hour, then nightly | CPU, situla; then sadalsuud | Run file. Pinned. Stage 1 read 2026-12-27, passes. Stage 2 runs nightly from 2026-12-29 (`ml/shadow/update_c2.py`); read once, at 90 vintages |
| EXP-050 LEAR, the published baseline | CPU, unmeasured; then nightly | situla; then sadalsuud | Below. Approved by the engineer 2026-12-29 and pinned. Implementation check passed 2026-12-29; the replay waits for prices from Energy-Charts |
| EXP-051 Chronos-3-small with the same inputs | CPU, unmeasured; then nightly | situla; then sadalsuud | Run file. Pinned. Offline replay read 2026-12-29: 4% below Chronos-2, inconclusive; the start rule passes. Runs nightly from 2026-12-30 (`ml/shadow/update_c3.py`); read once, at 90 vintages |

---

## EXP-050 — Chronos-2 with weather beats LEAR, the standard published baseline, on Dutch prices one to three days ahead

**Drafted 2026-12-29, before any LEAR model was run on our data.** A baseline arm that runs live beside EXP-047 and EXP-051. The dashboard does not change under this entry.

**Why.** Our record compares models with each other and with simple rules. LEAR, a LASSO-regularised linear model (Lago et al. 2021), is the usual baseline in papers on electricity prices. A claim that a foundation model predicts well needs it. It is also a real contender: it is trained on Dutch prices, and it can use more than a year of them.

**What is known before writing.**

1. EXP-047 Stage 1, 83 vintages from 2026-08-25 to 2026-12-08: `C_all` had MAE 38.9 EUR/MWh over three days, Chronos-Bolt 51.2, the profile rule 60.8.
2. Published results for Germany, next day only (`docs/archive/sota-2026-12/long-history.md`, not checked by us): longer training helps LEAR a little if prices are transformed, and averaging short and long windows helps more.
3. Our prices start on 2025-09-28 and our weather forecasts as issued on 2025-12-03. Older Dutch prices are available from the Energy-Charts API. Older weather forecasts as issued are not in our files.

**Question.** Does `C_all` beat LEAR by a margin that matters, live?

**Position (provisional).** Yes, by at least 5% pooled. LEAR comes closest on the first day.

**Definitions.** `t0`, `τ`, block, pooled MAE, weather inputs, `is_free_day`, `is_holiday` and the test (one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. `D` is the Dutch date that starts at `t0 + 1h`; the forecast covers `D`, `D+1` and `D+2`.

- **Model.** One LASSO regression per target hour of the day and per day ahead, so 72, each fitted directly for its own lead time. Refitted every night.
- **Transform.** Prices are centred on the median and scaled by the median absolute deviation (times 1.4826) of the training window, then asinh. The forecast is transformed back. The other inputs are standardised.
- **Price inputs.** All 24 prices of `D-1`, `D-2`, `D-3` and `D-7`. The price at `t0` is one of them, because production knows it. The Chronos arms do not read that hour, so any advantage here is LEAR's.
- **Calendar inputs.** Day of the week as dummies, `is_free_day` and `is_holiday`, for the target date.
- **Penalty.** Chosen per regression by AIC with `LassoLarsIC`, then refitted with `Lasso`.
- **Clock changes.** Days are Dutch local days. A missing hour takes the mean of its neighbours, a doubled hour its mean.
- **Arms.**
  - `E_px`: prices and calendar only, the mean of four fits on the last 56, 84, 364 and 728 days.
  - `E_wx` (PRIMARY): as `E_px`, plus the 24 hourly values of wind, sun and temperature for the target date, as known at that training day's own `τ`. The mean of three fits, on the last 56 and 84 days and on all days since 2025-12-04, at most 728. A training day without complete weather is left out.
- **Price history.** Before 2025-09-28 from Energy-Charts, stored outside git because we may not republish it. It is used only if it equals our ENTSO-E prices within 0.01 EUR/MWh on at least 99% of the hours in a shared month.
- **Point forecast only.** LEAR gives no band, so no coverage or quantile score is reported.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The standard model is as good.** **Signal:** `E_wx`'s pooled MAE is not above `C_all`'s.
2. **Weather does the work, whatever the model.** **Signal:** `E_wx`'s MAE is below Chronos-Bolt's, and the test passes.
3. **Good only on the first day.** **Signal:** `E_wx`'s MAE is below `C_all`'s on h1_24 and above it on the other two blocks.

**Method.**

- **Step 1, implementation check.** The code, with the settings of Lago et al., reproduces their published LEAR forecasts for the German market within 2% MAE on the first 60 days of their test period. If it does not, the run stops until the cause is written down.
- **Step 2, offline replay, exploratory.** `E_px` and `E_wx` run once on EXP-047's scored window and its 83 vintages. That window has been read before, so the replay confirms nothing and changes no setting. The live arms start whatever it shows, because a baseline is needed also when it is weak.
- **Step 3, live.** A nightly step on sadalsuud after the Chronos arms, with its own time limit and alarm, under 10 minutes and under 8 GB. It writes one readable forecast file per `t0`, once, to `ml/shadow/exp050_live/`. The step has its own review and the engineer's go. Settings and inputs do not change; a change is a new arm.
- **Vintage.** One unique `t0` that qualifies for EXP-047 Stage 2, with a finite `E_wx` forecast of 72 hours made before `t0`.
- **Read once**, at the first 90 qualifying vintages. No interim read of price error decides anything.
- **G1.** `C_all`'s pooled MAE is at least 5% below `E_wx`'s, and the test passes.
- **G2.** For each block, `C_all`'s MAE is at most 2% above `E_wx`'s.
- **If the test fails while `C_all`'s MAE is lower**, the comparison is inconclusive, not refuted.
- **Reported, not gated.** Both LEAR arms against Chronos-Bolt, the profile rule and, if it runs, EXP-051's `T_all`, per block and per month: MAE, bias, and MAE relative to the price one week earlier. Holidays apart.

**Outcome.**

- G1 and G2 pass: the claim that `C_all` beats the standard baseline stands for this period.
- Alternative 1 fires: `E_wx` becomes a candidate next to `C_all`, in a new entry, and the average of the two is the first thing to test.
- Anything else is recorded as it is. The arms go on.

**Cost.** Code for the model and its check, CPU only. The nightly run is 504 small regressions; the time is unmeasured. A one-time download of prices from Energy-Charts.

---

## Addendum 2026-12-30 to EXP-050 — the price source, and hours the Method leaves open

Written before any LEAR forecast of a Dutch price existed. The section above stays unedited; where the two conflict, this one wins. Gates, alternatives, arms, windows and vintages do not change.

1. **Price source.** energy-charts.info gave no answer on 2026-12-29 and 2026-12-30, from situla or sadalsuud. Older prices come from SMARD instead (Bundesnetzagentur, filter 256, hourly), which Energy-Charts names as its own source. The pinned check passes: within 0.01 EUR/MWh of our ENTSO-E prices on 99.6% of the 716 shared hours of October 2025, and on every hour of the other months up to 2026-12-12. The file is `~/lab/augur/data/smard/nl_day_ahead_2026-12-30.parquet` (sha256 `5cc3de6a2fcf532b0e470f628553d34fc50399c2f8668931dd4383675725b5be`), outside git, 2024-06-03 to 2026-12-30. It is downloaded once.
2. **Prices since 2025-09-28.** LEAR reads the price column that the Chronos arms read, fallback prices included, so that all arms know the same prices. Known before writing: that column misses 178 hours up to 2026-12-12, mostly whole days, and holds a fallback price on 259 others. A missing hour is filled from the SMARD file. An hour missing in both stays missing: a training day that needs it is left out, and a forecast that needs it is not made. Scoring uses ENTSO-E prices only, as in EXP-047.
3. **Windows.** A window of N days is the N days before `D`. As in Step 1, the lags lie inside it, so its first week serves only as lags. `D` in the price inputs is the first forecast day of a training row too: a row for lead 2 has the prices of the days before its own first day, and its target two days later. Every target lies before `D`. For `E_wx`'s longest window, only the weather sets the start.
4. **Scaling.** As in Step 1, each price column and each target hour has its own median and deviation. All other inputs, dummies included, are standardised.
5. **Missing weather.** If the weather for the target dates is incomplete, `E_wx` makes no forecast. Known before writing: this holds for 5 of the 83 replay vintages. The replay compares all arms on the vintages where every arm has 72 hours, and reports `E_px` on all 83 as well.
6. **Clock change in spring.** Three Dutch days then have 71 hours, so hour 72 falls outside `D+2` and gets no forecast. Those vintages do not qualify.
