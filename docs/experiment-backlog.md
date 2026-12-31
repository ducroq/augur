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
| EXP-055 Chronos-3 with regional weather and market data, offline | about 20 min, CPU | situla | This file. Pinned, not run yet |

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

## EXP-055 — Chronos-3-small predicts prices better than Chronos-2 when both get regional weather and market data

**Drafted 2026-12-31, before Chronos-3 was run on these inputs.** Offline, read once. The dashboard and the live arms do not change under this entry.

**Why.** `WM`, which is Chronos-2 with regional weather and market data, is the best model in our records. Chronos-3 was a little better than Chronos-2 on the smaller set of inputs. This entry tests whether the newer model and the larger set of inputs add up.

**What is known before writing.**

1. EXP-053, 128 nights from January to June 2026: `WM` has MAE 17.1 EUR/MWh over three days, `C_all` 19.4. EXP-052, 186 nights from June to December: 26.6 against 31.4. The inputs of `WM` were chosen on those 186 nights.
2. EXP-051's replay, 83 vintages from 2026-08-25 to 2026-12-08: `T_all`, which is Chronos-3 with `C_all`'s inputs, has MAE 37.4 and `C_all` 38.9. That is 4% lower, 5% on days 1 and 2 and 1% on day 3. The test passes at lag 14 and not at lag 5.
3. Chronos-3 has made no forecast for the 208 nights before 2026-08-25, except for harness checks on every fourth night from 2026-06-06 to 2026-08-21, which reported no error against prices.
4. A run on random numbers in the shape of `WM`'s inputs (2026-12-31) gave finite forecasts, also with gaps and with one series fully empty. The series that are known for the past only do change the forecast.
5. The model card gives a training cutoff of 2025-01-15, before the first night.

**Question.** With `WM`'s inputs, does Chronos-3-small predict prices better than Chronos-2?

**Position (provisional).** Yes, by 2% to 6%, and least on the third day.

**Definitions.** `t0`, `τ`, context (56 days), pooled MAE and the test (`diebold_mariano` per night, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. Prices and scoring are EXP-052's.

- **`T_WM` (PRIMARY)**: `amazon/chronos-3-small` at revision `970fce788f2d59b637d65c748afc6e6ee580a14c`, `chronos-forecasting` 3.0.0, with EXP-051's settings and exactly `WM`'s inputs, built by the code of EXP-052.
- **`T_all`**: the same model with `C_all`'s inputs.
- **`WM`** and **`C_all`**: the stored forecasts of EXP-052 and EXP-053.
- **New nights**: `t0` 2026-01-29 to 2026-08-24, 208 nights. The gates use these.
- **Autumn nights**: `t0` 2026-08-25 to 2026-12-08, 106 nights. Chronos-3's lower error there is the reason for this entry, so they are reported apart. They decide only G3.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The newer model adds nothing once the inputs are good.** **Signal:** on the new nights, `T_WM`'s pooled MAE is not below `WM`'s.
2. **Chronos-3 uses the added inputs less well.** **Signal:** on the new nights, the ratio of `T_WM`'s MAE to `T_all`'s is higher than the ratio of `WM`'s to `C_all`'s.
3. **First day only.** **Signal:** on the new nights, `T_WM`'s MAE is below `WM`'s on h1_24 and not on at least one of h25_48 and h49_72.

**Method.**

- **Harness check, before anything is scored.** `T_all` on every fifth autumn night (22) is forecast again and agrees with EXP-051's stored forecasts within 0.01 EUR/MWh. On five nights `T_WM` is finite, and two runs agree within 0.01.
- **One run, read once**: `T_WM` on all 314 nights, `T_all` on the 208 new ones.
- **G1, accuracy.** On the new nights, `T_WM`'s pooled MAE is below `WM`'s, and the test passes.
- **G2, every day.** On the new nights, `T_WM`'s MAE is at most 2% above `WM`'s on each day ahead.
- **G3, high prices.** On the autumn nights, `T_WM`'s pooled MAE is at most 2% above `WM`'s. Prices were highest there, and the new nights say little about such a period.
- **If the test fails while the MAE is lower**, the result is inconclusive, not refuted. The smallest gain that 208 nights show with 80% power is about 3% to 5%, scaled from EXP-051's replay on the assumption that the relative spread is the same. A gain within the Position can therefore stay inconclusive.
- **Reported, not gated.** All four arms, per period, month and day ahead: MAE, bias, quantile score and band coverage per side. Hours above 300 EUR/MWh apart. The new nights without the 17 for which EXP-053's weather table holds a wrong location.

**Limits, known in advance.**

- `WM`'s inputs were chosen with Chronos-2, partly on the 80 summer nights among the new ones. That favours `WM`, so a gain for `T_WM` is not flattered by it.
- All arms use the weather table of 2026-12-12, which has the location error above. The comparison stays fair because both models get the same values.

**Outcome.**

- **G1, G2 and G3 pass, or G1 is inconclusive with G2 and G3 passed:** `T_WM` gets a live arm, in a new entry with its own gates against `WM` and Chronos-Bolt, review and go. Only a live read counts for the dashboard.
- **Alternative 1 fires, or G2 or G3 fails:** no live arm. `WM` stays the best model in our records.
- A live arm needs a time limit within the 90 minutes that `wait_for_edh.sh` reserves, of which 30 seconds are left. Another step's limit then has to be shortened, which the new entry settles.

**Cost.** 554 forecasts with the harness check, about 20 minutes on situla's CPU at EXP-051's speed. No new data and no change to the nightly job.
