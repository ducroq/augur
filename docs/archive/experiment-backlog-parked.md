# Experiment Backlog: parked entries

Pre-commitments that have not been run and are not next, moved here from `docs/experiment-backlog.md` on 2026-11-16 to keep the backlog short. They are still open. Rules and the list of open entries are in `docs/experiment-backlog.md`.

Every section below is byte-identical to its pre-commit revision, and `scripts/audit_registry.py` check 5 proves it: the baseline comes from the backlog at the pinned revision and the current text from here. **Nothing in a section may change.** To pick an entry up, move its section back to the backlog unedited; an addendum moves with its entry and stays below it. Where a section says "this file", it means the backlog, where it was written; the promotion rule it cites is in `docs/archive/experiment-backlog-preamble-2026-12-12.md` since 2026-12-12.

Moved with them, from the backlog preamble as it stood on 2026-11-16:

| Entry | Cost | Runs on | Status |
|---|---|---|---|
| EXP-034 fragility-conditioned bands | minutes | CPU | **Added 2026-08-31, not run.** Parked 2026-10-28 with the LightGBM tuning |
| EXP-040 TabPFN-2/3, a tabular foundation model with covariates | GPU min–h (unverified) | b650-gpu | **Added 2026-10-29, not run.** License and feasibility checks first; see its own sequencing note |

**EXP-040 was added 2026-10-29** from Lipiecki & Weron (2026, arXiv:2609.00089), the first outside evidence that a *tabular* foundation model beats Chronos-2 on electricity prices. Its Method was fixed before any TabPFN number existed for Augur.

**EXP-034 was added 2026-08-31** and descends from the EXP-015/016 calibration arc. Its Method was fixed before any data was seen. It's parked with the rest of the LightGBM tuning.

---

## EXP-034 — A *leading* fragility indicator breaks the ceiling that a lagging one cannot

**Written 2026-08-31. Not part of the 2026-08-29 batch.** Descends from EXP-015/016, not from EXP-021/022.

**Sequencing — read before running.** Queue **after EXP-018a Stage 1**. The replay consumes `calibration_history` raws produced by the *production* model, so if Stage 1 changes `FEATURE_COLUMNS` the historical raws come from a superseded model. A result obtained before Stage 1 is a mechanism test, not a deployable one, and would need re-confirming on whichever base Stage 1 leaves standing. Runs offline on the existing window and consumes **no fresh vintages**.

**Question.** EXP-016 tested per-side ACI and parked it: it repairs post-shift days but hits a **γ-independent ~0.85 ceiling caused by first-shift-day misses**, and trips the Winkler guardrail. Is that ceiling a property of *adaptive conformal* specifically, or of *lagging* signals in general?

**Mechanism, which is the whole reason this entry exists.** ACI adapts using past coverage errors. It is therefore structurally incapable of reacting on the day a shift begins — no value of γ changes that, which is exactly what "γ-independent" reports. Every calibration attempt so far (EXP-015 static per-side, EXP-016 ACI) reads only the model's own realised misses. If a signal available **at t0, before the price moves** carries information about conditional *variance*, it can widen on day zero rather than day one, and that is the only part of the ceiling that has never been tested.

Residual load — `load_forecast − wind_gen_forecast_mw − solar_gen_forecast_mw` — is the standard scarcity proxy in power markets, all three columns are *forecasts* already in the parquet, and its price response is famously **convex**: it barely moves the mean until it moves it enormously.

**This is not a re-run of EXP-020, and the distinction is the load-bearing claim.** EXP-020 refuted these columns **as level features for the conditional mean**, four times over with EXP-019/024/029. It says nothing about them **as conditioning variables for the conditional variance**. A variable that is inert in the first moment and informative in the tail is precisely the shape the standing "levels hurt" conclusion does not cover — and if that turns out to be wishful, this experiment is how we find out cheaply.

