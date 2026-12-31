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
| EXP-054 its live arm: Chronos-2 with regional weather and market data | 16 s a night, CPU | sadalsuud | This file. Pinned. Runs nightly from 2026-12-31 (`ml/shadow/update_wm.py`); read once, at 90 vintages |
| EXP-056 its live arm: Chronos-3 with the same inputs | 11 s a night, CPU | sadalsuud | This file. Pinned. First night 2026-12-31, by hand; nightly from 2027-01-01 (`ml/shadow/update_c3_wm.py`); read once, at 90 vintages |

Running arms with their section in the run file (EXP-047, EXP-050, EXP-051) and their read dates: `docs/hypothesis-log.md`. Finished experiments: `docs/experiment-results.md`.

---

## EXP-054 — Chronos-2 with regional weather and market data predicts prices better than `C_all`, live

**Drafted 2026-12-30, before the arm made any live forecast that counts.** A live arm beside EXP-047's and EXP-051's. The dashboard does not change under this entry, and the other arms, their archives and their reads stay as they are.

**Why.** EXP-052 chose this set of inputs and EXP-053 confirmed it on other nights, both offline. Only a live read counts for the dashboard.

**What is known before writing.**

1. EXP-052, 186 nights from June to December 2026: MAE 26.6 EUR/MWh, `C_all` 31.4. This is the period the inputs were chosen on.
2. EXP-053, 128 nights from January to June 2026: 17.1 against 19.4, and 25.3 for Chronos-Bolt. The gain over `C_all` is 12%, and nearly the same on each of the three days.
3. The gain differs per month, from 4% in August to 23% in October (January, with 3 nights, left out). In every 90-night window of those 314 nights it is 12% to 18%.
4. Above 300 EUR/MWh every arm is far too low, this one by about 100 EUR/MWh in EXP-052 and 170 in EXP-053.
5. The live step was run once on 2026-12-30 as a trial, on that night's inputs. It took 15 seconds and 1.1 GB on sadalsuud. The forecast was not saved, and its error is unknown. For three past nights the step's input tables equal those of EXP-052 and EXP-053 exactly.

**Question.** Does the arm predict prices better than `C_all` and than Chronos-Bolt, live?

**Position (provisional).** Yes to both. Against `C_all` the gain is 8% to 15%.

