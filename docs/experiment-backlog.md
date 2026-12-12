# Experiment Backlog

Designed-but-not-run experiments, each written as a **pre-commitment under ADR-007**: Position, Alternatives with falsification signals, Method with gates fixed *before* the data is seen, and cost.

**The rule: a Method is never edited after its data is seen.** If a Method needs changing before its run, that is a new dated entry or a dated addendum, never an edit. Pre-commitment is evidenced by the section's pin in `PRECOMMIT_REV_BY_ID` (`scripts/audit_registry.py`; check 5 verifies each pinned section by sha256), or by copying the entry into `docs/hypothesis-log.md` `## Open` before the run. Provisional ids are indicative; take the next free id from the registry at run time. Neighbours, the promotion rule and its 2026-08-30 amendment → `docs/archive/experiment-backlog-preamble-2026-12-12.md`.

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
| EXP-045 LightGBM ordering blended with the profile | minutes | CPU, situla | Here. Draft 2026-12-12, not yet pinned |
| EXP-046 hourly wind and sun correction of the profile | minutes | CPU, situla | Here. Draft 2026-12-12, not yet pinned |
| Candidates: gas-parity threshold; fixed clock-window regret floor | minutes | CPU, situla | **Not pre-committed.** Ideas only, in augur#43 |

---

## EXP-045 — Adding LightGBM's ordering of a block to the profile rule's ranks cheap hours better than the profile rule alone

**Added 2026-12-12 under research programme R1 (`docs/research-programme-r1.md`, B2), before any blended number existed.** Offline, no fresh vintages consumed, no production path touched. The id is fixed; check 5 keys on it.

**Why this replaces the planned amplitude diagnostic.** R1's B2 planned to rescale LightGBM's p50 within each block to the profile's spread and rank the result. That cannot change anything: `ml/shadow/regret.py:score_block` picks hours with `argsort` alone, so any positive rescale or shift of a block leaves its k3, k6, hit rate and Spearman unchanged. LightGBM's flat amplitude therefore hides no ranking: its logged regret already is its ranking. What remains open is whether its ordering carries information the profile's lacks.

**What is known before writing, so this is part-blind.** On the population below (`ml/shadow/regret_log.jsonl`, eval days 2026-09-10..2026-12-11, 76 complete vintages per block), the logged mean k6 regret is profile 6.57 / 8.49 / 8.61 and LightGBM 13.23 / 14.76 / 17.22 (h1_24 / h25_48 / h49_72). The R1 rule's 21-vintage read of 2026-12-12 (profile 6.6/10.8/7.4, LightGBM 14.9/21.9/25.3, FM 5.3/9.4/7.0 since 11-12) is a subset. No blend of the two has been computed, and no correlation between their per-block regrets.

**Question.** LightGBM ranks hours about twice as badly as the profile. Does adding its ordering to the profile's still improve the ranking, because the two err on different hours?

**Position (provisional).** No. LightGBM's errors are large enough that an equal-weight blend ranks worse than the profile alone in at least two blocks.

**Definitions, fixed here.**

- **`R`**: `ml.shadow.update_profile.predict_hour` as shipped on 2026-12-12, on the vintage's logged `t0_utc`, prices from the snapshot below, holidays and weekend pool built as `update_profile` builds them (`nl_holidays` for the years around `t0`, joined with the snapshot's own holiday dates).
- **`L`**: LightGBM's delivered `p50` for the vintage, rebuilt from every committed `ml/models/shadow/shadow_state.json` `calibration_history` with the loader of `scripts/replay_cqr_unwidened.py:load_history` (a later commit's row for the same `(timestamp_utc, eval_day)` replaces an earlier one).
- **`z(x)`**: within one 24-slot block, `(x − mean) / sd` with `ddof = 1`. A block where either `R` or `L` has `sd = 0` is undefined for `B` and dropped.
- **`B` (PRIMARY)**: `z(R) + z(L)`, equal weights, fixed here and never tuned.
- **`B_rank`** (reported only): each arm's within-block ranks from a stable sort (a tie goes to the earlier hour), averaged; `score_block` then breaks ties in the mean rank by the earlier hour.

**Alternatives (falsification signals).** Exactly one applies.

