# Experiment Results

**Generated file — do not edit.** Rendered from `experiments/registry.jsonl` and the `summary.json` artifacts it references, by `scripts/render_results.py`. Regenerate after appending to the registry; `--check` fails if this file is stale. The summary table and per-experiment sections (every metric, caveat, artifact, commit) are in `experiment-results-detail.md`: grep it by id rather than reading it whole.

Registry state: **49 entries**, rendered at `daa0a1e`. Integrity of the underlying record is verified separately by `scripts/audit_registry.py` (schema, id order, artifact existence, number traceability, and sha256 proof that no pre-committed Method was edited after its result landed).

Decision values: `kept` (evidence stands / in production) · `parked` (works, not adopted, revisit) · `rejected` (does not work) · `rolled_back` · `superseded`.

## Decision state — read this before proposing new work

Derived from each entry's `decision` field, so it cannot drift from the record.

> **augur#29 verdict, 2026-11-06:** every effect size from before 2026-09-06 is measured against a reference that doesn't beat the seasonal-naive floor. Entry: `docs/archive/hypothesis-log-resolved.md` [2026-09-06].

### Closed — refuted, do not re-run as-is

Per ADR-007 a refuted position is **not** re-run with a looser Method. Re-opening one of these needs a *new* entry with a new Position and a mechanism that says why the earlier test could not have seen the effect — the way EXP-020 narrowed EXP-018, and EXP-028 narrowed EXP-020.

| id | what is closed | why |
|---|---|---|
| EXP-008 | River ARF retirement decision | Three independent failure modes confirmed in postmortem: (1) trees can't extrapolate to negative prices, (2) lower-band clamp at 0 in update.py:337 makes uncertainty channel also blind, (3) regime… |
| EXP-019 | Stationary reparameterisation (anchor + spreads) | Hypothesis refuted |
| EXP-020 | Market fundamentals (residual load, TTF gas, holiday) | Position refuted on both bases |
| EXP-024 | Lag richness refuted | Position REFUTED: adding raw lags does not recover the FM's context advantage, it costs. lean (15 feat) QS 9.51; lean_lag24 (33) +1.6% worse; lean_lag168 (37) +2.5% worse (DM p=1.0000, decisively the… |
| EXP-025 | Band transplant refuted — but production CQR already reaches most of the foundation model's calibration, and a weighted blend beats the FM alone | Position REFUTED |
| EXP-027 | Fine-tuning destroys the calibration prior — and point skill too | Position REFUTED, Alternative 2 confirmed decisively, and the mechanism half was right for the wrong overall outcome |
| EXP-029 | Residual pre-screen | The Position's NUMBER was confirmed (OOS R^2 = -2.00, far below the 0.05 bar; the correction makes MAE 79% worse) but the INFERENCE it existed to support was wrong, and that is the finding |
| EXP-044 | Weather-chosen neighbour days rank cheap hours 27% worse than the shipped rule's five most recent (k6 5.69 vs 4.47, every block, DM p 0.96), on honest known-at-t0 forecasts and on overwritten ones alike | G1 and G2 fail: A_known is worse than R in every block and DM p is 0.96. A_overwritten fails the same way (p 0.97), so Alternative 1 fires, inert as a similarity key too, a fifth independent negative… |
| EXP-057 | Plant outages as known the evening before don't lower the price error | G1 and G3 fail, G2 passes; alternative 1 fires (the price history already says it), 2, 3 and 4 do not |
| EXP-004 | ENTSO-E contamination rollback (Energy Zero consumer-price leak) | Model rolled back to pre-contamination checkpoint bbaa2c8 (4119 samples) |

### Open — works, not adopted. **These are the live decisions.**

The registry records *what was found*; the **revisit trigger and review-by date live in `docs/hypothesis-log.md`**, which is the file to check for what each of these is actually waiting on.

