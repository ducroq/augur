# Experiment drafts

Pre-commitments written but not yet pinned. `scripts/audit_registry.py` does not read this file. Once the engineer approves (edits allowed until then), move a section to `docs/experiment-backlog.md` unedited with `scripts/move_backlog_section.py <id> --to backlog`, and pin it in `PRECOMMIT_REV_BY_ID` in the following commit. Only then is it pre-committed.

**Review record.** Drafted 2026-12-12. Reviewed that day by a doc-accuracy pass and two adversarial rounds (Claude subagents), then by Codex, Fable and Vibe. The third review moved EXP-045's primary arm to the rank blend, put EXP-046's weather at production's information time, and nested EXP-046's attribution control.

EXP-049 was drafted and approved by the engineer on 2026-12-27, without an outside review of its Method. EXP-047 was drafted that day and reviewed by a Claude subagent and by Mistral Vibe (`outside-run review`), whose findings are worked in; the engineer gave the go on 2026-12-27.

EXP-051 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-050 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-052 and EXP-053 were drafted on 2026-12-30 and approved by the engineer that day, without an outside review of their Methods. An earlier draft of EXP-052 that day tested regional weather only; the engineer asked for the other EDH inputs, more nights and a designed experiment.

EXP-054 was drafted on 2026-12-30, after the engineer's go to draft it and build its step. Not approved yet.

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