1. **Complementary errors.** **Signal:** G1 and G2 pass. Then LightGBM's ordering holds information the profile lacks: a blended arm is a candidate for its own entry, and LightGBM's p50 stays an EXP-048 member.
2. **Only some horizons.** **Signal:** G2 passes, and G1 passes in at least one block but not in all three. Then a blend limited to the passing blocks is a new entry, and LightGBM's p50 is an EXP-048 member for those blocks only.
3. **Nothing to add (the default).** **Signal:** neither 1 nor 2 fires. Then LightGBM adds nothing to the profile at equal weight, and EXP-048 leaves LightGBM's p50 out of its members (fixed here).

**Method (pre-committed 2026-12-12).**

- **Population.** The vintages logged in `ml/shadow/regret_log.jsonl` from 2026-09-10 to 2026-12-11, blocks the log records as complete only (a block logged `incomplete` that the rebuild fills is excluded and listed), blocks where `R`, `L` and `B` are defined in all 24 slots. Rebuilt rows join the log on `eval_day` = the logged `date`, the logged `t0_utc` and the block's horizon range (as `ml/shadow/regret.py:score_vintage` assigns it); a logged block that the rebuilt history cannot fill with 24 slots is listed and dropped. `y` is the `realized` field of the rebuilt `calibration_history`, the value the log scored. `R`'s source prices come from `~/lab/augur/data/training_history_2026-12-12.parquet` (sha256 `45e7292d…`, verified by the runner). Scoring with `score_block`. No parameter is fitted, so there is no split; the window is read once.
- **Harness check, before `B` is computed.** On every population block, `score_block(L, y)` reproduces the logged `lightgbm_regret_k6` to four decimals. The same check of `ml.shadow.evaluate_shadow.naive_profile_prediction`, with `R`'s holiday set, against `profile_regret_k6` matches on every block, and `R` equals `naive_profile_prediction` in every population slot (the window holds no holiday, so the fallback should never run). Any mismatch stops the run. If fixing the code does not remove it (for example, the snapshot's prices differ from those the log was scored on, which no longer exist), the entry is re-pinned with a new harness rule before any `B` is computed.
- **G1, product form.** In each block, `B`'s mean k6 regret is at or below `R`'s.
- **G2, evidence.** Paired `ml/shadow/metrics.py:diebold_mariano` with `loss_a` = `B`'s per-block k6 regret and `loss_b` = `R`'s, blocks pooled and ordered by `t0` then block, `hac_lags = 5`. Passes iff the mean difference is negative and one-sided p < 0.10.
- **Reported, not gated.** Every arm per block (k3, k6, hit rate, Spearman); `B_rank`; the correlation of `R`'s and `L`'s per-block k6 regret; the pooled advantage against EXP-037's 1.0 EUR/MWh materiality bar; the blocks the harness listed.
- **Outcome.** Diagnostic only; it never swaps anything. The alternative that applies decides, as written there.

**Cost.** Minutes, CPU, situla: one `git show` per committed state since 2026-05-29, the loader's start (193 commits on 2026-12-12). The runner (`scripts/exp045_*.py`) is written and committed before the read, and its docstring states this pre-commitment.

---

## EXP-046 — Correcting the profile rule hour by hour with forecast wind and sun ranks cheap hours better than the rule alone

**Added 2026-12-12 under research programme R1 (`docs/research-programme-r1.md`, Phase C), after EXP-044 Step 0's coverage and EXP-044's read, before any correction was computed.** Offline, no fresh vintages consumed, no production path touched. The id is fixed; check 5 keys on it.

**Why the term is hourly.** `score_block` depends only on the order of the 24 hours. A correction that moves a whole block by one amount, which is what "weather moves the level" means, cannot change k6 regret, whatever it does to MAE. EXP-044 lowered MAE while ranking worse, so MAE gains are not ranking gains, and the R1 note that proposed a level-only term is superseded here. The correction below varies by hour: a forecast sunnier than the rule's source days lowers the midday hours, and a wind front arriving mid-block lowers the hours after it.

**Source.** Hybrid structures that keep a statistical profile and correct it with exogenous drivers (`docs/epf-sota-review-2026-12.md`, Beran, Vogler & Weber 2021). The literature's form moves the level, which cannot change regret; the hourly form here is this entry's own extension. Beran finds residual load helps at D+1..D+3, which spans all 72 hours here. Residual load drives the Dutch price; its forecasts known at `t0` reach only 23 hours (ENTSO-E load and wind generation), while the weather forecasts reach 72 (EXP-044 Step 0), so the drivers here are weather.