**Position (provisional).** Conditioning the CQR quantile on a residual-load scarcity z-score lifts **upper-side coverage on shift-onset days from ~0.77 to ≥0.85**, with pooled Winkler **not more than 5% worse** than production, **and** the gain is not reproducible by a uniform widening of the same average band width.

**Definitions, fixed here before any data is seen** (this is the part a post-hoc version would tune):

- **Scarcity score** at each t0 and horizon: z-score of residual load against the trailing **56-day** distribution *at the same hour-of-day*, computed from forecast columns only.
- **Shift-onset day**: a day whose realised daily-mean price differs from the trailing 7-day mean by more than **1.5σ** of the trailing 28-day daily-mean distribution. First qualifying day of a run only — subsequent days are "post-shift", which EXP-016 already handles.
- **Conditioning rule**: a single scalar multiplier on the per-side CQR quantile, monotone in the scarcity z, with **one** free parameter fitted on the first 70% of vintages and evaluated on the last 30% — temporal split, never random.

**Alternatives (falsification signals).**

1. **Inert in the variance too.** EXP-020's conclusion extends to the second moment. **Signal:** onset-day upper coverage improves <0.03, or improves but is matched by the uniform-width control. Then the exogenous columns are closed for calibration as well as for the mean, which is a genuinely useful negative — it would make the fifth independent confirmation and should be recorded as such.
2. **It works, but only as a price proxy.** Residual load may be standing in for price level or recent volatility, adding nothing over a signal derived from price alone. **Signal:** an EWMA-of-price-volatility baseline captures the same onset-day gain. Then the finding is *"conditional variance modelling helps"*, not *"exogenous helps"* — still worth having, but a different and weaker claim, and it should be re-titled rather than reported as an exogenous win.
3. **Underpowered.** **Signal:** fewer than **20** shift-onset days in the window. Then report as underpowered and say so; do not read a null from it. Pre-committed because onset days are rare by construction and the temptation to relax the 1.5σ definition after counting them is exactly what this section exists to prevent.

**Method (pre-committed 2026-08-31).** Offline replay, no new model, no GPU. Extend the harness in `scripts/exp015_replay_cqr.py` / `exp016_replay_aci.py`, which already read `p10_raw/p50_raw/p90_raw` from `shadow_state.json:calibration_history`.

1. Build the scarcity z-series from the parquet forecast columns; join to `calibration_history` on `timestamp_utc`.
2. Label shift-onset days by the definition above; report the count **before** looking at any coverage number.
3. Score **three** arms on the held-out 30%:
   - **A — production CQR** (baseline, as shipped).
   - **B — uniform widening**, scaled so its *mean band width equals arm C's*. This is the control, and it is not optional: without it the experiment measures "wider bands cover more", which is the EXP-024 matched-count lesson applied to width instead of feature count.
   - **C — fragility-conditioned CQR** per the conditioning rule.
4. Report for each arm: upper / lower / band coverage, pooled and restricted to onset days; Winkler; mean width; and the per-side breakdown, since augur#19's deficit has moved sides once already.

**Gates.** PROMOTE to a live shadow trial only if **all three** hold:
- onset-day upper-side coverage ≥ **0.85** in arm C;
- pooled Winkler in arm C not more than **5%** worse than arm A;
- arm B does **not** reach the first bar — i.e. the gain comes from *conditioning*, not from width.

Any one failing parks it with the reason recorded. Arm B reaching the bar is a `rejected`, not a `parked`.

**Cost.** Minutes of CPU on the existing window. No GPU, no fresh vintages, no production path touched.

**Standing caution.** EXP-029 is the cautionary twin: a cheap, well-motivated pre-screen that was rejected as a gate because it would have vetoed a true positive. Fragility indicators are the same shape — trivial to construct, hard to validate. The matched-width control in arm B is the specific defence against believing this one too early.

---

## EXP-040 — A tabular foundation model keeps the diurnal amplitude LightGBM loses, and uses the covariates

**Priority: after the EXP-028a review (due 2026-10-31), so the two covariate results aren't read together.** It runs on stored data and uses no fresh vintages. Provisional id; take the next free one from the registry at run time.

