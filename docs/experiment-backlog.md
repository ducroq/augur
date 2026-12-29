# Experiment Backlog

Designed-but-not-run experiments, each written as a **pre-commitment under ADR-007**: Position, Alternatives with falsification signals, Method with gates fixed *before* the data is seen, and cost.

**The rule: a Method is never edited after its data is seen.** If a Method needs changing before its run, that is a new dated entry or a dated addendum, never an edit. Pre-commitment is evidenced by the section's pin in `PRECOMMIT_REV_BY_ID` (`scripts/audit_registry.py`; check 5 verifies each pinned section by sha256), or by copying the entry verbatim into `docs/hypothesis-log.md` `## Open` before the run, adding only the run date. A batch run pinned this way gets a dated entry in `docs/archive/hypothesis-log-resolved.md` once its arc closes. An id is fixed when its entry is drafted (`docs/experiment-drafts.md` holds drafts until the engineer approves them); take the next id free in the registry, the backlog files and the drafts. Neighbours, the promotion rule and its 2026-08-30 amendment → `docs/archive/experiment-backlog-preamble-2026-12-12.md`.

**An entry lives in exactly one of three files**, and check 5 covers all three:

- here, while it is next or running;
- `docs/archive/experiment-backlog-parked.md`, while it is pre-committed but not next. Parking is a move, not a decision: the Method stays fixed and pinned. To pick one up, move its section back here unedited (with any addendum, in the same order);
- `docs/archive/experiment-backlog-run.md`, once it has a registry row.

Every move is the whole section, bytes unchanged, made with `scripts/move_backlog_section.py`; never keep a copy in two files.

**Open entries:**

| Entry | Cost | Runs on | Status |
|---|---|---|---|
| EXP-034 fragility-conditioned bands | minutes | CPU | Parked file. Not run; parked 2026-10-28 with the LightGBM tuning |
| EXP-040 TabPFN-2/3 (with its 2026-10-29 addendum) | GPU min–h (unverified) | b650-gpu | Parked file. Not run; license and feasibility checks first |
| EXP-045 LightGBM ordering blended with the profile | minutes | CPU, situla | Parked file. Pinned, not run; it tests cheap-hour ranking, and the criterion is price error now |
| EXP-046 hourly wind and sun correction of the profile | minutes | CPU, situla | Parked file. As EXP-045 |
| EXP-047 Chronos-2 with weather and calendar | minutes to an hour, then nightly | CPU, situla; then sadalsuud | Below. Approved by the engineer 2026-12-27 and pinned. Stage 1 read 2026-12-27, passes. Stage 2 runs nightly from 2026-12-29 (`ml/shadow/update_c2.py`); read once, at 90 vintages |
| EXP-050 LEAR, the published baseline | CPU, unmeasured; then nightly | situla; then sadalsuud | Below. Approved by the engineer 2026-12-29 and pinned. Implementation check passed 2026-12-29; the replay waits for prices from Energy-Charts |
| EXP-051 Chronos-3-small with the same inputs | CPU, unmeasured; then nightly | situla; then sadalsuud | Below. Approved by the engineer 2026-12-29 and pinned. Offline replay read 2026-12-29: 4% below Chronos-2, inconclusive; the start rule passes. Runs nightly from 2026-12-30 (`ml/shadow/update_c3.py`); read once, at 90 vintages |

---

## EXP-047 — Chronos-2 with weather forecasts and the calendar predicts prices better than Chronos-Bolt, one to three days ahead

**Drafted 2026-12-27, before Chronos-2 was run on any `t0` after 2026-08-21.** Offline first, then a live arm. The dashboard does not change under this entry.

**Why.** Chronos-Bolt drives the dashboard (ADR-010) and reads past prices only. It cannot know that a windy night or a public holiday is coming. The criterion is price error (engineer, 2026-12-27).

**What is known before writing, so this is part-blind.**