**What is known before writing, so this is part-blind.** (1) EXP-044 on the same vintages: `R`'s pooled k6 4.47; choosing whole neighbour days by weather ranks worse (5.69, p 0.96), the same with overwritten weather (there the parquet's forward-filled columns; `H_overwritten` below uses the as-of builder's final values instead); those days had MAE 33.1 against `R`'s 37.1. (2) EXP-044 Step 0: `wind_speed_80m` and `solar_ghi` as known at `t0` cover at least 99% of vintages in every block; the as-of values differ from the overwritten ones by 0.31–0.45 sd for wind. (3) R1's B3 metric audit: per-block Spearman tracks k6 best. (4) The R1 rule's 21-vintage read (profile 6.6/10.8/7.4, LightGBM 14.9/21.9/25.3, FM 5.3/9.4/7.0 since 11-12). None of the arms below has been computed.

**Question.** Given the profile rule's prices for the 24 hours of a block, does moving each hour by how much its forecast wind and sun differ from the hours the rule averaged improve the order of the cheap hours?

**Position (provisional).** Yes: `H` has lower k6 regret than `R` in every block, the gain is largest in h1_24 where the weather forecast is best, and it survives as-of covariates.

**Caveat fixed in advance.** A source hour's driver value comes from a file issued up to about a day after that hour, a near-nowcast; a target hour's is a forecast 4 to 75 hours ahead. Each anomaly therefore sets a forecast against a nowcast. That is not leakage, but it is a bias per block, which the intercept absorbs and which `H_overwritten` does not carry.

**Definitions, fixed here.**

- **Prices.** Every price, for `R`'s sources and for `y`, comes from `ml.shadow.evaluate_shadow.load_price_history` on the snapshot below (ENTSO-E hours only).
- **Incumbent `R`**: `ml.shadow.update_profile.predict_hour` as shipped on 2026-12-12, on each daily 23:00 UTC `t0`, holidays and weekend pool built per vintage as `update_profile` builds them. Its sources for a target hour are the hours it averages, including the weekend-pool fallback (`scripts/exp043_calendar_shape_level.py:rule_sources` with `k = 5`).
- **Drivers**, for an hour `x` as known at a given `t0` (the as-of table, `ml/data/asof.py`, stamp availability):
  - wind power proxy `w(x) = (min(max(v − 3, 0), 9) / 9)³`, with `v` = `wind_speed_80m` in m/s (cut-in 3, rated 12, fixed here);
  - `g(x)` = `solar_ghi`.
- **Anomaly** of target hour `h` at `t0`: `Δw(h) = w(h) − mean of w over R's sources for h`, and the same for `g`, every value as known at `t0`. Any missing value makes the hour undefined.
- **Residual** of an earlier vintage `t0'` at hour `h`: `y(h) − R_t0'(h)`, where `R_t0'` and its sources are those of vintage `t0'` itself, built from prices at or before `t0'`.
- **Training rows.** For a scored `t0` and block, the vintages `t0'` run daily at 23:00 UTC with `t0 − 56 days < t0' ≤ t0 − 4 days`, so every training hour ends before `t0`. A row is one hour of that block in vintage `t0'` with `y`, `R_t0'`, `Δw` and `Δg` all defined, every driver value as known at `t0'`. A vintage counts iff all 24 of its rows in the block are defined, and only counted vintages contribute rows. Fewer than 28 counted vintages: the block is undefined at that `t0` for every arm that trains.
- **`H` (PRIMARY)**, per block separately: `sklearn.linear_model.Ridge(alpha=1.0, fit_intercept=True)` (intercept not penalised) of residual on `(Δw, Δg)`, each driver standardised with the training rows' mean and sd (`ddof = 1`). A driver with sd 0 makes the block undefined at that `t0`. `H(h) = R(h) + ` the fitted value, intercept included.
- **`H_w`, `H_g`** (reported only): `H` with `Δw` alone and with `Δg` alone.
- **`H_overwritten`**: `H` with every driver value, training and target, from the final values (`final_asof_stamp_2026-12-12.parquet`). It measures backtest optimism and is never a candidate.
- **`R_bias`**: `R(h)` plus the mean residual of the same training rows as `H` at the same Europe/Amsterdam hour of day, no weather: the control for a fixed shape error and a level drift in `R`. On the night clocks go back, a block's two hours with the same local hour both get that hour's mean. An hour of day with no training row makes the block undefined.
- **G1 and G2 for an arm `X`**: the tests below with `X` in place of `H`, on the same surviving blocks.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **Inert for ranking.** **Signal:** `H` and `H_overwritten` both fail G2. Then weather does not reorder the profile's hours in this form.
2. **A freshness artifact.** **Signal:** `H_overwritten` passes G1 and G2, and `H` fails G1 or G2. Then the gain is a backtest artifact.
3. **A shape bias, not weather.** **Signal:** `R_bias`'s pooled k6 regret is at or below `H`'s. Then the gain belongs to correcting `R`'s daily shape, and a weather claim is not shown.
4. **Level, not order.** **Signal:** `H` fails G2, and `H`'s pooled MAE (on G4's rows) is below both `R`'s and `R_bias`'s. Then weather improves the price level beyond what a level drift explains; the dashboard's price line could use that, in a separate entry with MAE as its criterion.
5. **Unstable coefficients.** Expected signs are negative for both drivers. **Signal:** in some surviving block, fewer than 75% of the vintages scored there have a negative fitted coefficient in `H` for either driver, each driver counted separately (zero counts as not negative).

