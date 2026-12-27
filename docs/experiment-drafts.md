# Experiment drafts

Pre-commitments written but not yet pinned. `scripts/audit_registry.py` does not read this file. Once the engineer approves (edits allowed until then), move a section to `docs/experiment-backlog.md` unedited with `scripts/move_backlog_section.py <id> --to backlog`, and pin it in `PRECOMMIT_REV_BY_ID` in the following commit. Only then is it pre-committed.

**Review record.** Drafted 2026-12-12. Reviewed that day by a doc-accuracy pass and two adversarial rounds (Claude subagents), then by Codex, Fable and Vibe. The third review moved EXP-045's primary arm to the rank blend, put EXP-046's weather at production's information time, and nested EXP-046's attribution control.

EXP-049 was drafted 2026-12-27 and has had no review yet.

---

## EXP-049 — Shifting the profile rule to the last known price, fading over a day, lowers the first day's price error without ranking cheap hours worse

**Drafted 2026-12-27, after a discovery read on t0 2025-12-08..2026-08-21 and before any shifted arm was scored on a later t0.** Offline, no production path touched.

**Why.** The dashboard shows the profile rule (ADR-009), a mean over five earlier days. It ignores how far the latest known prices sit from that mean. The engineer proposed shifting the curve to the current price (2026-12-27).

**What is known before writing, so this is part-blind.**

1. The discovery read (`scripts/exp049_discovery.py`, about 250 vintages per block). MAE and k6 regret in EUR/MWh, h1_24 / h25_48 / h49_72:

   | Arm | MAE | k6 regret |
   |---|---|---|
   | `R`, the shipped rule | 24.20 / 25.36 / 25.90 | 2.24 / 2.53 / 2.64 |
   | constant shift, last hour's miss, weight 1 | 23.25 / 29.58 / 30.49 | as `R` |
   | constant shift, last hour's miss, weight 0.5 | 21.92 / 26.18 / 26.90 | as `R` |
   | constant shift, last day's mean miss, weight 0.5 | 23.90 / 26.94 / 27.49 | as `R` |
   | last hour's miss, fading, τ = 12 h | 21.86 / 25.27 / 25.88 | 2.00 / 2.41 / 2.67 |
   | last hour's miss, fading, τ = 24 h | 21.76 / 25.33 / 25.81 | 2.05 / 2.38 / 2.60 |

   The primary arm was chosen from 11 shifted arms on this window, after a first look at 13 constant shifts there with a `t0` one to two hours later. Its 10% gain on h1_24 is therefore likely flattered.
2. EXP-043 read `R` on the confirmation window: MAE about 65 and pooled k6 10.17 on its 122 blocks. Errors there are more than twice the discovery window's.
3. EXP-043's `SL5` took its level from the rule's own source days, so it did not test this.
4. A count without scoring, on the confirmation window: 106 vintages, 96 / 96 / 97 complete blocks, of which 89 / 87 / 87 have the shift defined.

**Question.** Does the fading shift lower the first day's price error on data it was not chosen on?

**Position (provisional).** Yes on h1_24, by less than the discovery read's 10%. It changes h25_48 and h49_72 by less than 2%, and its effect on cheap-hour regret stays under EXP-037's 1.0 EUR/MWh materiality bar.

**Definitions, fixed here.**

- **`t0`**: 23:00 Europe/Amsterdam on each day, the last hour of the last day with published prices. This is production's usual anchor.
- **`R`**: `ml.shadow.update_profile.predict_hour` as shipped on 2026-12-27, holidays and weekend pool built as `update_profile` builds them.
- **`δ(t0)`**: `price(t0) − R(t0)`, with that `R` anchored at `t0 − 24h`. It is the rule's miss on the last known hour, and reads no price after `t0`.
- **`S24` (PRIMARY)**: `R(t0 + h) + δ(t0) · exp(−h / 24)` for h = 1..72. Where `δ` is undefined (missing or non-ENTSO-E price), `S24 = R`, as it would be when deployed.
- **`S12`**, **`C50`** (reported only): the same with `exp(−h / 12)`, and with a constant factor 0.5.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **Chosen by luck.** **Signal:** G1 fails. The shift is not adopted, and the discovery gain is recorded as not reproduced.
2. **Only the first night.** **Signal:** `S24`'s MAE is below `R`'s over h1–6 and not below it over h7–24. Then the gain sits in hours few users act on.
3. **Regime-dependent.** **Signal:** G1 passes, and `S24`'s h1_24 MAE is above `R`'s in two or more of the window's calendar months, counting months with at least 10 scored vintages.
4. **Better line, worse choice.** **Signal:** G1 passes and G3 fails.

**Method.**

- **Data.** `~/lab/augur/data/training_history_2026-12-12.parquet` (sha256 `45e7292d91cd923ce4a61ca1457c5f7b6950d7b17f2058de61a23d0d7d3fb4de`, verified by the runner), read with `load_price_history` (ENTSO-E hours only).
- **Population.** `t0` daily from 2026-08-25 to 2026-12-08. Every block in which `R` and the realised price are defined in all 24 hours. Blocks with `δ` undefined stay in. The last discovery target hour is before the first `t0` here. No parameter is fitted, and the window is read once.
- **Harness check, before any gate is computed.** The runner reproduces the discovery table's `R` and `S24` rows on the discovery window to two decimals, and `S24` equals `R` in every hour where `δ` is undefined. Any mismatch stops the experiment.
- **Minimum data.** Fewer than 60 h1_24 blocks: the verdict is **insufficient data**.
- **G1, price line.** On h1_24, `S24`'s mean MAE is at least 3% below `R`'s, and `diebold_mariano` on per-block MAE (`loss_a` = `S24`, `loss_b` = `R`) gives one-sided p < 0.05 both at `hac_lags = 5` and at `hac_lags = 14`.
- **G2, later days.** On h25_48 and on h49_72, `S24`'s mean MAE is at most 1.02 times `R`'s.
- **G3, cheap hours.** `S24`'s mean k6 regret (`score_block`) is at or below `R`'s on h1_24 and pooled over the three blocks.
- **Reported, not gated.** `S12` and `C50`; MAE over h1–6, h7–12 and h13–24; k3, hit rate and Spearman per block; results per month; the same tables on only the blocks with `δ` defined.
- **Outcome.** Diagnostic only; it swaps nothing.
  - G1–G3 pass: `S24` is a candidate for the dashboard. Adoption is the engineer's call and amends ADR-009. It needs its bands recomputed from its own errors and its own arm in `regret.py`, so that the scored forecast stays the shown one.
  - G1 and G2 pass, G3 fails: parked. The line improves and the advice worsens.
  - G1 fails or G2 fails: rejected.

**Limit on what a pass is worth.** The forecast appears around 05:00, and h1_24 is the next calendar day. Day-ahead prices for that day are published early in the afternoon, and the dashboard loads them live. The gain therefore serves the morning and early afternoon.

**Cost.** Minutes, CPU, situla. The runner (`scripts/exp049_*.py`) is written, reviewed and committed before the read, and its docstring states this pre-commitment.
