# Experiment drafts

Pre-commitments written but not yet pinned. `scripts/audit_registry.py` does not read this file. Once the engineer approves (edits allowed until then), move a section to `docs/experiment-backlog.md` unedited with `scripts/move_backlog_section.py <id> --to backlog`, and pin it in `PRECOMMIT_REV_BY_ID` in the following commit. Only then is it pre-committed.

**Review record.** Drafted 2026-12-12. Reviewed that day by a doc-accuracy pass and two adversarial rounds (Claude subagents), then by Codex, Fable and Vibe. The third review moved EXP-045's primary arm to the rank blend, put EXP-046's weather at production's information time, and nested EXP-046's attribution control.

EXP-049 was drafted and approved by the engineer on 2026-12-27, without an outside review of its Method. EXP-047 was drafted that day and reviewed by a Claude subagent and by Mistral Vibe (`outside-run review`), whose findings are worked in; the engineer gave the go on 2026-12-27.

EXP-051 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-050 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-052 and EXP-053 were drafted on 2026-12-30 and approved by the engineer that day, without an outside review of their Methods. An earlier draft of EXP-052 that day tested regional weather only; the engineer asked for the other EDH inputs, more nights and a designed experiment.

EXP-054 was drafted on 2026-12-30, and approved by the engineer that day. Its Method was reviewed by a fresh Claude subagent, whose findings are worked in.

EXP-055 was drafted on 2026-12-31 and approved by the engineer that day, without an outside review of its Method.

EXP-056 was drafted on 2026-12-31 and waits for the engineer's approval. Its Method has had no outside review.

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