| id | finding | why it did not ship |
|---|---|---|
| EXP-006 | Long-history mini-warmup leakage probe (ADR-005 Phase A paused) | Calibrated noise improved rather than degraded the model (noisy beat clean by ~1.7 EUR/MWh) |
| EXP-007 | Phase 1 A/B | Direction is positive across MAE/MAPE/RMSE but the 1.28 EUR/MWh MAE delta is below the >=2 EUR/MWh decision gate |
| EXP-011 | LightGBM-Quantile shadow 14-day promotion decision (M4) | Criterion (a) failed (ratio 1.61, threshold <=0.75) and (b) failed both guards (mean cov 0.696, 3 days <0.60); (c) crushed it (0.450). n_low=69 >= 50 rules out Path C (extend window) - failure isn't… |
| EXP-015 | Per-side CQR on raw quantiles (offline replay) | Pre-committed Stage-1 verdict IMPLEMENT=False: lower-side 0.826 < 0.86 bar despite +0.048 over incumbent on same rows and Winkler within guardrail |
| EXP-016 | Per-side ACI (offline replay) | Pre-committed verdict IMPLEMENT=False: lower 0.852 in the Alternative-1 near-miss zone AND Winkler guardrail tripped (+12%, Alternative 3) |
| EXP-022 | Context ladder | Diagnostic, nothing to adopt |
| EXP-023 | Window-length sweep | All four pre-committed gates PASS at 112 days: DM p<0.0001, QS 3.0% better than 56d, coverage better on both sides (lower 0.857->0.877, upper 0.761->0.776), Winkler better (173.2->169.4) |
| EXP-028 | Covariates DO help a covariate-capable foundation model | The Position's skill claim is CONFIRMED and the exogenous question genuinely re-opens with model class. chronos-2 with the seven known-future covariates scores QS 7.30 vs 7.96 univariate — 8.3%… |
| EXP-032 | EXP-023a Stage A | The advantage does NOT reproduce |
| EXP-035 | Every stored arm re-scored against a seasonal-naive floor | PARKED, matching EXP-022's treatment of a mechanism diagnostic: this changes no production path and authorises no swap |
| EXP-043 | Seven day-type matches instead of five (N7_dt) passes all three pre-committed gates against the shipped profile rule, but only on the 122 blocks the four-arm population leaves; on the 270 blocks where R and N7_dt alone are defined its edge is 0.09 EUR/MWh (p 0.42) | The pre-committed verdict is a pass: N7_dt beats R in every block on Stage B (pooled k6 8.73 vs 10.17, DM p 0.046, MAE ratio 0.95), so under the Method it is a candidate and adoption is the… |
| EXP-049 | Shifting the profile rule to the last known price, fading over a day, cuts first-day MAE by 22% (54.7 to 42.9) but ranks its cheap hours slightly worse (k6 6.32 vs 6.12), so it is parked | G1 and G2 pass, G3 fails on h1_24 only, so Alternative 4 fires (better line, worse choice) |

### Standing evidence — `kept`

| id | finding |
|---|---|
| EXP-002 | Re-warmup after ENTSO-E historical backfill |
| EXP-003 | Extend forecast horizon 48h -> 72h |
| EXP-005 | Variance-preserving recursion + frozen-metrics fix |
| EXP-009 | LightGBM-Quantile beats River ARF on April 2026 next-hour MAE (shadow milestone 2) |
| EXP-010 | Split-conformal correction fixes LightGBM band under-coverage (shadow milestone 2.5) |
| EXP-012 | Metric-redesign validation on M4 window (no retraining) |
| EXP-013 | EXP-012 corrections following code-review battery (no new experiment) |
| EXP-014 | LightGBM-Quantile promoted to production (redesigned-criterion pass) |
| EXP-018 | Stage-0 per-feature-group ablation |
| EXP-021 | Zero-shot foundation model (Chronos-Bolt) beats the tuned LightGBM incumbent by 20% quantile score with no features at all — model class confirmed as the live lever |
| EXP-026 | Model-size ladder |
| EXP-030 | EXP-026 part (b) completed by proxy |
| EXP-031 | Documentation-integrity audit of EXP-021..030 |
| EXP-033 | EXP-021a Stage 2 latency gate discharged on the real host |
| EXP-036 | The skill floor was too weak |
| EXP-037 | The product lens does not rescue the incumbent |
| EXP-038 | Chronos-Bolt's zero-shot win reproduces on 60 fresh vintages |
| EXP-039 | Chronos-Bolt is feasible on sadalsuud |
| EXP-041 | Chronos-Bolt beats the profile rule on point error on 14 live vintages, but its upper band covers 10 points worse and it ranks cheap hours worse beyond 24h |
| EXP-042 | EXP-021a Stage 1 passes on 14 clean vintages |
| EXP-047 | Stage 1 |
| EXP-050 | Offline replay |
| EXP-051 | Offline replay |
| EXP-052 | Factorial screening of extra inputs for Chronos-2 |
| EXP-053 | Confirmed on 128 spring nights |
| EXP-055 | Chronos-3-small with regional weather and market data has 5% lower three-day MAE than Chronos-2 with the same inputs on 208 nights (17.4 vs 18.3), but only 1% lower in the expensive autumn |
| EXP-001 | Initial ARF warmup baseline (pre-backfill) |
