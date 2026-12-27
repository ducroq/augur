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
| EXP-045 LightGBM ordering blended with the profile | minutes | CPU, situla | Below. Approved by the engineer 2026-12-19 and pinned. Next: runner, then one read |
| EXP-046 hourly wind and sun correction of the profile | minutes | CPU, situla | Below. Approved by the engineer 2026-12-19 and pinned. Next: runner, then one read |
| EXP-049 fading shift of the profile to the last known price | minutes | CPU, situla | Below. Approved by the engineer 2026-12-27 and pinned. Next: runner, then one read |
| Candidates: gas-parity threshold; fixed clock-window regret floor | minutes | CPU, situla | **Not pre-committed.** Ideas only, in augur#43 |

---

## EXP-045 — Adding LightGBM's ordering of a block to the profile rule's ranks cheap hours better than the profile rule alone

**Added 2026-12-12 under research programme R1 (`docs/research-programme-r1.md`, B2), before any blended number existed.** Offline, no fresh vintages consumed, no production path touched. The id is fixed; check 5 keys on it.

**Why this replaces the planned amplitude diagnostic.** R1's B2 planned to rescale LightGBM's p50 within each block to the profile's spread and rank the result. That cannot change anything: `ml/shadow/regret.py:score_block` picks hours with `argsort` alone, so any positive rescale or shift of a block leaves its k3, k6, hit rate and Spearman unchanged. LightGBM's flat amplitude therefore hides no ranking: its logged regret already is its ranking. What remains open is whether its ordering carries information the profile's lacks. Since the metric sees only order, the primary blend is ordinal too.

**What is known before writing, so this is part-blind.** On the population below (`ml/shadow/regret_log.jsonl`, eval days 2026-09-10..2026-12-11, 76 complete vintages per block), the logged mean k6 regret is profile 6.57 / 8.49 / 8.61 and LightGBM 13.23 / 14.76 / 17.22 (h1_24 / h25_48 / h49_72). The R1 rule's 21-vintage read of 2026-12-12 (profile 6.6/10.8/7.4, LightGBM 14.9/21.9/25.3, FM 5.3/9.4/7.0 since 11-12) is a subset. A review dry run of the harness on logged quantities only reproduced both arms' logged regret on all 228 blocks, and found the autocorrelation of the logged LightGBM-minus-profile regret at most 0.15 at pooled lags 1–12. No blend has been computed, and no correlation between the two arms' per-block regrets.

**Question.** LightGBM ranks hours about twice as badly as the profile. Does adding its ordering to the profile's still improve the ranking, because the two err on different hours?

**Position (provisional).** No. LightGBM's errors are large enough that an equal-weight blend ranks worse than the profile alone in at least two blocks.

**Definitions, fixed here.**

- **`R`**: `ml.shadow.update_profile.predict_hour` as shipped on 2026-12-12, on the vintage's logged `t0_utc`, prices from the snapshot below, holidays and weekend pool built as `update_profile` builds them (`nl_holidays` for the years around `t0`, joined with the snapshot's own holiday dates).
- **`L`**: LightGBM's delivered `p50` for the vintage, rebuilt from every committed `ml/models/shadow/shadow_state.json` `calibration_history` with the loader of `scripts/replay_cqr_unwidened.py:load_history` (a later commit's row for the same `(timestamp_utc, eval_day)` replaces an earlier one).
- **Within-block rank** of an arm: the position of each hour in a stable ascending sort of the arm's 24 values (ties to the earlier hour), 0..23.
- **`B` (PRIMARY)**: the mean of `R`'s and `L`'s within-block ranks, equal weights, fixed here and never tuned. `score_block` breaks ties in the mean rank by the earlier hour.
- **`B_z`** (reported only): `z(R) + z(L)`, with `z(x) = (x − mean) / sd` within the block (`ddof = 1`); undefined where either arm has `sd = 0`.

**Alternatives (falsification signals).** Exactly one applies.

1. **Complementary errors.** **Signal:** G1 and G2 pass. Then LightGBM's ordering holds information the profile lacks, and a blended arm is a candidate for its own entry.
2. **Only some horizons.** **Signal:** G2 passes, and in at least one block but not all three `B`'s mean k6 regret is strictly below `R`'s. Then a blend limited to those blocks is a new entry.
3. **Nothing to add at equal weight (the default).** **Signal:** neither 1 nor 2 fires.

