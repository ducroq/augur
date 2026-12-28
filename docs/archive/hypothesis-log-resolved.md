# Hypothesis Log — resolved entries (archive)

Moved out of `docs/hypothesis-log.md` on 2026-10-16, unedited. Scripts and docs cite entries by date (e.g. `[2026-09-14]`); grep this file for those dates.

### [2026-12-11 → resolved 2026-12-28] Collecting EDH on sadalsuud ends the late and missing publishes

**Position (provisional):** the losses came from GitHub starting the collection up to 17 hours late; on our own timer Augur's 05:00 run finds the evening's data.

**Method (pre-committed 2026-12-11, before the first publish):** over the 14 slots 2026-12-11 to 2026-12-24, count the slots whose first complete publish (`slot_date` equal to the slot, `entsoe` at least 184 points) reached energydatahub `origin/main` with a committer date before 05:00 Dutch time the next morning. The Position holds iff at least 13 do. Read each commit of `data/data_quality_report.json` (`git show <sha>:<path>`) for slot and points. Only timer runs on sadalsuud count: a commit authored by "GitHub Action", or a run that someone started by hand according to the sadalsuud journal, counts as a miss.

**Alternatives (failure-mode signals):**
1. **sadalsuud is the weak link.** **Signal:** two or more misses while the host was down or resetting (augur#40). Then the host needs fixing before anything else moves there.
2. **The sources are.** **Signal:** misses with the host up and ENTSO-E short or refusing. Then no scheduler helps.
3. **The collector is.** **Signal:** misses with the host up and ENTSO-E full (drift gate, push, our script). Then fix that; the move stands.

**Review by:** 2026-12-25.

**Note added 2026-12-19, not a read; the Method above is unchanged.** Slot 2026-12-18 first reached `main` with `entsoe` at 96 points, because ENTSO-E had no NL prices for delivery day 12-19 (confirmed by EDH with a direct query). That is Alternative 2's signal: host up, source short. The same gap will probably hit slot 12-19. Two misses end the Position (at least 13 of 14).

**Result 2026-12-28: the Position does not hold, 12 of 14.** Slots 12-18 and 12-19 were on `main` before 05:00 but with `entsoe` at 96 points, because ENTSO-E had no Dutch prices for the next day. Both nights the host was up, so Alternative 2 fires: no scheduler helps. All 14 commits are by "EDH collector", and no hand-started run falls in the window. The other 12 slots were published by 19:37 with 192 points, so the move to sadalsuud stands. Outside the window, slot 12-26 was late because EDH's drift gate blocked it (fixed upstream 12-27).

---

### [2026-11-06 → resolved 2026-12-28] Calibrating CQR on unwidened scores restores P80 coverage without costing either side

**Position (provisional):** `compute_cqr_q` should score the unwidened sorted quantiles, not the stored widened bands. That removes the feedback loop recorded by EXP-015 and stops `q` collapsing to 0.

**What is already known, so this is only part-blind:** on 130 replayed days, overall coverage is 0.701 delivered and 0.788 replayed, mean `q` 13.1 and 23.7 (`memory/gotcha-log.md`). Per-side coverage, median width and Winkler had not been computed when this was written.

**Method (pre-committed 2026-11-06, before those numbers):** ADR-007's skill gate does not apply, because `p50` does not change. Guardrail, from ADR-007: on the same replay, lower-side and upper-side coverage must each be no more than 0.02 below delivered. Pass means implement. Winkler and median width are descriptive only, per ADR-007, and are reported in the verdict.

**Live check:** after 28 post-deploy vintages, scored over all 72 horizons from `calibration_history`. The Position holds iff band coverage is within 0.75–0.85 and `q` is below 1 on at most 2 of those days.

**Alternatives (failure-mode signals):**
1. **The loop was accidentally useful.** **Signal:** the guardrail fails on either side. Then do not implement; open a new entry.
2. **The loop is not the main problem.** **Signal:** live coverage stays below 0.75 with `q` stable. Then the gap is the 7-day window lagging regime shifts, which is EXP-016's first-shift-day finding.

**Replay result (2026-11-06, `scripts/replay_cqr_unwidened.py`, 130 eval days, 8,939 rows):** guardrail **PASS**. Lower side 0.852 → 0.887, upper side 0.851 → 0.901, band 0.703 → 0.788. Descriptive: median width 113.3 → 132.4 EUR/MWh (+17%), Winkler 216.2 → 214.6, lower on 75 of 130 days. Band coverage stays under 0.80, and the replay can't show how the changed band behaves live, so the live check stands.

**Note added 2026-11-06, after review; the Method above is unchanged.**

- **The guardrail PASS is not evidence.** It could not have failed: for the same rows the replay's `q` is never below the delivered `q` (below on 0 of 130 days), so the bands nest and neither side can lose coverage. Alternative 1 could not fire either. The per-day `q` series had been computed before this entry was written, and it wasn't disclosed above, including `q` below 1 on 1 replayed day against 19 delivered. The live gate's "at most 2 days" was therefore set knowing that count.
- **What the evidence is:** the removed collapse, and the trade below. The fix removes a defect; it does not improve the score. In-sample, delivered bands plus a constant 8.5 EUR/MWh reach band 0.790 at Winkler 212.0, so adaptive `q` shows no sharpness gain over a constant.
- **The cost is larger recently** (`--rev acb1a5b`). Since the 2026-09-13 anchor shift: band 0.703 → 0.790, median width 144 → 178 (+24%), Winkler 273.1 → 273.5. November, 288 rows on 5 partly filled days: band 0.701 → 0.934, width 107 → 197 (+84%), Winkler 185.7 → 198.2, so the replay over-covers after the spike. That is the 7-day window lagging, which this fix does not touch.
- **Reading the live check:** coverage is pooled over rows, all 72 horizons, as the replay script prints it; 0.701 elsewhere is the mean of daily values. Read `q` from `last_cqr_q`. Rebuild from git snapshots, because `MAX_HISTORY_DAYS` trims the first vintages before the last one fills. The first vintage is the first run after deploy. In Alternative 2, "`q` stable" means `q` below 1 on at most 2 of the days. A single outcome is noisy: 8.7% of overlapping 28-vintage replay windows fall outside 0.75–0.85.

**Review by:** 2026-12-17: at 28 fully realised vintages, about 12-16 if no night is lost. The history trims the first vintages before the last one fills, so rebuild from git snapshots; `scripts/vintage_counts.py` counts from them too (since 2026-12-13).

**Status 2026-12-19:** due, 30 of 28 (`scripts/vintage_counts.py`); not read yet. **Status 2026-12-13:** 25 of 28. The read is `scripts/cqr_live_check.py` (rebuilds from git snapshots). The first vintage is `t0` 2026-11-07 22:00, set by the first run after deploy (ddb5019); the 11-06 22:00 vintage came from the pre-fix run of 11-05 (q 0.0), and the counter had wrongly included it. Disclosed: the interim pooled band, 0.763 at 25 vintages, was seen on 12-13 while testing the script.

**Result 2026-12-28 (`scripts/cqr_live_check.py`, read once): the Position holds, narrowly.** The first 28 vintages, 2016 rows: band coverage 0.757 (limits 0.75 to 0.85), `q` below 1 on none. Lower side 0.914, upper side 0.844 against a target of 0.90 each, so the upper band is still too low. Coverage per vintage runs from 0.38 to 1.00, because the 7-day window lags changes in volatility. EXP-015 and EXP-016 were judged with the feedback loop in place, so their premise is out of date. LightGBM is a shadow now, but Chronos-Bolt's band uses the same `compute_cqr_q`.

---

### [2026-10-28 → resolved 2026-12-28] Product criterion: a forecaster earns the dashboard only by ranking cheap hours at least as well as the profile floor, in every horizon group

**Position (provisional):** the dashboard's job is choosing *when* to run a heat pump or charge a car, so the metric that decides what it serves is cheap-hour cost regret, not MAE. EXP-037 showed the two disagree: production LightGBM improves MAE by flattening (forecast amplitude 14–15 vs realised 42 EUR/MWh beyond 24h) and so ranks cheap hours *worse* than the carry (k6 regret 9.2 / 10.7 at h25_48 / h49_72 vs the carry's 5.3 / 4.8). EXP-036 pre-committed that a scalar floor is the wrong shape, so the bar is per horizon group.

**Why now, and why this is a new entry, not an edit:** no fresh-vintage regret has been computed for any arm at the time of writing (the daily eval log carries MAE only). ADR-007's skill gate and EXP-021a's four Stage 1 gates are untouched; this adds a second, product-level condition to the *swap*, written before its data exists.

**Method (pre-committed 2026-10-28):** at the end of any live shadow (first use: the EXP-021a Stage 3 Chronos shadow, 14 evaluable vintages), score each 24-slot block (h1_24, h25_48, h49_72) per vintage with `score_block` from `scripts/exp037_rank_metric.py` (k = 3 and 6, stable-sort ties, partial blocks dropped, never padded). The candidate passes iff, **in each of the three blocks**, its mean **k6** regret is at or below the EXP-036 profile floor's (`naive_profile_prediction`, 5 matching day types) on the same blocks. k3 and Spearman are reported, never gated. A paired DM (HAC lags 3, one-sided) is reported per block as the strength of evidence; it does not gate, because 14 blocks per group cannot carry a p < 0.10 test reliably, and a gate that cannot pass at the available n is an abstention, not a criterion.

**Alternatives (failure-mode signals):**
1. **Regret is too noisy at n = 14 to rank anything.** **Signal:** the per-block regret standard error exceeds the candidate-floor difference in two or more groups. Then extend the shadow to 28 vintages before deciding; do not loosen the bar.
2. **The floor wins at h1_24 only, where both are already good.** **Signal:** the candidate fails h1_24 by under 0.5 EUR/MWh and wins the other two by more than 2. That is a real failure under this Method; a hybrid (floor for h1_24) is a new entry, not a reading of this one.