**Definitions.** `t0`, `τ`, block, context (56 days), pooled MAE and the test (`diebold_mariano` per vintage, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's.

- **`WM` (PRIMARY)**: EXP-052's arm of that name. `amazon/chronos-2` at revision `29ec3766d36d6f73f0696f85560a422f50e8498c`, with `C_all`'s inputs and 13 added series, as known at `τ`:
  - eight regional means of wind, sun and temperature, past and future (`MEANS` in `scripts/exp052_factorial.py`);
  - five market series, past only: the German day-ahead price, and ENTSO-E's forecasts of load and wind power for the Netherlands and Germany (`M_SERIES` there).
- **`B`**, **`C`** and **`C_all`**: the live forecasts of the same night, from EXP-047's archive. **`T_all`**: idem, from EXP-051's.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The offline gain does not hold live.** **Signal:** `WM`'s pooled MAE is not below `C_all`'s.
2. **First day only.** **Signal:** `WM`'s MAE is below `C_all`'s on h1_24 and not on at least one of h25_48 and h49_72.
3. **Sharper but overconfident.** **Signal:** the guardrail fails while G1 passes.

**Method.**

- **A nightly step** after EXP-051's (`ml/shadow/update_wm.py`), with its own time limit and its own alarm. A failure costs only this arm's night. It reads `C_all`'s inputs from that night's `<t0>Z.inputs.enc` and builds the added series with the code of EXP-052. It writes two files per `t0`, once, to `ml/shadow/exp054_live/`: readable forecasts, and the added series encrypted. The step has its own review and the engineer's go.
- **Fixed.** Model revision, package version, inputs and context length do not change. A change is a new arm.
- **Gaps.** A regional mean is empty where one of its points is, and the model then forecasts without it. Such a night counts. A dead feed is reported, not replaced.
- **Vintage.** One unique `t0` that qualifies for EXP-047 Stage 2, with a finite `WM` forecast of 72 hours made before `t0`, from the inputs file `C_all` has. Count: `count_exp054` in `scripts/vintage_counts.py`.
- **Read once**, at the first 90 qualifying vintages. EXP-047's and EXP-051's reads come first, on partly the same nights, and change nothing here. No interim read of price error decides anything.
- **G1, accuracy.** `WM`'s pooled MAE is at least 5% below `B`'s, and the test passes against `B`.
- **G2, every day.** For each block, `WM`'s MAE is at most 2% above `B`'s, and at most 2% above `C_all`'s.
- **G3, the added inputs.** `WM`'s pooled MAE is at least 5% below `C_all`'s, and the test passes against `C_all`. The margin is there because `WM` depends on more feeds.
- **Guardrail for the dashboard.** The CQR band's coverage is at most 0.02 worse than `B`'s on either side, over vintages with at least 3 calibration days in both arms.
- **If a test fails while the MAE is lower**, that question is inconclusive, not refuted. With 90 vintages the gain over `C_all` that shows with 80% power is about 9% to 10%, computed from the 314 offline nights. If the test passes and the gain is under 5%, the arm is better but by too little. In both cases the gate counts as not passed.
- **Reported, not gated.** All arms, `T_all` included, per block and per month: MAE, bias, quantile score, and coverage per side before and after CQR. Hours above 300 EUR/MWh, nights with a gap in a regional mean, and holidays apart.

**Limits, known in advance.** The live read covers winter and early spring, so it says nothing about summer. The gain over `C_all` belongs to weather and market data together; EXP-052 puts most of it on the weather.

**Outcome.**

- G1, G2, G3 and the guardrail pass: `WM` is the candidate for the dashboard, the engineer's call, in a new ADR. If EXP-051 made `T_all` a candidate too, both are described on their shared nights for that decision, without a gate, and Chronos-3 with `WM`'s inputs becomes a new entry.
- G1, G2 and the guardrail pass, G3 fails: a simpler arm stays the candidate, if EXP-047 or EXP-051 made it one. If neither did, `WM` is the candidate, because it beats what the dashboard shows.
- G1, G2 or the guardrail fails: `WM` is no candidate. The arm goes on as a record.

**Cost.** One more nightly step of about 15 seconds, and two small files a night, about 170 kB together.

---

## EXP-056 — Chronos-3 with regional weather and market data predicts prices better than Chronos-Bolt and `C_all`, live

**Drafted 2026-12-31, before the arm made any live forecast.** A live arm beside those of EXP-047, EXP-050, EXP-051 and EXP-054. The dashboard does not change under this entry, and the other arms, their archives and their reads stay as they are.

**Why.** Chronos-3 with `WM`'s inputs had the lowest error of all arms offline (EXP-055). Only a live read counts for the dashboard.

**What is known before writing.**

1. EXP-055, 208 nights from January to August 2026: `T_WM` has MAE 17.4 EUR/MWh over three days, `WM` 18.3, `T_all` 20.0, `C_all` 21.3.
2. EXP-055, 106 nights from August to December: 30.9, 31.3, 35.7 and 36.7.
3. Over all 314 nights the gain over `WM` is 3.2%. In windows of 90 nights it is between -1.1% and 7.2%. Against Chronos-Bolt, on the 234 nights that have both, it is 35%, and between 27% and 38% per window (`scripts/exp056_power.py`).
4. With 90 nights a gain over `WM` of about 6% shows with 80% power. The expected gain is smaller, so a test against `WM` would probably be inconclusive. That is why no gate needs one.
5. Above 300 EUR/MWh in autumn, `T_WM` is off by 96 EUR/MWh on average, about as much as `WM`.

**Question.** Does the arm predict prices better than Chronos-Bolt and than `C_all`, live? And is it at least as good as `WM`?

**Position (provisional).** Yes to all. Against `WM` the gain is 0% to 6%.

**Definitions.** `t0`, `τ`, block, context (56 days), pooled MAE and the test (`diebold_mariano` per vintage, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's.

- **`T_WM` (PRIMARY)**: EXP-055's arm of that name. `amazon/chronos-3-small` at revision `970fce788f2d59b637d65c748afc6e6ee580a14c`, `chronos-forecasting` 3.0.0, with exactly `WM`'s inputs of that night.
- **`B`**, **`C_all`**, **`T_all`** and **`WM`**: the live forecasts of the same night, from the archives of EXP-047, EXP-051 and EXP-054.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The newer model adds nothing live.** **Signal:** `T_WM`'s pooled MAE is not below `WM`'s.
2. **First day only.** **Signal:** `T_WM`'s MAE is below `C_all`'s on h1_24 and not on at least one of h25_48 and h49_72.
3. **Sharper but overconfident.** **Signal:** the guardrail fails while G1 passes.

**Method.**

- **A nightly step** after EXP-054's, in EXP-051's environment, with its own time limit and its own alarm. A failure costs only this arm's night. It reads that night's inputs from the files EXP-047 and EXP-054 archived and never builds them again, so they are `WM`'s by construction. It writes one readable forecast file per `t0`, once, to `ml/shadow/exp056_live/`. The step has its own review and the engineer's go.
- **Time limit.** The new step gets 5 minutes. To make room, the limit of the Chronos-Bolt step goes from 15 to 8 minutes. That step took 10 seconds on 2026-12-31.
- **Check before the first night.** For three past nights the step's forecast equals EXP-055's within 0.01 EUR/MWh.
- **Fixed.** Model revision, package version, inputs and context length do not change. A change is a new arm.
- **Vintage.** One unique `t0` that qualifies for EXP-054, with a finite `T_WM` forecast of 72 hours made before `t0`, from the inputs files `WM` has.
- **Read once**, at the first 90 qualifying vintages. The reads of EXP-047, EXP-051 and EXP-054 come first, on partly the same nights, and change nothing here. No interim read of price error decides anything.
- **G1, accuracy.** `T_WM`'s pooled MAE is at least 5% below `B`'s, and the test passes against `B`.
- **G2, every day.** For each block, `T_WM`'s MAE is at most 2% above `B`'s, and at most 2% above `C_all`'s.
- **G3, the inputs and the model together.** `T_WM`'s pooled MAE is at least 5% below `C_all`'s, and the test passes against `C_all`.
- **G4, against `WM`.** `T_WM`'s pooled MAE is below `WM`'s. No test is asked: both arms cost the same to run, and EXP-055 is the evidence that the difference is real.
- **Guardrail for the dashboard.** The CQR band's coverage is at most 0.02 worse than `B`'s on either side, over vintages with at least 3 calibration days in both arms.
- **If a test fails while the MAE is lower**, that question is inconclusive, not refuted, and the gate counts as not passed.
- **Reported, not gated.** The test and the 95% interval against `WM` and `T_all`. All arms per block and per month: MAE, bias, quantile score, and coverage per side before and after CQR. Hours above 300 EUR/MWh, nights with a gap in a regional mean, and holidays apart.

**Limits, known in advance.** The live read covers winter and spring, and says nothing about summer. A lower MAE than `WM`'s in 90 nights can be chance.

**Outcome.**

- G1 to G4 and the guardrail pass: `T_WM` is the candidate for the dashboard, ahead of `WM`, the engineer's call, in a new ADR.
- Only G4 fails: `WM` stays the candidate if EXP-054 made it one. If it didn't, `T_WM` is.
- G1, G2, G3 or the guardrail fails: `T_WM` is no candidate. The arm goes on as a record.

**Cost.** One more nightly step, about 10 seconds, and one file of about 9 kB a night.