**Use for EXP-048.** This result is evidence for EXP-048's membership decision, not the decision. EXP-048 decides its members by its own pre-committed rule.

**Method (pre-committed 2026-12-12).**

- **Population.** The vintages logged in `ml/shadow/regret_log.jsonl` from 2026-09-10 to 2026-12-11, blocks the log records as complete only (a block logged `incomplete` that the rebuild fills is excluded and listed), blocks where `R`, `L` and `B` are defined in all 24 slots. Rebuilt rows join the log on `eval_day` = the logged `date`, the logged `t0_utc` and the block's horizon range (as `ml/shadow/regret.py:score_vintage` assigns it); a logged block that the rebuilt history cannot fill with 24 slots is listed and dropped. A block type left with fewer than 28 vintages is insufficient and leaves the pool; if all three are, the verdict is **insufficient data**. `y` is the `realized` field of the rebuilt `calibration_history`, the value the log scored. `R`'s source prices come from `~/lab/augur/data/training_history_2026-12-12.parquet` (sha256 `45e7292d…`, verified by the runner). Scoring with `score_block`. No parameter is fitted, so there is no split; the window is read once.
- **Harness check, before `B` is computed.** On every population block, `score_block(L, y)` reproduces the logged `lightgbm_regret_k6` to four decimals. The same check of `ml.shadow.evaluate_shadow.naive_profile_prediction`, with `R`'s holiday set, against `profile_regret_k6` matches on every block, and `R` equals `naive_profile_prediction` in every population slot (the window holds no holiday, so the fallback should never run). Any mismatch stops the experiment, recorded against this entry; a revised protocol is a new entry with a new id.
- **G1, product form.** In each surviving block, `B`'s mean k6 regret is at or below `R`'s.
- **G2, evidence.** Paired `ml/shadow/metrics.py:diebold_mariano` with `loss_a` = `B`'s per-block k6 regret and `loss_b` = `R`'s, blocks pooled and ordered by `t0` then block. Passes iff the mean difference is negative and one-sided p < 0.10 both at `hac_lags = 5` and at `hac_lags = 21` (one week of pooled blocks).
- **Reported, not gated.** Every arm per block (k3, k6, hit rate, Spearman); `B_z`; the correlation of `R`'s and `L`'s per-block k6 regret; DM on one row per vintage (the sum over its blocks); the pooled advantage against EXP-037's 1.0 EUR/MWh materiality bar. A pass below the bar is recorded as real but small, and any follow-up entry must say why it is still worth running. Also reported: the blocks the harness listed.
- **Outcome.** Diagnostic only; it never swaps anything. The alternative that applies decides, as written there.

**Cost.** Minutes, CPU, situla: one `git show` per committed state since 2026-05-29, the loader's start (193 commits on 2026-12-12). The runner (`scripts/exp045_*.py`) is written and committed before the read, and its docstring states this pre-commitment.

---

## EXP-046 — Correcting the profile rule hour by hour with forecast wind and sun ranks cheap hours better than the rule alone

**Added 2026-12-12 under research programme R1 (`docs/research-programme-r1.md`, Phase C), after EXP-044 Step 0's coverage and EXP-044's read, before any correction was computed.** Offline, no fresh vintages consumed, no production path touched. The id is fixed; check 5 keys on it.

**Why the term is hourly.** `score_block` depends only on the order of the 24 hours. A correction that moves a whole block by one amount, which is what "weather moves the level" means, cannot change k6 regret, whatever it does to MAE. EXP-044 lowered MAE while ranking worse, so MAE gains are not ranking gains, and the R1 note that proposed a level-only term is superseded here. The correction below varies by hour: a forecast sunnier than the rule's source days lowers the midday hours, and a wind front arriving mid-block lowers the hours after it.

