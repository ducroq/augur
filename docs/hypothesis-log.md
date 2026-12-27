# Hypothesis Log

Provisional positions whose evidence lies in the future. Tasks go to GitHub issues, designed-but-unrun experiments to `docs/experiment-backlog.md`, accepted decisions to ADRs.

- Every entry has a `Review by:`. **Method** fixes the test before the data lands; never edit it afterwards. To change the bet, open a new entry. `scripts/audit_registry.py` check 6 byte-pins pre-committed Methods: add the key to `HYPOTHESIS_PINS` in the commit after it lands. Notes and results go **after** the Method.
- Resolved entries move to `docs/archive/hypothesis-log-resolved.md`; a citation like `hypothesis-log.md [2026-09-14]` resolves there.

---

## Open

**Counts and read dates: run `.venv/bin/python scripts/vintage_counts.py`**, never by hand; it estimates each read date from the observed vintage rate.

| Entry | Read it when |
|---|---|
| [2026-12-11] EDH on sadalsuud | 14 slots, 2026-12-25 |
| [2026-11-06] CQR on unwidened scores | 28 fully realised vintages, rebuilt from git snapshots; read with `scripts/cqr_live_check.py` |
| [2026-10-28] Product criterion | 28 FM vintages; read with `scripts/product_criterion_read.py`. Read at 14: FAIL, extended (engineer). A pass reopens EXP-028a; FM `p50` with the rule's bands is deferred until then |

### [2026-12-11] Collecting EDH on sadalsuud ends the late and missing publishes

**Position (provisional):** the losses came from GitHub starting the collection up to 17 hours late; on our own timer Augur's 05:00 run finds the evening's data.

**Method (pre-committed 2026-12-11, before the first publish):** over the 14 slots 2026-12-11 to 2026-12-24, count the slots whose first complete publish (`slot_date` equal to the slot, `entsoe` at least 184 points) reached energydatahub `origin/main` with a committer date before 05:00 Dutch time the next morning. The Position holds iff at least 13 do. Read each commit of `data/data_quality_report.json` (`git show <sha>:<path>`) for slot and points. Only timer runs on sadalsuud count: a commit authored by "GitHub Action", or a run that someone started by hand according to the sadalsuud journal, counts as a miss.

**Alternatives (failure-mode signals):**
1. **sadalsuud is the weak link.** **Signal:** two or more misses while the host was down or resetting (augur#40). Then the host needs fixing before anything else moves there.
2. **The sources are.** **Signal:** misses with the host up and ENTSO-E short or refusing. Then no scheduler helps.
3. **The collector is.** **Signal:** misses with the host up and ENTSO-E full (drift gate, push, our script). Then fix that; the move stands.

**Review by:** 2026-12-25.

**Note added 2026-12-19, not a read; the Method above is unchanged.** Slot 2026-12-18 first reached `main` with `entsoe` at 96 points, because ENTSO-E had no NL prices for delivery day 12-19 (confirmed by EDH with a direct query). That is Alternative 2's signal: host up, source short. The same gap will probably hit slot 12-19. Two misses end the Position (at least 13 of 14).

---

### [2026-11-06] Calibrating CQR on unwidened scores restores P80 coverage without costing either side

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

---

### [2026-10-28] Product criterion: a forecaster earns the dashboard only by ranking cheap hours at least as well as the profile floor, in every horizon group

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
