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
| EXP-045 LightGBM ordering blended with the profile | minutes | CPU, situla | Parked file. Approved and pinned 2026-12-19, not run; parked 2026-12-28: it tests cheap-hour ranking, and the criterion is price error now |
| EXP-046 hourly wind and sun correction of the profile | minutes | CPU, situla | Parked file. As EXP-045; EXP-047 also brought weather in through a stronger model |
| EXP-047 Chronos-2 with weather and calendar | minutes to an hour, then nightly | CPU, situla; then sadalsuud | Below. Approved by the engineer 2026-12-27 and pinned. Stage 1 read 2026-12-27, passes. Stage 2 runs nightly from 2026-12-29 (`ml/shadow/update_c2.py`); read once, at 90 vintages |
| Candidates: gas-parity threshold; fixed clock-window regret floor | minutes | CPU, situla | **Not pre-committed.** Ideas only, in augur#43 |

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