**Why the weather is read a day early.** Production labels its forecast origin `t0` about 18 hours after the run that makes it: the run starts near 04:00 UTC, and `t0` is the end of that day (the lag-0 anchor, 2026-09-14). So the weather production holds is roughly a day older, relative to the target hours, than the weather known at `t0` itself. Reading weather as known at `t0` would hand the backtest about 18 hours of freshness that deployment never has, and its h1_24 would sit largely on day-ahead prices already published. Here every driver value comes from files available by `t0 − 24h`, about 5 hours earlier than production's run, which is conservative. EXP-044 read weather at `t0` and was rejected anyway, so its verdict stands.

**Source.** Hybrid structures that keep a statistical profile and correct it with exogenous drivers (`docs/epf-sota-review-2026-12.md`, Beran, Vogler & Weber 2021). The literature's form moves the level, which cannot change regret; the hourly form here is this entry's own extension. Beran finds residual load helps at D+1..D+3, which spans all 72 hours here. Residual load drives the Dutch price; its forecasts known at `t0` reach only 23 hours (ENTSO-E load and wind generation), while the weather forecasts reach 72 (EXP-044 Step 0), so the drivers here are weather.

**What is known before writing, so this is part-blind.**
1. EXP-044, on the vintages of 2026-02-01..2026-12-08, with weather known at `t0`:
   - `R`'s pooled k6 regret is 4.47;
   - choosing whole neighbour days by weather ranks worse (5.69, p 0.96), and so does the same with overwritten weather (the parquet's forward-filled columns);
   - those days had MAE 33.1 against `R`'s 37.1.
2. EXP-044 Step 0: `wind_speed_80m` and `solar_ghi` known at `t0` cover at least 99% of vintages in every block, and the as-of wind differs from the overwritten wind by 0.31–0.45 sd. Coverage at `t0 − 24h` from the 96-hour table: a feasibility pre-check on 2026-12-12, before the pin (`scripts/exp046_step0.py`), found 0.977 / 0.971 / 0.965 of the 311 vintages covered per block, so all three blocks are testable. It read no prices beyond whether each source price exists.
3. R1's B3 metric audit: per-block Spearman tracks k6 best.
4. The R1 rule's 21-vintage read: profile 6.6/10.8/7.4, LightGBM 14.9/21.9/25.3, FM 5.3/9.4/7.0 since 11-12.
5. A review feasibility count on the `t0`-based table: about 280 scored vintages per block, and never fewer than 36 training vintages.

None of the arms below has been computed.

**Question.** Given the profile rule's prices for the 24 hours of a block, does moving each hour by how much its forecast wind and sun differ from the hours the rule averaged improve the order of the cheap hours, beyond a fixed hour-of-day correction?

**Position (provisional).** Yes: `H` has lower k6 regret than `R` in every block and lower than `R_bias` pooled, and it beats its placebo.

**Caveat fixed in advance.** A source hour's driver value usually comes from a file issued after that hour, a near-nowcast; a target hour's value is a forecast 25 to 96 hours ahead. Each anomaly therefore sets a forecast against a mostly-nowcast value. That is not leakage. The part of the resulting bias that is constant in a fit goes into the intercept. A part that varies with lead, hour or weather does not, and the placebo arm bounds how much it can do.

**Definitions, fixed here.**

- **Prices.** Every price, for `R`'s sources and for `y`, comes from `ml.shadow.evaluate_shadow.load_price_history` on the snapshot below (ENTSO-E hours only).
- **Incumbent `R`**: `ml.shadow.update_profile.predict_hour` as shipped on 2026-12-12, on each daily 23:00 UTC `t0`, holidays and weekend pool built per vintage as `update_profile` builds them. Its sources for a target hour are the hours it averages, including the weekend-pool fallback (`scripts/exp043_calendar_shape_level.py:rule_sources` with `k = 5`).
- **Information time** of vintage `t0`: `τ = t0 − 24h`.
- **Drivers**, for an hour `x` as known at `τ`, from the as-of table built with commit availability (each file dated by the later of its stamp and its first commit in EDH's history) and a 96-hour forward window:
  - wind power proxy `w(x) = (min(max(v − 3, 0), 9) / 9)³`, with `v` = `wind_speed_80m` in m/s (cut-in 3, rated 12, fixed here);
  - `g(x)` = `solar_ghi`.
- **Anomaly** of target hour `h` at `t0`: `Δw(h) = w(h) − mean of w over R's sources for h`, and the same for `g`, every value as known at `τ`. Any missing value makes the hour undefined.
- **Residual** of an earlier vintage `t0'` at hour `h`: `y(h) − R_t0'(h)`, where `R_t0'` and its sources are those of vintage `t0'` itself, built from prices at or before `t0'`.
- **Training rows.** For a scored `t0` and block, the vintages `t0'` run daily at 23:00 UTC with `t0 − 56 days < t0' ≤ t0 − 4 days` (they may predate the scored window), so every training hour ends before `t0`.
  - A row is one hour of that block in vintage `t0'` with `y`, `R_t0'`, `Δw` and `Δg` all defined, every driver value as known at `τ' = t0' − 24h`.
  - A vintage counts iff all 24 of its rows in the block are defined, and only counted vintages contribute rows.
  - Fewer than 28 counted vintages: the block is undefined at that `t0` for every arm that trains.
- **Fit.** Every trained arm fits `sklearn.linear_model.Ridge(alpha=1.0, fit_intercept=True)` (intercept not penalised; with about 900–1,300 standardised rows this is close to OLS) on the same training rows. Each continuous driver is standardised with the training rows' mean and sd (`ddof = 1`); a driver with sd 0 makes the block undefined at that `t0`. The prediction is `R(h)` plus the fitted value, intercept included.
- **`R_bias`**: the fit on 24 indicators of the Europe/Amsterdam hour of day only (one dropped as the reference), no weather: the control for a fixed shape error and level drift in `R`. On the night clocks go back, both hours sharing a local hour take that hour's indicator.
- **`H` (PRIMARY)**: the fit on the same hour-of-day indicators plus `(Δw, Δg)`. It nests `R_bias`, so `H` against `R_bias` isolates what the weather adds.
- **`H_placebo`**: `H` with every target hour's `(Δw, Δg)` replaced by the values of the same hour shifted back 7 days (target and sources both shifted), as known at `τ − 7 days`; training unchanged. Same season and daylight shape, wrong weather.
- **`H_w`, `H_g`** (reported only): `H` with `Δw` alone and with `Δg` alone.
- **`H_fresh`** (reported only): `H` with every driver value, training and target, as known at `t0` instead of `τ`: the freshness the backtest would have carried.
- **G1 and G2 for an arm `X`**: the tests below with `X` in place of `H`, on the same surviving blocks.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **Inert for ranking.** **Signal:** G2 fails for `H`. Then weather, read when production could read it, does not reorder the profile's hours in this form.
2. **Freshness-dependent.** **Signal:** `H_fresh` passes G1 and G2, and `H` fails G1 or G2. Then any gain needs weather fresher than deployment has.
3. **Shape correction, not weather.** **Signal:** `H`'s pooled k6 regret is not below `R_bias`'s. Then the hour-of-day correction carries what gain there is, and an `R_bias` arm is a new entry.
4. **Season, not weather.** **Signal:** `H`'s pooled k6 regret is not below `H_placebo`'s. Then the drivers encode predictable seasonal shape, not forecast information.
5. **Level, not order.** **Signal:** G2 fails for `H`, and `H`'s pooled MAE (on G4's rows) is below both `R`'s and `R_bias`'s. Then weather moves the price level; the dashboard's price line could use that, in a separate entry with MAE as its criterion.
6. **Unstable coefficients.** The expected signs of both driver coefficients in `H` are negative. **Signal:** in some surviving block, fewer than 75% of the vintages scored there have a negative fitted coefficient for either driver, each driver counted separately (zero counts as not negative).

**Method (pre-committed 2026-12-12).**

- **Inputs, verified by sha256 in the runner.**
  - Prices and `y`: `~/lab/augur/data/training_history_2026-12-12.parquet` (`45e7292d…`).
  - Drivers: `~/lab/augur/data/asof/asof_commit_h96_2026-12-12.parquet` (`cabced38…`) and its twin `final_asof_commit_h96_2026-12-12.parquet` (`fdc54108…`). Both were built 2026-12-12 on sadalsuud by `ml/data/asof.py` at `c474670`, with commit availability and `--horizon-hours 96`, for every 23:00 UTC `t0` from 2025-12-03 to 2026-12-08 (371 `t0`s, no parse failures, no leaks). The runner refuses a table whose manifest names another rule. On every hour they share, the table equals the 72-hour commit build: 2,825,134 rows, with no difference in value or source.
- **Step 0, feasibility, before any price is scored.** Per block, the share of vintages in the scored window whose 24 target hours and all their source hours have both drivers as known at `τ`. A block is testable iff the share is at least 0.90. An untestable block is reported and leaves the pool; if none is testable, stop and score nothing.
- **Population.** `t0` every day at 23:00 UTC from 2026-02-01 to 2026-12-08, testable blocks only, blocks where `y`, `R`, `R_bias`, `H` and `H_placebo` are defined in all 24 slots. Scoring with `score_block`. Coefficients are refitted per vintage from earlier vintages only, so there is no split; the window is read once.
- **Harness check, before any trained arm is computed.** (a) The EXP-043 harness value (EXP-036's `N5_dt` MAE 24.3465, `scripts/exp043_calendar_shape_level.py`) reproduces through this runner's price path. (b) `R` built by this runner, scored on EXP-044's population as EXP-044's frozen runner rebuilds it, gives pooled k6 4.470875 (`ml/shadow/exp044_weather_analogs/summary.json`) to six decimals. Any mismatch stops the experiment, recorded against this entry; a revised protocol is a new entry with a new id.
- **Minimum data, before G1–G4 and taking precedence.** A block with fewer than 28 scored vintages is insufficient and leaves the pool. If no block survives, the verdict is **insufficient data**.
- **G1, product form.** In each surviving block, `H`'s mean k6 regret is at or below `R`'s.
- **G2, evidence.** Paired `diebold_mariano`, `loss_a` = `H`'s per-block k6 regret, `loss_b` = `R`'s, blocks pooled and ordered by `t0` then block. Passes iff the mean difference is negative and one-sided p < 0.10 both at `hac_lags = 5` and at `hac_lags = 21`.
- **G3, attribution.** `H`'s pooled mean k6 regret is below both `R_bias`'s and `H_placebo`'s.
- **G4, level guardrail.** `H`'s MAE, pooled over all scored rows of the surviving blocks, is not more than 2% above `R`'s on the same rows.
- **Reported, not gated.**
  - Every arm per block (k3, k6, Spearman, MAE), including `H_w`, `H_g` and `H_fresh`.
  - DM on one row per vintage (the sum over its blocks).
  - The share of `H_fresh`'s pooled k6 advantage over `R` that `H` keeps, `(R − H) / (R − H_fresh)`, null if the denominator is not positive.
  - The coefficient signs per block (Alternative 6).
  - `H` against `R` on pooled k6 in the top third of scored (vintage, block) pairs, ranked by the mean over the pair's 24 hours of `|Δw|/sd_w + |Δg|/sd_g` (sd from that fit's standardisation), against the rest; ties are broken by `t0`, and the cut is `n // 3`.
  - Results per month.
  - The pooled advantage against EXP-037's 1.0 EUR/MWh bar. A pass below the bar is recorded as real but small, and a shadow entry must say why it is still worth running.
- **Outcome**, by gate pattern:
  - G1–G4 pass: `H` is a candidate for a live shadow arm, which needs its own entry and the engineer's call (a new step in the daily job is REVIEW-class). If Alternative 6 also fired, it stays a candidate, flagged fragile.
  - G1 and G2 pass, G3 fails: Alternative 3 or 4 decides; no shadow on the weather claim.
  - G1, G2 and G3 pass, G4 fails: parked as level-damaging; a level-preserving variant is a new entry.
  - G2 passes, G1 fails in some block: parked. A block-limited arm is a new entry only if at least one block has `H` strictly below `R`, G3 and G4 hold on those blocks, and Alternative 2 has not fired.
  - G2 fails: rejected, with every signal that fired recorded.
  - Insufficient data, or no testable block: as stated above.

**Cost.** Minutes on situla; the 96-hour table is built (about 1.5 minutes on sadalsuud). The runner (`scripts/exp046_*.py`) is written and committed before the read, and its docstring states this pre-commitment.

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