1. EXP-028, 77 vintages from 2026-06-06 to 2026-08-21: Chronos-2 had MAE 23.10 without covariates and 21.14 with seven, against Chronos-Bolt's 24.41. Its weather values were overwritten by later forecasts, and three of the seven inputs (load, wind and solar generation) do not reach the target hours in production. Its band became too narrow (0.803 to 0.742).
2. `scripts/live_accuracy_compare.py`, vintages 2026-11-08..12-25: Chronos-Bolt's live MAE is 39.4 / 64.9 / 72.7 (h1_24 / h25_48 / h49_72). The part up to 2026-12-08 lies in Stage 1's scored window.
3. On 2026-12-26 Chronos-Bolt's first-day mean was 140 against an actual 82.
4. Weather has failed to help LightGBM (EXP-018, EXP-020) and as a key for choosing similar days (EXP-044). EnergyBench reports 34% lower price error for Chronos-2 with covariates, next day only.
5. A coverage count without scoring. In Stage 1's scored window, 97% / 95% / 97% of 106 vintages have wind, sun and temperature for all 72 hours. The window holds no Dutch public holiday, so Stage 1 cannot test `is_holiday`.
6. On EXP-028's 77 vintages `C` alone beat Chronos-Bolt by about 5%. From that run's variance, 80% power against Chronos-Bolt needs a true gain of about 8% at 96 vintages and 10% at 60. Stage 1 has 83 and Stage 2 has 90, so both need 8% to 9%.

**Questions.** With only what production knows at its run: (a) does Chronos-2 with weather and calendar predict prices better than Chronos-Bolt, and (b) is that because of the inputs?

**Position (provisional).** Yes, by at least 5% pooled over the three days, and most on h25_48 and h49_72.

**Definitions, fixed here.**

- **`t0`**: 23:00 Europe/Amsterdam on each day. **`τ`**: 23:00 UTC on the day before `t0`'s Dutch date, about five hours before production's run, which starts at 05:00 Dutch time on `t0`'s date. Weather is read as known at `τ`, prices up to `t0 − 1h`, as `ml/shadow/update_fm.py` does.
- **Block**: 24 forecast hours of one vintage: h1_24, h25_48 or h49_72 (day 1, 2, 3).
- **Context**: the 56 days ending at `t0 − 1h`, hourly, holes as NaN, for every model arm. The model predicts 73 steps from `t0`; horizon `h` is step `h`, counting `t0` as 0. Future inputs cover `t0`..`t0 + 72h`.
- **Weather inputs**: `wind_speed_80m`, `solar_ghi`, `temperature`, for past and future hours, from the as-of table. A missing value stays NaN.
- **Calendar inputs**, from the Dutch local date: `is_free_day` (Saturday, Sunday or a holiday in `ml.shadow.update_profile.nl_holidays`), `is_holiday`, and day of week as sine and cosine.
- **Arms**, point forecast is the median:
  - `B`: Chronos-Bolt base, the revision pinned in `update_fm.py`;
  - `C`: Chronos-2, prices only;
  - `C_cal`: `C` plus the calendar; `C_wx`: `C` plus the weather;
  - `C_all` (PRIMARY): `C` plus both;
  - `C_placebo`: `C_all`, with each weather value for `t0`..`t0 + 72h` replaced by the one 168 UTC hours earlier, as known at `τ`; the context is unchanged;
  - `C_late`: `C_all` on the overwritten weather, reported only;
  - `R`: the profile rule, reported only.
- **Model**: `amazon/chronos-2`, zero-shot, its revision hash recorded in the runner before the read. No fine-tuning.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The model, not the inputs.** **Signal:** `C_all` passes G1 and fails G3.
2. **Season, not weather.** **Signal:** `C_all`'s pooled MAE is not below `C_placebo`'s (Stage 1 only).
3. **A gain that needs late weather.** **Signal:** `C_late` passes G1 and `C_all` does not.
4. **First day only.** **Signal:** `C_all`'s MAE is below `B`'s on h1_24 and not below it on at least one of h25_48 and h49_72.