**Source.** Lipiecki & Weron (2026, arXiv:2609.00089); deep-dive in `docs/foundation-models-epf-literature-review.md`. On DE/PL/ES day-ahead over 2021–2025, zero-shot TabPFN beats Chronos-2 by 10–22% CRPS and DDNN-JSU by 12–15%, significant at 1% in every market. TabPFN-2 is within 1.7–4.4% of TabPFN-3. Both are pretrained on **synthetic data only**, so test-window contamination is ruled out by construction. In battery arbitrage TabPFN wins the riskier strategies and DDNN-JSU the risk-averse ones. **Their horizon is day-ahead only**, so nothing there speaks to 25–72h, which is where Augur's product question sits.

**Question.** EXP-037 traced LightGBM's regret loss to amplitude collapse: within-block forecast spread of 14.9 EUR/MWh at 49–72h against a realised 42.7. TabPFN is a tabular regressor like LightGBM, but it is a pretrained in-context learner: its predictive distribution comes from a synthetic prior over generative processes rather than from minimising pinball loss on a short window. Does it keep the diurnal shape beyond 24h, and do the covariates help it rank the cheap hours?

**Position (provisional).** TabPFN with covariates holds a within-block spread **≥ 30 EUR/MWh at 49–72h**, and its mean k6 regret is at or below the EXP-036 profile floor's **in all three horizon blocks**. That is the bar the 2026-10-28 product criterion in `docs/hypothesis-log.md` sets for any live candidate.

**Alternatives (falsification signals).**

1. **Tabular means flat.** Fitting rows of (lags, covariates) → price shrinks toward the conditional median, as LightGBM does. **Signal:** spread at 49–72h below 20 EUR/MWh and k6 regret above the floor at 25–48h and 49–72h. Then the amplitude problem belongs to the tabular framing, not to LightGBM, and the sequence models (Chronos) keep first claim.
2. **The paper's lead is a day-ahead lead.** **Signal:** TabPFN beats bolt-base on regret at 1–24h and loses at 25–48h and 49–72h. Then the paper is consistent with Augur, but the result doesn't transfer to the horizons the dashboard depends on.
3. **The covariate gain is backtest freshness.** Same failure mode as EXP-028a Alternative 4: the harness feeds vintage-overwritten covariates. **Signal:** the lagged-covariate arm loses more than half of the covariate arm's k6 regret advantage over the univariate arm. Then stop; the result can't survive deployment.
4. **Accuracy without regret.** The paper's own split, replayed on NL. **Signal:** the covariate arm beats bolt-base on quantile score but not on k6 regret in at least two blocks. Then it counts against TabPFN under the product criterion, whatever its QS.
5. **Short history erases the advantage.** The paper gave TabPFN 1,449 days of context; Augur's consolidated history starts 2025-09-28, so the earliest vintages see about 10 weeks. **Signal:** TabPFN's regret relative to bolt-base improves monotonically with available history (first vs last third of the vintages, by block). Then the verdict on the early vintages understates it, and a re-run belongs after history has grown, not a rejection.

**Pre-run checks (not gates; any failure stops the entry before data is scored).**

- **License.** The paper marks TabPFN-3 and TabPFN-TS-3 as not free for commercial use and does not mark TabPFN-2. Read the actual licenses. If TabPFN-2's doesn't permit use in Augur's pipeline either, the whole entry is research-only and says so in its registry row.
- **Contamination: confirm, don't assume.** Confirm from the model cards that the checkpoints used are synthetic-only, as the paper states. If one isn't, restrict that arm to vintages after its release date and record the reduced n.
- **Feasibility.** Time one vintage per arm on b650-gpu and on sadalsuud's CPU. Record both; a CPU time above 10 minutes per vintage is reported as a deployment blocker, not a reason to skip the run.

**Method (pre-committed 2026-10-29, before any TabPFN number has been computed on Augur data).** Same **260 paired vintages** (2025-12-05..2026-08-21) and context tape as EXP-035/037.