**Method (pre-committed 2026-12-12).**

- **Inputs, fixed here and verified by sha256 in the runner:** `~/lab/augur/data/training_history_2026-12-12.parquet` (`45e7292d…`) for prices and `y`; `~/lab/augur/data/asof/asof_stamp_2026-12-12.parquet` (`341608f0…`) and `final_asof_stamp_2026-12-12.parquet` (`1b8466f5…`) for drivers.
- **Population.** `t0` every day at 23:00 UTC in EXP-044 Step 0's window (2026-02-01..2026-12-08), all three blocks (Step 0 found all testable), blocks where `y`, `R`, `H`, `H_overwritten` and `R_bias` are defined in all 24 slots. Scoring with `score_block`. The coefficients are refitted per vintage from earlier vintages only, so there is no split; the window is read once.
- **Minimum data, before G1–G4 and taking precedence.** A block with fewer than 28 scored vintages is reported as insufficient and leaves the pool. If no block survives, the verdict is **insufficient data**.
- **G1, product form.** In each surviving block, `H`'s mean k6 regret is at or below `R`'s.
- **G2, evidence.** Paired `diebold_mariano`, `loss_a` = `H`'s per-block k6 regret, `loss_b` = `R`'s, blocks pooled and ordered by `t0` then block, `hac_lags = 5`. Passes iff the mean difference is negative and one-sided p < 0.10.
- **G3, attribution.** `H`'s pooled mean k6 regret is below `R_bias`'s.
- **G4, level guardrail.** `H`'s MAE, pooled over all scored rows of the surviving blocks, is not more than 2% above `R`'s on the same rows.
- **Reported, not gated.** Every arm per block (k3, k6, Spearman, MAE); `H_w` and `H_g`; the share of `H_overwritten`'s pooled k6 advantage that `H` keeps, `(R − H) / (R − H_overwritten)` (null if the denominator is not positive); the coefficient signs per block (Alternative 5); `H` against `R` on pooled k6 in the top third of scored (vintage, block) pairs by the mean over its 24 hours of `|Δw|/sd_w + |Δg|/sd_g` (sd from that fit's standardisation), against the rest; per month; the pooled advantage against EXP-037's 1.0 EUR/MWh bar.
- **Outcome**, by gate pattern:
  - G1–G4 pass: `H` is a candidate for a live shadow arm, which needs its own entry and the engineer's call (a new step in the daily job is REVIEW-class). If Alternative 5 also fired, it stays a candidate, flagged fragile.
  - G1 and G2 pass, G3 fails: Alternative 3; no shadow on the weather claim, and an `R_bias` arm is a new entry.
  - G1, G2 and G3 pass, G4 fails: parked as level-damaging; a level-preserving variant is a new entry.
  - G2 passes, G1 fails in some block: parked; a block-limited arm is a new entry only if G3 and G4 pass and Alternative 2 has not fired.
  - G2 fails: rejected, with every signal that fired recorded.
  - Insufficient data: as stated above.

**Cost.** Minutes, CPU, situla. The runner (`scripts/exp046_*.py`) is written and committed before the read, and its docstring states this pre-commitment.