**Stage 1, offline and exploratory.** It decides whether the live arms start. The live read in Stage 2 is the only confirmatory test.

- **Data.** Prices: `~/lab/augur/data/training_history_2026-12-12.parquet` (`45e7292d…`), context prices as production reads them, scored hours ENTSO-E only (`load_price_history`). Weather: `~/lab/augur/data/asof/asof_commit_h96_2026-12-12.parquet` (`cabced38…`) and its `final_` twin (`fdc54108…`) for `C_late`. The runner verifies all three.
- **Development window**: `t0` 2026-06-06..2026-08-21, for building and debugging the runner. It decides nothing.
- **Scored window**: `t0` 2026-08-25..2026-12-08, read once. A vintage counts iff all 72 prices exist and `B`, `C`, `C_all` and `C_placebo` have finite forecasts. A count gives 83 such vintages of 106 before forecasts are made. Vintages with missing weather stay in. `C_cal`, `C_wx`, `C_late` and `R` never remove a vintage.
- **Weights date.** Chronos-2's weights were last modified 2026-06-05, before both windows.
- **Harness check, before the scored window.** With EXP-028's own `t0` (23:00 UTC) and context (`build_inputs` in `scripts/exp028_chronos2_covariates.py`; `B` from EXP-021's `contexts.parquet`), `C` and `B` reproduce the stored forecasts of EXP-028 and EXP-021 on the development window within 0.5 EUR/MWh mean absolute difference. This check only tests the model setup. A mismatch stops the run until its cause is written down.
- **Minimum data.** Fewer than 60 vintages: **insufficient data**.
- **The test, for both stages.** `diebold_mariano` on each vintage's mean absolute error over its 72 hours, ordered by `t0`, one-sided p < 0.05 at both `hac_lags = 5` and `hac_lags = 14`. Hourly rows are not used, because the same target hour returns in three vintages.
- **Pooled MAE**: the mean over all scored hours of all three blocks. MAE without a block means this.
- **G1, accuracy.** `C_all`'s MAE is at least 5% below `B`'s, and the test passes against `B`.
- **G2, every day.** For each of the three blocks, `C_all`'s MAE over all vintages is at most 2% above `B`'s.
- **G3, the inputs.** `C_all`'s MAE is below `C`'s, and the test passes against `C`.
- **If G1 or G3 fails while the MAE is lower**, Stage 1 is inconclusive on that question. It is not a refutation: with 83 vintages a true gain of 5% to 8% will often miss the test.
- **Reported, not gated.** Every arm per block and per month: MAE, MAE divided by the MAE of the ENTSO-E price 168 UTC hours earlier on the same hours, bias, and quantile score. The tests of `C_all` against `C_placebo` and of `C` against `B`. The 80% band's coverage per side, raw and after production's CQR, the latter only for vintages with at least 3 calibration days. The same tables on the holidays from 2026-04-03 to 2026-05-25 for `B`, `C` and `C_all`, marked as before the weights date; temperature is missing from mid-May.

**Stage 2, live.**