*Rows.* One fit per vintage per horizon block, pooled over the block's 24 target hours, one row per (day, hour) with hour of day as a feature. This deviates from the paper, which fits one model per hour of day; pooling is chosen because our history gives a per-hour model only 70–330 rows. Features follow the paper's Eq. 5, shifted so every input is known at t0: price at the target hour on the three most recent days available for that block and 7 days before the target; the known-future covariates (the `KNOWN_FUTURE` columns of `scripts/exp028_chronos2_covariates.py`) for the target hour, and their values 1 and 7 days earlier; day of week as a categorical. **Context: every row available at t0 (expanding window)**, which is the paper's choice of using all the context the model takes. Zero-shot, default settings, no tuning.

*Arms.*

```
tabpfn2_covariates        Eq. 5 features with covariates          — PRIMARY (the arm that could ship)
tabpfn3_covariates        same, TabPFN-3                          — research arm, same gates
tabpfn2_univariate        price lags + calendar only
tabpfn2_cov_lagged        covariates as known at t0 (Alternative 3)
references                profile floor (naive_profile, 5 day types), carry, LightGBM full, chronos-bolt-base
```

*Scoring.* Per 24-slot block with `score_block` from `scripts/exp037_rank_metric.py` (k = 3 and 6, stable-sort ties, partial blocks dropped, never padded, identical surviving block set for every arm). Quantile score from the p10/p50/p90 of each arm's predictive distribution. Within-block forecast spread (max − min of p50) per block.

**Gates** (applied to the primary arm; the TabPFN-3 arm is gated identically and reported beside it).

- **G1 — product.** Mean k6 regret ≤ the profile floor's in **each** of the three blocks. Paired DM per block (HAC lags 3, one-sided) is reported as strength of evidence and does not gate.
- **G2 — amplitude.** Spread at 49–72h ≥ 30 EUR/MWh. Reported beside LightGBM's 14.9 and bolt-base's 35.7.
- **G3 — covariates.** `tabpfn2_covariates` beats `tabpfn2_univariate` on k6 regret pooled over blocks. If `tabpfn2_cov_lagged` loses more than half of that gain, Alternative 3 is confirmed and the entry stops there.
- **Reported, never gated:** QS against every reference, k3 regret, Spearman, bolt-base on the identical blocks, and the Alternative 5 history split.

**Pre-commitment boundary.** Stored-data corroboration only. Passing G1 earns a live-shadow entry of its own on fresh vintages under the 2026-10-28 criterion; it doesn't move the EXP-021a queue or touch production.

**What it would change.** G1 and G2 pass on the primary arm → TabPFN-2 joins Chronos as a live-shadow candidate, and the first one that uses Augur's exogenous data. Only the TabPFN-3 arm passes → the result stands as research until its license is settled. Alternative 1 fires → the amplitude problem is the tabular framing, and the covariate route runs through Chronos-2 (EXP-028a) only. Alternative 2 fires → the paper is filed as day-ahead evidence that doesn't extend to 72h.

**Cost.** Unverified until the feasibility check: 260 vintages × 3 blocks × 4 arms of in-context fits on up to ~8k rows each, which should be GPU minutes to low hours on b650-gpu. No fresh vintages, no production path touched.

---

## Addendum 2026-10-29 to EXP-040 — feasibility and definition defects, found by pre-commit review before any TabPFN number existed

The EXP-040 section above stays byte-identical. `scripts/audit_registry.py` check 5 pins it at `d53af7a`, and per this file's promotion rule a Method needing change before its run gets a new dated record, never an edit. A `/review-changes` round on 2026-10-29, the same day, found the defects below before anything was run or scored. This addendum **supersedes the section above where they conflict.** Gate thresholds and Alternative signals are unchanged; no gate is removed. What changes is the data source, the source of the lagged arm, and definitions that couldn't be executed as written.