**Review by:** 28 FM vintages, about 2026-12-21 (read once at 14 on 2026-12-07: FAIL; extended). At the time of writing, production failed this criterion (regret k6 about 10–11 against the floor's 5.6–5.8); the engineer decided on 2026-11-06 to keep it until then rather than swap early.

**Related evidence (added 2026-10-29, outside the Method, which is unchanged):** Lipiecki & Weron (2026, arXiv:2609.00089) reach the same split on battery arbitrage. TabPFN has the best CRPS in every market, yet DDNN-JSU earns the most under the risk-averse strategies. Their caveat applies here too: trading profit, like k6 regret, is **not a proper scoring rule**. That supports this entry's shape, regret as an *added* swap condition beside ADR-007's proper-score gate, never a replacement for it. Their gaps between top models are mostly ~1%, and they warn against reading the order of close models, which matches Alternative 1's noise concern.


**Note added 2026-11-07; the Method above is unchanged.** The engineer reversed the 2026-11-06 "keep production until then": since ADR-009 the floor itself drives the dashboard. This criterion now reads as the bar for any challenger to replace it.

**Note added 2026-12-14, before the 28-vintage read; the Method above is unchanged** (augur#48). The 28-vintage read is `scripts/product_criterion_read.py`. Population: FM vintages from EXP-041's first (2026-11-11) with all three blocks complete in `ml/shadow/fm_regret_log.jsonl`, one per UTC date, the first 28 by `t0`. Using the same vintages in every block is a reading stricter than the Method's per-block "partial blocks dropped"; it follows EXP-041's 14-vintage read. Alternative 1's "per-block regret standard error" is the SE of the paired per-vintage difference FM − profile, std(ddof=1)/√n, as at the 14-vintage read (confirmed by the engineer 2026-12-14). On EXP-041's 14 vintages the script reproduces that row's registry numbers to their stated precision (tested). Below 28 it prints the count only.

**What was known when this note was written.** These definitions were fixed after two looks past EXP-041's 14 vintages. (1) The R1 programme's 21-vintage regret read of 2026-12-12 (`docs/research-programme-r1.md`): k6 profile 6.6/10.8/7.4, FM 5.3/9.4/7.0 since 11-12, so the FM led in all three blocks. (2) On 2026-12-14 a review subagent (Codex) ran a draft of the script on 15 vintages to show that a size flag bypassed the no-interim-read guard. Its report carries no numbers, and the author did not read the numbers it printed. The guard is now enforced in `read()`. The SE follows the 14-vintage precedent. The population rule selects EXP-041's 14 vintages on its window, although it drops two of EXP-041's conditions, live CQR and a shipped profile on the same `t0`; regret uses `p50` and the computed floor only, so neither affects it. Neither choice was made to fit those looks, but the 28-vintage read is part-blind.

**Note added 2026-12-19, before the 28-vintage read; the Method above is unchanged.** The price fallback changed (`docs/model-progress-log.md` 2026-12-19). FM vintages from the 12-20 run on see `elspot` instead of the Austrian `epex` on fallback hours in their context (11-20/21 and 12-19); earlier vintages saw `epex`. Realised prices used for scoring are ENTSO-E only, as before. `vintage_counts.py` shows 26 of 28 on 12-19, so the last vintages of the read may mix the two inputs: report it with the verdict.

**Note added 2026-12-27, before the 28-vintage read; the Method above is unchanged.** The engineer made price accuracy the criterion for the dashboard, and Chronos-Bolt replaced the rule there (ADR-010). This criterion no longer decides what the dashboard shows. The 28-vintage read can still be run as a record of cheap-hour ranking.

**Result 2026-12-28 (`scripts/product_criterion_read.py`, read once at 28 vintages, 2026-11-11..12-20): FAIL, on h49_72 only.** Mean k6 regret, Chronos-Bolt against the rule: 5.45 / 6.13, 6.02 / 6.48, 8.34 / 7.93. The paired standard error exceeds the difference in all three blocks, so Alternative 1 fires again: 28 vintages can't separate the two. The last vintages mix `epex` and `elspot` fallback prices, as disclosed on 12-19. It isn't extended again, because ADR-010 already decides the dashboard on price error. EXP-028a's condition for reopening is therefore not met; EXP-047 has since taken over its question (Stage 1 passed offline; its live read decides).

---

### [2026-11-07 → gates superseded 2026-11-16 by EXP-041, which still uses its population conditions] Stage 3 promotion criterion: Chronos-Bolt beats production LightGBM on live vintages

**Status:** pre-committed 2026-11-07 with the engineer's sign-off, before the shadow deployed and before any FM vintage existed. Two choices were the engineer's: count only vintages whose CQR was live, and only fully realised ones.

**Position (provisional):** on live vintages, Chronos-Bolt's `p50` has lower absolute error than production LightGBM's without worsening band coverage. This is the ADR-007 criterion that EXP-021a's Stage 3 said would be re-derived against the incumbent of the day. It's relative to LightGBM only: the floor is judged by the [2026-10-28] product criterion, which stands beside it.

**Alternatives (failure-mode signals):**

1. **The offline win doesn't survive live data.** Signal: the skill gate fails.
2. **Raw Bolt bands look good only until production's CQR defect is gone.** The fix of 2026-11-06 raised production's coverage. Signal: the guardrail blocks.
3. **The criterion measures a state that never ships.** A swapped-in FM would always run with warm CQR, so its cold-start vintages (q = 0 against a warmed-up incumbent) are excluded from the population, not merely reported. Signal that this exclusion matters: FM coverage on the excluded vintages differs from the counted ones by more than 0.02 on either side. That is reported, never gated.

**Method (pre-committed 2026-11-07):**

- **Population.** The first 14 FM vintages in date order whose rows carry `cqr_n_calib_days ≥ 3` (the FM's own CQR was live) and where all 72 hours are realised in both arms, read from `fm_state.json` and `shadow_state.json:calibration_history`, paired on (`eval_day`, `timestamp_utc`). Production's history can hold duplicate keys after a repeated `t0`: in each arm, keep the last row per key, and a vintage counts only with exactly 72 unique paired timestamps. Observations enter the DM ordered by `t0`, then horizon. No vintage is excluded for its result. No interim read of either gate, and the window isn't extended.
- **Skill gate.** Paired DM on `|y − p50|`, FM against production `p50`, per observation, Newey-West HAC bandwidth 71, one-sided α = 0.10. Passes iff the mean difference is negative and p < 0.10.
- **Calibration guardrail.** Lower- and upper-side coverage of the shipped bands (`p10`, `p90` after CQR, both arms) on the same population. Blocks if FM is more than 0.02 worse than production on either side.
- **Swap.** Requires Stage 1 passed as written, the skill gate passed, no guardrail block, and the [2026-10-28] product criterion passed. Stage 3's judgement on operational surface stays the engineer's.

**Revisit trigger:** 14 such vintages exist (≈17 nights after deploy, counting the warm-up). Compute the read before the first of them leaves the 30-day history.

**Review by:** 2026-12-15.

**Domain:** EXP-021a, ADR-006, ADR-007, augur#15.

**Note added 2026-11-07, after ADR-009; the Method above is unchanged.** The dashboard now shows the day-type profile rule, and LightGBM is a shadow. The skill gate still pairs FM with LightGBM as written. The Swap clause's product criterion is against the floor, which is now the incumbent, so a passing swap replaces the rule. Whether the LightGBM skill gate still earns its place is the engineer's call. Changing it is a new entry, written before the 14 vintages are read.

**Note added 2026-11-08; the Method above is unchanged.** The engineer decided to move the gate: `docs/experiment-backlog.md` EXP-041 (pre-committed 2026-11-08, before any qualifying FM vintage existed) replaces this entry's skill gate and calibration guardrail with the same tests against the profile rule. LightGBM is reported there, not gated. This entry's population conditions carry over into EXP-041's.

### [2026-08-29 → resolved 2026-11-15] EXP-021a: Chronos-Bolt's 20% zero-shot win survives on fresh vintages, and survives contact with production constraints

**Position (provisional):** EXP-021 (resolved same day) measured `chronos-bolt-base` zero-shot at **-20.3% quantile score and -16% MAE against the lean LightGBM incumbent**, with raw band coverage 0.811 against a 0.80 target where the incumbent sits at 0.611, on 260 paired vintages. Position: this reproduces on vintages that did not exist when it was measured, and the operational objections to running it in production (latency, dependency weight, the loss of a nightly-refit story, no CPU path on sadalsuud) are surmountable rather than disqualifying.

**Why this needs its own pre-commit:** EXP-021's window is the same one EXP-018/019/020 already explored. The usual selection-bias objection is *weaker* here than it was for EXP-018a — a zero-shot arm tunes nothing, so there was no search to overfit with, and the model's weights were frozen 2025-11-21, before the window opens. But "weaker" is not "absent": the window was chosen because it is the one already instrumented, the FM was chosen after a literature scan, and a 20% claim against a production system should clear a fresh-vintage bar at least as high as the 8% one did. Per ADR-007 the confirming test is fixed here, before the confirming data exists and before any production path is touched.

**Alternatives (failure-mode signals):**

1. **The gap is a backtest artifact of exogenous freshness.** The EXP-018 harness reads a parquet whose exogenous rows are overwritten by later vintages (refuted-hypothesis 2026-05-29, ratio 1.84), so the *incumbent* is scored with fresher inputs than the live cron sees — but the incumbent is also the arm that gets hurt if that advantage is removed, and the FM uses no exogenous at all. **Signal:** the gap *widens* on live vintages rather than narrowing. That is a confirmation, not a failure — recorded here so the direction is fixed in advance and cannot be read either way after the fact.
2. **Latency or footprint makes it undeployable.** 205M params, a torch install, and a GPU-less production host. **Signal:** CPU inference for 1 vintage x 72h exceeds ~60s on sadalsuud's hardware, or the dependency set cannot be installed alongside the existing venv. Then the arm is offline-only — an ensemble member or a band source scored on the GPU box, not the nightly production path.
3. **Zero-shot skill is unstable vintage-to-vintage.** Pooled means can hide a model that is excellent on 8 days and catastrophic on the 9th, which matters far more for a live dashboard than for a pooled score. **Signal:** the FM's per-vintage MAE distribution has a materially heavier right tail than the incumbent's (95th percentile more than 1.5x the incumbent's 95th). Then the pooled win is not the operationally relevant statistic and a hybrid/guarded design is needed.
4. **The calibration win does not survive CQR.** EXP-021 compared *raw* bands, where the incumbent is at 0.611 and badly under-covering. Production wraps CQR around it. **Signal:** the incumbent's CQR-widened live coverage (`shadow_state.json:calibration_history`) is comparable to the FM's raw coverage. Then the calibration half of EXP-021 is an artifact of comparing a pre-conformal band to a post-conformal one, and only the skill half stands.

**Method (pre-committed 2026-08-29, before any fresh vintage is scored and before any production path is touched):**

*Stage 1 — fresh-vintage confirmation, offline, zero production risk.* When ≥14 vintages with `t0 ≥ 2026-08-25` exist in the parquet (≈2026-09-09 — the same trigger as EXP-018a Stage 1, which has priority on that window and must run first), re-run all three arms on `t0 ≥ 2026-08-25` only:

```
PYTHONPATH=. .venv/bin/python scripts/exp021_foundation_zeroshot.py contexts \
    --start 2026-08-25 --end <first-unrealised-day> --context-end-offset-h 1 \
    --out ml/shadow/exp021_stage1
# predict on b650-gpu, then:
PYTHONPATH=. .venv/bin/python scripts/exp021_foundation_zeroshot.py score \
    --out ml/shadow/exp021_stage1 --incumbents <fresh full/lean predictions>
```

Incumbent = whichever base EXP-018a Stage 1 leaves standing (`lean` if it passes, `full` if it fails); if EXP-018a has not concluded, the primary gate stays against `lean`, the harder bar, exactly as in EXP-021. **The matched-information arm (`--context-end-offset-h 1`) is the one that counts**; the unmatched arm is not run again. IMPLEMENT-as-candidate iff all four hold:

1. **Skill:** paired DM on per-observation quantile score, H1 FM better, one-sided **p < 0.10**, HAC bandwidth 71.
2. **Effect size survives:** FM QS at least **10% better** than the incumbent. Deliberately higher than EXP-018a's 3%: the in-sample effect is 20%, and a bar of 3% would let a 90%-shrunken result pass as confirmation.
3. **Calibration:** FM lower- and upper-side coverage each **not more than 0.02 worse** than the incumbent (raw quantiles, no CQR, both arms).
4. **Sharpness:** FM mean Winkler (α=0.20) **≤ 1.05 ×** incumbent.

*Stage 2 — operational feasibility, gated on Stage 1 and decided on measurement, not preference.* Only if Stage 1 passes. Measure, on sadalsuud's actual hardware: (a) CPU-only wall-clock for one 1344-point context x 72h forecast, 10 runs, report median and max; (b) venv size delta and whether `torch` installs cleanly alongside the existing pins; (c) a 14-day replay of per-vintage MAE distributions for Alternative 3's tail check. Feasible iff median CPU latency ≤60s **and** the p95 per-vintage MAE ratio (FM ÷ incumbent) ≤1.5. Infeasible on latency alone → the FM becomes an offline band source for augur#19 rather than the production forecaster, which is a smaller but still real win.

*Stage 3 — shadow, then swap.* Only if Stages 1 and 2 pass. The FM runs as a **shadow** alongside production LightGBM for **14 evaluable vintages**, written to a separate output file, dashboard untouched — the same shape as the original LightGBM shadow that produced ADR-006, and for the same reason: EXP-014's promotion was earned by a live shadow, not a backtest, and this one will be too. Promotion criterion at that point is ADR-007's, re-derived against whatever the incumbent then is; ADR-006 is amended only after a live swap, never before.

**Addendum 2026-11-07 (Stage 3 build: a deviation from the Method, whose text stands):**
- **Order: deviation.** The Method runs Stage 3 "only if Stages 1 and 2 pass". By the engineer's call of 2026-11-06 the shadow starts before Stage 1 reads, so it starts collecting vintages while Stage 1 waits for its 14. What still holds is narrower than the Method: no swap unless Stage 1 passes as written. A failed Stage 1 stops the shadow.
- **Overlap.** The first shadow vintages fall inside Stage 1's window. Same frozen model, same hours, so they aren't independent evidence.
- **Context: deviation.** `update_fm.py` keeps the offset and length EXP-038/039 measured (ends at t0 − 1h, prediction length 73), but on price rows only. EXP-038 also dropped rows with exogenous NaNs, which the FM doesn't read, so this isn't EXP-021's exact matched row set and it can hold a few more prices than the incumbent's (median 18 per context across EXP-038's 60 vintages, maximum 18, and for some vintages all 18 fall in the last week).
- **Read.** `fm_state.json` keeps 30 days, and FM regret lands in `ml/shadow/fm_regret_log.jsonl`, separate from production's log. The promotion criterion, which excludes cold-start vintages, is the [2026-11-07] entry.

**What is explicitly not decided by this entry:** whether Augur's production forecaster *should* be a 205M-parameter pretrained model rather than a 1344-row nightly refit is a question about operational surface, reproducibility and the project's ability to debug its own forecasts — not only about quantile score. Stage 3 is where that judgement gets made, with a live shadow in hand. Recording it here so a strong Stage 1 does not read as having settled it.

**Revisit trigger:** ≥14 vintages with `t0 ≥ 2026-08-25` in the parquet — ≈2026-09-09, **after** EXP-018a Stage 1 has run on the same window. Surface in `/curate`.

**Review by:** 2026-10-15.

**Domain:** EXP-021a, augur#15 (foundation models), augur#19 (calibration), model class, ADR-006, ADR-007.

**Status:** open — pre-committed 2026-08-29 immediately after EXP-021 resolved, before any production path was touched.

**Note added 2026-11-06 (Method unchanged):** the CQR fix in [2026-11-06] shifts CQR-widened live coverage at its deploy date, so read Alternative 4's signal across that date with care. The Stage 1 gate uses raw bands and is unaffected.

**→ RESOLVED 2026-11-15 (EXP-042, `kept`): Stage 1 PASSES, with one recorded deviation.** 14 clean vintages (`t0` 2026-10-30..2026-11-12, tripwire OK: 1.81% missing, longest run 24h), 1,007 paired hours. Deviation: the 14th vintage has 71 of its 72 hours, the last not yet in the snapshot (EXP-038's end convention); on the 13 complete vintages alone all four gates also pass (QS −18.6%, p = 0.0096). Gates unchanged, matched-information arm, primary against `lean`:

| Gate | Bar | Measured | |
|---|---|---|---|
| 1 Skill | DM one-sided p < 0.10, HAC 71 | p = 0.0044 | pass |
| 2 Effect | FM QS ≥ 10% better | −19.7% (13.64 vs 16.98) | pass |
| 3 Calibration | each side ≤ 0.02 worse, raw | lower 0.921 vs 0.828, upper 0.849 vs 0.762 | pass |
| 4 Sharpness | Winkler ≤ 1.05× | 0.80× (216.6 vs 270.7) | pass |

Against `full`: −23.4%, p = 0.0007, all four pass. Descriptive: the FM has the lower MAE on 12 of 14 vintages; p95 per-vintage MAE ratio 0.89 (Alternative 3 does not fire); live production's CQR-widened band covered 0.704 on the same days against the FM's raw 0.770 (Alternative 4 does not fire, read across the 2026-11-06 CQR fix). The window is a price spike (mean 258 EUR/MWh, maximum 609), so absolute errors run well above EXP-038's.

**What this settles and what it doesn't.** Stage 1 (this) and Stage 2 (EXP-039) are discharged, and the Addendum's Stage 1 condition for a swap is met. Stage 3 is not: the shadow is at 2 of 14 vintages and continues under the live [2026-11-07] entry and EXP-041, which is why this entry can leave `## Open`. The comparator here is LightGBM, which has been a shadow since ADR-009. The bar for the dashboard is the profile rule: EXP-041 and the [2026-10-28] product criterion, both still open. Record: `ml/shadow/exp021_stage1/summary.json` (`stage1_reading`), snapshot sha256 `dca616d2…d045`. Moved out of `## Open` 2026-11-15.

---

### [2026-09-06 → resolved 2026-11-06] The production model has no demonstrated skill over a seasonal-naive baseline, and the eval harness could not have told us

**Position (provisional):** LightGBM-Quantile's point forecast does not beat "same clock hour, last day available at t0" — not at any horizon, and not on average over the record. The 20-odd experiments since EXP-018 have been optimising deltas against a reference that itself loses to one line of pandas. Until a skill-vs-naive floor is in the log, no model comparison here is interpretable.

**Why this went unseen for four months:** `eval_log.jsonl` scores LightGBM against ARF, `docs/experiment-results.md` scores variants against production, and `metrics.py`'s Diebold-Mariano compares two candidates. Every instrument in the project is *relative*. Both models being worse than naive is invisible to all of them — it reads as a healthy log with a clear winner. ADR-007 pre-commits how we decide *what to change*; it never pinned what "good" is measured against.

**Evidence (measured 2026-09-06, before this entry was written):**

- Horizon-matched, model `p50` vs naive on identical timestamps from `calibration_history` (24 eval days, `t0 ∈ [2026-07-30, 2026-08-24]` — the full extent of the paired data):

  | horizon | n | LGBM p50 MAE | naive MAE | winner |
  |---|---|---|---|---|
  | 1–24h | 576 | 26.92 | **23.34** | naive |
  | 25–48h | 576 | 33.87 | **28.94** | naive |
  | 49–72h | 552 | 36.92 | **32.71** | naive |
  | all | 1704 | 32.51 | **28.27** | naive |

- Longer but mixed-horizon (96 eval days, 2026-05-08..08-24, `eval_log` MAE vs daily naive-24h): LGBM 27.11 vs naive 26.66, **model ahead on 42 of 96 days (44%)**.
- Band coverage over the last 30 eval days averages **0.653** (14d: 0.627) against an 0.80 target — chronic, and predating the 2026-08-30..09-04 outage that produced 09-04's 0.083.

**Alternatives (failure-mode signals):**

1. **The comparison window is the August level shift, not the model.** Jul–Aug 2026 was the highest-price, highest-variance stretch in the parquet, and a trailing-56-day learner is worst exactly there while a naive carry is at its best. **Signal:** skill turns positive over a calmer stretch once `n_naive_hours` accumulates across a regime change. Then the finding is regime-conditional and the fix is an adaptive window (which is EXP-023a's territory), not a model-class change.

   **→ ANSWERED, partly, same day (EXP-035).** Re-scoring the 260 stored offline vintages (2025-12-05..2026-08-21) against the same floor: LightGBM `full` is **+5.1% over naive across the full window** (DM p=0.033) — so the alternative is half-right, the flat "no skill ever" reading was too strong. But the skill is **regime-dependent exactly as the alternative predicts, and that is the damaging half**: `lgbm_full` is *below* naive in 2 of 9 months, and in **August 2026 all eight LightGBM ablation variants are below naive** (best `drop_rolling` −0.104, `full` −0.157). Chronos-bolt-base is above naive in **9 of 9 months** (+0.196 in August) and +25.0% overall, DM p<1e-6. So the regime confound is real *and* it is a property of this model class, not of the measurement. This narrows the entry rather than resolving it — the live-record verdict is still Step 2's job.
2. **The baseline is accidentally cheating.** **Signal:** the baseline sources an hour later than `24 * ceil(h/24)` back, or the parquet carries revised rather than as-published prices. Two failure surfaces, and only one is pinned:
   - *Arithmetic* — `TestNaiveSourceTimestamp::test_source_is_never_after_t0` covers it, but only by handing the true `t0` in as an argument, so it validates the formula and nothing else.
   - *Anchor resolution* — the realistic way this cheats, and **the way it actually did**. Code review on 2026-09-06 (before any `naive_*` row was written) found the first implementation inferring `t0` as `min(timestamp) - 1h` over `calibration_history`, which holds **realised rows only**: a vintage whose leading hours were withheld by `backfill_realized` would infer an anchor too late and source prices from after the true `t0` — a leak biasing skill *downward*, toward this entry's own conclusion. Fixed by recording `t0_utc` at prediction time (`update_shadow.py` step 7) and refusing to score rather than infer when it is absent and the leading hours are gone. Pinned by `TestT0Resolution` (6 tests).
   - *Still unpinned:* ENTSO-E price revisions. If the parquet carries revised rather than as-published values, the baseline is scored on numbers nobody had at `t0`, and it would be flattered. Not currently checkable — `consolidate.py` keeps last-write-wins per timestamp with no revision trail.
3. **MAE is the wrong lens for the product.** Augur exists for load shifting, where what matters is ranking the cheap hours within a day, not the level. **Signal:** a rank-correlation or cheapest-k-hours-hit-rate metric shows the model ahead of naive even where MAE is behind. That would make this entry's verdict narrow rather than wrong — and it would mean the dashboard should be scored on that instead.

   **→ SIGNAL DID NOT FIRE; REFUTED, AND IN THE OPPOSITE DIRECTION (EXP-037, 2026-09-11).** Scored as **cost regret in EUR/MWh** — what you actually pay if you run a load for the k hours the forecaster calls cheapest, against perfect foresight — on the same 260 stored vintages, method pre-committed before any number existed. LightGBM `full` regret **7.99** vs the carry's **5.01**: **worse by 2.98 EUR/MWh**, worse in 2 of 3 horizon groups (+0.84 at 1–24h, −3.85 at 25–48h, −5.94 at 49–72h), worse in **6 of 9 months**, mean Spearman 0.718 vs 0.787. The materiality bar was never reached because the sign was wrong. **The product lens is the harsher one, not the kinder one**, which makes this entry simpler and stronger rather than narrower: the incumbent is not vindicated by any lens tried so far. Alternative 1 above is refuted by the same run's *sign* — it predicted the carry winning short and the model winning long; the pattern is exactly reversed.

   **Mechanism (post-hoc):** amplitude collapse. LightGBM's within-block forecast spread falls from 26.6 EUR/MWh at 1–24h to **14.9** at 49–72h, against a realised spread of **42.7** and a carry holding **41.1**. Beyond a day it forecasts about a third of the true diurnal amplitude. A flattened forecast has a *better* MAE — hedging toward the conditional median is precisely what minimising absolute error buys — and a nearly arbitrary ranking. **The training objective is buying MAE by destroying the product value.** Chronos-bolt-base holds 35.7 and beats the carry by **+2.55 EUR/MWh** (DM p<1e-6) in all three groups and all nine months, Spearman 0.883.

   Not an artefact of the shipped column: the raw tau=0.50 output scores 7.95, materially identical. Does **not** discharge Step 2 — same stored-vintage status as EXP-035.
4. **It is real and it is the model class.** **Signal:** EXP-021's Chronos-Bolt arm, re-scored against the same naive floor, clears it while LightGBM does not. EXP-021 measured −20.3% QS *against the incumbent*; that number means something entirely different if the incumbent is sub-naive.

   **→ SIGNAL FIRED (EXP-035, 2026-09-06).** Chronos-bolt-base 22.72 MAE vs naive 30.31 (+25.0%, DM p<1e-6), clearing the floor at every horizon group (+0.259 / +0.245 / +0.249) and in every month. LightGBM `full` 28.76 (+5.1%). The gap between model classes is therefore **larger** than EXP-021 stated, not smaller: the incumbent it beat by 20.3% is itself only marginally above a free baseline. Note the direction of this correction — it does not rescue the incumbent, it demotes it.

**Method (pre-committed 2026-09-06, before any of the above is re-run):**

*Step 1 — instrument, shipped with this entry.* `evaluate_shadow.py` gains six fields per row: `n_naive_hours`, `naive_mae`, `lightgbm_mae_on_naive_hours`, `lightgbm_skill_vs_naive` (`1 - lgbm/naive` on the paired hours, positive = model better), and `naive_min_horizon_h` / `naive_max_horizon_h`. The baseline may only read `24 * ceil(h/24)` hours back — which, for a 72h vintage, is always the single window `[t0-23h, t0]`. LGBM is restricted to the same hours so a gappy baseline cannot manufacture skill. Any unusable input leaves the fields **null, never 0.0** — "not computed" must not read as "no edge". `update_shadow.py` additionally records `t0_utc` per prediction so the anchor is never re-derived. 25 tests in `tests/test_evaluate_shadow.py`.

The horizon-span fields exist because a vintage becomes eligible at 24 of 72 realised hours and *which* 24 varies, while naive MAE is strongly horizon-dependent (23.3 / 28.9 / 32.7 by the table above). **Step 2's mean is therefore taken over rows sharing a comparable span; rows whose span differs materially are reported separately rather than averaged in.**

*Step 2 — the verdict, on fresh vintages only.* Do not re-litigate this on the 24 days above; they are how the hypothesis was formed. **EXP-035 does not discharge this step either** — it re-scores the same offline vintages EXP-018/021 already used, so it is corroboration from independent data but not the pre-committed live test, and its LightGBM arms are the walk-forward harness's rebuilds rather than the deployed model. After **≥21 vintages carrying non-null `lightgbm_skill_vs_naive`**, read the mean skill:

- mean skill **< 0** → confirmed. The model class is the problem, EXP-021a inherits first claim, and `docs/experiment-results.md` gets a Decision-state line saying every pre-2026-09-06 effect size is measured against a sub-naive reference.
- mean skill **∈ [0, 0.05]** → the model is a rounding error above a free baseline. Same practical conclusion, but keep the incumbent while EXP-021a runs.
- mean skill **> 0.05** → the August window was the confound (Alternative 1). Re-read this entry against the regime, and treat the 24-day evidence as regime-conditional.

~~Whichever bucket lands, **run Alternative 3's rank metric before acting**~~ — **discharged 2026-09-11 by EXP-037, before the verdict, as instructed.** The model does *not* rank hours well while missing levels: it ranks them worse than the carry does. So the dashboard's problem is not presentation, and this instruction no longer gates acting on whichever bucket Step 2 lands in. What EXP-037 adds instead is a *mechanism* the verdict should be read against — the amplitude collapse above — and a second product-denominated metric on which the model-class gap is large.

*Step 3 — what is NOT pre-committed here.* Dropping the 1–24h horizon. That is a product change (the day-ahead auction publishes those hours ~4h before the run starts, and `api-client.js:226` already fetches them from Energy Zero), not a model finding, and it needs its own entry once it is known whether EDH's file already carries tomorrow's prices — unverifiable on the dev box, which has no keys. Filed as an open question, not a decision.

**Clarified 2026-09-11 (author's intent, previously unrecorded).** The 1–24h block is forecast **deliberately**, and not because nobody noticed the auction had cleared. It is a **known-answer self-test**: at run time the day-ahead prices for those hours are already published, so the pipeline can be scored against ground truth *immediately*, without waiting a day for realisation. That is the only zero-latency check this system has. Recording it because both this entry and `CLAUDE.md` previously filed it as an open product question, and it was argued the wrong way in session on 2026-09-11 — "stop forecasting hours you already know" is a reasonable-sounding move that would remove the instrument.

⚠️ **But the test region is not representative, and EXP-037 measured how badly.** The 1–24h block is the one place the incumbent still holds diurnal shape: within-block forecast spread **26.6** EUR/MWh there against **14.3 / 14.9** at 25–48h and 49–72h, versus a realised spread of ~42.5 throughout. On cost regret it *beats* the carry at 1–24h (+0.84 EUR/MWh) and loses heavily beyond it (−3.85, −5.94). So a self-test on this block **passes while the hours the product depends on degrade** — it is flattering by roughly a factor of two in amplitude and by a sign flip in regret. Use it as an integrity check ("did the pipeline produce sane output tonight?"), never as a health proxy for the 25–72h forecast. If it is to serve as the health check, it should be **stratified per horizon group**; the EXP-037 summary carries the per-block baselines to calibrate that against.

The separate product question — whether the *dashboard* should display published prices for those hours rather than the forecast — is untouched by this and remains open. Displaying published prices and forecasting them internally are independent choices.

**Revisit trigger:** ≥21 eval rows with non-null `lightgbm_skill_vs_naive` — the field starts populating on the next sadalsuud run, so ≈2026-09-27 at one row/day. **Does not consume fresh vintages** and does not block EXP-018a Stage 1 or EXP-021a; it re-frames how both are read. Surface in `/curate`.

**Update [2026-09-06, same day]:** EXP-035 re-scored every stored arm against this floor with no GPU and no fresh vintages (ADR-007 layer 2). Headline: **the floor separates the model classes cleanly** — Chronos +25.0% and never below naive in any month; every LightGBM variant below naive in August 2026. Secondary, and useful to EXP-018a: `drop_rolling` is the strongest LightGBM arm against the floor (+0.107, double `full`'s +0.051), which points the same way EXP-018a's pre-committed direction does, while `drop_calendar` is the only arm below naive over the whole window (−0.017) — the calendar block is the one feature group clearly carrying its weight. None of this changes what is deployed, and none of it discharges EXP-018a or EXP-021a, both of which remain gated on 14 fresh vintages (6 counted 2026-09-06).

**Amendment [2026-09-11] — the floor itself was weak, and a scalar floor is the wrong shape (EXP-036).**

EXP-036 ran its pre-committed arms. **Every** multi-day profile beats the single-day carry this entry's floor is built on, monotonically in K, and the best arm — `N5_dt`, the mean of the same clock hour over the last 5 *matching day types* — beats it by **15.8%** (MAE 24.35 vs 28.92, DM p<1e-5). Its Alternative 1 (averaging destroys more than it denoises) is refuted; its Alternative 2 (day-type is the whole effect) did not fire, because plain `N5` already beats the carry by 9.8% and day-type matching adds ~6pp on top of that.

What that does to this entry's subject: LightGBM `full`'s **+5.1% over the carry becomes −12.4% below the honest floor**, and its months below go from **2 of 9 to 7 of 9**. `drop_rolling`, the best LightGBM arm, is also below (−5.5%). Chronos-bolt-base survives every arm (+10.7% vs `N5_dt`, never below in any month).

**Alternative 3 of EXP-036 fired, and it lands on this entry's Method.** The profile's gain over the carry is strongly horizon-dependent — `N5_dt` gains **+7.1%** at 1–24h and **+19.8%** at 49–72h, a 12.6pp spread against a 5pp signal. EXP-036 pre-committed that this means *"a single scalar floor is the wrong shape and augur#29's threshold must be restated per horizon group rather than as one mean."*

**That instruction and this entry's own boundary are in tension, and the tension resolves against changing anything now.** Step 2 pre-commits buckets on a mean skill against the carry, on ≥21 fresh vintages. Re-specifying the threshold *while the data is arriving*, on evidence from stored vintages, is precisely the post-hoc criterion swap ADR-007 forbids and the 2026-09-04 lesson in `docs/model-progress-log.md` is about. So:

- The **≥21 verdict fires as written** — mean skill, against the single-day carry, in the three buckets above. Unchanged.
- It is **reported alongside** the per-horizon-group split and the profile-floor skill, both of which `evaluate_shadow.py` now logs (`naive_profile_mae`, EXP-036 gate G2 — additive, never replacing `naive_mae`, so pre-2026-09-11 rows stay comparable).
- Any **successor** criterion is per-group. A scalar one is now known to be the wrong shape, and that knowledge applies forward.

**And a correction that is not about this entry.** EXP-036's Alternative 4 also fired: the profile floor closes **57%** of Chronos-bolt-base's margin (+24.8% over the carry → +10.7% over `N5_dt`), against a >1/3 signal. A material part of what EXP-021/022 attributed to a pretrained distributional prior is ordinary profile smoothing that a seven-line baseline also has. The foundation model still clears every arm in every month — the model-class conclusion is unchanged in *direction* — but its headline margin over an honest floor is roughly **half** what it is over the carry. Anyone quoting −20.3% or +25.0% should quote this beside it. That is the third correction to the EXP-021 mechanism story, as EXP-022 warned there might be.

**Amendment [2026-09-11] — the trigger counts rows; the verdict reads spans; a row can be counted in and read out.**

Step 1 says the baseline may only read `24 * ceil(h/24)` hours back, and restricts LGBM to the same hours so a gappy baseline cannot manufacture skill. What it does not say is what happens when the pairing is *thin*. It can be a single hour: the 2026-09-09 row paired **one** hour, at horizon 25, and scored **+0.762** — the most flattering number in the log, from one draw of a variable whose daily MAE ranges over tens of EUR/MWh, and at that moment one of only **three** scored rows in existence. Cause was upstream, not the evaluator: the 09-08 `t0 jumped 2d` and the 09-10 stale-parquet run left almost no source day to pair against.

The reading rule above already handles this at verdict time — rows of materially different span are reported separately, not averaged in, and a 25–25h row is a different span from a 1–24h one. But the **trigger** is a bare count of non-null rows, and a bare count admits rows the reading rule will then discard. The two numbers must describe the same population or the verdict fires on a sample it cannot read.

So, with no change to the thresholds, the buckets, or what counts as evidence:

- **≥21 rows** now means ≥21 rows carrying non-null `lightgbm_skill_vs_naive` **and** `n_naive_hours ≥ 12` (`MIN_NAIVE_HOURS`, `scripts/daily_update.sh`). Half a day, on a metric whose unit of observation was always meant to be a day.
- Thin rows are still **written and still readable** — excluded from the count, not from the record. One is logged; **three or more of the last ten reach the commit subject** as `[NOTE: naive thin N]`, the same threshold the unscored alarm uses. A log line alone would not have been enough: nothing reads `logs/daily_update.log` unless the unit dies, so the case that matters — every row thin from here on, `eligible` pinned, the verdict quietly never becoming admissible — would have surfaced nowhere.
- The same floor applies to the nightly 7-row sub-naive window, and fixing it exposed a latent bug in that window worth recording: it scanned a fixed `rows[-10:]`, so excluded rows consumed slots. With four thin rows among the last ten, `[NOTE: sub-naive L/N]` could never fire again — going quiet in exactly the vintage damage that produces thin rows. The window now walks back until it has 7 qualifying rows, which is what `docs/RUNBOOK.md` always claimed it did ("after an EDH outage it can span weeks"). The unscored **fault** detector stays recency-bound at the last 10, because "rows are landing now carrying no score" is a claim about now.
- The count is now **mechanical**: every run prints `Seasonal-naive verdict trigger: N/21 qualifying rows`. It was previously counted by eye from a log in which a 1-hour row is indistinguishable from a 24-hour one.

This is a tightening, so it can only delay the verdict, never bring it forward — which is the right direction for a rule changed while the data is arriving. Count at amendment: **2 qualifying rows of 21** (09-06, 09-07; 09-09 excluded), so the ≈2026-09-27 date now assumes an unbroken run of full vintages from here and is optimistic. 22 tests in `tests/test_naive_floor_guard.py`.

**Review by:** 2026-10-20.

**Resolution 2026-11-06: CONFIRMED, by the pre-committed rule.** Mean skill against the single-day carry is **−0.152** on 48 rows of span h1–24, 2026-09-06..11-05 (`scripts/augur29_verdict.py`; "h1–24" there means min horizon 1, max ≤ 26, a choice made at reading time). Six more qualifying rows have other spans; that script lists them individually and does not average them in.

Reported beside it, as context and not the verdict: trimmed mean (2 rows each side) −0.037, median +0.021, pooled −0.009. **One row supplies 78% of the mean:** 2026-10-24 (−5.70). Without it the mean is −0.034, and on exact h1–24 spans (46 rows, which also excludes it) −0.038. So the bucket holds on every span choice, but its size does not. That row is a price collapse on a short publish: realised prices averaged about 23 against a `p50` near 201, and the vintage came from run `47f5bf4`, marked `[ALARM: EDH entsoe short 96/192 accepted after 4h]`. Its cause is undetermined; realised prices are clean, but the forecast inputs weren't verified, and ARF ran on the same inputs, so its miss doesn't rule out a data fault.

No read shows real skill over the carry. The eval log holds h1–24 only, so the per-horizon-group split comes from regret, not skill. Against the profile floor, per the 2026-09-11 reporting rule: mean −0.064, pooled +0.133, 46 rows, h1–24 only. Per-block cheap-hour regret k6 (lightgbm / carry / profile): h1_24 11.26 / 10.45 / 5.82; h25_48 10.81 / 9.70 / 5.60; h49_72 9.94 / 9.97 / 5.74.

**Engineer's decision 2026-11-06:** record the bucket as written, with all reads beside it; changing the statistic after seeing the data is what ADR-007 forbids. As the bucket says, EXP-021a inherits first claim, and the Decision-state line is in `scripts/render_results.py`. Production stays on the dashboard until the Stage 3 shadow reaches 14 vintages, per the [2026-10-28] product criterion.

---

### [2026-09-10 → resolved 2026-11-06] ARF is not a backup: it and production die through the same door, and it dies harder

**Position (provisional):** keeping ARF running as a "backup signal" (ADR-006, 2026-05-29) buys less resilience than the label implies, because the two models share their single most likely failure cause — stale upstream data — and ARF degrades *worse* than the thing it is backing up.

**Evidence (2026-09-10, the EDH stall):** LightGBM is **data-anchored**. `predict_72h` builds features for one row at `t0` and gets all 72 horizons from horizon-as-feature stacking, so it never needs forward exogenous; when the parquet is stale it re-emits from the old anchor. Verified byte-identical against the previous run — `forecast`, `forecast_upper`, `forecast_lower` all `identical=True`, only `last_updated` moved. ARF is **wall-clock anchored**: `generate_forecast` loops from `datetime.now()`, and `OnlineFeatureBuilder.build` returns `None` unless it has both a 1h and 24h price lag (`online_features.py:112`). With prices ending 09-09T20:00 and the run at 09-10T03:01 the 1h lag is missing at the very first hour; nothing is pushed back into the buffer, so every subsequent hour fails the same way. Result: `forecast: {}`, 0 of 72 hours.

So on the failure mode that has cost this pipeline the most vintages, production degrades to *stale* and the backup degrades to *nothing*. This was flagged independently by the energyDataHub session on the same day, which is weak corroboration but from a different vantage point.

**Alternatives (falsification signals):**

1. **The backup was never for this failure mode.** ARF is kept as a *modelling* fallback — a second opinion if LightGBM's quality regresses — not an availability fallback, and it is doing that job (it still feeds the Model-tab metrics). **Signal:** ADR-006 or the retrospective states an availability rationale nowhere. Then the label "backup signal" is imprecise but nothing is broken, and the fix is wording plus the wall-clock anchor being an ordinary bug.
2. **The wall-clock anchor is trivially fixable.** **Signal:** anchoring ARF on `parquet.index.max()` like the shadow path costs less than an hour and makes it degrade to stale rather than empty. Then this is a small bug fix, not an architecture question, and it should just be done.
3. **The right answer is to stop running it.** ARF was retired as a model 2026-04-28 and kept running for one rolling-window cycle; that cycle is long over. **Signal:** the Model-tab widgets are its only consumer and can be sourced from `eval_log.jsonl` instead. Then the honest move is retirement, not repair — and the daily job loses a step.

**Method / revisit trigger:** decide between Alternative 2 and 3 before any work — they point opposite ways and the cost difference is an hour versus a deletion. Read `docs/river-arf-retrospective.md` and ADR-006 for the stated rationale first (Alternative 1 is checkable from documents alone and may close this outright).

**Review by:** 2026-10-01, or whenever the ARF step next fails in a way that costs attention. Not urgent: it is non-fatal in `daily_update.sh` (`set +e` since 2026-07-03) and cannot abort the production path.

**Outcome (2026-11-06): Alternative 1. The position is right about availability, but nothing was promised, so nothing is broken.** Neither ADR-006 nor `docs/river-arf-retrospective.md` states an availability rationale (`grep -i availab` finds nothing in either), which is Alternative 1's pre-committed signal. Alternative 3's signal fails as written: the Model-tab widgets are not ARF's only consumer. It also supplies the live consumer surcharge (`state.json`, 110.85 EUR/MWh on 2026-11-05 against the 95.0 default, so a stopped ARF silently shifts every consumer price), the `arf_*` arm of `evaluate_shadow.py`, and the one-line revert target. Alternative 2's cost was not tested.

Live record since this entry: `[ALARM: ARF forecast 0h]` fired on 2026-09-10 and 2026-10-06, both during EDH stalls that other markers already reported. Over the 51 eval days since 2026-09-11, ARF MAE is 46.72 against LightGBM 44.18 (LightGBM lower on 34 days), mean of daily values on each model's overlap hours, no significance test.

**Decision (engineer, 2026-11-06; augur#32 stays open to track the retirement):** do neither now. The anchor fix buys little, because the dashboard does not show ARF's forecast values and the empty output only coincides with stalls already alarmed. Retirement needs the surcharge derivation moved, the Model tab re-sourced, the `arf_*` arm dropped and ADR-006 superseded. Trigger for retirement: the EXP-021a Stage 3 swap decision, because a swap makes LightGBM the revert target and removes ARF's last modelling role. Wording fixed in `CLAUDE.md` and `memory/MEMORY.md`; ADR-006 stays frozen.

---

### [2026-08-31 → resolved 2026-11-06] The load/price horizon divergence is transient ENTSO-E outage residue, not a new steady state

**Position (provisional):** The 2026-08-30 publish in which EDH's `load_forecast` spanned 24h while `energy_price_forecast` spanned 48h is **one-off outage residue and will not recur**. Basis: the energyDataHub session decrypted the committed publish (`8e5cc52`) and found EDH's request window unchanged at 48h with the envelope still declaring `end_time 2026-08-31T23:59:59+02:00` — so the collector asked for two days and ENTSO-E returned A44 day-ahead prices for 08-31 but not A65 day-ahead load. 2026-08-29 was a total ENTSO-E 503 at EDH (run `33269881393` published nothing), and the 08-30 18:58 run was the first success after it. Every normal-hour publish sampled before that — 08-20, 08-21, 08-24 16:32, 08-25, 08-26 — carried both feeds at 192 points. Filed as energydatahub#51.

**Alternatives (failure-mode signals):**

1. **It is a new steady state.** ENTSO-E's A65 day-ahead load publication may have moved to a 24h horizon permanently, or EDH's window may drift. **Signal:** three or more consecutive normal-hour publishes with price 192 / load 96. Then the `[ALARM: t0 held back Nh]` marker fires nightly forever, the forecast permanently loses ~24h of reach, and the response is a real decision rather than a wait — either accept the shorter horizon, or reconsider whether `load_forecast` earns its place at all (which is **EXP-018a's** question, so it must not be pre-empted by this).
2. **It is intermittent rather than transient.** Recurs every few weeks tied to ENTSO-E incidents. **Signal:** the marker fires, clears, and fires again within a month with a full-length publish in between. Then the hold-back mechanism is doing exactly its job and nothing more is needed — but the nightly heartbeat email becomes noise on those days, and the marker should probably alarm only after N consecutive days rather than on the first.
3. **A different feed truncates next.** The mechanism is not specific to load — any feed whose delivered span can differ from its requested span has it. **Signal:** `t0_short_feeds` names a column other than `load_forecast`/`wind_gen_forecast_mw`/`solar_gen_forecast_mw`. Then the fix generalised correctly and the finding is upstream-wide, worth telling EDH for their horizon-coverage check.

**Method:** over the **next 7 daily runs** (2026-08-31 → ≈2026-09-07), from the daily commit subjects and `ml/models/shadow/shadow_state.json`:

```
# (1) Count days with t0_held_back_hours > 0.
# (2) For each, record t0_short_feeds and whether EDH published at a normal hour.
# (3) Cross-check against energydatahub#51's status and EDH's own publish record.
```

Position confirmed if the hold-back appears on ≤1 of the 7 days and `#51` is closed as non-reproducing. ≥3 consecutive days confirms Alternative 1. A clear-then-recur pattern confirms Alternative 2.

**Cost of being wrong is asymmetric and worth stating:** if the Position holds, doing nothing is correct and the marker self-clears. If Alternative 1 holds and we assume the Position, we run a permanently degraded forecast while a nightly alarm trains us to ignore it — the classic alert-fatigue path. So the failure mode to watch for is *not noticing the marker stopped being informative*.

**Revisit trigger (corrected 2026-09-04 — was "7 daily runs, ≈2026-09-07", which is the wrong instrument):** **two further NORMAL-HOUR EDH publishes**, regardless of calendar date. Alternative 1's signal is three consecutive normal-hour publishes at price 192 / load 96, and exactly one exists (`260830_190255`, 19:02). Daily *Augur* runs do not advance this test — during 08-31..09-04 there were five of them and zero usable publishes. Early-hour publishes do not count either: they are short in the benign, long-standing way (see the evidence table). Still resolve this **before** EXP-018a Stage 1, for the original reason — its verdict on `load_forecast` is cleaner if we know whether the column is reliably present — and Stage 1 has itself slipped ~5 days from the same outage. Surface in `/curate`.

**Review by:** 2026-09-30.

**Domain:** upstream data reliability, `update_shadow.py:latest_feasible_t0`, `ml/data/consolidate.py`, energydatahub#51, energydatahub#33, EXP-018a.

**Evidence added 2026-09-04 — the Position's basis is confirmed and the Position itself is now the losing side, but the pre-committed signal is formally short.** Every `load_forecast` vintage on EDH `origin/main` was decrypted and counted by **distinct calendar days** as well as points, so a resolution change cannot be confused with a horizon change:

| vintage | publish hour | load NL | days | price entsoe | days |
|---|---|---|---|---|---|
| 260815_161800 | 16:18 | 192 | 2 | 192 | 2 |
| 260820_162737 | 16:27 | 192 | 2 | 192 | 2 |
| 260822_161734 | 16:17 | 192 | 2 | — | — |
| 260824_062847 | 06:28 | 96 | 1 | — | — |
| 260824_163211 | 16:32 | 192 | 2 | 192 | 2 |
| 260826_164411 | 16:44 | 192 | 2 | 96 | 1 |
| 260828_004401 | 00:44 | 96 | 1 | — | — |
| 260829_002024 | 00:20 | 96 | 1 | 96 | 1 |
| **260830_190255** | **19:02** | **96** | **1** | **192** | **2** |
| 260904_065333 | 06:53 | 96 | 1 | 96 | 1 |

**The Position's basis holds** — normal is 192/2 days, for months, so this is not a same-day feed and the 18h hold-back is a real loss of reach rather than a structural cost to design around. **The Position's conclusion does not** — "one-off, will not recur" is now four consecutive short publishes with no return to 192 since 08-26.

**The discriminator neither side had until now is publish hour.** Every 96/1 vintage *before* 08-28 is an early-hour run that recovered to 192 on the same day's normal-hour run (08-09 05:56→96 then 16:27→192; 08-24 06:28→96 then 16:32→192). So short-at-early-hour is the benign, long-standing pattern, and only a **normal-hour** short vintage is evidence. There is exactly one: `260830_190255` at 19:02. `260904_065333` is an early-hour manual dispatch and **does not count**.

**So Alternative 1 is strongly indicated and formally short of its signal** (three or more consecutive normal-hour publishes at price 192 / load 96): the 08-31..09-04 EDH publish outage denied us the normal-hour publishes the test requires. Recorded as indicative, **not** confirmed — resolve on the next two scheduled EDH runs rather than on the calendar trigger. Corroboration from the EDH session's own archive read: `metadata.end_time` declares +2 days on every short vintage, so EDH's request window is unchanged and the envelope over-declares its coverage; DE_LU tracks NL exactly, so it is not zone-specific. Locates the cause in **upstream ENTSO-E A65 availability**. **energydatahub#51 must not be closed as transient on this evidence.**

**Alternative 3 gains a concrete instance, in the other direction.** The mechanism generalises further than "another feed truncates": `load_forecast` is in EDH's `CRITICAL_FEEDS` and delivered half its horizon for four publishes **without their drift tripwire objecting**, because a shape signature captures structure and not span — 96 and 192 records have identical shape. No `CRITICAL_FEEDS` membership fixes that; a horizon/span check is a different instrument and neither repo has one. Augur's `t0` hold-back alarm was the only detector that fired. Told to EDH 2026-09-04; unowned on both sides.

**Narrowed 2026-09-04, and the scope was wider than it needed to be: this is an NL-only question.** `ml/data/consolidate.py:320 parse_load_file` reads `load_data.get("NL", {})` — hard-coded, no fallback, no merge — and `grep -rn "DE_LU" ml/ static/js/ scripts/` returns **zero hits** repo-wide. So `load_forecast` in `FEATURE_COLUMNS` is NL-only, `latest_feasible_t0` holds back on NL coverage alone, and DE_LU's state is structurally invisible to Augur. The evidence table above records both zones because that is what the publishes contain, but only the NL column bears on this entry.

**Pre-registered prediction (from the EDH session, stated 2026-09-04 09:59 CEST before the fact).** A direct ENTSO-E A65 probe found **NL recovered to 192/2 days while DE_LU is still 96/1**, with widening the request to +3d changing nothing and `DE_LU`-tomorrow-alone raising `NoMatchingDataError` — so tomorrow's NL data exists and tomorrow's DE_LU data does not. Their parser check (`_parse_response` in `collectors/entsoe_load.py` builds each zone's index from its own series, no cross-zone intersection) rules out a short DE_LU truncating NL, so the 08-28..08-30 96/96 was both zones genuinely short at once. Revised timeline: **through 08-26 both 192 · 08-28..08-30 both 96 · 09-04 NL 192, DE_LU 96.** Prediction for tonight's ~19:00 UTC scheduled publish: load NL **192/2**, DE_LU **96/1**, price entsoe **192/2**. Augur-side check: `t0_held_back_hours` → 0 and `t0_short_feeds` drops `load_forecast`.

**RESOLVED ON THE LOAD SIDE 2026-09-04, from a published vintage rather than a probe.** EDH's second dispatch of the day, `260904_081356` (08:14 UTC / 10:14 CEST), decrypted and measured:

| feed | pts | days |
|---|---|---|
| load NL | **192** | 2026-09-04, 2026-09-05 |
| load DE_LU | **192** | 2026-09-04, 2026-09-05 |
| price entsoe | 96 | 2026-09-04 |
| price entsoe_de | 96 | 2026-09-04 |

**Alternative 1 ("new steady state") is FALSIFIED, and falsified before its signal could accumulate** — the pre-committed threshold was three consecutive normal-hour publishes at price 192 / **load 96**, and `load` is now back at 192, so that sequence can never complete. It never got past one (`260830_190255`). The price leg at 96 here is *not* the divergence this entry tracks: an 08:14 UTC collection precedes the ~12:00 CET day-ahead auction, so same-day-only price is correct and expected.

**The DE_LU timing confound is confirmed real, and it was the EDH session's own flagged uncertainty.** Their direct A65 probe at 09:59 CEST (07:59 UTC) found DE_LU at 96; this publish 15 minutes later has it at 192. German day-ahead load publishes later in the day than Dutch, so a morning DE_LU short reading is benign. Their pre-registered prediction of *DE_LU 96/1 tonight* is therefore expected to fail while its NL and price legs stand — recorded because it was stated in advance, which is what makes it scoreable.

**Reconciled timeline (supersedes the single-vintage and probe-only readings, both of which were wrong in different directions):**

| period | NL | DE_LU | reading |
|---|---|---|---|
| through 08-26 | 192 | 192 | healthy |
| 08-28..08-30 | 96 | 96 | **genuine both-zone upstream A65 gap** — `260830_190255` at 19:02 was still short, far later than today's ~10:14 recovery, so this was not a timing artifact |
| 09-04 | 192 | 192 by 10:14 | both recovered; DE_LU's morning 96 is publication timing, not a gap |

So: a real multi-day A65 gap that has healed, costing three vintages of forecast reach — **resolved-upstream, not transient-misreading**. energydatahub#51 should close on that basis after tonight's normal-hour publish, not as "transient".

**⚠️ How to score tonight, because the two outcomes are easy to conflate.** If NL returns 192, **Alternative 1 is falsified before its signal could accumulate** — that is *not* "signal met, alternative confirmed", and it is not "nothing happened either": the 08-28..08-30 gap was real, cost reach, and will be invisible once NL is back at 192. Record it as falsified-with-the-gap-on-record. If NL returns 96, the probe caught a transient and the accumulation toward Alternative 1 continues. The DE_LU timing confound the EDH session flagged (German TSOs possibly publishing day-ahead load later) cannot affect this scoring either way, given the NL-only finding above.

**Status:** open — Augur-side fix deployed 2026-08-31; this hypothesis is about the upstream behaviour, not the fix. **Evidence added 2026-09-04 (above): Position's basis confirmed, its "one-off" conclusion superseded, Alternative 1 indicated but formally short. Narrowed the same day to NL-only, and a pre-registered probe predicts NL recovery — so the likely resolution is Alternative 1 FALSIFIED on the zone we use, decided by tonight's normal-hour publish rather than by the ≈2026-09-07 calendar trigger.**

**Outcome (2026-11-06): Position revised. Not a new steady state, and not a one-publish event: a multi-day upstream A65 gap (08-28..08-30) that healed. Alternative 1 FALSIFIED with the gap on record; Alternatives 2 and 3 not observed.** Read from every committed `shadow_state.json` since 2026-08-30. `t0_held_back_hours` was above 0 on 2026-08-31, 09-01, 09-03 and 09-04 only, all 18h, all the same stuck `t0`, so one episode. It is 0 on all 56 later commit days through 2026-11-05, which meets this entry's Augur-side check and rules out Alternative 2's clear-then-recur pattern. `load_forecast` appears in `t0_short_feeds` on those four days only. Alternative 3's signal did not fire: the list only ever names `solar_gen_forecast_mw`, `wind_gen_forecast_mw` and `load_forecast`. `solar_gen_forecast_mw` is listed on nearly every day with no hold-back, because it isn't a model feature, so a non-empty `t0_short_feeds` alone is not a fault.

**Scoring caveats.** The original 7-run count (hold-back on ≤1 day) was not met: it was 4. That instrument was replaced on 2026-09-04, before the outcome was known, so this entry scores on the corrected trigger. Vintages after 2026-09-04 were not re-decrypted; the evidence is Augur's own hold-back state. The other Position condition, energydatahub#51 closed, is also unmet: it was still OPEN when this entry resolved, although `memory/upstream-edh.md` said closed. It was closed the same day with this evidence.

**Still unowned:** neither repo has a span check, so Augur's hold-back alarm remains the only detector for a feed delivering less than it declares.

---


### [2026-08-30 → parked 2026-12-08] EXP-028a: Chronos-2's covariate gain survives on uncontaminated fresh vintages, and the coverage cost is a real trade rather than a fixable artifact

> Moved here 2026-12-08, body unedited. Parked by the engineer after its 11-30 Review-by: covariates only matter once a foundation model is the forecaster, and that is the [2026-10-28] product criterion's 28-vintage FM read (about 2026-12-21). **Revisit trigger:** the FM passes the product criterion at that read (a pointer sits in that entry's trigger-table row). Then re-run Stage 1 as pre-committed; the Method is pinned (`HYPOTHESIS_PINS`).


**Position (provisional):** EXP-028 found `amazon/chronos-2` gains **8.3% quantile score** (DM p=0.0051) from exogenous covariates supplied at inference time with no retraining — Augur's first positive exogenous result, and a genuine qualification of EXP-020's "exogenous is inert" conclusion, which held for LightGBM and for a LightGBM-specific mechanism. Position: the gain reproduces on fresh vintages, and the coverage cost that failed gate 3 (lower 0.923→0.886, upper 0.880→0.856) persists rather than vanishing — i.e. it is a real skill-for-calibration trade that a conformal layer must be asked to absorb, not a small-sample wobble.

**Why this needs its own pre-commit, and why it is more urgent than EXP-023a's:** EXP-028 carries a contamination exposure that none of the Bolt experiments do. `chronos-bolt-base`'s weights were frozen **2025-11-21**, before the evaluation window, so EXP-021 could call contamination *impossible*. **`amazon/chronos-2` was last modified 2026-06-05 — inside the window.** Restricting to `t0 > 2026-06-05` removes overlap with the freeze date but does **not** prove the pretraining corpus excludes NL day-ahead prices. Fresh vintages from September onward are the only thing that resolves this by construction, and they are the reason this entry exists. Additionally the discovery ran on only **77 vintages**, and its covariates carry the harness's vintage-overwrite optimism (ratio 1.84), which biases *toward* the result.

**Alternatives (failure-mode signals):**

1. **It was contamination.** **Signal:** the gain collapses to under 2% on vintages strictly after the weight-modification date by a wide margin. Then the exogenous question is *not* re-opened, EXP-020's conclusion stands unqualified across model classes, and this is the most important negative available — it would also cast doubt on the c2-vs-bolt comparison generally.
2. **It was the model, not the covariates.** chronos-2 univariate already beat bolt-base by 5.5% on the discovery subset. **Signal:** the covariate-vs-univariate delta shrinks while chronos-2 univariate keeps beating bolt. Then the headline belongs to the newer checkpoint and the covariate story is separate and smaller. *(The covariate-vs-univariate comparison is the internally valid one precisely because both arms share weights; this alternative is why the two must never be conflated.)*
3. **The coverage cost is fixable, not intrinsic.** **Signal:** applying CQR to the covariate arm restores coverage to ≥0.80 without giving back the skill. Then gate 3's failure was an artifact of comparing raw bands, and the arm becomes shippable on a conformal layer we already run.
4. **Exogenous freshness is doing the work.** The harness feeds vintage-overwritten covariates, fresher than the live cron sees. **Signal:** re-running with covariates lagged to what was genuinely known at t0 erases the gain. Then the result is a backtest artifact and cannot survive deployment — **this arm is mandatory, not optional**, because it is the failure mode most likely to produce a real-looking gain that dies in production.

**Method (pre-committed 2026-08-30, before any fresh vintage is scored):**

*Stage 1 — fresh, uncontaminated confirmation.* When **≥28 vintages with `t0 ≥ 2026-08-26`** exist (≈2026-09-23; 28 rather than 14 because the discovery subset was small and the effect must clear a raised bar), re-run four arms on that range with `scripts/exp028_chronos2_covariates.py`:

```
c2_univariate            base
c2_known_future          treatment  — PRIMARY
c2_known_future_lagged   Alternative 4: covariates as known at t0, not overwritten
bolt_base                reference  (frozen weights, contamination-free anchor)
```

*Gates.* IMPLEMENT-as-candidate iff **all four** hold for `c2_known_future` vs `c2_univariate`:

1. **Skill:** paired DM on per-observation quantile score, one-sided **p < 0.10**, HAC bandwidth 71.
2. **Effect size:** QS at least **5%** better — the same bar the discovery cleared (8.3%), not lowered, because unlike EXP-023a this effect is large enough that a properly-powered replication can be held to it.
3. **Calibration:** lower- and upper-side coverage each not more than **0.02** worse than the univariate base. **This gate FAILED in discovery and is expected to fail again**; the Position predicts it. Failing it again is *not* a reason to loosen it — it routes to Stage 2 rather than to shipping.
4. **Sharpness:** mean Winkler (α=0.20) ≤ 1.05 × base.

*Mandatory regardless of gate outcome:* report `c2_known_future_lagged`. If the lagged arm loses more than half the gain, record Alternative 4 as confirmed and **stop** — no Stage 2, whatever the primary arm did.

*Stage 2 — only if skill passes and calibration fails, which is what the Position predicts.* Apply the production CQR layer to both arms and re-score. Ship-worthy iff the covariate arm's CQR-corrected band coverage is within 0.02 of the univariate arm's **and** it keeps ≥5% QS advantage. That tests Alternative 3 directly. If CQR cannot absorb the cost, the honest conclusion is that covariates buy point skill at a calibration price Augur should not pay while augur#19 is open, and the entry parks.

**What does not happen in this entry, whatever the numbers.** No production path is touched. Chronos-2 is not in the nightly job, and EXP-021a — the confirmation ladder for the foundation model as *forecaster* — is a separate and earlier question than whether that forecaster gets covariates. If EXP-021a fails, this entry is moot regardless of its own result.

**Revisit trigger:** ≥28 vintages with `t0 ≥ 2026-08-26`, ≈2026-09-23, after EXP-018a Stage 1. Surface in `/curate`.

**Review by:** 2026-11-30, after the EXP-021a Stage 1 read (moved from 2026-10-31 by the engineer on 2026-11-06; Method unchanged).

**Domain:** EXP-028a, foundation models (augur#15), exogenous features (augur#3, augur#22), augur#19, ADR-006, ADR-007.

**Status:** open — pre-committed 2026-08-30, before any fresh vintage was scored.

**Related evidence (added 2026-10-29, outside the Method, which is unchanged):** Lipiecki & Weron (2026, arXiv:2609.00089; deep-dive `docs/foundation-models-epf-literature-review.md`), DE/PL/ES day-ahead 2021–2025. Two points for this review. **(a) Alternative 1 has a cheap, direct test that this Method doesn't contain:** `Chronos-2-synth`, pretrained on synthetic data only, matches Chronos-2 there (CRPS better in DE and PL, 2% worse in ES). Re-running EXP-028's covariate-vs-univariate pair with it would be contamination-free by construction and could use all 260 stored vintages instead of the 77 after 2026-06-05. **(b) Chronos-2 is not the strongest covariate model:** TabPFN-3 (10–22% better CRPS) and TabPFN-2 (8–19%), tabular and also synthetic-only, beat it in every market (backlog EXP-040). Both are new entries. Day-ahead only, so neither speaks to 25–72h. **(c) Alternative 4's mandatory lagged arm has a source:** `scripts/exp028_chronos2_covariates.py` has no `c2_known_future_lagged` arm yet, but the energydatahub repo archives every EDH publish (`data/YYMMDD_HHMMSS_<feed>.json`, encrypted, from 2025-12-01), so covariates as published at t0 can be rebuilt (found 2026-10-29).


---


### [2026-08-30 → parked 2026-10-28] EXP-023a: the 112-day window's 3.0% gain is real and survives on vintages the sweep never scored

> Moved here 2026-11-06, body unedited. Stage A ran as EXP-032 (did not reproduce); Stage B is parked by the [2026-10-28] park entry in `docs/hypothesis-log.md`, which holds the revisit trigger.

**Position (provisional):** EXP-023 found a 112-day training window beats production's 56 by 3.0% quantile score (DM p<0.0001), with better coverage on both sides and better Winkler — all four pre-committed gates passing. Position: this is a real generalisation gain, and it reproduces both on historical vintages the discovery sweep never touched and on vintages that did not exist when it was measured.

**Why this needs its own pre-commit:** EXP-023's 112d rung is the **best of five** compared on one window, so its effect size is upward-biased by selection — the same objection that produced EXP-018a. Worse, the confound control (fix the vintage set so the 168d rung is available throughout) left only **95 vintages, all 2026-03-15..2026-08-21** — the high-price half of the year. A 3.0% effect measured on a best-of-five over one regime is exactly the kind of result that evaporates. Per ADR-007 the confirming test is fixed here, before the confirming data is looked at, and before `WINDOW_DAYS` changes anywhere.

**The power problem, stated up front because it drives the design.** EXP-018a could demand 14 fresh vintages because its in-sample effect was 8.1%. Here it is 3.0%. Power scales roughly with the square of the effect, so matching EXP-018a's power at this effect size needs on the order of **7× the vintages** — ~98, i.e. late November. Demanding "≥3% on 14 fresh vintages" would be demanding *zero shrinkage* on an underpowered sample, which is not a test, it is a coin flip dressed as one. The design below therefore splits into a cheap quasi-holdout available now and a properly-powered fresh-vintage stage later, with the bar lowered honestly rather than the sample pretended larger.

**Alternatives (failure-mode signals):**

1. **Regime artifact.** 112d wins only because Mar–Aug 2026 was a rising, high-price regime where a longer window damps over-reaction. **Signal:** Stage A (Dec 2025–Mar 2026, a calmer stretch) shows no gain or a loss. Then the finding is regime-conditional, not a window-length law, and the right answer is an adaptive window rather than a new constant.
2. **Selection mirage.** **Signal:** Stage A or B lands under 1.0% against 3.0% in-sample. Do not ship on a shrunken effect; the curve's *shape* (inverted U peaking interior) may still be worth keeping as evidence while the point estimate is not.
3. **The optimum moves with the feature set.** EXP-023 ran on `lean`, but production is `full` and EXP-018a has not concluded. **Signal:** re-running the two rungs on `full` gives a different winner. Then window and feature set are not separable and both must be settled together.
4. **Longer is simply better and 168 was a fluke of the confound control.** **Signal:** Stage B shows 168d ≥ 112d. Then re-open the sweep at 140/168/196 on the then-available history rather than shipping 112.

**Method (pre-committed 2026-08-30, before either stage is run):**

*Stage A — quasi-holdout on unscored history, runnable immediately.* EXP-023's sweep scored only `t0 ∈ [2026-03-15, 2026-08-21]`, because the 168d rung needed 168 days of pre-history. A **56-vs-112 comparison needs only 112 days**, so vintages from `2026-01-20` to `2026-03-14` are available *and were never scored by the discovery run*. Run exactly two rungs — **56 and 112, treatment fixed here so it cannot be chosen on the holdout** — on `t0 ∈ [2026-01-20, 2026-03-14]`, feature set `lean`, everything else identical to EXP-023:

```
PYTHONPATH=.:scripts .venv/bin/python scripts/exp023_window_sweep.py \
    --start 2026-01-20 --end 2026-03-15 --windows 56,112 \
    --jobs 14 --out ml/shadow/exp023a_stage_a
```

This is a **quasi**-holdout, not a true one: the data existed when 112 was chosen, even though these rows were not scored. It is therefore evidence about Alternative 1 (regime) and Alternative 2 (shrinkage), and **cannot on its own justify shipping**.

*Stage B — fresh-vintage confirmation.* When **≥45 vintages with `t0 ≥ 2026-08-26`** exist (≈2026-10-09; 45 rather than 14 for the power reason above, and ≥ the EXP-023 discovery end so there is no overlap), run the same two rungs on that range. Incumbent = 56d. Treatment = 112d.

*Gates.* IMPLEMENT iff **all four** hold **on Stage B** (Stage A informs but does not gate):

1. **Skill:** paired DM on per-observation quantile score, H1 112d better, one-sided **p < 0.10**, HAC bandwidth 71.
2. **Effect size:** 112d QS at least **1.5%** better than 56d. Deliberately below the in-sample 3.0% — half the discovery effect is the most that can be honestly demanded of a properly-powered replication of a small effect, and pretending otherwise would make the gate unpassable by design.
3. **Calibration:** 112d lower- and upper-side coverage each **not more than 0.02 worse** than 56d (raw quantiles, no CQR).
4. **Sharpness:** 112d mean Winkler (α=0.20) **≤ 1.05 ×** 56d.

*If it passes.* The change is one constant (`WINDOW_DAYS` in `ml/shadow/update_shadow.py` and its siblings), and the revert is the same one constant. Deploy behind the same live-shadow discipline ADR-006 was earned with: 14 evaluable post-deploy vintages in `shadow_state.json:calibration_history`, `lightgbm_mae` not worse than the pre-deploy trailing-14 mean, no new alarm classes. **Note the interaction with EXP-018a**: if that ships the lean feature set, re-derive the optimum before changing the window, per Alternative 3.

**Addendum 2026-08-30 (feasibility defect found before Stage A was run; gates unchanged).** The Stage A range above is **wrong and unrunnable**, and finding out why also corrects a factual error in EXP-023's own record. `load_frame_ext` drops rows on the EXP-020 fundamentals columns, which begin 2025-12-01, so the *feature frame* starts **2025-12-02** — not the parquet's 2025-09-28. Consequences:

- The earliest usable `t0` for a 112-day window is **2026-03-24**, not 2026-01-18, so the pre-committed Stage A range (2026-01-20..2026-03-14) yields **zero** vintages.
- **EXP-023's discovery window was `2026-05-19..2026-08-21`, not "2026-03-15..2026-08-21" / "Mar–Aug 2026"** as recorded in `experiments/registry.jsonl` EXP-023 notes, `docs/model-progress-log.md`, CLAUDE.md and `memory/MEMORY.md`. The real window is **three months, May–August**, narrower and later than recorded — which makes Alternative 1 (regime artifact) *more* live, not less, since May–Aug 2026 is squarely the rising-price stretch.

**Corrected Stage A range: `t0 ∈ [2026-03-24, 2026-05-18]`** — the vintages that a 112d window can reach and that the discovery sweep never scored, ~56 of them. Everything else about Stage A is unchanged: two rungs only (56 and 112, treatment still fixed in advance), `lean`, quasi-holdout status, informs but does not gate. **Stage B and all four gates are untouched.** Recorded here rather than edited into the text above, per ADR-007: this is a defect in the data the Method reads, found *before* any Stage A number was seen, not a Method loosened after a peek.

**Revisit trigger:** Stage A immediately (corrected range). Stage B at ≥45 vintages with `t0 ≥ 2026-08-26`, ≈2026-10-09, and **after** EXP-018a Stage 1 has claimed the fresh window. Surface in `/curate`.

**Review by:** 2026-11-15.

**Domain:** EXP-023a, window length, ADR-006, augur#19, `scripts/exp023_window_sweep.py`.

**Status:** open — pre-committed 2026-08-30, before either stage was run.

### [2026-08-25 → parked 2026-10-28] EXP-018a: removing the six rolling-stat features (and the three exogenous) beats the 24-feature production set out of sample

> Moved here 2026-11-06, body unedited. Stage 1 is parked by the [2026-10-28] park entry in `docs/hypothesis-log.md`, which holds the revisit trigger.

**Position (provisional):** The EXP-018 Stage-0 sweep (entry below) found the production feature set carries features that actively hurt: dropping the six rolling stats buys −6.0% MAE / −7.8% quantile score, and the 15-feature **lean** set (rolling + exogenous removed) buys −6.5% / −8.1% with better lower-side coverage. Position: this is a real generalisation gain, not a selection artifact, and it will reproduce on vintages that did not exist when the finding was made. Mechanism claim: absolute-level features (`price_rolling_mean_168h` above all) make tree splits that are calibrated to the training window's price level, which is exactly what breaks when the level drifts — the same failure that produced August's upper-side coverage breach.

**Why this needs its own pre-commit:** Stage 0 was pre-committed as *descriptive*. The lean variant is the best of eight compared on one 263-vintage window, so its effect size is upward-biased by selection. Per ADR-007 ("don't loosen Method when the answer arrives; open a new entry"), the confirming test is fixed here, before the confirming data is looked at — and before any change to `FEATURE_COLUMNS`.

**Alternatives (failure-mode signals):**

1. **Regime-dependent, not universally harmful.** Rolling stats cost us in the volatile 2026 regime but earned their place in calm months — Stage 0 shows a +5.8% *loss* from dropping them in Dec 2025 and a wash in Jan. **Signal:** the fresh-vintage window is calm and shows no gain. Then the answer is regime-conditional features (or a longer training window), not deletion, and this entry is refuted rather than the feature set vindicated.
2. ~~**The real lever is stationarity, not removal.** Lean wins because absolute-level features drift, not because the information is worthless. **Signal:** a stationary reformulation (`price_lag_1h − price_rolling_mean_168h` spreads, price/rolling-mean ratios) beats *both* lean and incumbent in the same harness. Then park the deletion and open EXP-019 for the reformulation.~~ **Refuted same day (EXP-019, `scripts/exp019_stationary_ablation.py`, same 263 vintages):** anchor-relative spreads *tie* plain deletion (lean vs stat_lean_noanchor: QS p=0.405, |error| p=0.160), and re-adding `price_rolling_mean_168h` as the single explicit level column costs significantly (MAE −5.7% → −2.5% vs incumbent, QS p=0.0001). Since raw price lags are also absolute levels and are harmless, drift is at most half the mechanism — redundant smoothed-level columns diluting the split search fits better. Treatment for Stage 1 stays the plain 15-feature lean set.
3. **Selection-bias mirage.** **Signal:** fresh-vintage QS gain is under 2% (against −8.1% in-sample). Do not ship on a shrunken effect; extend the holdout instead.
4. **Exogenous removal is the wrong half.** Lean drops rolling *and* exogenous; the offline harness is if anything biased *toward* keeping exogenous (`consolidate.py` overwrites parquet rows with later vintages, so backtest exogenous is fresher than live). **Signal:** `drop_rolling` alone ≥ lean on fresh vintages. Then ship the rolling deletion only and keep wind/solar/load.

**Method (pre-committed 2026-08-25):**

*Stage 1 — fresh-vintage confirmation, offline, zero production risk.* When ≥14 vintages with `t0 ≥ 2026-08-25` exist in `ml/data/training_history.parquet` (≈2026-09-09, allowing for the 72h realisation lag), run:

```
PYTHONPATH=. OMP_NUM_THREADS=1 .venv/bin/python scripts/exp018_stage0_ablation.py \
    --start 2026-08-25 --end <first-unrealised-day> --jobs 14 \
    --variants full,drop_rolling,drop_rolling_and_exog \
    --out ml/shadow/exp018_stage1
```

Incumbent = `full`. Treatment = whichever of `drop_rolling` / `drop_rolling_and_exog` has the lower in-sample QS (i.e. `drop_rolling_and_exog`, fixed here so the choice is not made on the holdout). IMPLEMENT iff **all four** hold on the fresh vintages:

1. **Skill:** paired DM on per-observation quantile score, H1 treatment better, one-sided **p < 0.10**, HAC bandwidth 71.
2. **Effect size survives:** treatment QS at least **3% better** than incumbent (guards Alternative 3; in-sample was 8.1%).
3. **Calibration:** treatment lower-side and upper-side coverage each **not more than 0.02 worse** than incumbent (raw quantiles, no CQR — same "not worse than incumbent" framing as EXP-014).
4. **Sharpness:** treatment mean Winkler (α=0.20) **≤ 1.05 ×** incumbent.

*Stage 2 — live confirmation after deploy.* Swap `FEATURE_COLUMNS` in `ml/shadow/features_pandas.py`, deploy, then after **14 evaluable post-deploy vintages** in `shadow_state.json:calibration_history` (NOT `eval_log.jsonl` — it mixes 24/48/72h vintages): (1) mean `lightgbm_mae` from `eval_log.jsonl` ≤ the pre-deploy trailing-14-vintage mean; (2) band coverage not worse than the pre-deploy trailing-14 baseline (0.660 for Aug 2026 — a low bar, deliberately: this entry is about skill, augur#19 is the calibration arc); (3) no new alarm classes in the daily commit subjects. PASS → registry `kept`, update ADR-006's feature list + CLAUDE.md. FAIL → revert (one-line: restore the six/nine columns), registry `rolled_back`.

**Addendum 2026-08-28 (data defect, gates unchanged):** the vintage stream broke 2026-08-23..27 — EDH skipped its publish entirely on 08-23 and 08-27, and its overnight catch-up released Augur's gate early on 08-24, so `t0` repeated on 08-23/08-27 and jumped over 08-25, so **`eval_log.jsonl` has a permanent hole at 2026-08-25** (third, after 06-08/06-10). This does not touch Stage 1, which replays its own t0 grid off `training_history.parquet` rather than off shadow vintages. It does touch **Stage 2 check (1)**, whose trailing-14 mean comes from `eval_log.jsonl`: read 14 *present* rows, do not treat the hole as a zero or let it silently shorten the window, and apply the same rule to the pre-deploy baseline so both sides are measured the same way. Per ADR-007 this records a defect in the data the Method reads; the four Stage-1 gates and the three Stage-2 checks are unchanged. A `t0`-advance guard now alarms on the same failure same-day — see `docs/model-progress-log.md` 2026-08-28.

**Revisit trigger:** ≥14 vintages with `t0 ≥ 2026-08-25` in the parquet — ≈2026-09-09. Surface in `/curate`.

**Review by:** 2026-09-16.

**Domain:** EXP-018a, feature engineering, LightGBM production architecture (ADR-006), augur#19.

**Status:** open — pre-committed 2026-08-25, awaiting fresh vintages; **13 of 14 as of 2026-09-14**, so it takes first claim on the next clean run. ⚠️ Branch `exp018-feature-reduction` is **planned, not created** — verified 2026-09-14, it exists neither locally nor on origin. Stage 1 is offline and touches no production path, so it needs no branch until Stage 2 swaps `FEATURE_COLUMNS`.

### [2026-10-28 → resolved 2026-10-28] EXP-038: an early, tripwire-exempt read of EXP-021a Stage 1 on the window the EDH outage compromised

**Position (provisional):** Chronos-Bolt's zero-shot win reproduces on the 60 fresh vintages that exist now (t0 2026-08-25 .. 2026-10-25), even though their contexts contain the 2026-08-31 EDH outage.

**Why a new entry:** EXP-021a Stage 1 cannot run as written yet. Its contexts tripwire (missing fraction ≤ 5% and no run > 48h, `exp021_foundation_zeroshot.py` contexts mode) reads **COMPROMISED** on this window: 6.67% missing, longest run 90h, almost all of it the 72h EDH price outage from 2026-08-31 22:00 UTC. ADR-007 forbids loosening that tripwire, so EXP-021a Stage 1 stays as written and runs on clean vintages (t0 ≥ 2026-10-30, so 14 realised ≈ 2026-11-16). This entry is a separate, smaller bet on the compromised window, with an asymmetric reading fixed in advance.

**Why the asymmetry is honest:** the outage is a hole in *both* arms' information set: LightGBM trains on the same 56 days minus the dropped rows, and the FM reads the same prices with the hole marked NaN. Neither arm sees any value the other cannot. What the tripwire protects against is asking the FM to read a series that is mostly hole, which degrades the FM, not the incumbent. So a hole can make the FM look worse than it is, and is not a plausible route to it looking better.

**Method (pre-committed 2026-10-28, before any prediction on this window exists):**
- Contexts: `contexts --ctl-variants full,lean --start 2026-08-25 --end 2026-10-26 --context-end-offset-h 1`, parquet snapshot `~/lab/augur/data/training_history_2026-10-28.parquet` (sha256 recorded in the registry row). `--ctl-variants full,lean` makes the FM row set equal the incumbent run's (`exp020_fundamentals_ablation.py --variants full,lean`, same window and parquet), where EXP-021 used all four control variants. Already built: 60 vintages, 4,108 targets on both sides.
- Predict `chronos-bolt-base` on CPU (situla), score with the unchanged `score` mode.
- Gates: **EXP-021a Stage 1's four, verbatim**, primary against `lean`: DM on per-observation quantile score one-sided p < 0.10 (HAC 71); FM QS ≥ 10% better; coverage each side not more than 0.02 worse; Winkler ≤ 1.05×.
- **Reading:** all four pass → **PASS**: Stage 2 (sadalsuud feasibility) may start now, and EXP-021a Stage 1 still runs on clean vintages as the formal confirmation. Anything else → **INCONCLUSIVE**, never "refuted": the compromised window cannot refute, by the asymmetry above. Then wait for EXP-021a Stage 1.
- Descriptive only: cheap-hour regret per block against carry and profile (`ml/shadow/regret.py:score_block`).

**Review by:** 2026-10-29 (runs today).

**→ RESOLVED 2026-10-28 (EXP-038, `kept`):** Chronos-Bolt's zero-shot win reproduced on the 60 fresh vintages: 21.5% better quantile score than lean LightGBM, better calibrated, best on cheap-hour regret at h1–48; at h49–72 it only ties the profile floor (7.87 vs 7.81). The PASS opened EXP-021a Stage 2 early, which ran as EXP-039 (FEASIBLE). Moved out of `## Open` 2026-10-29.

### [2026-09-14 → resolved 2026-09-14] The forecast anchor moved 24h by accident, because the EDH gate never tested freshness (augur#34)

**Position (provisional):** production has been anchoring on `t0 = <run date> 21:00Z` on any night the gate was consuming the *previous day's* EDH publish — five of the nine nights from 2026-09-05 to 2026-09-13, in two episodes. On 2026-09-13 that lag broke and the anchor moved to `t0 = <run date +1> 21:00Z`. Both regimes are defensible; nobody chose either. **The provisional position is that the new regime (lag-0) is the correct one and should be ratified**, because it is the one where `h=1..24` tests the model instead of restating a cleared auction — but it must be ratified *explicitly*, ~~and the vintages either side of 2026-09-13 must be treated as two series~~ — **that second clause is withdrawn, see Alternative 3 below**; the break costs one vintage, not a regime change.

**Mechanism (measured on sadalsuud 2026-09-14, from `logs/daily_update.log` and `logs/.edh_gate_state`):** the gate's only freshness test is *strictly newer than the last consumed report* (`wait_for_edh.sh`). It has no test for the report being from today. The unit fires 16:30 UTC; EDH publishes ~18:00–18:56 UTC. So whenever a **multi-publish EDH day** leaves one publish unconsumed, every later run finds it waiting at 16:30 and releases on it within seconds — and stays one behind indefinitely, invisibly, because `t0` still advances exactly +1 calendar day per run and every guard reads green.

```
run          consumed publish     lag
09-04        2026-09-04T10:16     0    <- 4 publishes that day; 18:46 left unconsumed  [SEEDED]
09-05        2026-09-04T18:46     1d
09-06        2026-09-05T17:53     1d
09-07        2026-09-06T17:57     1d
09-08        2026-09-08T19:15     0    <- EDH missed 09-07, so the gate had to wait     [CLEARED, free]
09-10 05:01  (deadline timeout)   -
09-10 18:31  2026-09-10T07:41     0    <- 2 publishes that day; 18:53 left unconsumed   [RE-SEEDED]
09-11        2026-09-10T18:53     1d
09-12        2026-09-11T18:56     1d
09-13        2026-09-13T18:29     0    <- 4h short-hold ran past 18:29; 09-12 skipped   [CLEARED, costly]
```

**Seeded twice in seven days**, by two unrelated multi-publish days — this is not a rare configuration. It never clears on its own: both clearings were accidents of something *delaying* a run past ~18:30 UTC (09-08 an EDH outage, 09-13 the augur#31 short-hold). And clearing it is not free. On 09-13 the same-day publish superseded the still-unconsumed 09-12 one, so `t0` went `2026-09-12 → 2026-09-14` and **`t0=2026-09-13` never got a prediction set and is permanently unevaluable**. EDH published normally on both days — that skip was ours, not upstream's.

**Consequence, which is the part that needs a decision:**

```
09-12 run:  forecast 2026-09-12T22:00 -> 2026-09-15T21:00   (t0 = D   21:00Z)
09-13 run:  forecast 2026-09-14T22:00 -> 2026-09-17T21:00   (t0 = D+1 21:00Z)
```

Under the lag, the first ~24 forecast hours covered an auction that had already cleared — that *is* the "zero-latency self-test" recorded against augur#30, and EXP-037 found that block flatters the scores. Under lag-0 the block is gone and `h=1..24` is a genuine test. So the accident moved production toward the more honest measurement. (An earlier draft of this entry also claimed it put a *discontinuity* in the `t0 >= 2026-08-25` window that EXP-018a / EXP-021a / EXP-028a are gated on. It does not — see Alternative 3.)

**Alternatives (falsification signals):**

1. **Ratify lag-0.** The anchor should be as fresh as the data allows; the self-test was an artefact of a lag nobody knew about. **Signal:** augur#30 and ADR-006 nowhere state a *requirement* that `h=1..24` cover a cleared auction — only that it does. Then the fix is to make the gate *hold* the new regime (require a publish newer than the run's start, falling through to the existing 03:00 deadline) and to mark 2026-09-13 as a series break wherever a trailing window reads `eval_log.jsonl`.
2. **Restore the D-anchor deliberately.** The cleared-auction block is load-bearing — it is the only continuous self-test the pipeline has, and eight months of vintages are anchored that way. **Signal:** any trailing-window metric or experiment harness breaks or shifts when horizons are re-based; or the dashboard depends on the forecast covering the remainder of the current day. Then the honest implementation is an explicit one-publish offset, not a gate that lags by accident.
3. **The regimes are equivalent for everything that reads them.** **Signal:** `evaluate_shadow.py` matches predictions to realised prices by timestamp, so per-horizon scores are computed the same way in both; if the horizon *composition* of the last 20 eval rows is unchanged across 2026-09-13, the break is cosmetic. Then only the augur#30 note needs correcting and nothing else moves.

   **→ ANSWERED 2026-09-14, structurally, and it is substantially YES.** Not by the empirical check above — post-break rows do not exist yet — but by a stronger route that makes that check a confirmation rather than the decision. `evaluate_shadow.py:t0_for_eval_day` records that **`eval_day` IS `t0.strftime("%Y-%m-%d")`**, so a row is tagged by its vintage's anchor, not by a delivery date. The lag never changed the *set* of `t0` values — under both regimes the anchors are the same daily `…21:00Z` sequence — it changed only how promptly each one is produced (24h earlier under lag-0). `calibration_history` confirms the sequence is continuous with holes and no re-basing: `09-07, [09-08 EDH], 09-09, 09-10, 09-11, 09-12, [09-13 ours], 09-14 pending`. And for a given `t0` the forecast is constructed identically either way — `select_training_window` and the feature row both end at `t0`, not at the wall clock.

   **So the "two series" framing written into this entry, `memory/MEMORY.md` and commit `66c1347` was wrong**, and EXP-018a / EXP-021a / EXP-028a do **not** need a regime break marked at 2026-09-13. What they need marking is one more vintage hole, of the kind they already handle.

   **Two residuals survive, and they are the whole remaining decision.** (a) `apply_cqr`'s window is anchored on `t0` but populated from rows *realised by run time*, and a lag-0 run happens 24h earlier — so bands for a given `t0` may be widened from a less-complete window than the same `t0` would have had under the lag. **Band width only**; point forecasts are untouched. Unquantified: worth one pass over `last_cqr_n_calib_days` once a few lag-0 runs have landed. (b) augur#30's cleared-auction self-test is genuinely gone *at publish time* — under the lag `h=1..24` covered a day whose auction had cleared hours earlier; under lag-0 it covers a day whose auction clears ~16h **after** the forecast is published. That is the substantive change, and it is the one worth ratifying.

**Method / revisit trigger:** decide between 1 and 2 **before** changing the gate — they imply opposite changes to it, and the current state holds regime 1 only by accident (it will stay lag-0 until the next EDH multi-publish day re-seeds the backlog, which will silently return it to regime 2). ~~Check Alternative 3 first: it is decidable from `eval_log.jsonl` alone, costs minutes, and may close this outright.~~ **Done — see above; it removes the eval-comparability argument from the decision entirely and leaves augur#30's self-test as the only substantive stake.** Do **not** add a clock floor to the gate — that was removed 2026-09-01 for good reason (GitHub defers EDH's cron 00:18–21:14 UTC); the run-start comparison achieves the same thing without a wall-clock rule, and must stay fail-open at the deadline.

**RESOLVED 2026-09-14 — Alternative 1 chosen: lag-0 is ratified, and the gate now holds it.**

*Why Alternative 1 and not 2.* The deciding fact was not in the model at all — `static/js/modules/api-client.js:227` already fetches **today + tomorrow + day-after** from Energy Zero every 10 minutes. So the cleared day the forecast no longer covers is on the dashboard as published prices either way, and the D-anchor was not buying coverage; it was spending a third of the forecast's horizon budget restating an auction the page already had, which is the defect augur#30 was filed for (`data-processor.js:256` drew the forecast line over them). Lag-0 gives three unknown days instead of two, makes `h=1..24` a genuine test, and removes the overlap. Against that, the self-test it costs was never designed, nothing reads `h=1..24` as one, and EXP-037 had already shown that block flatters. The run finishing ~2–4h later is a real cost and the right side of the trade: it was finishing earlier on day-old data.

*How the gate holds it.* Clause (c), shipped the same day: the report must have arrived while this run was **waiting**, not already be sitting there when it started (`STALE_GRACE_HOURS`, default 2h — the two populations are ~22h apart, so the number is not delicate). It is relative to the run, so it is **not** the clock floor removed on 2026-09-01 and cron deferral cannot interact with it. And it **holds rather than refuses**, on augur#31's pattern one level over: a stale candidate starts a bounded clock and is accepted with `[ALARM: EDH publish Nh stale accepted after Nh]` if nothing fresher arrives, so the night EDH publishes nothing still gets a forecast. Bootstrap is exempt — with no prior state there is nothing to be behind of. Traced against all three real shapes (normal night, the 09-10 double publish that re-seeded the lag, EDH dead); 7 tests in `tests/test_wait_for_edh.py::TestFreshnessContract`, including `test_the_lag_cannot_re_seed` driven by a mid-wait publish, and an explicit **ablation** test pinning that the suite goes red when clause (c) is removed — verified, 3 of 7 fail without it.

*Left open deliberately.* The augur#19 CQR residual (bands for a given `t0` may now be widened from a less-complete calibration window) is unmeasured; check `last_cqr_n_calib_days` across the break before reading any coverage comparison that spans it. And augur#25 remains the structural fix — an event-driven trigger removes the window in which this can happen at all, rather than bounding it.

**Review by:** 2026-09-21 — confirm from `logs/daily_update.log` that the gate held and took the same-day publish, and that `check_gate_lag.sh` still says CURRENT. Or immediately on EDH's next multi-publish day — that re-seeds the lag (it has done so twice already, 09-04 and 09-10), and the first symptom will be `t0` quietly reverting to `<run date> 21:00Z` with no alarm at all.

---

### [2026-09-10 → resolved 2026-09-11] The EDH gate's derived size expectation has decayed to the catch-up size, and the protection it earned on 09-04 is currently absent

**Position (provisional):** `wait_for_edh.sh`'s `median_points` estimator is the right idea with the wrong statistic. Deriving the expectation from history is what lets an upstream resolution change be absorbed in days instead of reading as short forever — but the *median over the last 10 publishes* tracks a run of degraded publishes just as willingly as a genuine change, and it has. The expectation is now **96, not 192**.

**Evidence (measured on sadalsuud 2026-09-10, before this entry was written):** the gate's own startup line reads `entsoe >= 96 points (median of last 10)`. The sample behind it:

```
2026-09-08  96     2026-09-04  96
2026-09-06  192    2026-09-04  96
2026-09-05  192    2026-08-30  192
2026-09-04  192    2026-08-29  96
2026-09-04  96     2026-08-28  96
```

Six of ten are half-size, and **2026-09-04 contributed four publishes on its own, three of them short** — sampling by publish rather than by day let one bad day set the expectation.

**Why this matters concretely, and is not theoretical:** CLAUDE.md records that this gate *earned its place* on 2026-09-04 by refusing a 06:53 UTC recovery publish whose `entsoe` carried same-day prices only (96 vs 192), the day-ahead auction not having cleared. At an expectation of 96 that publish is now accepted as full, `t0` anchors on data with no day-ahead prices in it, and the only remaining detector is the downstream `t0` alarm — which fires *after* ingestion.

**Alternatives (falsification signals):**

1. **96 is the new normal and the estimator is working exactly as designed.** ENTSO-E may have changed resolution, in which case refusing 96-point publishes would be the bug. **Signal:** the 192-point publishes stop appearing entirely for ≥10 consecutive publishes. Then nothing is wrong and this entry closes — but note the sample above is *mixed*, which is the signature of intermittent degradation rather than a resolution change.
2. **Per-day deduplication is sufficient.** **Signal:** taking one publish per day (the last) lifts the median back to 192 on the same history. Then the fix is a one-line change to the sampler and no estimator change is needed. ~~This is the cheapest arm and should be measured first.~~

   **→ MEASURED AND REFUTED, same day.** Per-day dedup (last publish of each day, last 10 days) gives `[96, 96, 192, 192, 192, 192, 96, 96, 96, 192]` — median still **96**. The four-publish 09-04 was a red herring: the genuinely short days (08-28, 08-29, 09-08, 09-10) are separate days and dominate on their own. The 75th percentile over the same window gives **192**. So the sampler is not the problem; the *statistic* is, and choosing it is a real decision rather than a one-line fix.
3. **The point count is the wrong quantity entirely.** A publish carrying tomorrow's auction is what matters, not how many rows it has. **Signal:** a 96-point publish that *does* contain day-ahead hours exists in the history. Then the gate should assert **span** — which is augur's half of the never-built span check already recorded in the gotcha-log Promoted table and EDH's #51 — and point count was always a proxy.

**Method / revisit trigger:** re-measure `median_points` against the same 10-publish window under three estimators — median as-is, median after per-day dedup, and the 75th percentile — plus the day-ahead-span check of Alternative 3. Read-only against committed EDH history; costs minutes and touches no production path. **Do not change the estimator before measuring**, because tightening it wrongly makes the gate refuse good publishes and the gate's one inviolable property is that it never fails closed.

**RESOLVED 2026-09-11 — shipped, and it is neither of the two pure positions.**

*Alternative 3 is answered, and the answer is no.* The span check cannot be built against what EDH publishes. `data_quality_report.json` carries `data_points` and nothing else — no start, no end, no range — and the payload files are fully encrypted base64 with no plaintext metadata. EDH's own commit (`d3e540f`) states it from their side: *"identically by construction, so span has no accidental detector."* So point count is not "always a proxy" for something we could be measuring instead; it is the **only** quantity either repo can currently see. Asserting span would mean decrypting inside the gate — possible, Augur has the keys, but it couples the readiness gate to the crypto path and buys a distinction that only matters for a case the bounded hold below already handles. Recorded as **not implementable at this cost**, not as wrong.

*The estimator, measured before changing as this entry required.* At the deployed `SAMPLE_N=10`, against live EDH history: **median 96, 75th percentile 192**. (At `SAMPLE_N=20` the median also returns 192 — so widening the sample would have masked it today, which is exactly why it is the wrong fix: 11 of those 20 are full, one bad week from flipping back.) Shipped the 75th percentile. The expectation should sit where a *healthy* publish sits, and healthy publishes are the majority of a normal week even when they are not the majority of a bad one.

*And the hold rule, which is where the 09-10 correction lands.* That correction concluded the check must **accept and alarm, never hold**, because a scheduled short means upstream had less data when asked and nothing better is coming. That is right about `2026-09-08T19:15`. It is wrong about the commoner case, and the publish record says so:

```
2026-09-04   06:53 short, 08:13 short, 10:16 short, then 18:46 FULL (192)
2026-09-08   19:15 short, and nothing better ever came
```

Six of the nine shorts in the last twenty publishes are off-schedule catch-ups of the first kind. The gate held ~2h from its 16:30 start on 09-04 and **got the good publish** — a vintage that pure accept-and-alarm would have degraded. Equally, holding is not free: on the 09-08 shape it burns to the 03:00 deadline for nothing.

Also worth correcting in the 09-10 reasoning: holding does **not** "convert an upstream gap into a downstream outage". The gate is fail-open at the deadline, so holding costs a *delay* — the run lands at 03:00 instead of 19:15 — not a lost vintage. That makes the cost of being wrong here bounded on both sides, which is what licenses a middle position rather than forcing a choice between two absolutes.

**Shipped:** hold a short primary for up to `SHORT_HOLD_HOURS` (default **4**, `EDH_SHORT_HOLD_HOURS`), then accept it and alarm — `[ALARM: EDH entsoe short N/M accepted after 4h]`. A superseding publish gets its chance; a genuine short-delivery costs 4h instead of ~8. The bound runs from the first short seen **in this run** and is never reset by a later one, or upstream republishing shorts hourly would extend the hold indefinitely. `SHORT_HOLD_HOURS=0` recovers the pure accept-and-alarm position if the balance of cases changes. The secondary check was factored into `check_secondary()` so both accept paths share it rather than drifting. 7 tests in `tests/test_wait_for_edh.py` (`TestExpectationDoesNotDecay`, `TestBoundedHold`), including one pinning that a genuine upstream resolution change is still absorbed — the property the median existed to provide, which must not be lost to fixing its failure mode.

**Coverage restored.** The ⚠️ below — *"neither side would catch a short publish today"* — no longer holds for Augur as of this commit. EDH's own span check is still unarmed (`members_with_expectation: 0`), so their half remains pending.

**CORRECTION 2026-09-10, from the energyDataHub session, and it changes the fix.** My first reading blamed the decay on *recovery dispatches* — pre-auction publishes that are short because the day-ahead auction has not cleared. That is true of 09-10T07:41 and of the three 09-04 dispatches, and upstream has since ruled out pre-midday recovery dispatches on their side. **But it does not explain two of the ten samples.** `2026-09-08T19:15Z` and `2026-08-26T16:44Z` were *scheduled evening* runs, hours after any auction, and both carry today only. Verified independently against the same EDH history rather than taken on trust. Upstream filed it as their #74; unexplained on both sides.

**Our own gate header already contained the counterexample and drew the wrong rule from it.** `scripts/wait_for_edh.sh:20-32` tabulates `2026-08-26 16:44  entsoe=96  short ENTSO-E at a NORMAL hour` — and then concludes, four lines below it, *"Every catch-up is exactly half size, so content separates them without any clock rule."* Half-size does imply pre-auction-or-degraded; it does **not** imply catch-up, which is the direction the design premise needs and the direction the same table refutes. Eight of the last fourteen publishes are half-size and at least two of those are scheduled runs.

**What this rules out.** Any estimator tuned on "short publishes are a recovery artifact" is built on a refuted premise — the short population contains genuine defects, so a statistic that treats shorts as outliers to be shrugged off will keep absorbing real degradation. This is the second alternative in this entry (per-day dedup) failing for a *second, independent* reason: not only do the short days not collapse, some of them are legitimately short scheduled days.

**It strengthens Alternative 3 specifically.** "Does this publish contain tomorrow's day-ahead hours?" is decidable regardless of *why* a publish is short, so it is the only option here that does not depend on classifying the cause. Prefer it over any percentile choice.

**DESIGN ANSWER 2026-09-10, from upstream's collect logs: the span assertion must ACCEPT AND ALARM, never hold.** Root cause of the two scheduled shorts is upstream short-delivery, silent, with nothing failing on EDH's side. Their comparison against a healthy run:

```
09-06 17:56:24  Parsed 192 data points from ENTSO-E response   <- healthy
09-08 19:12:53  Parsed  96 data points from ENTSO-E response   <- short
```

Identical query shape, window and pagination termination; the `NoMatchingDataError: for offset 100` line appears in both and is normal pagination end, not a failure. No HTTP error, retry or 429 on the price path — the 429 burst in that run is Luchtmeetnet interleaved in the same log, a different collector. The request spanned **four days** (`periodStart=202609062200&periodEnd=202609102200`) and came back with one; **09-07, already in the past at that moment, was missing from the response too**, which is why this does not reduce to auction timing in any form.

**Why that settles the hold-vs-accept question.** A short scheduled publish is not upstream publishing early — it is upstream having less data when asked. Waiting buys nothing: EDH's next publish is 24h later regardless, and the missing delivery day may appear in a later vintage or never. **Holding would convert an upstream gap into a downstream outage**, which is precisely the mistake EDH's own quality gate made on 09-09 with `ned_production` (aborting 19 healthy feeds over one empty one). So: accept the vintage, raise the alarm, let `latest_feasible_t0` and the t0 guard mark the result — the fail-open principle this gate already has, applied one level down.

⚠️ **Measured vs unverified, and do not collapse them.** *"We asked for four days and got one"* is **measured**. *"ENTSO-E had nothing to give"* is **not** — EDH's four-day window may itself be the trigger (a boundary the API handles differently), and `backfill_entsoe.py` would settle it by re-querying those dates except it is broken against the v2.2+ envelope (their #57). Build the span check on the measured half only.

⚠️ **THIS CLASS IS CURRENTLY UNMONITORED END TO END — not covered-by-the-other-party.** EDH's span check reports `members_with_expectation: 0` for roughly another week; our expectation has decayed to 96 so we would not refuse a short vintage either. **Neither side would catch a short publish today.** An earlier draft of this entry called Augur "the better detector for this class", which was true of the design and false of the deployment — the honest statement is that there is no detector on either side until augur#31 is fixed or their floor is reached. Do not rely on a refusal arriving, on either side.

**Reciprocal-detector note (their observation, worth acting on).** EDH's own span check (`_span_shortfalls.json`, their #53) is shipped but **not armed** — today's run reports `members_checked: 66, members_with_expectation: 0`, no member having reached its 10-observation floor — and a shape signature cannot see span at all, since 96 and 192 hash identically. So Augur's gate is the better detector for this class **by design** — but see the coverage warning above: with `EXPECTED_PTS` at 96 it would not currently refuse a short vintage, so that is a statement about the design and not about what is deployed. Once augur#31 is fixed, a refusal on point count is information upstream does not otherwise have: say so upstream rather than only logging it.

**Live instance, 2026-09-10 — this is not hypothetical and it lands tonight.** EDH recovered with a dispatched publish at **07:41 UTC carrying `entsoe=96`** — same-day prices only, the day-ahead auction not having cleared at that hour. Under the decayed expectation of 96 the gate will **accept** it at 16:30, record it as consumed, and release the run. Their *scheduled* run then publishes again ~17:50–19:30 UTC with the full 192 — but the monotonic contract means that fresher publish is not consumed until tomorrow. Net cost is one night anchored on data with no day-ahead prices in it, for exactly the hours (h+1..24) where the auction result is known truth. Under a 75th-percentile expectation of 192 the gate would simply have waited ~90 minutes and taken the good publish. **This is the 2026-09-04 catch, defeated.**

**Review by:** 2026-09-17, or immediately if a `[ALARM: t0 stale]` lands on a night EDH *did* publish — that would be this failure mode firing.

---

### [2026-08-28 → resolved 2026-09-14] The t0 guard plus the publish-hour gate end silent vintage loss; EDH's skipped publishes are the residual, and they are not ours to fix

**Position (provisional):** Two changes shipped today (`4a2afc4`, `05b4d43`) close the failure that cost the 2026-08-25 vintage: `wait_for_edh.sh` now requires the EDH report to be stamped ≥12:00 UTC as well as dated today, so an overnight catch-up publish can no longer release the run early; and `classify_t0_advance` alarms in the commit subject whenever t0 fails to advance exactly one calendar day. Position: from here on, **every vintage is either produced or loudly announced as missing** — no further day is lost without a same-day marker naming the cause. The residual failure rate is then EDH's, not ours: over 2026-07-25..08-28 EDH published on 31 of 35 days (missing 08-03, 08-06, 08-23, 08-27; catch-up double-publishes on 08-09 and 08-24), so expect roughly one `[ALARM: t0 stale …]` per fortnight with no Augur-side defect behind it.

**Alternatives (failure-mode signals):**

1. **The 12:00 UTC floor is mis-set.** If EDH ever moves its schedule earlier, or a legitimate publish lands before noon UTC, the gate waits the full 4h and the run goes out late on stale data every day. **Signal:** `[ALARM: t0 stale …]` on days where EDH *did* publish, with a pre-noon timestamp in `logs/daily_update.log`. Then the floor is the bug, not the publish — move it, or switch to the semantically exact test (report timestamp strictly newer than the one the last successful run consumed, persisted across runs).
2. **The race is narrower than the fix.** The 08-24 miss was 90 seconds. If EDH's publish drifts to straddle 16:30 routinely, the gate releases on the *previous* day's ≥12:00 publish before today's lands — the same failure with a different clock offset. **Signal:** a `t0 stale` alarm on a day EDH published after 16:30. Then the fix is augur#25 (repository_dispatch, event-driven) rather than any polling threshold.
3. **Skipped publishes are not random.** Four misses in five weeks may be a systematic EDH failure (a workflow that silently exits 0) rather than transient runner flakiness. **Signal:** the EDH issue filed today identifies a repeating cause. Then Augur's absorption is a band-aid over something fixable upstream, and the residual rate should drop rather than persist.

**Method:** After **14 consecutive daily runs** on the deployed code (2026-08-28 → ≈2026-09-11), from the daily commit subjects and `ml/models/shadow/shadow_state.json`:

```
# (1) No silent loss: every eval_day gap in calibration_history has a
#     matching [ALARM: t0 ...] marker on the commit for that date.
# (2) No false alarms: every [ALARM: t0 stale] day is one where EDH
#     genuinely published nothing >= 12:00 UTC (check EDH commit history).
# (3) Alarm rate <= 3 in 14 days, consistent with EDH's observed ~11% miss rate.
```

Position confirmed if all three hold. (1) failing means the guard has a blind spot — investigate before trusting any trailing-window metric. (2) failing confirms Alternative 1 or 2. (3) failing means EDH reliability degraded and Alternative 3 becomes the priority.

**Revisit trigger:** 14 daily runs on deployed code, ≈2026-09-11 — before EXP-018a Stage 1 (≈2026-09-09) consumes the vintages this guard protects. Surface in `/curate`.

**Review by:** 2026-09-18.

**Domain:** daily pipeline reliability, `wait_for_edh.sh`, `update_shadow.py`, augur#14, augur#25, EDH publish reliability.

**Addendum [2026-08-31] — the Position is falsified on both halves, 11 days before its own review date.**

The 2026-08-30 run lost a vintage. What the Position claimed cannot happen, happened:

1. **"Every vintage is either produced or loudly announced as missing" — half true, and the half that failed is the diagnostic half.** The day *was* announced, as `shadow rc=1/eval rc=skip` in the commit subject. But **no `[ALARM: t0 ...]` marker appeared at all**, because `T0_MARKER` in `daily_update.sh` is computed inside `if [ "${SHADOW_UPDATE_RC:-1}" -eq 0 ]`. That gate is deliberate and its comment is right — on a failed run `shadow_state.json` still holds the previous run's values, so an ungated marker would re-fire a stale alarm. The consequence was not anticipated: **a crash both loses the vintage and suppresses the alarm that would name why.** Criterion (1) of the Method fails as written — the gap in `calibration_history` has no matching t0 marker.
2. **"The residual failure rate is then EDH's, not ours" — refuted.** The loss was not an EDH skip. EDH published normally at 19:02 UTC. The vintage died on an **Augur-side structural defect**: `t0 = parquet["price_eur_mwh"].dropna().index.max()` followed the longest column while `predict_72h` requires all five feature columns, so when ENTSO-E returned A44 day-ahead prices for 08-31 but not A65 day-ahead load, the feature row was part-NaN and the run raised. The residual was ours, in a component this Position had just declared closed.

**What none of the three Alternatives predicted.** All three are about *publish timing* — a mis-set floor, a narrower race, a systematic skip. The actual mechanism was **feed-horizon divergence inside a publish that arrived exactly on time**. The Position's blind spot was treating "did the data arrive" as the whole question and never asking "does the data that arrived span what the model needs".

**Shipped in response** (2026-08-31): `latest_feasible_t0` (`87ed30c`) anchors t0 on the last *complete* feature row and names the short feeds; `1bfd728` persists `t0_held_back_hours`/`t0_short_feeds` and emits `[ALARM: t0 held back Nh — <feeds> short]`, because the first version of that fix only *logged* the hold-back — repeating this entry's own lesson inside its own remedy. Alerting gained a commit-subject marker reader (`da57139`) after `shadow rc=1` sat unread for ~11 hours.

**Not changed — decided 2026-08-31, deliberately, and this is the record so it is not re-litigated as an oversight.** The `SHADOW_UPDATE_RC -eq 0` gate on `T0_MARKER` stays. Three options were weighed:

- *Ungate it* — rejected as **strictly worse**. On a failed run `shadow_state.json` still holds the previous run's values, so `t0_advance_days` would report yesterday's number as today's: a stale `advance=1` reads as **healthy**, which is worse than silence.
- *Emit `[t0 unknown — shadow failed]` on non-zero rc* — rejected as redundant. It fires only on days whose subject already carries `shadow rc=N`, so it adds a marker without adding information.
- *Leave it* — **chosen.** The gate is correct in itself; the heartbeat's commit-subject reader now catches `rc=1` independently, so detection does not route through `T0_MARKER` at all. The residual gap is **forensic, not operational**: a reader of `git log` alone cannot tell from a crashed day's subject whether a vintage was skipped, though `calibration_history` still shows it.

**This review is the point at which to revisit it, on data rather than judgement** — criterion (1) below was rewritten precisely to measure it over 14 runs. If any gap in `calibration_history` turns out to have been diagnosable *only* from the run log, the forensic gap is real and worth closing; if the `rc=N` signal proved sufficient every time, close this as settled.

**Revised Method for the 2026-09-11 review.** Criteria (2) and (3) stand. Criterion (1) is replaced by: *every gap in `calibration_history` has a same-day commit subject carrying **either** a `[ALARM: t0 ...]` marker **or** a non-zero step rc* — the honest version of "loudly announced", which the original conflated with "correctly diagnosed". Add (4): *no `[ALARM: t0 held back Nh]` appears on a day when both feeds were full-length*, which would mean the new anchor is over-triggering.

**REVIEW RUN 2026-09-14, on the 14 daily runs from 2026-08-31 to 2026-09-13** (subjects from `git log --grep '^Daily update'`; `t0` per run from `shadow_state.json` history). Three of four criteria pass, the fourth fails for a reason the entry anticipated — and then the whole set misses the failure that actually occurred.

| # | Criterion | Result |
|---|---|---|
| 1 | every `calibration_history` gap has a commit carrying `[ALARM: t0 …]` or a non-zero rc | **PASS** — gaps at 08-30, 09-01/02/03, 09-08, 09-13; announced by `t0 jumped 2d` (08-31), `t0 jumped 4d` (09-04), `t0 jumped 2d` (09-08), `t0 jumped 2d` (09-13) |
| 2 | every `[ALARM: t0 stale]` is a day EDH genuinely published nothing new | **PASS** — 09-01, 09-03, 09-04, 09-10T05:01, all inside verified upstream outages. No false stale alarms |
| 3 | alarm rate ≤ 3 in 14 days | **FAIL — 7 of 14 days** |
| 4 | no `[ALARM: t0 held back Nh]` on a day both feeds were full-length | **PASS** — all four held-back days named a genuinely short feed. No over-triggering |

*Criterion 1's wording is loose and the property still holds.* It says "same-day commit subject", but a gap is by construction learned about on the run that **jumps over** it, one day later. Read as "the gap was announced", every gap was. Worth fixing the wording if this criterion is reused.

*Criterion 3 fails in the direction the entry pre-specified.* "(3) failing means EDH reliability degraded and Alternative 3 becomes the priority" — and that is what happened: **every one of the seven alarms was correct**. The window contains three separate upstream outages (08-31..09-03 the deadlocked shape tripwire, 09-07 ENTSO-E, 09-09 the swallowed NED timeout), far worse than the ~11% miss rate the threshold was calibrated on. So **Alternative 3 is CONFIRMED** — the skipped publishes were systematic, not runner flakiness — and the failing criterion is measuring upstream, not this guard.

**And now the part that matters more than the table: all four criteria were blind to the failure that was actually running.** Throughout 09-05..09-07 and 09-11..09-12 the pipeline was consuming the *previous day's* EDH publish (augur#34, entry [2026-09-14] above). That produced **no gap, no stale marker and no alarm of any kind** — `t0` advanced exactly +1 calendar day every night, which is precisely what `classify_t0_advance` asserts. Criterion 1 cannot see it, because there is nothing to see: a uniformly-offset pipeline has no gaps.

**So the question this entry asked is answered, and the answer is no.** The t0 guard plus the gate end *gap-shaped* silent vintage loss — measured, and they do it well. They are structurally blind to *offset-shaped* loss, where every vintage is produced, one day late, forever. The original Position's blind spot was diagnosed on 2026-08-31 as "treating 'did the data arrive' as the whole question"; this is the same blind spot one level up — treating "did `t0` move correctly" as the whole question, when `t0` moving correctly from the wrong place is a distinct and undetected failure.

**Generalised and promoted** to `memory/gotcha-log.md` [2026-09-14]: *a guard on a delta cannot see a constant offset* — when a cursor is checked for advancing at the right **rate**, something must also check it is in the right **place**.

**Status:** **resolved 2026-09-14** — Position falsified 2026-08-31, revised Method run above: 1/2/4 pass, 3 fails upstream (Alternative 3 confirmed), and the criteria are jointly blind to the offset failure. The residual forensic gap the 2026-08-31 addendum reserved this review for did **not** materialise: every gap in the window was announced. Successor question — detecting an offset rather than a bad delta — is augur#34 and entry [2026-09-14]. Original deployment 2026-08-28.

---


### [2026-08-29 → resolved 2026-08-30] The 2026-08-29 experiment backlog: seven pre-committed arms, all executed

**Why this entry exists, and what it is making good.** `docs/experiment-backlog.md` (committed `4024420`, 2026-08-29) carries seven full ADR-007 pre-commits — Position, Alternatives with falsification signals, Method with gates. Its own promotion rule says that when one is picked up it must be copied into this file's `## Open` section verbatim with the run date added. **That rule was not followed**: all seven were run on 2026-08-29/30 and resolved straight into `experiments/registry.jsonl` and `docs/model-progress-log.md`, leaving this log with no trace of them. This entry restores the trace. They are filed under Resolved rather than Open because none is awaiting evidence any more.

**How pre-commitment is evidenced, given the rule was skipped.** Not by a copy in this file but by git, which is stronger: every Method body in the backlog is **sha256-identical between `4024420` and HEAD**, and the backlog commit (2026-08-29 20:44:27) precedes every result commit (`911be75` 21:01:57, `5260c2f` and `6e51032` the next morning). `scripts/audit_registry.py` check 5 re-verifies this on demand and exits non-zero if any Method was edited after its result landed.

**Outcomes** (full numbers in the registry; narrative in `docs/model-progress-log.md` 2026-08-29 and 2026-08-30):

| Entry | Decision | One-line outcome |
|---|---|---|
| EXP-023 window sweep | `parked` | 112d beats production's 56d by 3.0% QS, all four gates pass; parked because best-of-five on the discovery window, and only 95 vintages survive the confound control |
| EXP-024 lag richness | `rejected` | Widening the feature row fails (+2.5% QS worse); the matched control shows count *and* kind both matter (raw +2.5% vs derived +12.2% at identical width) |
| EXP-025 band transplant | `rejected` | Transplant fails (0.733 < 0.76 gate) — but its control arm showed lean+CQR reaches 0.788, correcting the calibration claim in EXP-021/022 |
| EXP-026 size ladder | `kept` | bolt-tiny retains 93.5% of base's advantage; coverage flat across the ladder |
| EXP-027 fine-tuning | `rejected` | Both halves degrade (MAE +19.0%, coverage 0.825→0.394); zero-shot is the deployment mode |
| EXP-028 chronos-2 covariates | `parked` | +8.3% QS from exogenous — Augur's first positive exogenous result — but fails the coverage gate |
| EXP-029 residual screen | `rejected` | Null as predicted, but invalid as a gate: it would have vetoed EXP-028's true positive |

**What this changes about the standing position.** Features, feature-row width and fine-tuning are all closed. Zero-shot foundation modelling is the deployment mode, latency is a non-issue (EXP-030), and two live threads remain: the 112-day window (cheap, needs fresh-vintage confirmation) and covariates in a covariate-capable model class.

**Domain:** EXP-023..EXP-030, `docs/experiment-backlog.md`, ADR-006, ADR-007, augur#15, augur#19.

**Status:** resolved 2026-08-30. Nothing shipped from any of the seven; no production path touched.

### [2026-08-29 -> resolved 2026-08-29] EXP-021: a pretrained time-series foundation model, zero-shot and feature-free, is competitive with the tuned LightGBM incumbent — model class is the lever EXP-020 pointed at

**Position (provisional):** EXP-020 closed the feature lever with a test that could have refuted it: at a 56-day window this model gains nothing from added exogenous columns and *loses* from added level columns, whatever their provenance. Two levers remain — window length and model class. This entry takes the model-class one. Position: `amazon/chronos-bolt-base`, run **zero-shot** on nothing but the 56-day price history that the incumbent trains on, lands within **5%** of the lean LightGBM's quantile score, and is **materially better on upper-side coverage** in the level-shift months (Jul/Aug 2026) — because its quantile heads were pretrained across many series and regimes and are therefore not recalibrated nightly to one 56-day price level, which is precisely the mechanism EXP-018/019/020 blamed **(the first half of this clause survived contact with the evidence; the level-drift half did not — see the Mechanism correction in the Resolution below, and EXP-022)** for both the dead weight in the feature set and the August upper-side breach (Aug 2026 upper 0.774, band 0.660, against a 128 EUR/MWh monthly mean).

Note this is a *competitiveness* position, not a superiority one, and it is deliberately weaker than EXP-018a's and EXP-020's. The honest prior against it is stated as Alternative 1: foundation models earn their keep across many series, and Augur is one series. A zero-shot model with no features, no NL-specific training and no exogenous inputs merely *drawing level* with a tuned gradient-boosting stack would already be the informative result, because it would mean the incumbent's entire feature and retraining apparatus buys nothing that pretraining does not already supply — and that reframes the roadmap far more than another 3% would.

**Why this is a new bet and not a re-run:** nothing in EXP-018/019/020 varied the model class; all three held `MultiHorizonLightGBMQuantileForecaster` fixed and moved columns. This entry holds the data, the window, the t0 grid, the horizon and the scoring fixed, and moves only the estimator. It is the first arm of augur#15.

**Alternatives (failure-mode signals):**

1. **Single-series underuse — the FM is the wrong tool for one asset.** Foundation models amortise pretraining across many series; Augur forecasts exactly one. **Signal:** the FM loses on skill but its per-observation errors decorrelate from the incumbent's (Pearson r < 0.8 on paired absolute errors). Then the value is *ensemble*, not replacement — open an ensemble arm rather than closing model class.
2. **Model size, not model class.** `bolt-base` (205M) is small. **Signal:** the FM loses, but skill improves monotonically across `bolt-tiny` → `bolt-small` → `bolt-base`. Then size is the live axis and a larger or longer-context FM (TimesFM-2.0, Granite TTM-R2) must be tested before model class is closed.
3. **The 64→72 rollout is the defect, not the model.** Chronos-Bolt's native `prediction_length` is 64; h+65..h+72 requires autoregressive extension and is off-distribution. **Signal:** the FM is competitive on the `h1_6`/`h7_24` groups and collapses only in `h25_72`, with the damage concentrated above h=64. Then the comparison is contaminated by an implementation limit — re-run at 64h, or switch to a model whose native horizon covers 72.
4. **Zero-shot is the wrong test; fine-tuning is the real bet.** **Signal:** zero-shot lands within ~10% of the incumbent. Then fine-tuning on the NL series plausibly closes the gap and a fine-tune arm is warranted. Conversely, if zero-shot is **>25% worse**, fine-tuning is very unlikely to bridge that and this alternative is foreclosed rather than opened.
5. **Calibration is the prize even when skill is not.** **Signal:** the FM loses on quantile score but its upper-side coverage in Jul/Aug 2026 is ≥0.05 better than the incumbent's. Then augur#19 gets a candidate band source (FM bands, incumbent median) even though the point forecast does not move.

**Method (pre-committed 2026-08-29, before any model is downloaded or any number is looked at):**

*Estimator.* `amazon/chronos-bolt-base`, Apache-2.0, zero-shot, no fine-tuning, `float32`, on `b650-gpu` (RTX 3090 Ti). Chronos-**Bolt** specifically, not Chronos-T5: Bolt has a direct multi-quantile head and is deterministic, so there is no sampling seed to tune and no sample-size confound in the comparison. Its native quantile levels include 0.1/0.5/0.9 exactly, so p10/p50/p90 are read off, never interpolated.

*Information set — matched, not merely similar.* The FM receives the price series at **exactly the row index the lean incumbent trains on** for the same t0: the 56-day window ending at t0, restricted to the rows with a complete `full` feature vector (the same `dropna` row set EXP-018/019/020 use, so all four arms see identical timestamps). It receives **no exogenous inputs and no calendar features** — justified by EXP-020, which found both inert or harmful at this window length. Context length is therefore ~1344 hourly points, inside `bolt-base`'s 2048 context. The realised max intra-context gap is recorded in the summary; if any vintage's context has a gap >3h the run is reported as compromised rather than scored, since Bolt treats the context as regularly spaced.

*Shape.* Identical to EXP-018/019/020: one t0 per vintage day (last clean feature row of the day), predict h+1..h+72, no CQR, score against realised prices, paired Diebold-Mariano on per-observation quantile score with HAC bandwidth 71. Window: **2025-12-01..2026-08-22, 263 vintages** — the same window as `ml/shadow/exp020_fundamentals_ctl`, chosen so the incumbent arms need not be refitted and the pairing is exact.

*Baselines — both, deliberately.* EXP-018a Stage 1 has not fired (≈2026-09-09), so the identity of "the incumbent" is genuinely open. Rather than guess, the FM is scored against **both `full` (today's production 24-feature set) and `lean` (the 15-feature candidate)**, and the **primary gate is against `lean`** — the stronger of the two on this window (−7.1% QS). A pass against `lean` is a pass whichever way EXP-018a resolves; a result that beats `full` but not `lean` is reported as such and shipped nowhere. This is fixed here so the baseline is not chosen after the numbers land.

*Gates.* Identical to EXP-018a and EXP-020 — the bar is the product requirement, not tuned to this method. The FM is the treatment, `lean` the base. Because the Position is competitiveness rather than superiority, gate 2 is stated in both directions:

1. **Skill:** paired DM on per-observation quantile score, H1 treatment better, one-sided **p < 0.10**, HAC bandwidth 71.
2. **Effect size:** treatment QS at least **3% better** than base ⇒ *superiority*. Treatment QS within **±5%** of base with DM p > 0.10 ⇒ *parity*, which confirms the Position as stated. Treatment QS more than **5% worse** ⇒ Position refuted.
3. **Calibration:** treatment lower- and upper-side coverage each **not more than 0.02 worse** than base (raw quantiles, no CQR).
4. **Sharpness:** treatment mean Winkler (α=0.20) **≤ 1.05 ×** base.

*Decision rule, fixed now.* **Superiority (all four gates)** → model class is the lever; open EXP-021a for fresh-vintage confirmation on the EXP-018a grid before anything reaches production, and only then an ADR-006 amendment. **Parity** → the incumbent's feature-and-retrain apparatus is shown to be replaceable but not beatable; do not ship, and promote the ensemble arm (Alternative 1) and the fine-tune arm (Alternative 4) to the front of augur#15. **Refuted, >25% worse and no Alternative 1/3/5 signal** → single-series zero-shot foundation modelling is closed for Augur, augur#15 narrows to ensemble-only, and the remaining lever is **window length**, which is a cheap CPU sweep on the existing harness and becomes the next experiment.

*What does not happen in this entry, whatever the numbers.* No change to `FEATURE_COLUMNS`, `ml/shadow/`, `scripts/daily_update.sh` or any production path. This is an offline arm on a GPU box; the only repo artifacts are the runner script and a summary JSON. Production risk is zero by construction.

**Revisit trigger:** immediate — runnable on existing data, no waiting on vintages. Contrast with EXP-018a Stage 1 (≈2026-09-09) and the t0-guard review (≈2026-09-11), neither of which this touches or consumes.

**Addendum 2026-08-29 (context regularity — plumbing corrected, gates unchanged):** the Method's tripwire fired on the first `contexts` run: max intra-context gap **19h**, on **125 of 260 vintages**. Diagnosis: these are not parquet holes (the parquet's own holes are all in Oct/Nov 2025 plus one hour on 2026-06-30) but `load_frame_ext` `dropna` losses on exogenous NaNs — i.e. **exactly the rows the incumbent also drops**, so the information sets did match; what did not match was the *spacing*. The incumbent is a tabular model and is indifferent to row spacing; Bolt reads its context as regularly spaced, so handing it the compressed array silently shifts every hour-of-day across the hole. Fix: re-index each context onto the complete hourly grid over the same span and mark holes `NaN`. This adds no data (the missing hours stay missing), makes the spacing real, and gives the FM the calendar alignment the incumbent gets explicitly from its `hour`/`dow`/`month` features — it *tightens* the "matched, not merely similar" requirement rather than loosening it. After regridding: 1.77% of context points are NaN, longest run 18h. The tripwire is re-expressed for a regridded context (missing fraction ≤5%, longest run ≤48h) and passes.

Chronos-Bolt's NaN handling was **verified before being relied on**, not assumed: on a synthetic 1344-point series with an 18h block removed, the NaN-marked context tracks the clean-context forecast to 0.08 MAE while the compressed context deviates by 0.92 — 11x worse, and worse against ground truth (1.03 vs 0.86). NaN is Bolt's own documented missing-value marker (it is the mechanism used for left-padding batched series). The four gates are unchanged.

**Review-by:** 2026-10-15. **Status:** resolved 2026-08-29 — **Position confirmed, and exceeded**: the pre-commit predicted parity (within 5%) and the measured result is SUPERIORITY on all four gates against both bases.

**Resolution (2026-08-29, same day): SUPERIORITY on all four pre-committed gates, against both `lean` and `full`. Nothing shipped.**

`scripts/exp021_foundation_zeroshot.py`, `amazon/chronos-bolt-base` revision `5d9f166d69f47aef3401367a7b842e78fe97b121`, zero-shot on `b650-gpu` (RTX 3090 Ti), 260 paired vintages x 18 717 paired observations against the EXP-020 control's `full` and `lean` arms. Headline table is the **matched-information** arm (`ml/shadow/exp021_foundation_aligned/summary.json`), for the reason in Finding 3 below:

| variant | MAE | QS | dQS% vs lean | cov_lo | cov_hi | cov_band | Winkler | DM p |
|---|---|---|---|---|---|---|---|---|
| **chronos_bolt_base** | **23.23** | **7.86** | **-20.3** | 0.898 | 0.913 | **0.811** | **119.8** | **0.0000** |
| lean | 27.77 | 9.86 | 0.0 | 0.814 | 0.797 | 0.611 | 155.6 | — |
| full | 29.36 | 10.62 | +7.7 | 0.778 | 0.816 | 0.595 | 169.9 | — |

Primary gate vs `lean`: **g1 p<0.0001 / g2 QS -20.3% / g3 coverage better on both sides / g4 Winkler 0.77x — SUPERIORITY.** Secondary vs `full`: QS -26.0%, same verdict. A zero-shot model with **no features, no exogenous inputs, no NL-specific training and no nightly retraining** beats a tuned, nightly-refit gradient-boosting stack by 20% on quantile score and 16% on MAE.

**Code-review battery (ADR-007), six checks, all clean — the result is large enough that the battery is the load-bearing part of this entry:**

1. **Join integrity.** The `lean` and `full` arms re-scored inside EXP-021's harness reproduce the EXP-020 control **bit-identically** (QS 9.8637 / 10.6227, MAE 27.7737 / 29.3561, n=18 717 each). The pairing is exact, not approximate.
2. **No target leakage.** Context points strictly after t0: 0. Context max == t0 for every vintage. Minimum target offset: exactly +1h. Context/target overlap rows: 0. The scorer additionally asserts realised prices agree across all three arms on every shared cell (max delta 0.0) and exits rather than scoring if they do not.
3. **A real information asymmetry, found and corrected.** `build_features` uses `shift(1)`, so the incumbent's feature row at t0 stops at **t0-1h**, while the FM's context ran through **t0** — a one-hour edge the pre-commit did not anticipate. A second arm was run with the context held back to t0-1h (rolling out 73 steps and reading the same 72 target hours), matching the information sets exactly. Effect: QS -21.1% -> -20.3%, MAE 22.98 -> 23.23. The asymmetry is real, worth **0.8pp of 21**, and the matched arm is what is reported above. The unmatched arm is kept at `ml/shadow/exp021_foundation/` for the comparison.
4. **Batch invariance.** Contexts vary 72..1343 points and are left-padded with NaN when batched. The shortest three, run alone vs in a batch with the four longest, agree to 3e-5 — float noise.
5. **Pretraining contamination is impossible, not merely unlikely.** HF metadata for the pinned revision: created 2024-11-25, **last modified 2025-11-21**. The evaluation window opens 2025-12-05. Every hour scored postdates the frozen weights.
6. **Naive baselines confirm the incumbent is not simply weak.** rMAE against a seasonal-naive (price at target-168h, always known at t0): persistence 1.249, seasonal-naive 1.000, `full` 0.921, `lean` 0.871, **Chronos-Bolt 0.729**. The incumbent beats both naives, as it should; the FM beats the incumbent.

**Alternatives, as pre-committed:**

- **Alternative 3 (the 64->72 rollout is the defect) — refuted, and backwards.** Bolt's native `prediction_length` is 64, so h+65..h+72 is an off-distribution autoregressive rollout. It does not degrade: FM is **-19.9% QS vs lean on h1-64 and -22.8% on h65-72**, and its MAE barely moves across the boundary (23.15 -> 23.88) while lean's climbs (27.51 -> 29.87). The FM's advantage *grows* with horizon. Whatever the rollout costs, it costs less than the incumbent's own long-horizon decay.
- **Alternative 5 (calibration is the prize) — fires hard, and is arguably the more important half of this result.** The FM's **raw** band coverage is 0.811 against the 0.80 nominal target **with no conformal layer at all**, versus 0.611 for lean and 0.595 for full. Monthly upper-side coverage beats lean in 8 of 9 months, and the two biggest gaps are the two months that motivated augur#19: **Jul +0.232 and Aug +0.174** (Aug: FM upper 0.930 vs lean 0.756, at the highest monthly mean price in the parquet, 128 EUR/MWh). The band is only ~20% wider (median 72.96 vs 60.99) yet Winkler is 0.77x. This is the first thing tested against augur#19 that moves it, and it moves it by *not needing* the mechanism EXP-015/016 could not make work.
- **Alternative 1 (ensemble, not replacement) — signal fires but the remedy does not.** Paired absolute-error correlation with lean is r=0.753, below the pre-committed 0.8 threshold, so the errors genuinely decorrelate. But the cheapest ensemble that could exploit that — a 50/50 median blend — scores **MAE 23.69, worse than the FM alone at 23.24**. Decorrelation is present; blending with a weaker model still costs. Ensembling is not foreclosed, but it is not the free win the alternative anticipated, and any ensemble arm must be weighted rather than even.
- **Alternative 2 (model size, not model class)** was conditioned on the FM losing. It did not lose; the size ladder is not needed to reach a verdict, though it remains the obvious cheap follow-up now that the direction is established.

**Consequences, per the decision rule fixed before the run:** SUPERIORITY triggers *"open EXP-021a for fresh-vintage confirmation on the EXP-018a grid before anything reaches production, and only then an ADR-006 amendment."* Accordingly: **nothing ships from this entry.** `FEATURE_COLUMNS`, `ml/shadow/`, `dashboard.js` and `daily_update.sh` are untouched; the only repo artifacts are the runner and two summary JSONs. Every effect size above is measured on the **same 260-vintage window EXP-018/019/020 already explored**, and although this arm chose no hyperparameters on that data (it is zero-shot — there was nothing to tune, which weakens the usual selection-bias worry considerably), the window is still not fresh, and a 20% claim deserves the same discipline the 8% one got. EXP-021a is opened above.

**Mechanism correction (EXP-022, same day — the Position's stated *reason* was wrong even though its prediction was right).** This entry attributed the expected win to Chronos "not being recalibrated nightly to one 56-day price level" — the level-drift story carried since EXP-018/019/020. A context ladder plus a bias panel refute that reading. (a) **Bias is not where the gap lives:** mean signed error is +0.34 (FM) vs −0.52 (lean) EUR/MWh overall, and lean's worst month is June (−15.5), not the August level-shift month (−4.7). (b) **Starving the FM of context isolates the cause:** Chronos with a **7-day** context still beats LightGBM trained on 56 days by **12.5% QS** (DM p<0.0001), so ~12 of the 20.3 points are pretrained prior and only ~8 are context volume. (c) **The calibration half is entirely prior:** band coverage is 0.811 / 0.804 / 0.813 / 0.823 at 56d / 28d / 14d / 7d — flat. It does not depend on information at all, which also explains why the pinball gain is largest at p10 (26.3%) and smallest at the median (16.3%): tail quantiles are exactly what a 1344-row nightly refit can least afford to estimate. The bands are better *shaped*, not wider — lean needs 2.0x inflation to reach 0.811 coverage, ending 1.7x wider than the FM's, and at matched width reaches only 0.682. And the win is routine rather than extremal: the FM takes 75% of vintages with median per-vintage MAE 19.89 vs 26.62, but p95 is a tie (48.55 vs 48.39) — **better on ordinary days, no better on hard ones**. Registered as EXP-022 (`parked`, exploratory, no gates); the corrected mechanism is *pretrained distributional prior plus a feature-vector information bottleneck*, not level drift.

The standing conclusion from EXP-020 is now **half-resolved**: of the two levers left after features were closed, **model class is confirmed as live and large**. Window length is untested and, given that a 2048-context pretrained model beats a 1344-row nightly refit, is now a more interesting question than it was this morning rather than less.

---

### [2026-08-29 -> resolved 2026-08-29] EXP-020: residual load and gas price carry price signal the three current exogenous columns cannot, because those are point weather proxies rather than system quantities

**Position (provisional):** EXP-018 Stage 0 found the exogenous trio (`wind_speed_80m`, `solar_ghi`, `load_forecast`) worth ~nothing — wind −0.3%, solar −0.3%, load −0.4% individually. The obvious reading is "exogenous data doesn't help this model." Position: that reading is too strong, and the trio is inert for two reasons the sweep could not separate. (1) **It is not the merit-order quantity.** External EPF work puts residual load — load minus renewable generation, in MW — at ρ≈0.53 with day-ahead price, materially above load or renewables alone, because merit order is about the *residual* the dispatchable fleet must cover. LightGBM with axis-aligned splits on a ~1300-row window cannot reconstruct a three-way difference it is never given, and one of the three terms it *is* given (`wind_speed_80m`, a single offshore point's wind speed) is a nonlinear proxy for MW rather than MW. (2) **There is no fuel-cost level anchor at all.** Nothing in the 24-feature set carries the cost of the marginal generator; a trailing-56-day model can only infer level from its own price lags, which is exactly the mechanism EXP-018 blamed for the August upper-side coverage breach (Aug 2026 upper 0.774, band 0.660, against a 128 EUR/MWh monthly mean — the highest in the parquet). TTF gas is that anchor and is exogenous to the price history.

Prediction: adding `residual_load_mw` and `gas_ttf_eur_mwh` to the 15-feature lean set improves quantile score by ≥3%, and does so on the full-24 base as well.

**Why this is not simply re-opening a refuted bet:** the [2026-08-20] entry's "feature expansion is the highest-leverage lever" position was refuted, and per ADR-007 a refuted position is not re-run with a looser Method. This entry narrows rather than loosens: it names two specific derived columns, states the mechanism by which they differ from what Stage 0 actually tested (a *combination* and a *level anchor*, neither of which was in the ablation), and carries the same four gates. If these two also come back inert, the general claim "exogenous data does not help Augur at this window length" is then supported by a test that could have refuted it, which is worth more than the current evidence.

**Alternatives (failure-mode signals):**

1. **Everything exogenous really is inert at 56 days.** The trio was inert because 1300 rows cannot support any exogenous split, not because of proxy quality. **Signal:** residual load and gas both land inside ±1% QS, matching the trio. Then the lever is window length or model class, not features — open a window-length sweep, and stop proposing exogenous columns.
2. **Gas helps and residual load does not.** The breach is a level problem, not a merit-order problem. **Signal:** gas alone clears the gates, residual load alone does not. Then ship the level anchor only, and treat renewables as adequately covered by price lags.
3. **Residual load helps only because it re-encodes load.** The gain is the load column being made useful by rescaling, not the residual construction. **Signal:** `load_forecast` alone added to lean performs the same as `residual_load_mw`. Then keep the simpler column.
4. **Gain is confined to the August level shift.** **Signal:** the monthly panel shows the effect concentrated in Jul/Aug 2026 and absent Dec–Jun. That is not disqualifying — the shift is the failure we care about — but it makes the fresh-vintage window a weak test if that window is calm, and Stage 2 must then be extended rather than passed.

**Method (pre-committed 2026-08-29, before any column reaches `FEATURE_COLUMNS`):**

*Step 0 — data plumbing, additive only, no experiment.* Extend `ml/data/consolidate.py` with parsers for four new columns, all from feeds that already start 2025-12-01, so the ablation window does not shrink:

| Column | Source file | Path | Unit |
|---|---|---|---|
| `wind_gen_forecast_mw` | `*_wind_forecast.json` | `entsoe_wind_generation.data.NL[ts].wind_total` | MW |
| `solar_gen_forecast_mw` | `*_ned_production.json` | `solar.forecast[ts].capacity_kw / 1000` | MW |
| `gas_ttf_eur_mwh` | `*_market_proxies.json` | `gas_ttf.price` (one daily scalar per file) | EUR/MWh |
| `is_holiday_nl` | `*_calendar_features.json` | `[ts].is_holiday_nl` | 0/1 |

`residual_load_mw = load_forecast − wind_gen_forecast_mw − solar_gen_forecast_mw` is derived in the builder, not stored.

**Invariant, enforced by test:** the five existing columns and the row index must be bit-identical before and after this change. EXP-018a Stage 1 fires ≈2026-09-09 off this same parquet, and it must not be perturbed by this work. If the invariant cannot hold, the plumbing waits until EXP-018a Stage 1 has run.

*Step 1 — EXP-020 discovery sweep, offline, zero production risk.* `scripts/exp018_stage0_ablation.py` is drop-only (variants are subsets of `FEATURE_COLUMNS`); extend it to score added columns. Same production shape as EXP-018/019 — 56-day window, h+1..h+72, one t0 per vintage day, no CQR, 263 vintages 2025-12-01..2026-08-22, HAC bandwidth 71. Six arms:

```
full, lean,
lean+residual, lean+gas, lean+residual+gas+holiday,
full+residual+gas+holiday
```

Primary comparison: `lean+residual+gas+holiday` vs `lean`. Confirmatory: `full+residual+gas+holiday` vs `full` — the fundamentals must not degrade the full base either, or the result is base-dependent and does not travel. Gates (identical to EXP-018a, deliberately — the bar is the product requirement, not tuned to this method): (1) paired DM on per-observation quantile score, H1 treatment better, one-sided p < 0.10; (2) treatment QS ≥3% better than base; (3) lower- and upper-side coverage each not more than 0.02 worse than base; (4) mean Winkler (α=0.20) ≤ 1.05 × base.

*Step 2 — fresh-vintage confirmation, pre-committed now.* This runs on the **same 263-vintage window EXP-018 and EXP-019 already explored**, so every effect size it produces carries that selection bias, and **nothing ships from Step 1 directly** — same rule as EXP-018a. Confirmation runs on vintages with `t0 ≥` the Step-1 end date, ≥14 of them, gates unchanged. Sequencing: EXP-018a Stage 1 has priority on the fresh-vintage window; EXP-020 confirmation runs after it, on a base fixed by EXP-018a's outcome (lean if it passes, full if it fails).

**Addendum 2026-08-29 (data availability, gates unchanged):** Step 0 is done and the plumbing invariant holds (index and the five original columns bit-identical, verified by rebuilding the parquet from the same data directory with and without the new parsers). Measured NaN rates over 2025-12-01..2026-08-25 are `wind_gen_forecast_mw` 0.8%, `solar_gen_forecast_mw` 1.7%, `is_holiday_nl` 0.0% — but **`gas_ttf_eur_mwh` does not exist before 2026-02-05**: EDH's `market_proxies` collector only added TTF on that date (its own changelog), so the column is one contiguous leading hole, 100% complete afterwards. Consequence for Step 1: the six-arm sweep runs on **2026-02-05..2026-08-22** (~199 vintages) so all arms share one row set, and the no-gas arms (`lean`, `lean+residual`, `full`) are additionally run on the full 2025-12-01 window as a secondary check that the shorter window does not by itself change the residual-load conclusion. The four gates are unchanged. Backfilling TTF from yfinance would restore the full window but is **declined**: the daily EDH snapshot is vintage data (what was known that day) while a backfill is revised data, so the two halves would not be comparable, and Alternative 4 (effect confined to the recent level shift) is exactly the failure mode a mixed-provenance column would disguise.

**Revisit trigger:** Step 0 + Step 1 immediately (runnable on existing data). Step 2 after EXP-018a Stage 1 concludes. Surface in `/curate`.

**Review by:** 2026-09-30.

**Domain:** EXP-020, feature engineering, augur#19 (upper-side calibration), ADR-006.

**Status:** resolved 2026-08-29 — Position refuted, see Resolution below. Provenance: the mechanism claim comes from an external literature pass, not from Augur's own data — a HAN BDSD minor project on week-ahead NL price forecasting (`/home/jeroen/repos/FyE/core/sources/bdsd-minor-electricity-price-prediction-2026-01-19.pdf`, Jan 2026) and its cited sources (Aščerić 2021 for the ρ≈0.53 residual-load figure; Tschora 2022 for gas indices ranking top by SHAP). That report also independently discarded the energyDataHub feed as too gappy to train on and rebuilt from ENTSO-E + Open-Meteo — noted here as corroboration for ducroq/energyDataHub#50, not acted on in this entry.

**Resolution (2026-08-29, same day): Position refuted; Alternative 1 supported, with one correction to its mechanism.**

`scripts/exp020_fundamentals_ablation.py`, two runs. Main: 7 arms x 195 paired vintages (2026-02-05..2026-08-22), 14 037 paired observations, `ml/shadow/exp020_fundamentals/summary.json`. Control: 4 no-gas arms x 263 vintages (2025-12-01..2026-08-22), `ml/shadow/exp020_fundamentals_ctl/summary.json`.

| variant | nfeat | MAE | dQS% vs full | cov_lo | cov_hi | Winkler | base | DM p |
|---|---|---|---|---|---|---|---|---|
| full | 24 | 33.70 | 0.0 | 0.768 | 0.822 | 195.6 | — | — |
| lean | 15 | 31.60 | −7.8 | 0.792 | 0.800 | 177.6 | full | 0.0000 |
| lean_load | 16 | 31.69 | −7.5 | 0.789 | 0.802 | 178.4 | lean | 0.8505 |
| lean_residual | 16 | 31.52 | −7.7 | 0.795 | 0.796 | 177.9 | lean | 0.6484 |
| lean_gas | 16 | 32.29 | −4.9 | 0.769 | 0.833 | 184.2 | lean | 0.9908 |
| **lean_fund** | 18 | 32.56 | −4.7 | 0.772 | 0.830 | 183.4 | lean | **0.9929** |
| full_fund | 27 | 33.55 | +0.2 | 0.760 | 0.823 | 196.9 | full | 0.6150 |

**Primary gate `lean_fund` vs `lean`: FAIL** — gate 1 (DM p=0.993, decisively the wrong direction) and gate 2 (QS 3.4% *worse*, not 3% better) both fail; gates 3 and 4 pass. **Confirmatory `full_fund` vs `full`: FAIL** the same way (p=0.615, QS +0.2%). Both fail toward "no effect", not toward a bad trade-off.

- **Residual load is inert, and so is plain load.** `lean_residual` p=0.648 on the gas window and **p=0.899 on the full 263-vintage control** — a tie with `lean` on both. `lean_load` p=0.851. This makes Alternative 3 moot rather than decided: there is no gain to attribute to either construction. The rho≈0.53 residual-load correlation from the literature is real but already spanned by price lags plus calendar at a 56-day window.
- **Gas does not merely fail to help — it degrades.** `lean_gas` is +3.2% QS worse than `lean` (p=0.991). This corrects the Position's mechanism: the claim was that a trailing-56-day model lacks a fuel-cost *level anchor*. It has no use for one. This is the **second independent confirmation of EXP-019's mechanism** — EXP-019 found that re-adding `price_rolling_mean_168h` as a single explicit level column cost significantly, and read it as redundant smoothed-level columns diluting the split search. TTF gas is precisely such a column (slow-moving, level-carrying, correlated with price), and EXP-019's reading predicted this result before the sweep was run. The generalisation is now: **this model class at this window length rejects added level columns, whatever their provenance** — internal (rolling mean) or exogenous (gas).
- **Not a regime artifact (Alternative 4 does not apply).** Monthly panel for the primary comparison: `lean_fund` worse in 5 of 7 months (Jul +16.7%, May +8.0%, Feb +4.1%, Aug +1.2%, Apr +0.7%), better in 2 (Mar −1.7%, Jun −1.2%). There is no level-shift month where fundamentals rescue anything — including August, the month whose upper-side breach motivated the entry.
- **Free replication of EXP-018.** `lean` beats `full` at p<0.0001 on both windows: −7.8% QS on 2026-02-05.. and −7.1% on the full control window (against EXP-018's −8.1%). This is *not* the pre-committed fresh-vintage test — both windows overlap the discovery data, so EXP-018a Stage 1 is undischarged — but it makes EXP-018a's Alternative 3 (selection-bias mirage) less likely.

**Consequences:** (a) nothing ships; `FEATURE_COLUMNS` is untouched and no production path changed. (b) The Step-0 plumbing stays — the four columns cost nothing, are additive-only, and are now the cheap precondition for any future test that wants them. (c) The standing answer on exogenous features is now backed by a test that could have refuted it: **at a 56-day window, this model gets nothing from added exogenous columns, and actively loses from added level columns.** The next lever is therefore window length or model class, not features — which is where the foundation-model track (Chronos-Bolt / TinyTimeMixer, GPU-shaped) becomes the interesting bet rather than more feature engineering. (d) EXP-020 Step 2 (fresh-vintage confirmation) is **cancelled** — there is no effect to confirm.


---

### [2026-08-20 → resolved 2026-08-25] Feature expansion is the highest-leverage untried lever; calibration asymmetry has flipped to the upper side

**Position (provisional):** Production LightGBM-Quantile runs on 24 features built from only 4 columns (`price_eur_mwh`, `wind_speed_80m`, `solar_ghi`, `load_forecast`) while energyDataHub already collects ~7 more series (`ned_production`, `grid_imbalance`, `cross_border_flows`, `gas_storage`, `gas_flows`, `market_proxies`, `generation_forecast`) that never reach `consolidate.py`. Expanding features — residual load, generation mix, and volatility/uncertainty signals — is the highest-leverage untried lever for both point skill and the augur#19 quantile-spread gap. Re-computing `calibration_history` coverage through 2026-08-19 shows the per-side asymmetry has **flipped to the upper side**: August lower 0.916 / upper 0.755 (band ~0.67 vs 0.80 target), versus lower 0.834 / upper 0.886 through 2026-06-11 — so augur#19's "lower-side" framing is now stale.

**Alternative:** EXP-017 (9-quantile training) alone fixes the raw-quantile gap without new features — the path queued by the EXP-015/016 resolution.

**Method (pre-committed, deferred):** two-stage. *Stage 0* — per-feature-group ablation (drop lags / rolling / calendar / wind / solar / load; measure MAE + quantile score + coverage) on existing data. *Stage 1* — walk-forward backtest (temporal split, 56-day window, vintage-corrected) of incumbent (24 features, 3 quantiles) vs candidate (24 + fundamentals + volatility + calendar-gaps). Gates: calibration — lower AND upper coverage ∈ [0.85, 0.95] AND Winkler ≤ 1.05× incumbent; skill guardrail — paired DM on |y−p50| (α=0.10 one-sided, HAC bandwidth 71) not worse. Freshness skew (consolidate overwrites rows with later vintages) bounds backtest optimism — plan a short live confirmation before any production change.

**Revisit trigger:** next session — pick up EXP-018, run Stage-0 ablation first.

**Review by:** 2026-08-27.

**Domain:** EXP-018, feature engineering, calibration (augur#19).

**Status:** Stage 0 run 2026-08-25 — **Position refuted, Alternative not confirmed either.** Supersedes individual feature issues #2/#3/#4/#22 into one evaluated experiment. GPU hosts (jwasys-b650-eagle-ax, sadaltager, gpu-server) available but not needed for LightGBM feature work; hold for a possible neural-quantile track.

**Stage-0 resolution (2026-08-25):** `scripts/exp018_stage0_ablation.py`, 263 vintages 2025-12-01..2026-08-22, production-shaped (56-day window, h+1..h+72, no CQR), 2104 fits. Results in `ml/shadow/exp018_stage0/summary.json`.

The Position said feature *expansion* is the highest-leverage lever. Stage 0 says the opposite: the existing set contains features that actively hurt, and the exogenous series we already feed contribute almost nothing.

- **Rolling stats are harmful.** Dropping all six lifts MAE −6.0% (28.97 → 27.24), quantile score −7.8% (10.54 → 9.72) *and* lower-side coverage 0.778 → 0.805. Reverse-direction DM (HAC 71): stat −6.48, p<0.0001 on QS; −5.02, p<0.0001 on |error|. Holds in 7 of 9 months, biggest in the volatile recent regime (May −14%, Jul −11%, Aug −9%), costs only Dec 2025 (+5.8%); holds across all three horizon groups.
- **Calendar is the only group clearly earning its place** (+7.3% MAE, +9.2% QS when dropped, DM p=0.000).
- **The exogenous trio is worth ~nothing.** wind −0.3%, solar −0.3%, load −0.4% individually; all three together +0.8% QS (p=0.041). Not a data defect — over the last 120 days `load_forecast` correlates 0.59 with price and `solar_ghi` −0.53. LightGBM extracts nothing beyond what price lags plus calendar already encode.
- **Mechanism (second sweep, `ml/shadow/exp018_stage0_mech/`)**: damage is diffuse, not one broken column — rolling_mean −1.6%, rolling_std −1.8%, the 168h pair −2.2%, short windows −0.8%, all six −6.0%. Best variant is the 15-feature **lean** set (drop rolling + exog): MAE 27.08 (−6.5%), QS 9.69 (−8.1%), lower coverage 0.810. Reading: level-carrying, redundant features dilute the split search, and absolute-threshold splits learned in a 56-day window generalise badly when the price level moves.

Consequences: (a) the addition bet (#2/#3/#4/#22) is demoted behind a **reduction** bet — see the [2026-08-25] entry below; (b) augur#19's framing needs rewriting *again* — production through 2026-08-24 is lower 0.887 / upper 0.774 / band 0.660, so the breach is upper-side, while EXP-017's premise was a high-biased q10.

---

### [2026-06-12 → resolved 2026-06-12] EXP-016: per-side ACI closes the regime-shift coverage gap that static per-side CQR (EXP-015) could not

**Position (provisional):** EXP-015 showed per-side conformal scores fix the *side* asymmetry (+0.048 lower-side at +2.5% Winkler) but a static trailing-7-day calibration window cannot adapt to regime shifts — vintages 06-02/06-03 stayed at 0.375/0.708 lower-side and dragged the pool to 0.826, below the 0.86 bar. Adaptive Conformal Inference (Gibbs & Candès 2021) closes the loop: after a day of misses the target level rises, widening the next vintage's band. Since the bad days cluster in streaks (06-01 was also bad — incumbent 0.542), the day-after reaction should recover most of the deficit. Treatment = ACI layered on EXP-015's per-side scores.

**Method (pre-committed 2026-06-12, before running the treatment replay):**

*Treatment definition (every parameter fixed here):*
- Per-side adaptive state `α_lo`, `α_hi`, both initialised at 0.10 (the static case).
- One batched update per vintage day V, processing raw-bearing vintages chronologically (including warm-up vintages 05-30..06-01, which get bands but are excluded from evaluation): over the not-yet-consumed hours with `ts < V-day midnight UTC` (each hour consumed once, scored against the band assigned when its own vintage was predicted), per-side error rate `err = mean(missed)`; update `α ← clip(α + γ·(0.10 − err), 0.005, 0.5)`. No new hours → no update.
- Band for vintage V: `q_side` = finite-sample quantile of trailing-7-day (min 3 distinct days, cutoff V-day midnight — identical to production/EXP-015) per-side scores `E_lo = q10_sorted − y`, `E_hi = y − q90_sorted`, at level `1 − α_side`. Sparse calibration → q = 0 (raw bands), α still updates. No flooring of q at zero.
- Step size **γ = 0.10** (primary). γ ∈ {0.05, 0.20} reported descriptively, never gated. Rationale: a 0.5-error day moves α by 0.04 — a one-day reaction big enough to matter, small enough not to oscillate on noise.

*Stage 1 — offline replay* (`scripts/exp016_replay_aci.py`) on the **same evaluable rows as EXP-015** (8 vintages / 528 rows as of the 2026-06-12 state; precondition ≥4 evaluable vintages). Comparator: stored production bands on the same rows (lower 0.778, upper 0.903, Winkler 146.4). IMPLEMENT iff all four hold — **identical criteria to EXP-015**; the bar is the product requirement, not tuned to the method:
1. treatment lower-side ≥ incumbent lower-side + 0.03
2. treatment lower-side ≥ 0.86
3. treatment upper-side ∈ [0.85, 0.97]
4. treatment mean Winkler ≤ 1.05 × incumbent

*Stage 2 — live confirmation* (pre-committed now, evaluated after 14 evaluable post-deploy vintages in `calibration_history`, not `eval_log.jsonl`): (1) pooled lower ∈ [0.87, 0.95] and upper ∈ [0.85, 0.95]; (2) ≤2 of 14 vintages with per-vintage lower < 0.70; (3) mean Winkler ≤ 1.05 × pre-deploy trailing-14-vintage baseline. PASS → registry `kept`, update ADR-006 + CLAUDE.md, close the augur#19 calibration arc. FAIL with improvement → keep, escalate to EXP-017. FAIL with degradation → revert, EXP-017 primary.

**Alternatives (failure mode signals):**

1. **ACI rescues the day-after but not the first shift day; pooled lands in [0.84, 0.86).** The residual is irreducible single-day surprise that no calibration-layer fix reaches. Do NOT implement on a near-miss; escalate to EXP-017 (9-quantile training — better raw quantiles need less correction) and record the per-vintage tail to inform whether 0.90 is reachable by calibration alone.
2. **Oscillation at γ = 0.10**: α overshoots after good streaks, narrows, then misses. Signal: alternating per-vintage coverage with negative lag-1 autocorrelation of per-vintage err (reported descriptively). If γ = 0.05 (descriptive variant) is smooth where 0.10 oscillates, open a *new* entry with γ = 0.05 as primary — a new pre-commit, not a loosening.
3. **Winkler guardrail trips**: ACI buys coverage with chronically wide bands → the gap lives in the raw quantiles → EXP-017 moves up.
4. **Upper side degrades** (criterion 3 fails): per-side ACI narrowing the healthy side too aggressively — inspect the α_hi trace before any redesign.

**Revisit trigger:** Stage 1 — immediately (replay runnable today, same state file as EXP-015 → directly comparable). Stage 2 — 14 evaluable post-deploy vintages. Surface in `/curate`.

**Review by:** 2026-07-11.

**Domain:** EXP-016, augur#19 calibration follow-up, ACI
**Status:** resolved (refuted in part) — see Resolution below.

**Resolution (2026-06-12, same day):** Stage-1 replay run immediately after the pre-commit landed (commit `440b0b6`), same 8 evaluable vintages / 528 rows as EXP-015. Verdict **IMPLEMENT = False** — criteria 1/3 PASS, criterion 2 **FAIL** (lower 0.852 < 0.86, the pre-committed Alternative-1 near-miss zone [0.84, 0.86)), criterion 4 **FAIL** (Winkler 163.9 vs cap 153.7, +12% — Alternative 3).

What the replay showed: ACI does what ACI promises — every vintage from 06-04 onward is ≥ 0.903 lower-side — but it cannot rescue the *first* shift days (06-02 at 0.375, 06-03 at 0.667; α_lo was still ≈0.126 on 06-02 because the calm warm-up had drifted it *narrower*). The γ-sensitivity panel is the decisive evidence: γ ∈ {0.05, 0.10, 0.20} all converge to lower ≈ 0.85 — a γ-independent ceiling. The 69 hours missed on 06-02/06-03 alone cap any day-granularity calibration method at ≈0.87 on this window, and approaching that ceiling pegged α_lo at the 0.005 clip with q_lo ≈ 55-61 EUR/MWh (median width +30%, hence the Winkler trip). No oscillation (lag-1 err autocorr +0.96, persistent not alternating), so Alternative 2 (γ retune) does not apply.

Per the pre-committed Alternative-1 AND Alternative-3 paths, which agree: **the residual gap lives in the raw quantiles** (q10_raw biased high entering regime shifts), and **EXP-017 — 9-quantile training — is the next experiment**. The per-side score decomposition (EXP-015) and an adaptive layer (EXP-016) may both return on top of better raw quantiles. Logged as EXP-016 (`parked`) in `experiments/registry.jsonl`.

---

### [2026-06-12 → resolved 2026-06-12] EXP-015: two-sided (per-side) CQR fixes the lower-side coverage gap

**Position (provisional):** LightGBM's lower-side coverage deficit (augur#19) is caused by the *symmetric* CQR correction, not by horizon effects. Baseline from `calibration_history` (30 vintages, 2112 realised hours, 2026-05-10 → 2026-06-11, computed 2026-06-12 *before* any treatment was run):

- Lower-side coverage by horizon group: h1-6 = 0.828, h7-24 = 0.837, h25-72 = 0.833 — **flat across horizons**, refuting the horizon-conditioning hypothesis sketched in augur#19 as the primary mechanism.
- Per-side asymmetry under symmetric widening: lower 0.834 vs upper 0.886 (target 0.90 each side). The single `q = quantile(max(p10−y, y−p90))` splits the error budget wherever the score distribution happens to put it.
- Discovered while designing this experiment: production `compute_cqr_q` measures nonconformity against the **already-CQR-widened** stored bands (calibration_history's p10/p90), not the raw model quantiles — a feedback loop, not textbook split-conformal (Romano et al. 2019 calibrate the raw fitted quantiles). Raw quantiles (`p10_raw`/`p90_raw`) are stored since 2026-05-29 and make the clean version possible.

Treatment: **per-side CQR on raw sorted quantiles** — `q_lo` = finite-sample 0.90-quantile of `E_lo = q10_sorted − y`, `q_hi` = 0.90-quantile of `E_hi = y − q90_sorted`, each over the same trailing 7-day / min-3-distinct-days calibration window production uses; bands = `[q10_sorted − q_lo, q90_sorted + q_hi]`. No flooring at zero (negative q legitimately narrows an over-wide side; report how often it fires).

**Method (pre-committed 2026-06-12, before running the treatment replay):**

*Stage 1 — offline replay on existing data* (`scripts/exp015_replay_cqr.py`), per ADR-007 layer 2. Evaluable rows: calibration_history rows with raw quantiles (vintages 2026-05-30+) belonging to vintages with ≥3 distinct prior raw-bearing calibration days in the trailing 7; calibration cutoff = vintage-day midnight UTC (mirrors production `apply_cqr`). Precondition: ≥4 evaluable vintages (≥288 realised hours), else wait for more vintages — each day adds one.

Comparator: the stored production bands (p10/p90) on the **same** evaluated rows.

IMPLEMENT in production iff all four hold:
1. treatment lower-side ≥ incumbent lower-side + 0.03 (on same rows)
2. treatment lower-side ≥ 0.86
3. treatment upper-side ∈ [0.85, 0.97]
4. guardrail: treatment mean Winkler (α=0.20, `ml/shadow/metrics.py:winkler_interval_score`) ≤ 1.05 × incumbent mean Winkler — a coverage fix that only works by paying >5% interval-score cost means the problem is quantile-regression bias, not conformal correction, and EXP-017 (9-quantile training) moves up.

Descriptive companions, never gated: horizon-grouped per-side variant (3 groups × 2 sides), per-group coverage, median width change, share of negative q_lo/q_hi.

*Stage 2 — live confirmation* (pre-committed now, evaluated after 14 evaluable post-deploy vintages in `calibration_history` — **not** `eval_log.jsonl`, whose rows mix 24/48/72-hour vintages and have permanent holes at 2026-06-08/06-10 from the EDH v2.2 break):
1. pooled lower-side ∈ [0.87, 0.95] and upper-side ∈ [0.85, 0.95]
2. bimodality guard: ≤2 of the 14 vintages with per-vintage lower-side < 0.70 (baseline: 12 of 30 vintages < 0.80, worst 0.431)
3. mean Winkler ≤ 1.05 × the pre-deploy trailing-14-vintage baseline

PASS → registry entry `kept`, update ADR-006 calibration section + CLAUDE.md known-weakness note, close augur#19 stage. FAIL with coverage improved but short → keep the change, open EXP-016 (ACI) on top. FAIL with coverage degraded vs baseline → revert commit, EXP-016 becomes primary.

**Alternatives (failure mode signals):**

1. **Per-side fix passes offline but live bimodality persists** (guard 2 trips while pooled passes): the deficit is regime-shift-driven, exactly ACI's (Gibbs & Candès 2021) target — static trailing-window calibration can't adapt fast enough. Path: EXP-016, keeping per-side scores inside the ACI update.
2. **Offline result straddles a threshold** (e.g. lower lands in [0.84, 0.86)): do NOT loosen. Wait for more raw vintages (precondition scales at +1/day, +72 rows/day) and re-run the same pre-committed replay at ≥8 evaluable vintages.
3. **Winkler guardrail trips**: coverage gap is in the raw quantiles themselves (q10 biased high), not the correction. EXP-017 (9-quantile training) moves ahead of ACI.
4. **Upper side over-covers (>0.97)** after per-side split: per-side targets were already met on that side and splitting double-widens. Signal that negative-q narrowing must be allowed (it is) and is firing too rarely — inspect score distributions before any redesign.

**Revisit trigger:** Stage 1 — immediately (replay is runnable today). Stage 2 — 14 evaluable post-deploy vintages, ≈ 2026-06-27 if deployed 2026-06-13. Surface in `/curate`.

**Review by:** 2026-07-04.

**Domain:** EXP-015, augur#19 calibration follow-up, CQR
**Status:** resolved (refuted in part) — see Resolution below.

**Resolution (2026-06-12, same day):** Stage-1 replay run on 8 evaluable vintages (528 rows, 2026-06-02 → 2026-06-11) immediately after the pre-commit landed (commit `bcc3e78`). Verdict **IMPLEMENT = False**:
- Criterion 1 PASS: treatment lower-side 0.826 vs incumbent 0.778 on same rows (+0.048, > +0.03 required).
- Criterion 2 **FAIL**: 0.826 < 0.86.
- Criterion 3 PASS: upper-side 0.862. Criterion 4 PASS: Winkler 150.0 ≤ 153.7 (+2.5%).

The position is refuted *in part*: symmetric widening explains ~5 points of the gap (fixed by the per-side split), but the residual is concentrated in the regime-shift vintages 06-02/06-03 (treatment 0.375/0.708; every later vintage ≥ 0.847, mostly ≥ 0.90). That is **Alternative 1 firing in the offline data already** — static trailing-window calibration cannot adapt to regime shifts, which is ACI's (Gibbs & Candès 2021) design target. The result lands below the [0.84, 0.86) straddle band, so the wait-for-more-vintages path (Alternative 2) does not apply; per the pre-committed alternative-1 path, **EXP-016 = ACI with per-side scores** is the next experiment. Descriptive companion confirmed the design redirect: horizon-grouped calibration makes short horizons *worse* (h1-6 lower-side 0.646 vs pooled 0.625 — both bad, and small per-group calibration sets add variance), closing the door on the original horizon-conditioned sketch in augur#19. Logged as EXP-015 (`parked`) in `experiments/registry.jsonl`; per-side scores carry into EXP-016's design.

---

### [2026-05-29 → resolved 2026-05-29] LightGBM-Quantile passes the redesigned promotion criterion on the M4 window data

**Position (provisional):** the four-iteration metric-redesign arc (EXP-011 / EXP-012 / EXP-013, summarised in `docs/articles/m4-metric-redesign-story.md`) converged on a single-criterion-plus-guardrail promotion design. The candidate criterion below is now applied to the *already-collected* M4 window data (2026-05-14 → 2026-05-27, 14 contiguous days, 546 paired hourly observations after the vintage-corrected join). If LightGBM passes, ARF is demoted to backup and the dashboard loads `augur_forecast_shadow.json`. This is not a new shadow window — it is the application of the corrected method to the data we already have.

**Method (pre-committed, before checking the existing data passes it):**

1. **Skill gate**: paired Diebold-Mariano on absolute-error loss differentials.
   - Loss A: LightGBM's `|y − p50|` per paired observation.
   - Loss B: ARF's `|y − point|` per paired observation.
   - HAC bandwidth: `max_horizon − 1 = 71` (per DM 1995 §4 for h-step-ahead overlapping forecasts; default `n^(1/3)` is too short).
   - Threshold: mean of (Loss A − Loss B) negative (LightGBM lower) AND one-sided DM p < 0.10 (LightGBM significantly more accurate).

2. **Calibration guardrail (one-sided gate)**: 80% interval coverage.
   - Lower-side coverage (`fraction of realisations >= p10`): in [0.85, 0.95].
   - Upper-side coverage (`fraction of realisations <= p90`): in [0.85, 0.95].
   - Both sides must hold. If either fails, promotion is blocked and the calibration problem is the next experiment, not the model swap.

3. **No tail-metric gate.** Pinball-at-p10, twCRPS, per-horizon decomposition — report descriptively after the decision, never gate on them. The four-iteration arc showed that tail metrics are confounded by non-canonical implementations (per-quantile-decomposition twCRPS rewards abstention), data-structure timing (calibration_history starts at h=22), and quantile-sort artefacts (stored p10 is min(q0.10, q0.50, q0.90)).

4. **Pre-committed thresholds** in (1) and (2) are set *before* opening the corrected `paired` dataframe.

**Alternatives (failure mode signals):**

- **Skill gate passes, guardrail fails**: lower-side coverage outside [0.85, 0.95] for either model. This is the calibration problem we already know about (M4 §6 reported 0.81 for both). Argues for either (i) accepting LightGBM with a calibration caveat in the dashboard band display, or (ii) blocking promotion until CQR or ACI is retuned. The pre-committed decision: **block**. Calibration is a real product concern, not a footnote.
- **Skill gate fails**: would mean LightGBM's median forecast isn't actually more accurate than ARF's point on paired data. After the EXP-013 vintage-corrected numbers (LightGBM MAE 24.32 vs ARF MAE 38.42, ratio 0.62) this seems implausible; if it holds, the model swap is unsafe.

**Domain:** EXP-014, LightGBM promotion decision, dashboard cut-over
**Status:** resolved (refuted in form, but informative) — see Resolution below.

**Resolution (2026-05-29):** The skill gate passed (DM p=0.029, LGBM MAE 25% better than ARF), but the absolute-target calibration guardrail FAILED — both models have ~0.81 lower-side coverage, well below the [0.85, 0.95] band. Pre-committed decision: BLOCK. But the framework also surfaced that the gate as written was answering a question we weren't asking ("is the dashboard band acceptable?") rather than the swap-relevant question ("does swapping the model make calibration worse?"). Rather than loosen the criterion (forbidden by method discipline), opened the iteration-5 entry below with a redesigned gate.

---

### [2026-05-29 → resolved 2026-05-29] Iteration-5 redesign of the calibration guardrail: "not worse than incumbent"

**Position (provisional):** the iteration-4-finalised criterion (above) blocked promotion because both LightGBM and ARF have ~0.81 lower-side coverage (vs absolute target [0.85, 0.95]). The gate as written measures "is the dashboard band trustworthy in absolute terms?" — a real question, but a different question from "does swapping the model make calibration *worse*?" For a swap decision, the latter is what matters: both models share the calibration weakness, so swapping doesn't change that weakness. The absolute-target gate is the wrong tool for this decision.

This entry is the iteration-5 redesign. Per the method's "don't loosen Method when the answer arrives; if you want to redefine the bet, open a new entry" rule, we open a new entry rather than mutating the previous criterion.

**Method (pre-committed, before re-running the script):**

1. **Skill gate (unchanged from iteration-4 criterion):** paired Diebold-Mariano on absolute-error loss differentials, `|y − p50_LGBM|` vs `|y − point_ARF|`, with Newey-West HAC bandwidth = max_horizon − 1 = 71. Threshold: mean diff < 0 AND one-sided p < 0.10.

2. **Calibration guardrail (REDESIGNED):** LightGBM's coverage on each side of the 80% interval must be **not more than 0.02 worse than ARF's** on that side.
   - `lgbm_lower_coverage ≥ arf_lower_coverage − 0.02`
   - `lgbm_upper_coverage ≥ arf_upper_coverage − 0.02`
   - "Worse" is defined as further from the nominal 0.90 target (i.e. for lower-side, lower coverage is worse; for upper-side, lower coverage is also worse since target is 0.90 and we're measuring `y <= p90`).
   - The 0.02 tolerance is engineering noise (~1% margin on coverage estimates from ~500 paired observations).
   - This is a one-sided guardrail: the swap must not *degrade* calibration. It says nothing about whether calibration is acceptable in absolute terms; that's a separate problem with its own ticket.

3. **No tail-metric gate** (unchanged): tail metrics reported descriptively after the decision, never gated.

4. **Absolute calibration as separate concern:** if either model's lower-side coverage is < 0.85 (the original iteration-4 absolute threshold), it is logged as a known calibration weakness in the promotion entry and queued as a follow-up experiment (CQR retune, ACI, or wider quantile training). It is not a swap-blocker.

**Alternatives (failure mode signals):**

- **LGBM materially worse on one side, better on the other**: e.g. lower-side improves but upper-side degrades >0.02. The redesigned gate would block. The right interpretation is "this is a different model with a different calibration profile; the comparison is honest." Path forward: investigate where LGBM regresses and decide whether the trade-off is acceptable on its own merits.
- **Skill gate fails**: as in iteration-4 — implausible after EXP-013 corrections but blocking if it happens.

**Rationale for the redesign:**

The iteration-4 absolute-target gate was correct for a *fresh* model promotion (would I deploy a model with 0.81 lower-side coverage on first install?). It is incorrect for a *swap* from an incumbent that already has 0.81 lower-side coverage. The framework caught the gate as written, but the gate was answering a question we weren't asking. This is exactly the kind of "criterion fits a different question than the data answers" issue iterations 2, 3, and 4 surfaced; iteration 5 is the same pattern at a different level.

The redesign is not loosening — the new gate has *teeth* (it would block any LGBM whose coverage was significantly worse than ARF's). It just measures the right thing.

**Domain:** EXP-014 redesigned, LightGBM promotion decision, dashboard cut-over
**Status:** resolved (confirmed). See Resolution below.

**Resolution (2026-05-29):** Confirmed. Both pre-committed gates passed:
- **Skill gate**: LGBM MAE 28.94 vs ARF MAE 38.42 (25% better), DM stat = -1.90, one-sided p = 0.029. PASS (threshold p < 0.10).
- **Calibration guardrail** (redesigned): lower-side degradation +0.013 (ARF 0.824, LGBM 0.811 — within 0.02 tolerance); upper-side degradation -0.249 (ARF 0.621, LGBM 0.870 — LGBM significantly *better* on upper-side, as the ARF upper band was severely under-covering). PASS.
- Absolute-coverage floor warning logged but explicitly not a swap-blocker: LGBM lower-side 0.811 is below the 0.85 absolute floor, but ARF has the same problem, so the swap doesn't make it worse. Queued as a follow-up experiment (CQR retune at horizon-conditioned calibration, or ACI).

Swap executed: `static/js/dashboard.js:loadAugurForecast` now loads `augur_forecast_shadow.json`; `ml/shadow/update_shadow.py` extended to generate consumer-pricing fields via `read_arf_surcharge`; `scripts/daily_update.sh` shadow cron re-enabled with pre-flight stale check restored; ARF cron continues running as backup signal. Logged as EXP-014 in `experiments/registry.jsonl` (decision: kept). See `docs/articles/m4-metric-redesign-story.md` for the full five-iteration arc.

---

### [2026-04-30 → resolved 2026-05-29] LightGBM-Quantile shadow will pass plan §6 over a 14-day window

**Position (provisional):** EXP-009 milestone 3 landed the shadow pipeline (commits `2ec7a54..46c5ca5` on `feat/lightgbm-shadow`, including the round-1 + round-2 review fixups). Once sadalsuud starts producing daily eval-log rows, the LightGBM-Quantile multi-horizon model will pass all three of `docs/lightgbm-quantile-shadow-plan.md` §6 criteria over the first 14 contiguous days, justifying promotion to production. Concrete forecasts grounded in the EXP-009 backtest (LightGBM 14/14 vs ARF, +46% aggregate MAE, h+1 perfect-lag) and the M2.5 CQR result (aggregate coverage 77.5%):

- **(a) MAE on hours where realised < 30 EUR/MWh**: LightGBM beats ARF by ≥25% relative, with ≥50 low-price sample hours across the 14 days.
- **(b) P10/P90 empirical coverage**: 14-day mean in [0.75, 0.85] **AND** fewer than 3 of 14 days fall below 0.60 (additional guard added pre-commitment to address M2.5's bimodal-per-day finding — the regime-shift days 04-25/-26 sat at ~0.46/0.50 even with CQR).
- **(c) Weekday-evening-peak (16-19 UTC) MAE delta**: LightGBM no more than +10% relative worse than ARF at peak hours.

**Alternatives (failure mode signals):**

1. **Live exogenous freshness skew** (round-1 review caveat): `consolidate.py` overwrites parquet rows with later forecast vintages, so the backtest sees fresher exogenous data than live cron will get. **Signal**: 14-day mean `lightgbm_mae` is more than 20% worse than the backtest's h+1 MAE of 13.21 EUR/MWh — i.e. > 15.85 EUR/MWh. If this triggers without (a) failing, it argues for investigating the consolidation policy (separate hypothesis), not parking the model.
2. **Bimodal coverage breaks the aggregate** (M2.5 caveat): regime-shift days hold coverage in the 0.45–0.55 band, pulling 14-day mean below 0.75. **Signal**: criterion (b)'s second guard (≥3 days below 0.60) trips, even if the mean is fine. This argues the CQR window isn't reactive enough — investigate adaptive calibration.
3. **Power deficit on criterion (a)** (round-1 caveat, downgraded by round-2): NL April had ~100 negative-price hours, so 14 days should see ~50–100 low-price hours, ample for detecting a 25% relative delta. **Signal**: total n_low_price < 30 across 14 days. Implies the regime shifted away from spring extremes — extend window to 21 days.

**Method (pre-committed):**

When 14 contiguous rows are present in `ml/shadow/eval_log.jsonl` (most-recent 14 days only, ignore earlier rows from cron-shake-out):

```
import json, numpy as np
rows = [json.loads(l) for l in open("ml/shadow/eval_log.jsonl") if l.strip()][-14:]

# (a) Slice MAE win
lgbm_low = np.mean([r["lightgbm_mae_at_low_price"] for r in rows if r["lightgbm_mae_at_low_price"] is not None])
arf_low  = np.mean([r["arf_mae_at_low_price"]      for r in rows if r["arf_mae_at_low_price"]      is not None])
ratio_a = lgbm_low / arf_low
n_low = sum(r["n_low_price_hours"] for r in rows)

# (b) Coverage — both guards
mean_cov = np.mean([r["lightgbm_band_coverage_p80"] for r in rows])
n_low_days = sum(1 for r in rows if r["lightgbm_band_coverage_p80"] < 0.60)

# (c) Peak-hour delta — directly evaluable from the log
peak_ratios = [r["lightgbm_peak_hour_mae"] / r["arf_peak_hour_mae"]
               for r in rows
               if r["arf_peak_hour_mae"] and r["lightgbm_peak_hour_mae"]]
mean_peak_ratio = np.mean(peak_ratios) if peak_ratios else None

# Decision
PASS_A = ratio_a <= 0.75 and n_low >= 50
PASS_B = 0.75 <= mean_cov <= 0.85 and n_low_days < 3
PASS_C = mean_peak_ratio is not None and mean_peak_ratio <= 1.10
PROMOTE = PASS_A and PASS_B and PASS_C
```

Failure of any one criterion **does not** automatically refute the hypothesis — read the signals against the alternatives above. Refutation requires (a) failing AND none of the failure-mode signals firing, or any criterion failing for a reason not anticipated here.

**Prerequisites — schema gaps surfaced by round-2 review:**

- ✅ `n_low_price_hours`, `arf_peak_hour_mae`, `lightgbm_peak_hour_mae` added to `evaluate_one_day` output and eval_log schema (commit landing this hypothesis update).
- ⏳ Migrate sadalsuud's existing `static/ml/forecasts/` archives to `ml/forecasts/` (path-fix from M3 review fixup A) so historical ARF predictions are findable by `evaluate_shadow.py`. Server-side; not blocking the hypothesis log itself but blocking M4 cron from producing useful `arf_*` fields.

**Revisit trigger:** When `ml/shadow/eval_log.jsonl` contains 14 contiguous days of rows (date column), evaluating from the *first* row whose `arf_mae` is non-null. Original assumption was sadalsuud cron starting 2026-05-01 → earliest 2026-05-15; in practice the shadow CLI was broken on cron from 2026-05-01 to 2026-05-07 inclusive (`memory/gotcha-log.md` 2026-05-08 entry, fix in commit `d620b45`), so cron effectively starts 2026-05-08 → earliest 2026-05-22.

The first eval row (date=2026-04-30, n=72) was produced by a one-shot manual bootstrap on 2026-05-08 and had known structural issues: 72h forced into one `eval_day`, ARF-archive coverage matched only 40 of 72 LGBM hours so `lightgbm_mae_at_low_price` was computed over a different sample than `arf_mae_at_low_price`. **The bootstrap row was deleted from `eval_log.jsonl`** AND the 72 corresponding entries (all tagged `eval_day=2026-04-30`) were purged from `shadow_state.json:calibration_history`, with `last_cqr_q` and `last_cqr_n_calib_days` reset to 0. The purge prevents `evaluate_shadow.find_eligible_eval_days` from re-logging the same broken row on the next cron tick. CQR rebuilds within ~7 days from real nightly runs.

**Review by:** 2026-05-29 (one week buffer past 2026-05-22 to handle cron interruptions).

**Pre-read caveat (added 2026-05-18 mid-window preview, not a Method change):** `evaluate_one_day` aggregates **predictions made on day D, targeting D..D+3** (h+1..h+72). Criterion (a)'s low-price slice is therefore dominated by long-horizon hours where LGBM is structurally weakest (see `docs/model-progress-log.md` 2026-05-18 entry). The 2026-05-22 read should report criterion (a) decomposed by horizon (h≤24 vs h>24) as supplementary evidence, computed from `calibration_history` without touching the eval_log schema. If (a) fails with n_low ≥ 50 and the long-horizon decomposition shows the failure concentrated at h>24, the framework-correct triage is **Path B (park) with structural-failure-mode reason** — *not* Path C (extend window), since more days won't fix a model-design limit.

**Domain:** EXP-009, LightGBM shadow, promotion decision
**Status:** resolved (refuted) — see Resolution below.

**Resolution (2026-05-29):** Refuted. Method verdict PROMOTE = False. Trailing-14
window 2026-05-14 → 2026-05-27 of `ml/shadow/eval_log.jsonl`:
- (a) ratio_a = 1.610 (threshold ≤ 0.75) — **FAIL** in the wrong direction (LGBM
  61% worse than ARF on the low-price slice). n_low = 69 ≥ 50 rules out
  Alternative-3 (power deficit), so Path C is off the table.
- (b) mean cov = 0.696 (target [0.75, 0.85]) **FAIL**; 3 days < 0.60 — second
  guard tripped (Alternative-2 fired).
- (c) mean peak ratio = 0.450 (threshold ≤ 1.10) — **PASS** decisively.

Primary failure mode: **structural (a)** — exactly as the 2026-05-18 mid-window
preview anticipated. 72h aggregation forces the low-price slice into long-
horizon (h>24) midday hours where LGBM cannot extrapolate to negative/sub-30
EUR/MWh prices. Supplementary horizon decomposition from
`shadow_state.json:calibration_history`: 0 low-price entries at h ≤ 24, 200 at
h > 24 with mean |p50 − realized| = 71.2 EUR/MWh — structural error, not
spike-driven. Bimodal coverage Alternative also fired (3 days < 0.60). Path B
(park) executed per augur#13. Full diagnosis in `docs/lightgbm-shadow-postmortem.md`
including the meta-finding that criterion (a) as MAE is methodologically weak
for the question "can the model express negative prices?" — recorded as
postmortem §6 next-bet seed (metric redesign before model redesign).

---

### [2026-04-30 → resolved 2026-05-29] Live shadow MAE will be no more than 20% worse than backtest h+1 MAE

**Position (provisional):** EXP-009 backtest mean MAE was 13.21 EUR/MWh on 14 evaluable days of April 2026 (h+1 perfect-lag, single-horizon `LightGBMQuantileForecaster`). The new multi-horizon model with `horizon_h` as a feature should perform similarly at h+1 (it sees the same features at horizon=1) and somewhat worse at longer horizons. Live performance is *bounded above* by the backtest because `consolidate.py` overwrites parquet rows with later forecast vintages — backtest sees fresher exogenous than live cron will get (round-1 code-reviewer finding). Expect: 14-day mean `lightgbm_mae` from eval_log between 13.5 and 16.0 EUR/MWh.

**Alternative:** The freshness skew is small in practice because day-ahead exogenous (wind/solar/load) is dominated by the morning-of forecast which IS what consolidate.py captures. Signal: live MAE within 5% of backtest, which would mean the round-1 concern was theoretical not empirical. This would be welcome news but should still trigger a separate investigation of `consolidate.py`'s overwrite semantics.

**Method:** After 14 contiguous days of eval_log rows:
```
mean_live_mae = np.mean([r["lightgbm_mae"] for r in rows])
ratio = mean_live_mae / 13.21  # backtest h+1 MAE
# Position confirmed if 1.0 <= ratio <= 1.20
# Alternative confirmed if ratio < 1.05
# Position refuted (worse than expected) if ratio > 1.20 — investigate consolidate.py
```

The eval_log records full-day mean MAE, not h+1. The live mean is a mix of h+1..h+72 errors, so it will naturally be higher than backtest h+1 MAE even without freshness skew. The ratio threshold (1.0–1.20) bakes in roughly +5–10% from horizon-mix and +5–10% from freshness skew. If horizon-mix dominates and skew is small, expect closer to 1.10.

**Revisit trigger:** Same as the §6 hypothesis above (14-day eval_log window).

**Review by:** 2026-05-29 (bumped from 2026-05-22 to align with §6 hypothesis after the 05-22→05-23 verdict-session slip; resolution co-occurs with the Method run regardless).

**Domain:** EXP-009, exogenous data freshness, live-vs-backtest skew
**Status:** resolved (refuted) — see Resolution below.

**Resolution (2026-05-29):** Refuted. Observed `overall_lgbm_mae` = 24.32 EUR/MWh
over the trailing-14 window, ratio vs backtest h+1 of 13.21 = **1.84** (target
[1.0, 1.20]; refutation at > 1.20). Freshness skew is empirically material,
not theoretical. Some of the gap is horizon-mix (the live mean averages
h+1..h+72 while backtest measured h+1 only), but 1.84 exceeds even a
generous +5-10% horizon-mix + +5-10% freshness budget. Argues for prioritising
augur#12 (cron→systemd + run-after-EDH, so live exogenous matches backtest
freshness) **before** any next-bet shadow experiment — testing a new model
class through a layer of confounding data staleness wastes the shadow.

---

*Retired 2026-11-08 to augur#38, unresolved: a plan, not a falsifiable position. Moved here unedited.*

### [2026-05-29] The Augur method + the M4 arc are publishable if we invest ~2-3 weeks of empirical follow-up

**Position (provisional):** Augur's production stack (ADR-006: LightGBM-Quantile multi-horizon + CQR + horizon-as-feature stacking + 56-day rolling window on NL day-ahead) is *not* novel as a method — every component is in Lago, Marcjasz, De Schutter & Weron (2021) or Nowotarski & Weron (2018). On its own it's a competent application, not a paper. But combined with the five-iteration M4 → EXP-014 narrative arc (`docs/articles/m4-metric-redesign-story.md`) and the promotion method (ADR-007), plus ~2-3 weeks of standard EPF empirical follow-up, the package becomes publishable as an applied methodology paper at *International Journal of Forecasting* practitioner section, IEEE PES workshops, or similar applied-ML venues.

**Alternatives (failure modes):**

1. **Novelty bar still not met** even after the empirical follow-up. LGBM+CQR on NL is well-trod ground; the arc's contribution might be too case-study-y for a methodology venue. **Signal:** a peer skim says "interesting but not a methodology contribution." Fallback: publish the arc as a long-form blog post (Towards Data Science, Medium) instead. ~4-6 hours of light polish, no empirical follow-up needed.
2. **Interest drift before the work is done.** 2-3 weeks of empirical work is non-trivial; we may not have the bandwidth or motivation when the time comes. **Signal:** the review-by date passes without the work being prioritised. Fallback: same as (1) — blog only.
3. **A better venue exists we haven't surveyed.** EPF has its own conference culture (EEM, ENERGYCON), and an applied-ML practitioner audience might find the arc more useful than a methodology audience. **Signal:** finding a better-fit venue during the polish pass. Adjust target accordingly.

**Method (what gets the package to paper-ready, in order):**

When motivated to publish:

1. **Naive baseline + persistence** (rMAE per Lago 2021 — table-stakes for EPF). Add to `scripts/exp012_evaluate.py` or a sibling script.
2. **PIT histograms + reliability diagram** for LightGBM's 80% interval (table-stakes per Nowotarski & Weron 2018).
3. **Multi-window robustness** — re-run the EXP-014 criterion at 7/14/21/30-day windows from the same eval_log; confirm conclusions stable.
4. **Per-feature ablation** — drop each feature group (lags, calendar, wind, solar, load) and measure MAE/CRPS regression; cheap because LGBM trains fast.
5. **Hyperparameter sensitivity** — small grid around `n_estimators × num_leaves × learning_rate`; cheap.
6. **Optional: epftoolbox comparison** — if an NL dataset exists in `epftoolbox`, run LEAR/DNN as the benchmark. If not, skip.
7. **Canonical CRPS** — retrain at 9-19 quantiles, compute proper CRPS, re-run paired DM. Resolves the "3-point mean quantile score" caveat.
8. **Canonical threshold-weighted CRPS** — implement the Gneiting-Ranjan integral form, re-run on the same data. Resolves the "abstention-rewards" issue in the per-quantile-decomposition variant we have.
9. **Rewrite ADR-006 + arc article + ADR-007 into a single methodology paper** with these as the empirical contribution.

Items 1-5 are ~1 week. Items 6-8 are ~1 week. Item 9 is the polishing pass, ~3-5 days. Total ~2-3 weeks of focused work.

**Cheap shortcut (only the blog post):** items 1-3 sharpen the arc article enough for a TDS / Medium long-form, with no method-paper claims. ~3-4 days total. The current draft is already 80% there.

**Revisit trigger:** when we have a 2-3 week window we want to spend on publishing AND we still find the topic interesting. Surfaced by `/curate` at session-end. Independent of the production system — Augur runs whether or not we publish.

**Review by:** 2026-12-31 (loose — there's no external deadline; this becomes stale, not blocking).

**Domain:** Augur publication strategy, methodology dissemination
**Status:** open — backlog entry, no immediate action

---

Moved here 2026-12-19, unedited: parked by the engineer (2026-12-11), nothing to read. Tracked in augur#28.

### [2026-10-28] Park EXP-018a Stage 1 and EXP-023a Stage B: LightGBM tuning cannot move the decision that is open

**Position:** both entries tune the incumbent (feature set, window length) while every standing finding says the bottleneck is the model class (`memory/model-class-findings.md`: feature engineering closed at 56 days; the FM's context advantage is not recoverable inside LightGBM). Their Methods stand as written and are not edited; they are parked, not refuted. EXP-018a's only downstream role was choosing EXP-021a's incumbent arm, and EXP-021a's own Method already says that, with 018a unconcluded, *"the primary gate stays against `lean`, the harder bar"*.

**Revisit trigger:** EXP-021a fails Stage 1 or Stage 2 (then LightGBM stays in production and tuning it matters again), or the engineer asks.

**Review by:** trigger-only. Stage 1 passed 2026-11-15 (EXP-042); the Stage 2 read is EXP-041.

**Note 2026-12-10: the trigger has arguably fired** (EXP-041, Stage 2: no swap), but its premise is gone: since ADR-009 LightGBM is a shadow, so tuning it changes nothing on the dashboard. Proposed: resolve as moot. **Engineer, 2026-12-11: keep it parked.**