- **Start.** `C` and `C_all` run every night beside Chronos-Bolt, on the same `t0`, unless Stage 1 shows `C_all` more than 5% worse than `B` pooled. A failed Stage 1 gate does not stop the live arms, because the live record is what holidays and any paper need. The change to the nightly job has its own review and the engineer's go.
- **Live weather.** The nightly parquet holds no weather beyond the last price. The step therefore builds it with `ml/data/asof.py` (commit availability, 96 hours ahead), read as known at `τ`, and stores the inputs with each forecast. Forecasts and realised prices are kept for good, beyond the state's 30 days.
- **Feasibility first.** Before the live start, both arms together must take under 10 minutes and under 8 GB on sadalsuud's CPU. This is a requirement; neither is measured yet.
- **Fixed.** Model revision, inputs and context length do not change. A change is a new arm.
- **Read once**, at the first 90 qualifying vintages, about four months, because about 0.8 vintages a night qualify. A vintage is one unique `t0`, its first run, with `B`, `C` and `C_all` all made live and all 72 prices known. G1, G2 and G3 as above, against live Chronos-Bolt, and the test of `C` against `B`, reported. No interim read of price error decides anything. The dashboard's scoreboard, if built, is descriptive and is named in the read.
- **Power.** 80% power against Chronos-Bolt needs a true gain of 8% to 9% at 90 vintages, if the live variance equals EXP-028's. A smaller gain that misses the test is recorded as inconclusive.
- **Guardrail for the dashboard.** The CQR band's coverage is at most 0.02 worse than Chronos-Bolt's on either side (ADR-007), over vintages with at least 3 calibration days in both arms.
- **Holidays.** Reported apart at the read and again after 2027-05-17, the last of eight public holidays from 2027-01-01 (seven if the arms start later than that). Too few for a test, so never gated.

**Outcome.** Only the live read counts for the dashboard.

- Live G1, G2, G3 and the guardrail pass: `C_all` is a candidate, the engineer's call, in a new ADR.
- G1, G2 and the guardrail pass, G3 fails: the newer model helps and the inputs are unproven. `C`, the simpler arm, may be considered in a new entry, if its own reported test against `B` supports it.
- G1 or G2 fails: Chronos-Bolt stays, and the live arms go on as a record.

**Cost.** Stage 1: minutes to an hour on situla's CPU (unmeasured), in an environment of its own. Stage 2: a nightly step on sadalsuud and one new forecast file per arm.

---

## EXP-051 — Chronos-3-small predicts prices better than Chronos-2 from the same weather and calendar inputs

**Drafted 2026-12-29, before any Chronos-3 model was run on our data.** A live arm beside EXP-047's. The dashboard does not change under this entry, and EXP-047's arms, archive and read stay as they are.

**Why.** Amazon released Chronos-3 in December 2026 and reports higher accuracy than Chronos-2 on three general benchmarks. EXP-047's `C_all` is the best forecaster in our records so far. If the newer model is better on Dutch prices, it is the one to consider for the dashboard.

**What is known before writing.**

1. EXP-047 Stage 1, 83 vintages from 2026-08-25 to 2026-12-08: `C_all` had MAE 38.9 EUR/MWh over three days (32.4 / 41.1 / 43.4 per day), Chronos-Bolt 51.2 (37.0 / 53.9 / 62.7).
2. EnergyBench, computed by us from its daily scores (`docs/sota-2026-12.md`): with covariates, Chronos-3-small had 13% lower MAE than Chronos-2 for NL, over 20 days and the next day only, interval -30% to +7%. Its 80% band covered 74%.
3. The model card gives a training cutoff of 2025-01-15, so neither window below was in its training data.
4. Chronos-3 needs `chronos-forecasting` 3.0 or later. The nightly job runs 2.3.1 for Chronos-Bolt and Chronos-2.
5. Nothing is known here about days 2 and 3, or about its run time on sadalsuud. The card recommends the small model for CPUs with many cores; sadalsuud has 8.

**Questions.** With the same inputs, (a) does Chronos-3-small beat Chronos-Bolt, and (b) does it beat Chronos-2?

**Position (provisional).** Yes to both. Against Chronos-2 the gain is 5% to 10% and largest on the first day.

