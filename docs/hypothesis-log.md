# Hypothesis Log

Provisional design decisions under observation. Each entry is a position we took where the evidence to confirm or revise it lives in the future. Different from:

- **`docs/TODO`** / GitHub issues — tasks with an owner, ready to execute
- **`docs/experiment-backlog.md`** — experiments *designed but not started*, each already pre-committed under ADR-007. Promoted into this file verbatim (adding only the run date) when work begins; if the Method needs changing first, that is a new entry with a new date, never an edit.
- **ADRs** — decisions accepted, with rationale frozen
- **`memory/gotcha-log.md`** — problems encountered & solved

Lifecycle: **open** → dormant → revisit (with evidence) → resolved (close or promote to ADR).

**How to use this file:**

- Add an entry when you take a provisional position you want to revisit later.
- Each entry has a `Review by:` date and a `Revisit trigger:` so Claude can surface due items at session start and in `/curate`.
- The **Method** field pins the falsification criterion *before* the data lands — that's the whole point. Don't loosen Method when the answer arrives; if you want to redefine the bet, open a new entry.
- A pre-committed Method is byte-pinned by `scripts/audit_registry.py` check 6: add its key to `HYPOTHESIS_PINS` in the commit after it lands. Status, results and "discharged" marks go in a dated note **after** the Method, never inside it; check 6 fails on any edit within the block.
- When an entry is resolved (ratified, revised, or no longer relevant), move it to the `## Resolved` section at the bottom with a one-line outcome.
- Keep entries tight. If an entry grows a plan, it becomes a TODO; if it grows a rationale, it becomes an ADR.

---

## Open

> **Counts: run `.venv/bin/python scripts/vintage_counts.py`.** Don't hand-count, and don't trust an "≈date" in any entry below; those dates are all stale. It counts fully realised 72-hour vintages per each entry's Method, plus the room left before the oldest one leaves `calibration_history` (30 vintage days, `MAX_HISTORY_DAYS`). Every pre-committed Method below is pinned by `scripts/audit_registry.py` check 6 (`HYPOTHESIS_PINS`); a new one is pinned in the commit after it lands. Eval-log days are h1–24 only and overcount: the 2026-11-06 hand count said 7 when 6 were fully realised.
>
> | Entry | Trigger | Status |
> |---|---|---|
> | [2026-11-06] CQR on unwidened scores | 28 post-deploy vintages (`t0 ≥ 2026-11-06 22:00`) | fix merged 2026-11-06; live check running. **No slack:** 28 plus two partial vintages fill the 30-day history, so read it the run the 28th is fully realised (the counter's room hits 0) |
> | [2026-10-28] product criterion | FM Stage 3 shadow reaches 14 vintages | **Read 2026-12-07 with EXP-041: FAIL** at h25_48 and h49_72 (registry EXP-041). The paired SE exceeds the difference in both, so Alternative 1 applies. **Engineer decided 2026-12-07: the FM shadow runs to 28 vintages, then the criterion is read again, bar unchanged.** An FM `p50` with the rule's bands (EXP-041 Alternative 2) is deferred until that read. **A pass reopens EXP-028a** (parked 2026-12-08; archive, `[2026-08-30 → parked 2026-12-08]`) |
>
> Vintage holes: count them at run time; do not trust a list here. Holes since 2026-09-14 have not been enumerated.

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

**Review by:** 2026-12-15, or sooner: the run `scripts/vintage_counts.py` shows room 0 (room 2 on 2026-12-10). Lost nights may leave fewer than 28.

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

### [2026-10-28] Park EXP-018a Stage 1 and EXP-023a Stage B: LightGBM tuning cannot move the decision that is open

**Position:** both entries tune the incumbent (feature set, window length) while every standing finding says the bottleneck is the model class (`memory/model-class-findings.md`: feature engineering closed at 56 days; the FM's context advantage is not recoverable inside LightGBM). Their Methods stand as written and are not edited; they are parked, not refuted. EXP-018a's only downstream role was choosing EXP-021a's incumbent arm, and EXP-021a's own Method already says that, with 018a unconcluded, *"the primary gate stays against `lean`, the harder bar"*.

**Revisit trigger:** EXP-021a fails Stage 1 or Stage 2 (then LightGBM stays in production and tuning it matters again), or the engineer asks.

**Review by:** trigger-only. Stage 1 passed 2026-11-15 (EXP-042); the Stage 2 read is EXP-041.

**Note 2026-12-10: the trigger has arguably fired** (EXP-041, Stage 2: no swap), but its premise is gone: since ADR-009 LightGBM is a shadow, so tuning it changes nothing on the dashboard. Proposed: resolve as moot. Engineer to confirm.

---

## Resolved

**Archived to `docs/archive/hypothesis-log-resolved.md`** (2026-10-16), unedited. A citation like `docs/hypothesis-log.md [2026-09-14]` for a resolved entry resolves there. New resolutions move there too, when they are resolved.
