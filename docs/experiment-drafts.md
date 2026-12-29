# Experiment drafts

Pre-commitments written but not yet pinned. `scripts/audit_registry.py` does not read this file. Once the engineer approves (edits allowed until then), move a section to `docs/experiment-backlog.md` unedited with `scripts/move_backlog_section.py <id> --to backlog`, and pin it in `PRECOMMIT_REV_BY_ID` in the following commit. Only then is it pre-committed.

**Review record.** Drafted 2026-12-12. Reviewed that day by a doc-accuracy pass and two adversarial rounds (Claude subagents), then by Codex, Fable and Vibe. The third review moved EXP-045's primary arm to the rank blend, put EXP-046's weather at production's information time, and nested EXP-046's attribution control.

EXP-049 was drafted and approved by the engineer on 2026-12-27, without an outside review of its Method. EXP-047 was drafted that day and reviewed by a Claude subagent and by Mistral Vibe (`outside-run review`), whose findings are worked in; the engineer gave the go on 2026-12-27.

EXP-051 was drafted on 2026-12-29 and is waiting for the engineer's approval. It has had no outside review.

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