**Definitions.** `t0`, `τ`, block, context (56 days), weather inputs, calendar inputs, pooled MAE and the test (`diebold_mariano` per vintage, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's.

- **`T_all` (PRIMARY)**: `amazon/chronos-3-small` at revision `970fce788f2d59b637d65c748afc6e6ee580a14c`, zero-shot, in float32 on CPU. It gets exactly `C_all`'s inputs and predicts the same 73 steps. Quantiles 0.1, 0.5 and 0.9, sorted; the point forecast is the median. No text input, no fine-tuning, and the pipeline's other settings at their defaults in 3.0.0.
- **`B`** and **`C_all`**: the live forecasts of the same night, from EXP-047's archive.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The inputs did the work, and the newer model adds nothing.** **Signal:** G1 passes and `T_all`'s MAE is not below `C_all`'s.
2. **First day only.** **Signal:** `T_all`'s MAE is below `C_all`'s on h1_24 and not on at least one of h25_48 and h49_72.
3. **Sharper but overconfident.** **Signal:** the guardrail fails while G1 passes.

**Method.**

**Step 1, setup.** Nothing here is evidence about accuracy.

- **An environment of its own** on sadalsuud, from its own lock file with `chronos-forecasting` 3.0.0. The nightly job's environment does not change, because EXP-047 fixes what its arms run on.
- **Feasibility.** One `T_all` forecast on sadalsuud takes under 10 minutes and under 8 GB. If it fails, the arm does not start under this entry.
- **Harness check** on EXP-047's development window (`t0` 2026-06-06..2026-08-21): every forecast is finite, and two runs on the same input agree within 0.01 EUR/MWh.

**Step 2, offline replay, exploratory.** `T_all` runs once on EXP-047's scored window (`t0` 2026-08-25..2026-12-08) with the same files and vintages, and is compared with the stored `B` and `C_all`. That window has been read before, so the replay confirms nothing. The live arm starts unless `T_all`'s pooled MAE is more than 5% above `C_all`'s. The replay's result is recorded in the registry as exploratory either way.

**Step 3, live.**

- **A nightly step after EXP-047's**, with its own time limit and its own alarm. A failure costs only this arm's night. It reads the inputs from that night's `<t0>Z.inputs.enc`, so they are `C_all`'s by construction, and writes one readable forecast file per `t0`, once, to `ml/shadow/exp051_live/`. The step has its own review and the engineer's go.
- **Fixed.** Model revision, package version, inputs and context length do not change. A change is a new arm.
- **Vintage.** One unique `t0` that qualifies for EXP-047 Stage 2, with a finite `T_all` forecast of 72 hours made before `t0`.
- **Read once**, at the first 90 qualifying vintages, about four months after the start. EXP-047's own read comes first, on partly the same nights, and changes nothing here. No interim read of price error decides anything.
- **G1, accuracy.** `T_all`'s pooled MAE is at least 5% below `B`'s, and the test passes against `B`.
- **G2, every day.** For each block, `T_all`'s MAE is at most 2% above `B`'s.
- **G3, the newer model.** `T_all`'s pooled MAE is below `C_all`'s, and the test passes against `C_all`.
- **Guardrail for the dashboard.** The CQR band's coverage is at most 0.02 worse than `B`'s on either side, over vintages with at least 3 calibration days in both arms.
- **If a test fails while the MAE is lower**, that question is inconclusive, not refuted. The power against `C_all` is unknown until the replay gives the variance of the difference. The replay reports the gain that 90 vintages can detect with 80% power; the target of 90 stays.
- **Reported, not gated.** `T_all` and `C_all` per block and per month: MAE, bias, quantile score, and coverage per side before and after CQR. Holidays apart.

**Outcome.**

- G1, G2, G3 and the guardrail pass: `T_all` is the candidate for the dashboard, the engineer's call, in a new ADR.
- G1, G2 and the guardrail pass, G3 fails: `C_all` stays the candidate if EXP-047 made it one, because it is already running.
- G1, G2 or the guardrail fails: `T_all` is no candidate. The arm goes on as a record.

**Cost.** Steps 1 and 2 run on CPU; the time is unmeasured. Step 3 is one more nightly step, one more environment to maintain on sadalsuud, and one small file a night.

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