1. **Data source (blocker).** The section says both "same … context tape as EXP-035/037" and "every row available at t0 (expanding window)". Both can't hold: `ml/shadow/exp021_foundation/contexts.parquet` stores price only, at most 56 days per vintage and 73 hours for the earliest. **Corrected:** the 260 stored vintages supply only the list of `t0` anchors and the realised prices for scoring, as in EXP-037. Features come from the fundamentals parquet EXP-028 reads (`ml/data/training_history_fundamentals.parquet`; copy at `~/lab/augur/data/`), loaded with `load_frame_ext` from `scripts/exp020_fundamentals_ablation.py`. Covariates take their stored values, with EXP-028's vintage-overwrite optimism.
2. **Rows.** For a target at slot *h* of block *b* = ⌈h/24⌉: price at target − 24·k elapsed hours (UTC, not clock hour, so DST days don't shift it) for k ∈ {b, b+1, b+2}, and at target − 168 h; each known-future covariate at the target, target − 24 h and target − 168 h; hour of day and day of week (Europe/Amsterdam) as categoricals. Every price lag is ≥ 24·b h back, so it's known at t0 for every slot in the block. Training rows use the same offsets, and their target is ≤ t0. **Rows with any missing feature are dropped, never imputed.** The univariate arm trains on the *same* rows as the covariate arm, so G3 isolates the covariates.
3. **Vintage set.** The covariates start 2025-11-30..2025-12-02, not on the price parquet's 2025-09-28. A vintage is scored only if, for every block, t0 minus the first complete training target is ≥ 28 × 24 h (a span, not a row count). With wind from 2025-12-02 23:00 and a 168 h lag, the first complete row falls around 2025-12-09, so the first scorable t0 is around 2026-01-07: roughly 33 of the 260 vintages drop. **Alternative 5's premise changes accordingly:** the earliest scored vintages see about 4 weeks of complete rows, not 10, so the history-split signal is read across that range. All arms are scored on the identical surviving vintages and blocks, and n is reported. EXP-037 itself scored 253 vintages and 755 blocks after its intersection; this one will be smaller.
4. **Spread (G2 and Alternative 1).** "Max − min of p50" is wrong. The comparators the section quotes (LightGBM 14.9, bolt-base 35.7, realised 42.7) are the **mean over vintages of the within-block standard deviation of p50**, from `amplitude()` in `scripts/exp037_diagnostics.py`. Under max − min the incumbent itself would pass G2 (44.9). **Corrected:** spread is `amplitude()`'s measure. The thresholds stay as written (G2 ≥ 30, Alternative 1 < 20).
5. **Profile floor.** It's not "5 day types". `naive_profile_prediction` (`ml/shadow/evaluate_shadow.py`) is the mean of the same hour over the last 5 days of the matching day type, out of the 3 that `_day_type` distinguishes.
6. **Source for the lagged-covariate arm.** Nothing in augur builds it, but the energydatahub repo archives every EDH publish (`data/YYMMDD_HHMMSS_<feed>.json`, encrypted with the same keys, from 2025-12-01; about 365 each for load, wind and solar). `tabpfn2_cov_lagged` takes, for each covariate, the last publish at or before t0, with HMAC verified before decryption. The run records the column → feed mapping for every `KNOWN_FUTURE` column. A column with no archived feed is dropped from **all** covariate arms, so they stay comparable, and is named in the report. The arm and G3's stop rule stay as written.
7. **G3 with no gain.** If `tabpfn2_covariates` doesn't beat `tabpfn2_univariate` on pooled k6 regret, G3 fails and the half-the-gain rule doesn't apply.
8. **Id.** EXP-040 is fixed, not provisional. The audit keys check 5 on it.
9. **Source paragraph.** The 10–22% and 12–15% CRPS gains are TabPFN-3's. The primary arm, TabPFN-2, is 8–19% better than Chronos-2 and 10–11% better than DDNN-JSU (Tables 3–5).
10. **Declared deviations from the paper's Eq. 5:** target-hour values instead of full 24-hour vectors, pooled per block instead of one model per hour, and no EUA/TTF/Brent/API2 columns.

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
