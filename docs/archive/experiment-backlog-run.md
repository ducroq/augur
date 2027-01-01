# Experiment Backlog: run entries

Pre-commitments that have been executed, retired here from `docs/experiment-backlog.md` on 2026-11-06. Results are in `experiments/registry.jsonl` and `docs/experiment-results.md`. Read this file to check what an experiment committed to, not to find out what happened.

Every section below is byte-identical to its pre-commit revision, and `scripts/audit_registry.py` check 5 still proves it: the baseline comes from the backlog at the pinned revision and the current text from here. **Nothing in a section may change.** The rules are in `docs/experiment-backlog.md`.

Moved with them, verbatim, is the backlog preamble these entries were written under. **It is a record, not current status.** Its "below" means this file, and its dates and statuses are as of writing, so EXP-036 still reads "not run". Its framing describes the 2026-08-29 batch; EXP-036 and EXP-037 came later. Its table also lists EXP-034 and EXP-040, which are still open; since 2026-11-16 they wait in `docs/archive/experiment-backlog-parked.md`.

**Written 2026-08-29**, immediately after EXP-021 (foundation model beats the incumbent by 20.3% QS) and EXP-022 (~12 of those points are pretrained prior, ~8 are context volume; the calibration half is *entirely* prior). Every entry below descends from those two results.

**Standing calendar these must not collide with** (dates revised 2026-09-04 — **count vintages, do not read dates**; the 2026-08-30..09-04 EDH publish outage cost five vintages and moved every threshold-based trigger by ≥5 days): EXP-018a Stage 1 fires **≈2026-09-14 at the earliest** and has priority on the fresh-vintage window (`t0 ≥ 2026-08-25`); EXP-021a Stage 1 runs after it; EXP-028a ≈09-28; the t0-guard review is ≈2026-09-11 and is *unaffected*, since its criteria concern `calibration_history` gaps having a matching alarm and the outage days are legitimate data for that. These are floors, not estimates — EDH published on 31 of 35 days over 2026-07-25..08-28, so a further miss moves them again. See the warning block at the top of `docs/hypothesis-log.md` `## Open` for the vintage-count one-liner. **Everything in this backlog runs on the existing 260-vintage historical window and consumes none of those fresh vintages.**

**Suggested order** — by decision value per unit cost, and by what blocks what:

| # | Entry | Cost | Runs on | Status |
|---|---|---|---|---|
| 1 | EXP-025 transplanted calibration prior | minutes | CPU | **RUN 2026-08-29 — `rejected`**, but forced a correction to the EXP-021/022 calibration claim |
| 2 | EXP-023 window-length sweep | ~3h | jwasys | **RUN 2026-08-29 — `parked`**, 112d beats 56d by 3.0% QS, all four gates pass |
| 3 | EXP-024 lag richness | ~1h | jwasys | **RUN 2026-08-30 — `rejected`**; matched control shows count *and* kind both matter |
| 4 | EXP-029 FM-residual exogenous pre-screen | minutes | CPU | **RUN 2026-08-29 — `rejected` as a gate**; it would have vetoed EXP-028's true positive |
| 5 | EXP-028 Chronos-2 with covariates | GPU min | jwasys | **RUN 2026-08-29 — `parked`**, +8.3% QS, Augur's first positive exogenous result |
| 6 | EXP-026 model-size ladder | GPU min + bench | jwasys | **RUN 2026-08-29 — `kept`**; latency half completed by proxy 2026-08-30 (EXP-030): base 0.52s, ~115× headroom |
| 7 | EXP-027 fine-tuning dissociation | GPU hours | jwasys | **RUN 2026-08-30 — `rejected`**; both halves degrade, zero-shot is the deployment mode |
| 8 | EXP-034 fragility-conditioned bands | minutes | CPU | **Added 2026-08-31, not run.** Queued *after* EXP-018a Stage 1 — see its own sequencing note |
| 9 | EXP-036 profile baseline as the skill floor | minutes | CPU | **Added 2026-09-10, not run.** Independent of the fresh-vintage queue; see its own sequencing note |
| 10 | EXP-040 TabPFN-2/3, a tabular foundation model with covariates | GPU min–h (unverified) | b650-gpu | **Added 2026-10-29, not run.** License and feasibility checks first; see its own sequencing note |

**Entry 9 was added 2026-09-10** and belongs to neither batch — it descends from the 2026-09-06 naive-floor finding (augur#29) and its Method was fixed on 2026-09-10 before any profile baseline was computed.

**Entry 8 was added 2026-08-31 and is not part of the 2026-08-29 batch** — it descends from the EXP-015/016 calibration arc rather than from EXP-021/022, and its Method was fixed on 2026-08-31 before any data was seen. The seven-entry framing below refers to the original batch.

**Run status: ALL SEVEN EXECUTED (2026-08-29 overnight + 2026-08-30).** Originally five of seven executed on `b650-gpu`, with environment parity verified bit-identically against situla before any result was trusted. Results are in `experiments/registry.jsonl` (EXP-023/025/026/028/029) and `docs/model-progress-log.md`. **EXP-024 and EXP-027 have since been run (2026-08-30), both `rejected`.** Every Method below is preserved exactly as written on 2026-08-29, before any data was seen; none was edited after a result landed. The entries below are kept verbatim as written on 2026-08-29 *before* any data was seen; where a Method's cost estimate proved wrong (EXP-023 predicted ~150 usable vintages, actual 95) that is recorded in the registry rather than corrected here, because editing a pre-commit after the fact is exactly what the promotion rule forbids.

**On feeding features to the foundation model** (added 2026-08-29): EXP-021's Chronos-**Bolt** is architecturally univariate — `predict(inputs, prediction_length, limit_prediction_length)`, a 1-D series in — so *no amount of retraining* gives it covariates. **`amazon/chronos-2` (Apache-2.0, already installed) takes `past_covariates` and `future_covariates` at inference time with no retraining**, and Augur's exogenous are the favourable known-future case. EXP-028 is that test; EXP-029 is the near-free screen that should gate it. Note EXP-028 carries a contamination constraint EXP-021 did not: Chronos-2's weights were modified **2026-06-05, inside the evaluation window**, so it can only be scored on `t0 > 2026-06-05`.

---

## EXP-025 — The calibration prior is separable from the point forecast, and can be transplanted onto the incumbent

**Priority: 1.** Cheapest entry here and the most directly actionable against augur#19.

**Question.** EXP-022 showed Chronos's band advantage is *pure pretrained prior*: coverage is flat at 0.811 / 0.804 / 0.813 / 0.823 across 56d / 28d / 14d / 7d contexts, i.e. it does not depend on information at all. If the spread prior is genuinely independent of the point forecast, it should be transplantable — Chronos's *spread* wrapped around the incumbent's *median*. That is the concrete form of the fallback EXP-021a Stage 2 already contemplates ("infeasible on latency → the FM becomes an offline band source rather than the production forecaster").

**Position (provisional).** Applying Chronos's quantile spread around the incumbent's median lifts band coverage from **0.611 to ≥0.76** while costing **<3% quantile score** relative to the full FM — i.e. most of the calibration win survives separation from the point forecast.

**Mechanism.** The incumbent's p10/p90 are estimated from ~1344 rows with pinball loss, split across 3 horizon groups, so each tail quantile is fit on the sparsest part of a small sample — which is why EXP-022 found the pinball gain largest at p10 (26.3%) and smallest at the median (16.3%). Spread is the part a small sample estimates worst and a pretrained prior supplies best. Point forecasting is the part the incumbent is *least* bad at.

**Alternatives (falsification signals).**

1. **Spread is calibrated only to its own median.** The FM's band is conditioned on the FM's point forecast, so transplanting it onto a different median mis-covers asymmetrically. **Signal:** transplanted lower- and upper-side coverage differ by >0.08 from each other, or band coverage lands below 0.70. Then the two halves are not separable and it is all-or-nothing — which strengthens the case for deploying the FM whole.
2. **A weighted median blend beats both.** EXP-021 found a 50/50 blend (MAE 23.69) worse than the FM alone (23.24), but 50/50 was never optimised and the errors do decorrelate (r=0.753). **Signal:** some w ∈ (0,1) beats the FM alone on QS. Then ensembling is back on the table and should be its own entry.
3. **CQR already gets there.** Production wraps a conformal layer around the incumbent that this comparison omits. **Signal:** the incumbent + production CQR reaches coverage comparable to the transplant. Then the pretrained prior adds nothing over the layer we already run, and the calibration half of EXP-021 was an artifact of comparing a pre-conformal band to a post-conformal one. **This arm also discharges EXP-021a's Alternative 4 and must be run even if the others are skipped.**

**Method (pre-committed 2026-08-29).** Pure post-processing of prediction parquets that already exist — no refit, no GPU, no new data. All arms on the same 260 paired vintages, same functions, HAC 71.

```
arm A  incumbent median + FM spread      (p50_lean, p50_lean ± (FM spread))
arm B  FM median + incumbent spread      control; expected to be poor
arm C  weighted median blend w ∈ {0, .25, .5, .75, 1} × {own spread, FM spread}
arm D  incumbent + production CQR        the honest comparator (Alternative 3)
```

Spread is applied as the FM's *asymmetric* half-widths (`p50−p10`, `p90−p50`) so the transplant preserves skew rather than assuming symmetry. Report per-side coverage, band coverage, median width, Winkler, and paired DM on QS against both `lean` and the full FM.

**Gates.** (1) band coverage ≥0.76; (2) per-side coverage within 0.08 of each other (guards Alternative 1); (3) QS no more than 3% worse than the full FM; (4) Winkler ≤ the incumbent's. Passing all four makes arm A a live candidate for augur#19 **independent of whether the FM is ever deployed as the forecaster.**

**What it would change.** A pass gives augur#19 a fix that needs no production torch dependency — the FM runs offline, its spread is cached, and the nightly path stays LightGBM. That is a far smaller operational surface than EXP-021a Stage 3, and it is available much sooner.

---

## EXP-023 — The incumbent's 56-day window is too short, and part of the FM's context advantage is available for free

**Priority: 2.** The lever EXP-020 named and nobody has yet pulled.

**Question.** EXP-020 closed features and left two levers: window length and model class. EXP-021/022 resolved model class and showed context length is worth ~8 percentage points *to the FM* (−12.5% QS at a 7-day context, −20.3% at 56-day). The incumbent's 56-day window is simultaneously its training set and its context, and **it has never been tuned** — it is an artifact of when the pipeline was built.

**Position (provisional).** LightGBM's quantile score improves monotonically with window length out to at least **112 days**, and the optimum is **≥5% better** than 56 days. The gain concentrates in the tail quantiles (p10/p90) rather than the median.

**Mechanism.** Nine models (3 horizon groups × 3 quantiles) are fit on ~1344 rows. Quantile estimation is far more sample-hungry than mean estimation — the p10 head is effectively fit on the sparse lower tail of a small sample. EXP-022's per-quantile decomposition (gain 26.3% at p10 vs 16.3% at p50) says precisely this is where the incumbent is starved. More window = more tail observations, at no architectural cost.

**Alternatives (falsification signals).**

1. **56 days is already near-optimal.** The curve is an inverted U peaking at or near 56. **Signal:** no rung beats 56d by ≥3%. Then the window was well chosen, the FM's context advantage does not transfer to a tabular model, and this lever closes for good — which is itself worth knowing, because it would leave model class as the *only* remaining lever.
2. **Monotone all the way to the data limit.** No optimum inside the ~9 months available. **Signal:** the longest rung is the best rung. Then the window is purely a data-availability artifact; ship the longest feasible and re-test as history accumulates. Note this would also mean the parquet's length is now a binding constraint on model quality — a new and actionable fact.
3. **Window and feature set are not separable.** **Signal:** the optimum differs between `lean` and `full`. Then EXP-018a's conclusion is window-conditional and its Stage 2 needs re-deriving at the new window.
4. **Gains are tail-only.** **Signal:** p10/p90 pinball improves ≥5% while p50 improves <2%. That *confirms* the mechanism and redirects this at augur#19 rather than at point skill — and makes it complementary to EXP-025 rather than redundant.

**Method (pre-committed 2026-08-29).** The EXP-018 harness with `WINDOW_DAYS` promoted from a module constant to a `--window-days` flag (a small patch; the constant is currently read by `run_vintage` in both `exp018_stage0_ablation.py` and `exp020_fundamentals_ablation.py`, so patch it in one place and import).

Rungs: **28 / 56 / 84 / 112 / 168 days**, feature set `lean`, same parquet.

**Critical confound, controlled by construction:** a longer window needs more history *before* the first vintage, so the rungs would otherwise be scored on different vintage sets. Fix the vintage set to those where the **168-day** window is fully available, and run every rung on that identical set. This costs the earliest ~112 days of vintages (leaving ~150 of 260) and is not optional — comparing a 168d rung on 150 vintages against a 56d rung on 260 would confound window length with evaluation period.

**Gates.** Paired DM on per-observation QS vs the 56-day rung, H1 longer-is-better, one-sided p<0.10, HAC 71; treatment QS ≥3% better; per-side coverage not more than 0.02 worse; Winkler ≤1.05×. Report the full curve and the per-quantile pinball decomposition regardless of gate outcome — the shape of the curve is the deliverable even if no rung passes.

**Cost.** CPU on situla, ~35 min per rung at 10 workers, ~3h total. No GPU. Consumes no fresh vintages.

---

## EXP-024 — The bottleneck is *derived* features, not feature count: more raw lags should help where rolling stats hurt

**Priority: 3.** Sharpens EXP-018's conclusion into something more precise and more useful.

**Question.** There is a real tension in the record. EXP-018 found that *removing* features improves skill (lean 15 beats full 24 by 7-8% QS, replicated on three windows). EXP-022 found that the FM's edge is partly **information the incumbent never receives** — it predicts all 72 horizons from a single ~14-number feature row while the FM reads 1343 raw points. Both cannot be naively true: either more input helps or it hurts.

**Position (provisional).** The resolution is that **kind matters, not count**. Adding raw price lags out to 168h (from the current 8) recovers **≥4 of the ~8 percentage points** EXP-022 attributed to context volume, *without* changing model class — while adding the same number of *derived* columns would not.

**Mechanism.** EXP-019 already established the distinction and this entry only extends it: raw price lags are absolute levels and are **harmless**, whereas smoothed level columns (`price_rolling_mean_168h`) **cost significantly**, read as redundant smoothed-level columns diluting the split search. EXP-020 then generalised the harm to exogenous level columns (TTF gas, +3.2% QS). Nothing in that record predicts harm from *raw, non-redundant* lags — they are the one input type that has never been shown to hurt. If split-search dilution is about redundancy rather than dimensionality, raw lags are safe and informative.

**Alternatives (falsification signals).**

1. **Dilution is about dimensionality per se.** **Signal:** the richer lag set degrades QS like the rolling stats did (p>0.5 in the wrong direction). Then "fewer features" is about count after all, the bottleneck is not closable inside LightGBM, and model class is confirmed as the *only* remaining lever — a clean and valuable negative.
2. **Gains saturate at 24h.** **Signal:** lags 1..24 capture essentially all of the gain; extending to 168h adds <1%. Then diurnal structure is the whole story and weekly structure is already carried by the calendar features.
3. **Tail-only gains.** **Signal:** p10/p90 improve while p50 does not. Same reading as EXP-023 Alternative 4; the two entries then jointly point at sample starvation in the quantile heads.
4. **Short-horizon only.** **Signal:** gains confined to `h1_6`/`h7_24`, nothing at `h25_72`. Then lag information decays as expected and the FM's *long*-horizon edge (−22.8% at h65-72) is confirmed as prior rather than context — which would make EXP-023 and this entry both insufficient, and strengthen the FM case.

**Method (pre-committed 2026-08-29).** EXP-018 harness, extended to *add* lag columns rather than only drop them (the same extension EXP-020 made for added columns; reuse `VARIANT_SPECS`). Arms:

```
lean                         current 8 lags               (base)
lean_lag24     lean + price lags 2..24h
lean_lag168    lean + price lags 2..24h, 48, 72, 96, 120, 144, 168h
lean_lag168_derived   CONTROL: lean + an equal COUNT of rolling/derived columns
```

The fourth arm is the load-bearing one and must not be skipped: it separates "more input helps" from "more *raw* input helps" by matching dimensionality exactly. Without it a positive result is uninterpretable. Same 260 vintages, fixed row set across arms, no CQR, HAC 71.

**Gates.** Primary `lean_lag168` vs `lean`: DM p<0.10, QS ≥3% better, per-side coverage not >0.02 worse, Winkler ≤1.05×. **Interpretive requirement:** the control arm must *not* pass. If both the raw-lag and the derived-column arms pass, the mechanism claim is wrong even though the Position's number is right, and this must be recorded as such rather than reported as a win.

**Cost.** CPU on situla, ~1h. Consumes no fresh vintages.

---

## EXP-026 — The advantage is a cheap prior: a small Chronos keeps most of it and makes CPU deployment trivial

**Priority: 4.** Resolves EXP-021's Alternative 2, which was left open because it was conditioned on the FM *losing*, and it de-risks EXP-021a's Stage 2 feasibility gate directly.

**Question.** EXP-021a Stage 2 gates deployment on **median CPU latency ≤60s** on sadalsuud, which has no GPU. `chronos-bolt-base` is 205M parameters. If a much smaller model retains the advantage, the feasibility gate becomes trivial and the "a 205M-parameter model in our nightly path" objection largely dissolves.

**Position (provisional).** `chronos-bolt-small` retains **≥80% of base's QS advantage** over `lean` (i.e. ≥16.2 of the 20.3 points) and completes one 1343-point / 72h forecast on sadalsuud CPU in **≤10s** median.

**Mechanism.** EXP-022 showed the advantage is a prior over shape and spread, largely insensitive to context length. Priors of that kind — daily and weekly seasonality, plausible h-step spread — are low-complexity relative to 205M parameters. There is no obvious reason they need the largest checkpoint.

**Alternatives (falsification signals).**

1. **Skill scales strongly with size.** **Signal:** a monotone ladder with `small` retaining <60%. Then `base` is a floor rather than a ceiling, larger models (or Chronos-2) are worth testing, and CPU deployment probably fails — pushing EXP-021a toward the offline-band-source fallback, i.e. toward EXP-025.
2. **`tiny` ≈ `base`.** **Signal:** `tiny` retains ≥90%. Then the whole advantage is a cheap prior, deployment is easy, and it becomes worth asking what the *minimum* model that captures it is — a genuinely interesting question about how much of EPF quantile forecasting is just seasonality-plus-spread.
3. **Skill and calibration scale differently.** **Signal:** `tiny` holds coverage (~0.81) but loses materially on MAE. Then deploy the small model as a *band source* and keep LightGBM's median — which is exactly EXP-025's arm A, with a cheaper spread source.

**Method (pre-committed 2026-08-29).** Two parts, both required.

*(a) Skill ladder.* `chronos-bolt-tiny`, `-mini`, `-small`, `-base` on the **identical matched-information contexts** already built at `ml/shadow/exp021_foundation_aligned/` — no regeneration, so the only variable is the checkpoint. Same scoring, same gates, DM against `lean` and against `base`.

*(b) Latency benchmark on sadalsuud, not on a GPU box.* For each checkpoint: 10 runs of a single 1343-point / 72h forecast, CPU only, report median and max wall-clock, plus resident memory and venv size delta. Latency measured on the machine that would actually run it, per the Stage 2 gate.

**Gates.** Skill: retention ≥80% of base's advantage with DM p<0.10 vs `lean`. Feasibility: median CPU latency ≤10s, max ≤30s. A checkpoint passing both is the Stage 2 candidate and should be named in EXP-021a before its Stage 2 runs.

---

## EXP-027 — Fine-tuning will improve point skill and *destroy* the calibration prior

**Priority: 5.** The most interesting prediction here because it is a **dissociation**, not a direction — and it is falsifiable in a way "fine-tuning helps" is not.

**Question.** EXP-021's Alternative 4 said a zero-shot result within ~10% would make fine-tuning worth trying. The result was better than that, so fine-tuning is the natural next move. But EXP-022 established that the calibration advantage is a **broad pretrained prior**, context-independent and worth ~0.20 of band coverage — which is exactly the kind of thing that fine-tuning on a single narrow series destroys.

**Position (provisional).** Fine-tuning `chronos-bolt-base` on NL day-ahead history improves MAE by **≥5%** over zero-shot **and simultaneously degrades raw band coverage by ≥0.05** (0.811 → ≤0.76). Point skill up, calibration down.

**Mechanism.** Fine-tuning on one series for many steps overwrites a spread prior learned across a large heterogeneous corpus with one estimated from ~7900 NL points. That is the same sample-starvation that gives the incumbent 0.611 coverage — so a heavily fine-tuned FM should drift *toward the incumbent's failure mode*, not away from it. If true, this is the sharpest available evidence for what the pretrained corpus is actually buying.

**Alternatives (falsification signals).**

1. **Both improve.** **Signal:** MAE better and coverage holds ≥0.79. Then the prior is robust to fine-tuning, and a fine-tuned candidate should go to EXP-021a's shadow stage instead of the zero-shot one.
2. **Both degrade.** **Signal:** MAE worse too. Then ~7900 points is simply too little to fine-tune 205M parameters and zero-shot is the right deployment mode — the cheapest possible answer, and the one the single-asset caveat predicts.
3. **Fine-tuning re-introduces window sensitivity.** **Signal:** gains concentrated in months resembling the fine-tuning window and losses in the level-shift months (Jul/Aug 2026). Then fine-tuning has turned the FM into the incumbent — it would have *acquired* the very regime-fragility that EXP-018 spent three experiments diagnosing. This is the most informative outcome available and should be checked explicitly via the monthly panel even if the headline gates pass.

**Method (pre-committed 2026-08-29).** The leakage discipline here is stricter than anywhere else in this backlog, because fine-tuning makes contamination trivially easy to create by accident.

- **Temporal split, no exceptions.** Fine-tune only on data with `timestamp ≤ 2026-02-28`. Evaluate **only** on vintages with `t0 ≥ 2026-03-01`. The 260-vintage set used by EXP-021/022 **must not** be reused, since it spans the fine-tuning period; the zero-shot comparator must be re-scored on the same restricted vintage subset so both arms see an identical evaluation set.
- **Report the training curve, not just the endpoint.** Evaluate at several checkpoints (e.g. 0/250/1000/4000 steps). The Position predicts MAE and coverage move in *opposite* directions as steps increase; a single endpoint cannot show that, and the trajectory is the actual evidence.
- Same scoring functions, HAC 71, matched-information contexts, no CQR.

**Gates.** The dissociation is the claim, so it is gated as a conjunction: MAE improvement ≥5% **and** coverage degradation ≥0.05 confirms the Position. Either one alone refutes it and selects among the alternatives above.

**Blocked by.** Should follow EXP-021a Stage 1 — do not spend GPU hours on fine-tuning before the zero-shot advantage has been confirmed on fresh vintages. Not technically blocked, but sequencing it earlier would be investing in a refinement of an unconfirmed result.

---

## EXP-028 — A covariate-capable foundation model can use the exogenous data that LightGBM demonstrably cannot

**Priority: inserted at 4** (before EXP-026). Added 2026-08-29 in response to a direct question: none of EXP-023..027 feeds exogenous data to the foundation model, and that was a real gap in the backlog.

**Why this is not re-opening a refuted bet.** EXP-020 tested exogenous features and refuted them — residual load inert (p=0.648 main, p=0.899 control), plain load inert (p=0.851), TTF gas *degrading* (+3.2% QS). But it refuted them **for one model class**, and the mechanism it landed on is explicitly LightGBM-specific: *"redundant smoothed-level columns diluting the split search"*, generalised to *"this model class rejects added level columns."* A cross-attention transformer has no split search to dilute. So the mechanism that killed exogenous for LightGBM does not transfer, and the question genuinely re-opens with model class. This is the same "narrows rather than loosens" move EXP-020 itself made after the [2026-08-20] refutation, and it carries the same gates.

**The sharper motivation.** EXP-021's foundation model wins by 20.3% **while being strictly information-poorer than the model it beats.** The incumbent receives wind speed, solar GHI and load forecast; Chronos-Bolt receives nothing but the price series. There is an entire information channel that the winning model currently cannot see, and EXP-022 localised its advantage to a *distributional prior* — spread and shape — which is precisely the part of the problem that exogenous data does *not* address. The two could be additive.

**Position (provisional).** `amazon/chronos-2` with the exogenous columns supplied as covariates improves quantile score by **≥5%** over the same model run univariate, on the same vintages — and the gain sits in the **median** (pinball@p50 ≥5% better) rather than in the tails, because covariates carry conditional-mean information while the pretrained prior already supplies the spread.

**Do we need to retrain? No — and for Bolt it is not a training question at all.**

- **Chronos-Bolt (EXP-021's model) cannot accept features under any amount of training.** Its `predict` signature is `(inputs, prediction_length, limit_prediction_length)` — a 1-D series in, quantiles out. There is no covariate slot; adding one means changing architecture, not weights.
- **Chronos-2 accepts covariates at inference time, zero retraining.** Its `predict` takes a list of dicts with `target` (required), `past_covariates` (past-only, or past values of known-future covariates) and `future_covariates` (known ahead, length = `prediction_length`; keys must be a subset of `past_covariates`).
- **Augur's exogenous are the favourable case:** `wind_speed_80m`, `solar_ghi`, `temperature`, `load_forecast`, `wind_gen_forecast_mw`, `solar_gen_forecast_mw` and `is_holiday_nl` are all *forecasts or calendar*, i.e. genuinely **known-future** over the 72h horizon — they go in both dicts. `gas_ttf_eur_mwh` is a daily realised scalar with no forward curve, so it is **past-only**.
- **The columns already exist.** All nine are in `ml/data/training_history_fundamentals.parquet` from EXP-020's Step-0 plumbing, which was kept precisely because it was additive and free. This entry is that decision paying off.

**Alternatives (falsification signals).**

1. **Exogenous is inert here too.** **Signal:** covariate arm lands within ±1% QS of the univariate arm, matching EXP-020's result for LightGBM. Then "exogenous does not help NL day-ahead at this horizon" is established across *two* model classes with different mechanisms, which is a far stronger claim than EXP-020 alone supports, and the feature lever closes permanently rather than provisionally.
2. **Gas degrades here too.** **Signal:** dropping the past-only gas covariate recovers the loss. Then the level-column harm is not a split-search artifact after all but something more general about slow-moving level regressors — which would *contradict* EXP-019/020's stated mechanism and is worth knowing.
3. **Chronos-2 univariate is already worse than Bolt.** The comparison assumes Chronos-2 is a fair vehicle. **Signal:** Chronos-2 run univariate underperforms Bolt on the same vintages. Then a covariate gain may only be recovering Chronos-2's own deficit; the honest baseline becomes Chronos-2-univariate, and any claim against Bolt must be made separately.
4. **The gain is in the tails, not the median.** **Signal:** pinball@p50 improves <2% while p10/p90 improve. That refutes the stated mechanism even if the headline number passes, and suggests covariates are acting as a volatility proxy rather than a mean signal. Record as such rather than as a win.

**Method (pre-committed 2026-08-29, before any Chronos-2 weight is downloaded).**

**Contamination control, and it is stricter than EXP-021's.** Chronos-Bolt's weights were frozen **2025-11-21**, before the evaluation window opens, which is why EXP-021 could call contamination impossible. **`amazon/chronos-2` was last modified 2026-06-05 — inside the window.** So the Bolt guarantee does not transfer. Every Chronos-2 arm is therefore evaluated **only on vintages with `t0 > 2026-06-05`** (82 days available, 2026-06-05..2026-08-25), and the Bolt and LightGBM comparators are **re-scored on that same restricted subset** so all arms share an evaluation period. Results on the full 260-vintage window may be computed for curiosity but must not be reported as evidence, and must be labelled contaminated in the registry.

Arms, all on the restricted subset, same 56-day context, same h+1..h+72, same scoring functions, HAC 71, no CQR:

```
chronos2_univariate            target only                          (base)
chronos2_known_future          target + the 7 known-future covariates
chronos2_all                   + gas as past_covariates only
chronos2_gasdrop               = chronos2_all minus gas   (Alternative 2)
bolt_base_univariate           EXP-021's model, re-scored here      (reference)
lean_lgbm / full_lgbm          re-scored here                       (reference)
```

Covariates are supplied at their **parquet values**, which for the forecast columns are the vintage-overwritten values the EXP-018 harness already uses — carrying the same documented backtest optimism (`consolidate.py` overwrites with later vintages, ratio 1.84). That bias favours *this* entry, so a null result is strong and a positive result must be read as an upper bound. State this in the resolution regardless of outcome.

**Gates.** Primary `chronos2_known_future` vs `chronos2_univariate`: (1) paired DM on QS, one-sided p<0.10; (2) QS ≥5% better; (3) per-side coverage not >0.02 worse; (4) Winkler ≤1.05×. **Mechanism requirement:** pinball@p50 must improve ≥5%, or the Position's mechanism is refuted even if the gates pass (Alternative 4).

**Cost.** GPU minutes on `b650-gpu`; `chronos-forecasting` 2.3.1 is already installed and exposes `Chronos2Pipeline`. No training, no new dependency. The restricted subset (~82 vintages) is the binding constraint on power, not compute — note that a 5% effect on 82 vintages is a weaker test than EXP-021's 260, and do not over-read a marginal p-value.

---

## EXP-029 — Cheap pre-screen: are the foundation model's residuals correlated with the exogenous at all?

**Priority: run immediately before EXP-028.** Minutes of CPU, and it can save the GPU work entirely.

**Question.** EXP-028 is worth running only if the exogenous carry information the FM's residuals do not already contain. That is directly measurable on prediction files that already exist, with no new model of any kind.

**Position (provisional).** The FM's residuals `(y − p50_FM)` carry **little exploitable exogenous signal**: a gradient-boosted regression of residual on the nine exogenous columns plus horizon achieves out-of-sample R² **< 0.05**, and correcting the median by its prediction improves MAE by **<2%**.

**Mechanism.** EXP-020 found exogenous inert for a model that *had* price lags and calendar; EXP-022 found the FM's advantage is a distributional prior rather than a conditional-mean gain. If price history plus calendar already spans what wind/solar/load contribute at this horizon — which is EXP-020's standing conclusion — then the FM's residuals should be close to exogenous-orthogonal, and EXP-028 should be expected to return Alternative 1.

Stating it this way makes the pre-screen honest: **this entry expects EXP-028 to fail**, and a surprise here is the thing that would justify the GPU work.

**Alternatives (falsification signals).**

1. **Real exploitable signal.** **Signal:** R² ≥0.05, or a residual correction that improves MAE ≥2%. Then EXP-028 is well motivated and should run at higher priority — and a residual-regression hybrid is itself a candidate needing no covariate-capable model at all.
2. **Signal exists but only linearly / only in one column.** **Signal:** most of the R² traces to a single covariate. Then the finding is about that column, not about "exogenous", and should be tested as such.
3. **Screen is too weak.** A tree on residuals could miss interactions the covariate model would find. **Signal:** near-zero R² *and* EXP-028 later shows a gain. Recorded here in advance so a negative screen is treated as *evidence against* rather than as *proof of absence* — a null here lowers EXP-028's priority, it does not cancel it.

**Method (pre-committed 2026-08-29).** No new models, no GPU. Take `ml/shadow/exp021_foundation_aligned/fm_predictions.parquet`, join the nine parquet columns on `timestamp_utc`, and:

1. Report Pearson and Spearman correlation of the signed residual against each covariate, pooled and by horizon group.
2. Fit LightGBM on `(y − p50_FM)` from the nine covariates plus `horizon_h`, using a **temporal** split (fit on the first 70% of vintages, score the last 30% — never random, per the project's hard constraint), and report out-of-sample R².
3. Apply the fitted correction to the FM median on the held-out vintages and report ΔMAE and ΔQS against the uncorrected FM.

**Gates.** Advisory rather than decisive: R² ≥0.05 **or** ΔMAE ≥2% promotes EXP-028 ahead of EXP-026; below both, EXP-028 drops to lowest priority but stays open on Alternative 3.

---

## EXP-036 — The skill floor is too weak: an averaged daily profile beats the single-day carry, and takes the incumbent's remaining edge with it

**Priority: high, and cheap.** Descends from the 2026-09-06 entry in `docs/hypothesis-log.md` and augur#29. Nothing here consumes a fresh vintage, so it does not touch the EXP-018a / EXP-021a / EXP-028a queue.

**Question.** `evaluate_shadow.py`'s floor is a *single-day carry*: `24 * ceil(h/24)` hours back, which for a 72h vintage is always the one window `[t0-23h, t0]`. That is one sample per forecast hour. The obvious strengthening is a **profile**: the mean of the same clock hour over the last N days. EXP-035 measured LightGBM `full` at **+5.1%** over the single-day carry across nine months, below it in 2 of 9, and below it on *all eight ablation variants* in August 2026. The question is how much of that +5.1% is real skill and how much is the floor being one draw from a noisy distribution.

**Position (provisional).** A multi-day profile baseline beats the single-day carry, and against the best profile arm LightGBM `full`'s overall skill falls to **≤ +2%** (from +5.1%) and goes negative in **≥4 of 9 months** (from 2 of 9). Chronos-bolt-base stays clearly above every profile arm.

**Mechanism.** Day-ahead prices are strongly autocorrelated at lag 24h, which is why the single-day carry is hard to beat at all — but a single draw carries that day's idiosyncratic noise in full. Averaging K days cuts the baseline's variance roughly as 1/K while leaving the diurnal shape, which is the part that actually repeats. It should therefore gain most where the carry is stalest (49–72h) and least at 1–24h. That the incumbent only clears such a noisy reference by 5.1% is the reason to suspect the margin is mostly the reference's variance rather than the model's skill.

**Alternatives (falsification signals).**

1. **Averaging destroys more than it denoises.** Level shifts are real and fast; a mean over 5 days lags a step change by more than a single carry does. **Signal:** every multi-day arm is worse than N1 overall. Then the current floor is already the right instrument, the +5.1% stands as measured, and this closes — a genuinely useful outcome, because it retires the doubt rather than leaving it standing.
2. **Day-type is the whole effect.** **Signal:** the day-type-matched arm beats N1 by ≥3% while plain N5 does not. Then the lever is calendar handling rather than averaging, which directly reopens EXP-035's odd result that `drop_calendar` was the *only* LightGBM arm below the floor.
3. **The gain is horizon-dependent.** **Signal:** skill differential between the 1–24h and 49–72h groups exceeds 5 percentage points. Then a single scalar floor is the wrong shape and augur#29's threshold must be restated per horizon group rather than as one mean.
4. **It erodes the foundation model's margin too.** **Signal:** the best profile arm closes >1/3 of Chronos-bolt-base's +25.0%. Then part of what EXP-021/022 attributed to a pretrained prior is ordinary profile smoothing, and the mechanism story needs its *third* correction. This is the arm most likely to be uncomfortable and least likely to be run if it is not written down first.

**Method (pre-committed 2026-09-10, before any profile baseline has been computed).** Pure re-scoring of stored artifacts — no refit, no GPU, no fresh vintages, no production path touched. Extends `scripts/exp035_naive_floor.py` rather than replacing it, on the **same 260 paired vintages** (2025-12-05..2026-08-21), same scoring functions, same HAC bandwidth 71.

Every baseline is built **only from prices at or before `t0`**, read from the same context tape EXP-035 uses, so the baseline's information set stays a subset of the candidate's *by construction*. A clock hour with no observation in the lookback is dropped from the paired comparison, never zero-filled, and all arms are scored on the intersection of hours where every arm is defined.

```
N1        same clock hour, 1 day back            the incumbent floor, for continuity
N2/N3/N5/N7   unweighted mean, same clock hour, last 2/3/5/7 days
N5_decay  exponentially weighted over 5 days, half-life 2 days
N5_dt     mean over the last 5 *matching* day types (weekday / weekend / NL holiday)
```

Candidates scored against each arm: LightGBM `full`, LightGBM `drop_rolling` (EXP-035's best arm against the floor), and Chronos-bolt-base. Report MAE and quantile score overall, per horizon group (1–24 / 25–48 / 49–72), and per month, with paired Diebold-Mariano against N1 and against the winning arm.

**Gates.** (1) A profile arm must beat N1 by **≥3% MAE** with DM p<0.05 to be adopted as the floor. (2) If adopted, `evaluate_shadow.py` gains it as an additional field — `naive_profile_mae` alongside the existing `naive_mae`, never replacing it, so the pre-2026-09-10 rows stay comparable. (3) The arm chosen is the *simplest* within 1% of the best, not the best: a floor that needs tuning is not a floor.

**Pre-commitment boundary — this must not retroactively move augur#29.** The 2026-09-06 entry pre-commits a verdict on ≥21 fresh vintages read against the floor **as specified there**. That verdict is read against the single-day carry when it fires (≈2026-09-27), whatever EXP-036 finds. Re-reading an already-pre-committed criterion against a floor chosen later is exactly the post-hoc criterion swap ADR-007 forbids, and the 2026-09-04 lesson in `docs/model-progress-log.md` is on precisely this. A new floor applies to vintages scored *after* it lands, and both numbers get reported side by side for at least one full review cycle.

**What it would change.** If the position holds, the honest statement of the incumbent's point skill is "indistinguishable from an averaged daily profile", not "+5.1% over naive" — which changes what the model tab should claim, and makes the model-class case (EXP-021a) the only live path rather than one of several. If Alternative 1 fires instead, augur#29 narrows to a regime-conditional finding and the incumbent keeps a small but real edge.

**Cost.** Minutes of CPU on the existing window. No GPU, no fresh vintages, no production path touched.

**Not in scope.** The rank-based metric (does it pick the cheap hours?) named as Alternative 3 of the 2026-09-06 entry is a different question — a different *metric*, where this is a stronger *baseline* under the existing metric. Both are cheap and they are independent; running them together would confound which one moved the verdict.

---

## EXP-037 — The verdict is a lens artefact: the model ranks the cheap hours well even where it misses the level

**Priority: high, and cheap.** Discharges **Alternative 3** of the `docs/hypothesis-log.md` [2026-09-06] entry, which that entry names as "the cheapest thing on this list" and instructs be run *before acting* on whichever verdict bucket lands. Independent of EXP-036 by construction: that one is a stronger **baseline** under the existing metric, this one is a different **metric** under the existing baseline. Running them together would confound which of the two moved the verdict, so they stay separate and the order between them does not matter.

**Question.** augur#29 measures MAE. Augur does not exist to state prices — it exists so a heat pump, an EV or an industrial thermal load runs during the cheap hours. That is a *ranking* problem within a day, and it is invariant to exactly the error the incumbent is known to make. A forecast biased 20 EUR/MWh low for a whole day has a terrible MAE and a perfect ranking. So: does the model pick the cheap hours better than the carry, even where its MAE is worse?

**Position (provisional).** LightGBM `full` has lower cost regret than the single-day carry in **all three** horizon groups, and the margin is widest at 49–72h. Its advantage on rank is **larger than its +5.1% MAE advantage**, because rank discards the level error that dominates its MAE — but the advantage is **economically small**, under 2 EUR/MWh against a ~100 EUR/MWh mean. Chronos-bolt-base beats both.

**Mechanism.** Two of the incumbent's documented weaknesses are level errors, not shape errors: the trailing-56-day window under-reaches an upward level shift (the August 2026 regime, `augur#19`), and the band deficit has moved to the upper side. Ranking within a 24h block is invariant to any per-block constant, so both vanish under this lens. Meanwhile EXP-035's oddest secondary result points the same way: `drop_calendar` was the **only** LightGBM arm below the floor overall, i.e. the calendar block — hour-of-day and weekday, which is precisely the diurnal *shape* — is the one feature group clearly carrying its weight. A model whose only load-bearing features encode shape should rank better than it levels.

**Alternatives (falsification signals).**

1. **The model learned the average shape; the carry brings yesterday's actual one.** The day's cheap hours move with wind and solar, and four independent results (EXP-019/020/024/029) say this model cannot use exogenous data. Then the carry — which embeds yesterday's realised weather for free — ranks better at short horizons where yesterday still resembles today. **Signal:** the carry wins at 1–24h while the model wins at 49–72h. That would be the most informative outcome on this list: it says the ranking problem is a *weather* problem and points straight at EXP-028's covariate-capable arm.
2. **Rank just tracks MAE and there is no separate story.** **Signal:** per-month rank skill correlates with per-month MAE skill above ρ=0.8, and August is negative on both. Then augur#29 stands unqualified, this lens adds nothing, and the question is closed rather than left open as a standing "but maybe".
3. **It wins and nobody cares.** **Signal:** the regret advantage is real and statistically clean but below the materiality bar in G2. Then the honest statement is that neither lens justifies the incumbent, which is a *stronger* conclusion than augur#29 currently makes, not a weaker one.
4. **The foundation model wins on rank too, by more.** **Signal:** Chronos-bolt-base's regret advantage over the carry exceeds LightGBM's by ≥2×. Then the model-class case rests on two independent metrics rather than one, and EXP-021a inherits first claim on rank grounds as well as level grounds.

**Method (pre-committed 2026-09-11, before any rank or regret number has been computed).** Pure re-scoring of stored artifacts — no refit, no GPU, no fresh vintages, no production path touched. Same **260 paired vintages** (2025-12-05..2026-08-21), same context tape, same arms as EXP-035, so the two are directly comparable line for line.

*Decision windows.* Each vintage is cut into three 24-slot blocks by horizon: 1–24, 25–48, 49–72. A block is one load-shifting decision. Blocks are never pooled across horizon groups before scoring, because the carry's quality is strongly horizon-dependent and pooling would average three different problems.

*The decision rule.* Within a block, each forecaster ranks the 24 hours by its own point forecast (`p50`) and selects the cheapest **k**, for k ∈ {3, 6} — an EV top-up and an overnight heat-pump run. Ties are broken by earlier timestamp, identically for every arm.

*Primary metric — cost regret, in EUR/MWh.* The mean **realised** price over the k hours the forecaster chose, minus the mean realised price over the k truly cheapest hours in that block. Zero is perfect foresight; it can never be negative; it is denominated in the unit the user actually pays. This is the metric, not an accuracy proxy for it.

*Secondary metrics.* Hit rate `|chosen ∩ true cheapest k| / k`, and Spearman ρ between predicted and realised prices over the block's 24 slots. Reported because they are interpretable, but they do not decide anything: missing the third-cheapest hour by 0.1 EUR/MWh is a hit-rate miss and not a loss.

*Baseline.* The same single-day carry EXP-035 uses (`24*ceil(h/24)` back, read from the context tape), so its information set stays a subset of the candidate's by construction. Within a 1–24h block this makes the baseline exactly "run the load when it was cheapest yesterday", which is the real-world heuristic worth beating.

*Significance.* Paired Diebold-Mariano on per-(vintage, block) regret differences, **HAC bandwidth 3**, not the 71 used elsewhere: the observation here is a block, not an hour, and blocks from anchors more than three days apart share no realised hours. Stated here so it cannot be chosen after seeing the series.

*Hygiene.* A block is scored only where all arms and the baseline are defined on all 24 slots; partial blocks are dropped, never padded. Arms are scored on the identical surviving block set.

**Gates.**

- **G1 — the Alternative-3 signal.** LightGBM `full` has strictly lower mean regret than the carry at k=6 in **all three** horizon groups, with pooled DM p<0.10. Fires → augur#29's verdict is **narrow, not wrong**: the model's value is in ranking, the Model tab and the dashboard should be scored on regret rather than MAE, and that becomes a product change with its own entry.
- **G2 — materiality.** The pooled k=6 regret advantage must exceed **1.0 EUR/MWh** to be called material (≈1% of a ~100 EUR/MWh mean). A win below that bar is reported as real-but-immaterial and explicitly does **not** discharge G1's product change.
- **G3 — refutation.** LightGBM's regret is ≥ the carry's in **≥2 of 3** horizon groups → Alternative 3 is refuted, augur#29 stands unqualified on both lenses, and this question is closed rather than left standing as a doubt.
- **G4.** Whatever LightGBM does, Chronos-bolt-base is scored on the identical blocks and reported beside it.

**Pre-commitment boundary — this must not retroactively move augur#29.** These 260 vintages include the 24 days the hypothesis was formed on. Like EXP-035, this is therefore **corroboration on stored data, not the pre-committed live test**: it cannot discharge the ≥21-fresh-vintage verdict, and it cannot be used to re-read that verdict against a metric chosen later. If G1 fires, the live confirmation on a rank metric needs its own fresh-vintage entry.

**What it would change.** If the position holds and G2 clears, the Model tab is measuring the wrong thing and `evaluate_shadow.py` should log regret alongside MAE. If Alternative 1 fires, the ranking problem is a weather problem and EXP-028 is revived on rank grounds. If G3 fires, augur#29 gets simpler and harder: the incumbent is not rescued by any lens.

**Cost.** Minutes of CPU on the existing window. No GPU, no fresh vintages, no production path touched.

## EXP-041 — Chronos-Bolt beats the profile rule, the dashboard's incumbent, on point error without worse band coverage, on live vintages

**Added 2026-11-08 on the engineer's decision of that day, before any FM vintage counted under it was read.** It replaces the skill gate and the calibration guardrail of `docs/hypothesis-log.md` [2026-11-07], whose comparator, production LightGBM, has been a shadow since ADR-009. That entry's Method text is unchanged; it stays the record of the old gate. EXP-021a Stage 3 said its criterion would be re-derived against "the incumbent of the day", and since 2026-11-07 that is the profile rule. Without this entry the FM met the incumbent only on k6 regret, which is not a proper scoring rule ([2026-10-28], related evidence) and should sit beside a proper-score gate, never replace it. The id is fixed; check 5 keys on it.

**What is known before writing, so this is part-blind.** Offline, EXP-038 (60 vintages): bolt-base MAE 37.5 vs `lean` 45.6, and at h49–72 its k6 regret only ties the profile floor (7.87 vs 7.81). EXP-036: production `p50` sits 12.4% behind the floor offline. FM MAE against the floor was not computed in either. No live FM vintage with `cqr_n_calib_days ≥ 3` existed when this was written (`scripts/vintage_counts.py`: 0 of 14).

**Position (provisional).** On live vintages, Chronos-Bolt's `p50` has lower absolute error than the profile rule's shipped forecast, and its shipped bands are not worse covered on either side.

**Alternatives (falsification signals).**

1. **The FM wins on error and loses on ranking.** It improves MAE by flattening, as LightGBM did (EXP-037). **Signal:** the skill gate passes and the [2026-10-28] product criterion fails in at least one block. Then no swap: both are required.
2. **The rule's own-error bands are the stronger bands.** They are fitted on the rule's last 28 days of errors per block, while the FM's CQR window is shorter. **Signal:** the guardrail blocks with the skill gate passing. Then the band choice is a separate question (an FM `p50` with the rule's bands is a new entry, not a reading of this one).
3. **The offline win was a LightGBM-relative win.** **Signal:** the FM beats LightGBM (reported below) and fails the skill gate against the rule. Then EXP-021's result does not transfer to the incumbent that matters.

**Method (pre-committed 2026-11-08).**

- **Population.** The first 14 FM vintages in date order that meet all of: (a) the [2026-11-07] FM conditions: every row has `cqr_n_calib_days ≥ 3`, and after keeping the last row per (`eval_day`, `timestamp_utc`) in `fm_state.json:calibration_history`, 72 unique timestamps all have `realized`; (b) a shipped profile forecast for the same vintage: the `static/data/augur_forecast_profile.json` in the daily commit for that `eval_day`, whose `metadata.t0` equals the FM vintage's `t0_utc`, with `forecast`, `forecast_lower` and `forecast_upper` present on the same 72 timestamps. A vintage failing (b), such as one where the profile step was skipped, is excluded and listed in the verdict, never for its result. `y` is the FM row's `realized`. Observations are ordered by `t0`, then horizon. No interim read, and the window isn't extended.
- **Skill gate.** `ml/shadow/metrics.py:diebold_mariano` with `loss_a = |y − FM p50|`, `loss_b = |y − profile forecast|`, per observation, `hac_lags = 71`, one-sided α = 0.10. Passes iff the mean difference is negative and p < 0.10.
- **Calibration guardrail.** Lower-side coverage (share of `y ≥ lower`) and upper-side coverage (share of `y ≤ upper`), FM `p10`/`p90` after CQR against the profile's `forecast_lower`/`forecast_upper`, on the same population. Blocks if FM coverage is more than 0.02 below the rule's on either side. Winkler score and median width are reported, never gated (ADR-007).
- **Reported, not gated.** The same DM and coverage against production LightGBM on the vintages of this population that also meet the [2026-11-07] pairing, and the profile JSON's `n_holiday_fallback_hours` per vintage.
- **Swap.** Requires EXP-021a Stage 1 passed as written, this skill gate passed, no guardrail block here, and the [2026-10-28] product criterion passed. The judgement on operational surface stays the engineer's.

**Revisit trigger.** 14 such vintages exist. Read before the first leaves the FM's 30-day `calibration_history`; the profile side lives in git history and doesn't expire.

**Cost.** Minutes, CPU, situla, from committed state and git history. The runner (`scripts/exp041_*.py`) is written before the read, and its docstring states this pre-commitment.

---

## EXP-043 — A finer calendar, more days, or a shape/level split ranks cheap hours better than the shipped day-type rule

**Added 2026-11-16 on the engineer's request to register the similar-day route for later, before any challenger arm below was computed.** Offline, price-only, no fresh vintages consumed, no production path touched. The id is fixed; check 5 keys on it.

**Sequencing.** Runs any time. Whatever it finds, the shipped rule does not change before EXP-041 is read: EXP-041's population pairs the FM with the *shipped* profile forecast, and a rule change inside that population would mix two estimators.

**Source.** The similar-day family in electricity price forecasting (`docs/literature.md`, "Similar-day and analog methods"). Its calendar-only form treats Monday, Saturday and Sunday apart from the mid-week days; the shipped rule (ADR-009) has three types: weekday, weekend, NL holiday. EXP-036 chose that rule (`N5_dt`) among seven arms **on MAE**, before the product criterion existed, and never crossed day-type matching with any `k` other than 5.

**What is known before writing, so this is part-blind.** EXP-036 (t0 2025-12-08..2026-08-21, MAE): N5 26.10, N7 25.20, N5_decay 25.92, N5_dt 24.35, so more days helped without matching and matching helped at k = 5. The incumbent's own regret is known on later vintages (EXP-038: k6 7.81 at h49–72 on 60 vintages; `ml/shadow/regret_log.jsonl` nightly since 2026-09-14). No challenger below has been computed on any window, on any metric.

**Question.** Cheap-hour regret depends on the *shape* of a 24-slot block and is blind to its level. Does a rule that matches shape more closely (finer day types) or averages it over more days rank the cheap hours better, and can it do so without the stale level that reaching five Mondays back brings?

**Position (provisional).** At least one challenger has lower pooled k6 regret than the shipped rule on the discovery window, and the selected one keeps that on the confirmation window in every block. Expected order: `SL5` best, `N5_dt5` better on regret and worse on MAE, `N7_dt` a small gain.

**Definitions, fixed here.**

- **Incumbent `R`.** `ml.shadow.update_profile.predict_hour` as shipped on 2026-11-16: `naive_profile_prediction` (5 matching days of three types, local calendar, whole UTC days back from `naive_source_timestamp`, at most 56 days) with its weekend-pool fallback for a holiday it cannot fill. The holiday set is built as `update_profile` builds it.
- **Five-type calendar `dt5`**, on the Europe/Amsterdam date: Monday; Tuesday–Thursday; Friday; Saturday; Sunday or NL holiday. A holiday is the last type whatever its weekday.
- **Walk.** Every challenger walks back exactly as `naive_profile_prediction` does (same start, whole days, at most 56) and keeps a candidate iff its type matches the target hour's and its price is present. It stops at `k`. Fewer than `k` means undefined: dropped, never filled.
- **`N7_dt`**: `R` with k = 7 (the fallback pool unchanged).
- **`N5_dt5`**: k = 5 under `dt5`.
- **`SL5`**: let `F` be `N5_dt5`'s five sources and `G` the five sources `R` uses for the same hour. With `c(x)` the mean price over the 24 hours `x−23h..x` (all 24 required), `SL5 = mean over F of [p(x) − c(x)] + mean over G of c(x)`: shape from the finer calendar, level from the shipped rule's days. Where `F = G` it equals `R`.

**Alternatives (falsification signals).**

1. **Recency beats resemblance.** Five same-type days reach five weeks back for four of the five types, and the price shape drifts with the season faster than the weekday pattern repays. **Signal:** `N5_dt5` and `SL5` both have higher pooled k6 regret than `R` on the discovery window. Then the three-type calendar is as fine as this window supports, and the calendar axis is closed.
2. **It is only averaging.** **Signal:** `N7_dt` is selected. Then the finding is `k`, not the calendar, and it says nothing for the similar-day literature's day classes.
3. **Selection noise.** One arm of three chosen on about 257 vintages can win by chance. **Signal:** the selected arm fails G1 or G2 on the confirmation window. Then the rule stands and the discovery ranking is recorded as noise.
4. **Shape improves, level worsens.** **Signal:** G1 and G2 pass and G3 blocks. Then the result is a ranking-only finding; a dashboard that also shows prices cannot take it as it is.

**Method (pre-committed 2026-11-16).**

- **Data.** `price_eur_mwh` from the newest parquet snapshot in `~/lab/augur/data/` at run time (name and sha256 recorded). `t0` = every day at 23:00 UTC. `y` is the same column at the target hour. Every source is at or before `t0` by the walk's construction. Scored with `score_block` and the block rules of `scripts/exp037_rank_metric.py` (24 slots, k = 3 and 6, stable-sort ties, partial blocks dropped), on the blocks where all four arms are defined in all 24 slots.
- **Harness check, before any challenger is read.** The strict `N5_dt` of EXP-036, built by this runner on EXP-036's tape and row set with EXP-036's own holiday set (`scripts/exp036_profile_floor.py:holiday_dates`), reproduces `baselines.N5_dt.mae` 24.3465 (`ml/shadow/exp036_profile_floor/summary.json`; `N5_dt_mae` in the registry) to four decimals. If not, stop and fix the harness.
- **Stage A, discovery: t0 2025-12-08..2026-08-21.** Pooled mean k6 regret (all complete blocks, the three block types together) for `R` and the three challengers. If no challenger is below `R`: stop, the rule stands, no Stage B read. Otherwise, among the challengers below `R` only, select the simplest (order `N7_dt`, `N5_dt5`, `SL5`) whose pooled k6 regret is within 1% of the best challenger's.
- **Stage B, confirmation: t0 from 2026-08-25 to the last t0 whose 72 hours are all in the snapshot.** The selected challenger `C` against `R`, read once:
  - **G1, product form.** In each of the three blocks, mean k6 regret of `C` is at or below `R`'s.
  - **G2, evidence.** Paired `ml/shadow/metrics.py:diebold_mariano` with `loss_a` = `C`'s per-block k6 regret and `loss_b` = `R`'s, blocks pooled and ordered by `t0` then block, `hac_lags = 5` (h49–72 of one vintage scores the same 24 hours as h1–24 two vintages later, 4 positions on). Passes iff the mean difference is negative and one-sided p < 0.10.
  - **G3, level guardrail.** MAE of `C` on the common rows is not more than 2% above `R`'s.
- **Reported, not gated.** Every arm on both windows (k3, k6, Spearman, MAE, per block); the per-block DM; the pooled k6 advantage against EXP-037's 1.0 EUR/MWh materiality bar, a pass below it being recorded as real but small; the count of rows each arm leaves undefined.
- **Outcome.** All three gates pass: `C` is a candidate to replace the shipped rule, which is an ADR-009 amendment and the engineer's call, with bands regenerated by the shipped own-error procedure and their coverage read live. Anything else: the rule stands.

**Caveat fixed in advance.** Snapshot prices are final; the live rule can read a provisional price that a later EDH file corrects. The nightly regret log is the check on that, not this experiment.

**Cost.** Minutes, CPU, situla. The runner (`scripts/exp043_*.py`) is written before the read, and its docstring states this pre-commitment.

---

## EXP-044 — Choosing the five neighbour days by forecast weather ranks cheap hours better than choosing the five most recent

**Added 2026-11-16 on the engineer's request to register the similar-day route for later, before any analog number existed for Augur.** Offline, no fresh vintages consumed, no production path touched. The id is fixed; check 5 keys on it.

**Sequencing and prerequisites.** Independent of EXP-041 and EXP-043. Needs, on situla: an `energydatahub` clone current to the run date (the local one stood at 2026-10-28 when this was written) and the decryption keys in the environment (absent from the shell this was written in). Step 0 decides whether the experiment can run at all.

**Source.** The similar-day literature's second level picks neighbours by a distance on features instead of by recency (`docs/literature.md`, "Similar-day and analog methods"; read from search snippets only, 2026-11-16).

**What is known before writing.** (1) The shipped rule sees no weather: it cannot anticipate a wind front or a clear day inside its 72 hours. (2) EXP-019/020/024/029 refuted added level columns, exogenous ones included, **as features for LightGBM's conditional mean**. Nothing has tested them **as similarity keys** for an estimator that predicts only prices that occurred; that is a different use, and EXP-028 (Chronos-2 with covariates, 8.3% better quantile score than the same model univariate, offline on vintage-overwritten covariates, and failing its coverage gate; it says nothing against the profile floor) already showed the refutation is model-specific. (3) The harness's covariates are vintage-overwritten, fresher than the live job sees (`ml/data/consolidate.py`: later files overwrite earlier ones; EXP-028a Alternative 4, ratio 1.84). (4) In the parquet snapshot of 2026-11-14 20:22 UTC every forecast column ends by 2026-11-15 22:00 UTC, about 26 hours ahead, and `solar_gen_forecast_mw` ends before the snapshot time. So residual load as known at `t0` does not reach the blocks where the product question sits (25–72h, augur#30), and the parquet cannot say how far the raw wind and solar forecast files reach. That is unmeasured: Step 0.

**Question.** Within the same day type and the same 56 days, do the five days whose weather most resembles the *forecast* for the target block rank its cheap hours better than the five most recent days?

**Position (provisional).** Yes where the weather forecast reaches: the analog arm has lower k6 regret than the shipped rule in every testable block, the gain sits in blocks whose forecast weather differs most from the recent days', and it survives using only what was known at `t0`.

**Definitions, fixed here.**

- **Incumbent `R`**: as in EXP-043, the rule shipped on 2026-11-16.
- **Weather vector.** For a 24-slot block, the 48 values of `wind_speed_80m` and `solar_ghi` (the two weather columns production's feature builder requires; load is carried by the day type). Each variable is z-scored with the mean and standard deviation of its hourly values over the 56 days ending at `t0`, taken from the same values the arm's vectors use (known-at-`t0` for `A_known`, final snapshot for `A_overwritten`).
- **Known at `t0`.** A value built from EDH files whose filename timestamp is at or before `t0` (a stamp without a zone is read as UTC, the conservative reading: a local stamp is one or two hours earlier in UTC), parsed by `consolidate`'s own parsers, later files overwriting earlier ones and stopping at `t0`. The target block's vector is therefore a forecast; a past block's vector is whatever those files last said of it.
- **Candidates.** For a target hour, exactly the rule's: the walk of `naive_profile_prediction` (matching three-type day type, price present, at most 56 days), without stopping at five. Candidate `j` lies a whole number of days `Δj` before the target hour; its block is the target's 24 slots shifted back by `Δj`. A candidate whose shifted block lacks any of the 48 values is not eligible.
- **`A_known` (PRIMARY).** The mean price over the 5 eligible candidates with the smallest Euclidean distance between the target block's vector and the candidate block's, both as known at `t0`; ties go to the more recent. Fewer than 5 eligible: undefined, dropped. A holiday the rule fills by its weekend-pool fallback uses the same pool here.
- **`A_overwritten`.** The same with vectors from the final snapshot. It measures the backtest optimism and is never a candidate.
- **`P_all`.** The mean price over all eligible candidates (at least 5): the control for averaging more days.
- **`A_price`.** The same selection with a price-only distance: Euclidean between the 24 prices `t0−23h..t0` and the same window shifted back by `Δj`. The control for selection without weather.

**Alternatives (falsification signals).**

1. **Inert as a key too.** EXP-020's conclusion extends from features to similarity. **Signal:** G2 fails for `A_known` and `A_overwritten` alike. Then weather is closed for this estimator at this window, a fifth independent negative, and it should be recorded as one.
2. **A freshness artifact.** **Signal:** `A_overwritten` passes G1 and G2 and `A_known` does not. Then the gain is a backtest artifact that cannot survive deployment.
3. **It is only averaging.** **Signal:** `P_all`'s pooled k6 regret is at or below `A_known`'s. Then the finding belongs with EXP-043's `k`, not with weather.
4. **Recent prices already carry it.** **Signal:** `A_price` is at or below `A_known`. Then selection helps and weather is not shown to; re-title the finding instead of reporting an exogenous win.
5. **Shape improves, level worsens.** Neighbours up to 56 days old carry an old price level. **Signal:** G1 and G2 pass and G4 blocks. Then it is a ranking-only result, and a level correction (EXP-043's `SL5` construction) is a new entry.

**Method (pre-committed 2026-11-16).**

- **Step 0, feasibility, before any price is scored.** Build the known-at-`t0` values for every `t0` (23:00 UTC daily) from 2026-02-01 (the EDH archive starts 2025-12-01; the first `t0` with 56 days of candidates behind it falls in late January) to the last `t0` whose 72 hours are realised in the newest parquet snapshot at run time. Report, per block, the share of vintages whose 24 slots all have both variables. A block is **testable** iff that share is at least 0.90. An untestable block is reported as such and never filled from later files. If neither h25_48 nor h49_72 is testable: stop, record the horizons the files do reach, and score nothing. A similarity on other columns is then a new entry.
- **Population.** The vintages of Step 0, testable blocks only, blocks where `R` and all four arms are defined in all 24 slots. `y` and all prices are `price_eur_mwh` from that snapshot (name and sha256 recorded). Scoring as in EXP-043: `score_block`, 24 slots, k = 3 and 6, partial blocks dropped. No parameter is fitted, so there is no split; the window is read once.
- **G1, product form.** In each testable block, mean k6 regret of `A_known` is at or below `R`'s.
- **G2, evidence.** Paired `diebold_mariano` with `loss_a` = `A_known`'s per-block k6 regret and `loss_b` = `R`'s, testable blocks pooled, ordered by `t0` then block, `hac_lags = 5` (as EXP-043: the same realised hours recur up to 4 positions on). Passes iff the mean difference is negative and one-sided p < 0.10.
- **Minimum data, applied before G1–G4 and taking precedence over them.** A testable block with fewer than 28 scored vintages is reported as insufficient and leaves the pool; "testable block" in G1–G4 means a block that survives this filter. If no h25_48 or h49_72 block survives, the verdict is **insufficient data**: nothing passes or fails, no shadow follows, and a longer window is a new entry.
- **G3, attribution.** `A_known`'s pooled mean k6 regret is below both `P_all`'s and `A_price`'s.
- **G4, level guardrail.** MAE of `A_known` on the common rows is not more than 2% above `R`'s.
- **Reported, not gated.** Every arm per block (k3, k6, Spearman, MAE); the share of `A_overwritten`'s pooled advantage over `R` that `A_known` keeps; the same comparison on **weather-change blocks**, the top third of blocks by distance between the target vector and the mean vector of `R`'s five neighbours, against the rest; the pooled advantage against EXP-037's 1.0 EUR/MWh bar.
- **Outcome.** G1–G4 pass: `A_known` is a candidate for a live shadow arm, which needs its own entry and the engineer's call (a new step in the daily job is REVIEW-class). G1 and G2 pass and G3 fails: record what Alternative 3 or 4 says; no shadow on the weather claim. Anything else: parked or rejected by the signal that fired.

**Cost.** Unverified. Step 0 parses about a year of EDH files once per file and snapshots at each `t0`; the scoring is minutes. CPU, situla. The runner (`scripts/exp044_*.py`) is written before the read, and its docstring states this pre-commitment.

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

---

## EXP-047 — Chronos-2 with weather forecasts and the calendar predicts prices better than Chronos-Bolt, one to three days ahead

**Drafted 2026-12-27, before Chronos-2 was run on any `t0` after 2026-08-21.** Offline first, then a live arm. The dashboard does not change under this entry.

**Why.** Chronos-Bolt drives the dashboard (ADR-010) and reads past prices only. It cannot know that a windy night or a public holiday is coming. The criterion is price error (engineer, 2026-12-27).

**What is known before writing, so this is part-blind.**

1. EXP-028, 77 vintages from 2026-06-06 to 2026-08-21: Chronos-2 had MAE 23.10 without covariates and 21.14 with seven, against Chronos-Bolt's 24.41. Its weather values were overwritten by later forecasts, and three of the seven inputs (load, wind and solar generation) do not reach the target hours in production. Its band became too narrow (0.803 to 0.742).
2. `scripts/live_accuracy_compare.py`, vintages 2026-11-08..12-25: Chronos-Bolt's live MAE is 39.4 / 64.9 / 72.7 (h1_24 / h25_48 / h49_72). The part up to 2026-12-08 lies in Stage 1's scored window.
3. On 2026-12-26 Chronos-Bolt's first-day mean was 140 against an actual 82.
4. Weather has failed to help LightGBM (EXP-018, EXP-020) and as a key for choosing similar days (EXP-044). EnergyBench reports 34% lower price error for Chronos-2 with covariates, next day only.
5. A coverage count without scoring. In Stage 1's scored window, 97% / 95% / 97% of 106 vintages have wind, sun and temperature for all 72 hours. The window holds no Dutch public holiday, so Stage 1 cannot test `is_holiday`.
6. On EXP-028's 77 vintages `C` alone beat Chronos-Bolt by about 5%. From that run's variance, 80% power against Chronos-Bolt needs a true gain of about 8% at 96 vintages and 10% at 60. Stage 1 has 83 and Stage 2 has 90, so both need 8% to 9%.

**Questions.** With only what production knows at its run: (a) does Chronos-2 with weather and calendar predict prices better than Chronos-Bolt, and (b) is that because of the inputs?

**Position (provisional).** Yes, by at least 5% pooled over the three days, and most on h25_48 and h49_72.

**Definitions, fixed here.**

- **`t0`**: 23:00 Europe/Amsterdam on each day. **`τ`**: 23:00 UTC on the day before `t0`'s Dutch date, about five hours before production's run, which starts at 05:00 Dutch time on `t0`'s date. Weather is read as known at `τ`, prices up to `t0 − 1h`, as `ml/shadow/update_fm.py` does.
- **Block**: 24 forecast hours of one vintage: h1_24, h25_48 or h49_72 (day 1, 2, 3).
- **Context**: the 56 days ending at `t0 − 1h`, hourly, holes as NaN, for every model arm. The model predicts 73 steps from `t0`; horizon `h` is step `h`, counting `t0` as 0. Future inputs cover `t0`..`t0 + 72h`.
- **Weather inputs**: `wind_speed_80m`, `solar_ghi`, `temperature`, for past and future hours, from the as-of table. A missing value stays NaN.
- **Calendar inputs**, from the Dutch local date: `is_free_day` (Saturday, Sunday or a holiday in `ml.shadow.update_profile.nl_holidays`), `is_holiday`, and day of week as sine and cosine.
- **Arms**, point forecast is the median:
  - `B`: Chronos-Bolt base, the revision pinned in `update_fm.py`;
  - `C`: Chronos-2, prices only;
  - `C_cal`: `C` plus the calendar; `C_wx`: `C` plus the weather;
  - `C_all` (PRIMARY): `C` plus both;
  - `C_placebo`: `C_all`, with each weather value for `t0`..`t0 + 72h` replaced by the one 168 UTC hours earlier, as known at `τ`; the context is unchanged;
  - `C_late`: `C_all` on the overwritten weather, reported only;
  - `R`: the profile rule, reported only.
- **Model**: `amazon/chronos-2`, zero-shot, its revision hash recorded in the runner before the read. No fine-tuning.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The model, not the inputs.** **Signal:** `C_all` passes G1 and fails G3.
2. **Season, not weather.** **Signal:** `C_all`'s pooled MAE is not below `C_placebo`'s (Stage 1 only).
3. **A gain that needs late weather.** **Signal:** `C_late` passes G1 and `C_all` does not.
4. **First day only.** **Signal:** `C_all`'s MAE is below `B`'s on h1_24 and not below it on at least one of h25_48 and h49_72.

**Stage 1, offline and exploratory.** It decides whether the live arms start. The live read in Stage 2 is the only confirmatory test.

- **Data.** Prices: `~/lab/augur/data/training_history_2026-12-12.parquet` (`45e7292d…`), context prices as production reads them, scored hours ENTSO-E only (`load_price_history`). Weather: `~/lab/augur/data/asof/asof_commit_h96_2026-12-12.parquet` (`cabced38…`) and its `final_` twin (`fdc54108…`) for `C_late`. The runner verifies all three.
- **Development window**: `t0` 2026-06-06..2026-08-21, for building and debugging the runner. It decides nothing.
- **Scored window**: `t0` 2026-08-25..2026-12-08, read once. A vintage counts iff all 72 prices exist and `B`, `C`, `C_all` and `C_placebo` have finite forecasts. A count gives 83 such vintages of 106 before forecasts are made. Vintages with missing weather stay in. `C_cal`, `C_wx`, `C_late` and `R` never remove a vintage.
- **Weights date.** Chronos-2's weights were last modified 2026-06-05, before both windows.
- **Harness check, before the scored window.** With EXP-028's own `t0` (23:00 UTC) and context (`build_inputs` in `scripts/exp028_chronos2_covariates.py`; `B` from EXP-021's `contexts.parquet`), `C` and `B` reproduce the stored forecasts of EXP-028 and EXP-021 on the development window within 0.5 EUR/MWh mean absolute difference. This check only tests the model setup. A mismatch stops the run until its cause is written down.
- **Minimum data.** Fewer than 60 vintages: **insufficient data**.
- **The test, for both stages.** `diebold_mariano` on each vintage's mean absolute error over its 72 hours, ordered by `t0`, one-sided p < 0.05 at both `hac_lags = 5` and `hac_lags = 14`. Hourly rows are not used, because the same target hour returns in three vintages.
- **Pooled MAE**: the mean over all scored hours of all three blocks. MAE without a block means this.
- **G1, accuracy.** `C_all`'s MAE is at least 5% below `B`'s, and the test passes against `B`.
- **G2, every day.** For each of the three blocks, `C_all`'s MAE over all vintages is at most 2% above `B`'s.
- **G3, the inputs.** `C_all`'s MAE is below `C`'s, and the test passes against `C`.
- **If G1 or G3 fails while the MAE is lower**, Stage 1 is inconclusive on that question. It is not a refutation: with 83 vintages a true gain of 5% to 8% will often miss the test.
- **Reported, not gated.** Every arm per block and per month: MAE, MAE divided by the MAE of the ENTSO-E price 168 UTC hours earlier on the same hours, bias, and quantile score. The tests of `C_all` against `C_placebo` and of `C` against `B`. The 80% band's coverage per side, raw and after production's CQR, the latter only for vintages with at least 3 calibration days. The same tables on the holidays from 2026-04-03 to 2026-05-25 for `B`, `C` and `C_all`, marked as before the weights date; temperature is missing from mid-May.

**Stage 2, live.**

- **Start.** `C` and `C_all` run every night beside Chronos-Bolt, on the same `t0`, unless Stage 1 shows `C_all` more than 5% worse than `B` pooled. A failed Stage 1 gate does not stop the live arms, because the live record is what holidays and any paper need. The change to the nightly job has its own review and the engineer's go.
- **Live weather.** The nightly parquet holds no weather beyond the last price. The step therefore builds it with `ml/data/asof.py` (commit availability, 96 hours ahead), read as known at `τ`, and stores the inputs with each forecast. Forecasts and realised prices are kept for good, beyond the state's 30 days.
- **Feasibility first.** Before the live start, both arms together must take under 10 minutes and under 8 GB on sadalsuud's CPU. This is a requirement; neither is measured yet.
- **Fixed.** Model revision, inputs and context length do not change. A change is a new arm.
- **Read once**, at the first 90 qualifying vintages, about four months, because about 0.8 vintages a night qualify. A vintage is one unique `t0`, its first run, with `B`, `C` and `C_all` all made live and all 72 prices known. G1, G2 and G3 as above, against live Chronos-Bolt, and the test of `C` against `B`, reported. No interim read of price error decides anything. The dashboard's scoreboard, if built, is descriptive and is named in the read.
- **Power.** 80% power against Chronos-Bolt needs a true gain of 8% to 9% at 90 vintages, if the live variance equals EXP-028's. A smaller gain that misses the test is recorded as inconclusive.
- **Guardrail for the dashboard.** The CQR band's coverage is at most 0.02 worse than Chronos-Bolt's on either side (ADR-007), over vintages with at least 3 calibration days in both arms.
- **Holidays.** Reported apart at the read and again after 2027-05-17, the last of eight public holidays from 2027-01-01 (seven if the arms start later than that). Too few for a test, so never gated.

**Outcome.** Only the live read counts for the dashboard.

- Live G1, G2, G3 and the guardrail pass: `C_all` is a candidate, the engineer's call, in a new ADR.
- G1, G2 and the guardrail pass, G3 fails: the newer model helps and the inputs are unproven. `C`, the simpler arm, may be considered in a new entry, if its own reported test against `B` supports it.
- G1 or G2 fails: Chronos-Bolt stays, and the live arms go on as a record.

**Cost.** Stage 1: minutes to an hour on situla's CPU (unmeasured), in an environment of its own. Stage 2: a nightly step on sadalsuud and one new forecast file per arm.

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

---

## EXP-050 — Chronos-2 with weather beats LEAR, the standard published baseline, on Dutch prices one to three days ahead

**Drafted 2026-12-29, before any LEAR model was run on our data.** A baseline arm that runs live beside EXP-047 and EXP-051. The dashboard does not change under this entry.

**Why.** Our record compares models with each other and with simple rules. LEAR, a LASSO-regularised linear model (Lago et al. 2021), is the usual baseline in papers on electricity prices. A claim that a foundation model predicts well needs it. It is also a real contender: it is trained on Dutch prices, and it can use more than a year of them.

**What is known before writing.**

1. EXP-047 Stage 1, 83 vintages from 2026-08-25 to 2026-12-08: `C_all` had MAE 38.9 EUR/MWh over three days, Chronos-Bolt 51.2, the profile rule 60.8.
2. Published results for Germany, next day only (`docs/archive/sota-2026-12/long-history.md`, not checked by us): longer training helps LEAR a little if prices are transformed, and averaging short and long windows helps more.
3. Our prices start on 2025-09-28 and our weather forecasts as issued on 2025-12-03. Older Dutch prices are available from the Energy-Charts API. Older weather forecasts as issued are not in our files.

**Question.** Does `C_all` beat LEAR by a margin that matters, live?

**Position (provisional).** Yes, by at least 5% pooled. LEAR comes closest on the first day.

**Definitions.** `t0`, `τ`, block, pooled MAE, weather inputs, `is_free_day`, `is_holiday` and the test (one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. `D` is the Dutch date that starts at `t0 + 1h`; the forecast covers `D`, `D+1` and `D+2`.

- **Model.** One LASSO regression per target hour of the day and per day ahead, so 72, each fitted directly for its own lead time. Refitted every night.
- **Transform.** Prices are centred on the median and scaled by the median absolute deviation (times 1.4826) of the training window, then asinh. The forecast is transformed back. The other inputs are standardised.
- **Price inputs.** All 24 prices of `D-1`, `D-2`, `D-3` and `D-7`. The price at `t0` is one of them, because production knows it. The Chronos arms do not read that hour, so any advantage here is LEAR's.
- **Calendar inputs.** Day of the week as dummies, `is_free_day` and `is_holiday`, for the target date.
- **Penalty.** Chosen per regression by AIC with `LassoLarsIC`, then refitted with `Lasso`.
- **Clock changes.** Days are Dutch local days. A missing hour takes the mean of its neighbours, a doubled hour its mean.
- **Arms.**
  - `E_px`: prices and calendar only, the mean of four fits on the last 56, 84, 364 and 728 days.
  - `E_wx` (PRIMARY): as `E_px`, plus the 24 hourly values of wind, sun and temperature for the target date, as known at that training day's own `τ`. The mean of three fits, on the last 56 and 84 days and on all days since 2025-12-04, at most 728. A training day without complete weather is left out.
- **Price history.** Before 2025-09-28 from Energy-Charts, stored outside git because we may not republish it. It is used only if it equals our ENTSO-E prices within 0.01 EUR/MWh on at least 99% of the hours in a shared month.
- **Point forecast only.** LEAR gives no band, so no coverage or quantile score is reported.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The standard model is as good.** **Signal:** `E_wx`'s pooled MAE is not above `C_all`'s.
2. **Weather does the work, whatever the model.** **Signal:** `E_wx`'s MAE is below Chronos-Bolt's, and the test passes.
3. **Good only on the first day.** **Signal:** `E_wx`'s MAE is below `C_all`'s on h1_24 and above it on the other two blocks.

**Method.**

- **Step 1, implementation check.** The code, with the settings of Lago et al., reproduces their published LEAR forecasts for the German market within 2% MAE on the first 60 days of their test period. If it does not, the run stops until the cause is written down.
- **Step 2, offline replay, exploratory.** `E_px` and `E_wx` run once on EXP-047's scored window and its 83 vintages. That window has been read before, so the replay confirms nothing and changes no setting. The live arms start whatever it shows, because a baseline is needed also when it is weak.
- **Step 3, live.** A nightly step on sadalsuud after the Chronos arms, with its own time limit and alarm, under 10 minutes and under 8 GB. It writes one readable forecast file per `t0`, once, to `ml/shadow/exp050_live/`. The step has its own review and the engineer's go. Settings and inputs do not change; a change is a new arm.
- **Vintage.** One unique `t0` that qualifies for EXP-047 Stage 2, with a finite `E_wx` forecast of 72 hours made before `t0`.
- **Read once**, at the first 90 qualifying vintages. No interim read of price error decides anything.
- **G1.** `C_all`'s pooled MAE is at least 5% below `E_wx`'s, and the test passes.
- **G2.** For each block, `C_all`'s MAE is at most 2% above `E_wx`'s.
- **If the test fails while `C_all`'s MAE is lower**, the comparison is inconclusive, not refuted.
- **Reported, not gated.** Both LEAR arms against Chronos-Bolt, the profile rule and, if it runs, EXP-051's `T_all`, per block and per month: MAE, bias, and MAE relative to the price one week earlier. Holidays apart.

**Outcome.**

- G1 and G2 pass: the claim that `C_all` beats the standard baseline stands for this period.
- Alternative 1 fires: `E_wx` becomes a candidate next to `C_all`, in a new entry, and the average of the two is the first thing to test.
- Anything else is recorded as it is. The arms go on.

**Cost.** Code for the model and its check, CPU only. The nightly run is 504 small regressions; the time is unmeasured. A one-time download of prices from Energy-Charts.

---

## Addendum 2026-12-30 to EXP-050 — the price source, and hours the Method leaves open

Written before any LEAR forecast of a Dutch price existed. The section above stays unedited; where the two conflict, this one wins. Gates, alternatives, arms, windows and vintages do not change.

1. **Price source.** energy-charts.info gave no answer on 2026-12-29 and 2026-12-30, from situla or sadalsuud. Older prices come from SMARD instead (Bundesnetzagentur, filter 256, hourly), which Energy-Charts names as its own source. The pinned check passes: within 0.01 EUR/MWh of our ENTSO-E prices on 99.6% of the 716 shared hours of October 2025, and on every hour of the other months up to 2026-12-12. The file is `~/lab/augur/data/smard/nl_day_ahead_2026-12-30.parquet` (sha256 `5cc3de6a2fcf532b0e470f628553d34fc50399c2f8668931dd4383675725b5be`), outside git, 2024-06-03 to 2026-12-30. It is downloaded once.
2. **Prices since 2025-09-28.** LEAR reads the price column that the Chronos arms read, fallback prices included, so that all arms know the same prices. Known before writing: that column misses 178 hours up to 2026-12-12, mostly whole days, and holds a fallback price on 259 others. A missing hour is filled from the SMARD file. An hour missing in both stays missing: a training day that needs it is left out, and a forecast that needs it is not made. Scoring uses ENTSO-E prices only, as in EXP-047.
3. **Windows.** A window of N days is the N days before `D`. As in Step 1, the lags lie inside it, so its first week serves only as lags. `D` in the price inputs is the first forecast day of a training row too: a row for lead 2 has the prices of the days before its own first day, and its target two days later. Every target lies before `D`. For `E_wx`'s longest window, only the weather sets the start.
4. **Scaling.** As in Step 1, each price column and each target hour has its own median and deviation. All other inputs, dummies included, are standardised.
5. **Missing weather.** If the weather for the target dates is incomplete, `E_wx` makes no forecast. Known before writing: this holds for 5 of the 83 replay vintages. The replay compares all arms on the vintages where every arm has 72 hours, and reports `E_px` on all 83 as well.
6. **Clock change in spring.** Three Dutch days then have 71 hours, so hour 72 falls outside `D+2` and gets no forecast. Those vintages do not qualify.

---

## EXP-052 — Which extra inputs lower Chronos-2's price error: a factorial screening of weather, gas, market and system data

**Drafted 2026-12-30, before any model was run on these inputs.** Offline, on nights that have been read before. It picks one candidate and proves nothing: EXP-053 tests that candidate on other nights. No live arm and no change to the dashboard under this entry.

**Why.** `C_all` (EXP-047) reads past prices, the calendar and three weather points: wind at Borssele, sun in Rotterdam, temperature in Arnhem. EDH holds much more. Chronos-2 can also read a series that is known only up to now, and no arm has used one yet.

**What is known before writing, so this is part-blind.**

1. On EXP-047's 83 scored vintages `C_all` has MAE 38.9 EUR/MWh. With every 24-hour block's mean corrected it would be 24.8, with every block's shape corrected 33.1. The price level is the larger part of the error.
2. Hours above 300 EUR/MWh are 11% of those hours and 29% of the error, with a bias of −87.
3. Over the nights of 2026 the gas price in our files ran from 27 to 104 EUR/MWh.
4. Gas, load and residual load did not help LightGBM (EXP-018, EXP-020), and gas made it worse. Seven extra inputs, load and wind and solar output among them, did help Chronos-2 on 77 summer vintages (EXP-028), but their values had been overwritten by later forecasts.
5. Coverage was counted without scoring (table under Data).

**Question.** Which of four groups of inputs lowers `C_all`'s error, and do they strengthen or weaken each other?

**Position (provisional).** Gas (G) and regional weather (W) each lower the MAE by at least 1%. Market (M) and system (S) add less, because recent prices already contain most of what they say.

### Design

A full two-level factorial design: four factors, each off or on, in all 2⁴ = 16 combinations.

| Factor | On means these series are added | Known until |
|---|---|---|
| **W** regional weather | 8 means: sea wind south and north, land wind west and east, temperature west and east, sun north and south | 96 hours after `τ` |
| **G** gas | 1: the TTF price, last close | about two days before `t0` (the last close) |
| **M** market | 5: German day-ahead price; load forecast NL and Germany; wind power forecast NL and Germany (MW) | about `t0` |
| **S** system | 13: gas, coal and nuclear output NL; gas and coal output Germany; gas output Belgium; nuclear output and availability France; net flow of NL with Belgium, Germany, Denmark and Great Britain; imbalance price | about two days before `t0` |

- **The arm with everything off is `C_all`**, rerun. Every other arm is `C_all` plus its groups. Arms are named by their letters: `WG` has weather and gas.
- **Why all 16.** The model is not trained, so a run costs minutes and a fraction of the design would save nothing that matters.
- **Why a factorial and not one group at a time.** Each factor's effect is averaged over eight pairs of arms that differ in that factor only. It also shows interactions: whether gas helps more, or less, when German weather is there too.
- **The night is the block**, in the design's sense of the word: all 16 arms forecast the same nights, and every effect is computed within a night first.
- **What the design does not give.** The forecasts have no random error of their own, so 16 arms are not 16 times the data. The uncertainty comes from the nights.

**Definitions.** `t0`, `τ`, context (56 days, prices as production reads them), calendar inputs and pooled MAE are EXP-047's. A "block" of 24 forecast hours is called a **day** here, to keep it apart from the design's block.

- **W's means.** Sea wind (80 m) south: Borssele, HollandseKust, IJmuidenVer, NorthSeaBE. North: Gemini, BorkumRiffgrund, HelgolandCluster, HornsRev, DoggerBank. Land wind (10 m) and temperature, west: Arnhem, IJmuiden, Brussels. East: Hamburg, Munich, Esbjerg. Sun north: Rotterdam, Eindhoven, Lelystad, Groningen, Antwerp. South: Munich, Stuttgart. A mean is missing when one of its points is.
- **Only what had arrived.** Every series is read as known at `τ`, from files whose commit in EDH is not later. W has values for the forecast hours. G, M and S are given for the context only, as past-only inputs.
- **Gas** counts from the Dutch date after its close and keeps its value until the next close. An hour takes the last close dated before its own date.
- **Missing values** stay NaN. No night is dropped for one.
- **Left out on purpose.** The flow with Norway (about a quarter of the hours in summer and autumn) and Belgian nuclear output (zero more than half the time, not explained). CO2: stuck on most nights from 2026-03-20 to 2026-12-28. NED's extended forecast: two days of history. City weather for demand, gas storage and gas flows: a next round, if W or G passes.
- **Model.** Chronos-2 at EXP-047's revision and package version, zero-shot. No other group, series or setting is tried under this entry.

### Nights

`t0` 2026-06-06 to 2026-12-08: 186 nights in two periods, **summer** (to 2026-08-24, 80 nights) and **autumn** (106 nights).

- EXP-047 scored 83 nights of autumn, because a day without ENTSO-E price in our file takes up to three nights with it. Here a missing ENTSO-E hour is scored with the SMARD price, which equals ENTSO-E's within 0.01 EUR/MWh on at least 99.6% of the hours in every shared month (EXP-050's addendum). The context is not filled, so the model reads what production read.
- These nights have been read before, by EXP-028, 047, 050 and 051. That is why they serve to choose and not to confirm.

### Method

1. **Harness check.** The arm with everything off reproduces EXP-047's stored `C_all` on its 83 vintages within 0.5 EUR/MWh mean absolute difference, and all 16 arms are finite on five nights. No error is printed. A mismatch stops the run until its cause is written down.
2. **One run** of all 16 arms on the 186 nights.
3. **Main effect** of a factor: the mean MAE of the eight arms that have it, minus that of the eight that don't, as a percentage of the latter. Computed per period and over all nights.
4. **Interaction** of two factors: half the difference between the effect of the first with the second on and with the second off. Six pairs. Three-way and four-way terms are reported as one figure, their largest.
5. **Uncertainty.** Each effect is computed per night first. Its standard error over the nights is the one in `diebold_mariano`, at `hac_lags` 5 and 14. The intervals are reported and decide nothing.

**Selection rule, fixed here.**

- **A factor passes** if its main effect is −1% or lower in summer and in autumn.
- **The candidate** is the arm with exactly the passing factors on.
- **Check for interactions.** If switching off one or more of the candidate's factors gives an arm whose MAE over all nights is lower than the candidate's by more than 1%, the best of those arms becomes the candidate.
- **No factor passes:** no candidate, EXP-053 does not run, and `C_all` stays as it is.
- An arm that has a non-passing factor and still does best is recorded. It is a reason for a new entry, never the candidate here.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **`C_all` has what it needs.** **Signal:** no factor passes.
2. **More inputs, more noise.** **Signal:** `WGMS` has a higher MAE than `C_all`.
3. **The level is not in the fuel.** **Signal:** G's effect on the error of the day means is not below zero.
4. **It depends on the season.** **Signal:** a factor's main effect is −1% or lower in one period and above zero in the other.

**Reported, not gated.** For every arm: MAE and bias per day ahead, per period and for prices above 300 and below 50 EUR/MWh; the error split into day mean and shape; quantile score and raw coverage. Main effects for each of those. All 16 arms are published in the summary, the bad ones too.

**What can be detected.** EXP-051's replay put the smallest gain that 90 nights can show at 5% to 7%. If the variance is the same, 186 nights show 3.5% to 5%. An effect of 1% to 3% can therefore pass the rule by chance. EXP-053 exists for that reason.

**Data.** All in `~/lab/augur/data`, built on 2026-12-30 by `scripts/build_asof_wide.py`; the runner verifies the checksums.

| File | sha256 |
|---|---|
| `training_history_2026-12-12.parquet` (prices) and EXP-047's as-of weather | as in EXP-047 |
| `asof/asof_wide_h96_2026-12-08.parquet` (W) | `a2a4ed70740d9d2cb155098728054bb1ee50e7a28a8523254a9350f7db637ea6` |
| `asof/asof_market_h96_2026-12-08.parquet` (G, M, S) | `3de6f5aac2fa804e2a67f27a0bf14df013b2b85109ffa6903b6807a5037048d4` |
| `smard/nl_day_ahead_2026-12-30.parquet` (scoring) | `5cc3de6a2fcf532b0e470f628553d34fc50399c2f8668931dd4383675725b5be` |

Share of the context hours that have a value, averaged over the nights (counted with period limits that differ by up to three nights from the ones above):

| Series | Spring (EXP-053) | Summer | Autumn |
|---|---|---|---|
| M: German price, load, wind power | 93–99% | 97–100% | 92–95% |
| S: plant output NL, Germany, Belgium | 30–31% | 93% | 86% |
| S: French nuclear | 67% | 75% | 70% |
| S: flows with Belgium, Germany, Denmark, Great Britain | 92% | 93% | 85–86% |
| S: imbalance price | 89% | 63% | 86% |

G has a close on 306 of the 315 nights counted. S ends about two days before `t0`, which costs it 3 to 4 points.

**Outcome.** One candidate, or none. A registry row either way.

**Cost.** 2,976 forecasts on situla's CPU. At EXP-047's speed that is about 25 minutes; more inputs per forecast will make it slower (unmeasured).

---

## EXP-053 — The inputs chosen in EXP-052 lower Chronos-2's price error on nights nobody chose them on

**Drafted 2026-12-30, before EXP-052 was run.** Offline, read once. It runs only if EXP-052 gives a candidate. The dashboard does not change under this entry.

**Why.** EXP-052 picks the best of several options on nights that were read before, so its gain is flattered. This entry tests one arm on nights that played no part in the choice.

**What is known before writing.** On these nights EXP-047 made holiday tables for Chronos-Bolt, `C` and `C_all`, for the holidays from 2026-04-03 to 2026-05-25. Nothing else on them has been scored for a Chronos-2 arm. Chronos-2's weights date from 2025-10-30, before the first night.

**Question.** Does the candidate predict prices better than `C_all` on these nights?

**Position (provisional).** Yes, by less than EXP-052 shows.

**Definitions.** EXP-052's.

- **Nights**: `t0` 2026-01-29 to 2026-06-05, 128 nights. Stored weather starts in December 2025 and the context takes 56 days, so there are no earlier ones. On 101 of them the regional weather is complete for all 72 hours.
- **`X`**: EXP-052's candidate, unchanged. **`C_all`**: the arm with everything off.
- **`X_placebo`**: `X`, with every added series replaced by its own values from 168 hours earlier. The inputs that `C_all` has stay right.
- **The test**: EXP-047's, `diebold_mariano` on each night's mean absolute error, one-sided p < 0.05 at `hac_lags` 5 and 14.

**Alternatives (falsification signals).**

1. **Chosen by luck.** **Signal:** `X`'s pooled MAE is not below `C_all`'s.
2. **Any extra series would do.** **Signal:** `X`'s pooled MAE is not below `X_placebo`'s.
3. **First day only.** **Signal:** `X`'s MAE is below `C_all`'s on the first day and not on at least one of the other two.

**Method.** One run of the three arms, read once.

- **G1.** `X`'s pooled MAE is below `C_all`'s, and the test passes.
- **G2.** For each day ahead, `X`'s MAE is at most 2% above `C_all`'s.
- **If the test fails while the MAE is lower**, the result is inconclusive, not refuted. With 128 nights the smallest gain that shows is about 4% to 6%, on the same assumption as in EXP-052.
- **Reported, not gated.** As in EXP-052, plus Chronos-Bolt on the same nights.

**Limits, known in advance.**

- Spring was calmer and cheaper than autumn: monthly mean prices of 85 to 108 EUR/MWh from January to May, against 153 to 234 from September to November. This entry says little about price spikes.
- If the candidate contains S: plant output is stored from 2026-03-27, so most of these nights have little of it. The result then also gets reported for the nights with at least half of the context filled, and only the live arm can settle S.

**Outcome.**

- **G1 and G2 pass, or inconclusive with G2 passed:** the candidate gets a live arm beside EXP-047's, in a new entry with its own gates against `C_all` and Chronos-Bolt, review and go. Only a live read counts for the dashboard.
- **Alternative 1 or 2 fires, or G2 fails:** no live arm. The factor that led to the candidate is not tried again without a new reason.

**Cost.** 512 forecasts, minutes on situla's CPU.

---

## EXP-055 — Chronos-3-small predicts prices better than Chronos-2 when both get regional weather and market data

**Drafted 2026-12-31, before Chronos-3 was run on these inputs.** Offline, read once. The dashboard and the live arms do not change under this entry.

**Why.** `WM`, which is Chronos-2 with regional weather and market data, is the best model in our records. Chronos-3 was a little better than Chronos-2 on the smaller set of inputs. This entry tests whether the newer model and the larger set of inputs add up.

**What is known before writing.**

1. EXP-053, 128 nights from January to June 2026: `WM` has MAE 17.1 EUR/MWh over three days, `C_all` 19.4. EXP-052, 186 nights from June to December: 26.6 against 31.4. The inputs of `WM` were chosen on those 186 nights.
2. EXP-051's replay, 83 vintages from 2026-08-25 to 2026-12-08: `T_all`, which is Chronos-3 with `C_all`'s inputs, has MAE 37.4 and `C_all` 38.9. That is 4% lower, 5% on days 1 and 2 and 1% on day 3. The test passes at lag 14 and not at lag 5.
3. Chronos-3 has made no forecast for the 208 nights before 2026-08-25, except for harness checks on every fourth night from 2026-06-06 to 2026-08-21, which reported no error against prices.
4. A run on random numbers in the shape of `WM`'s inputs (2026-12-31) gave finite forecasts, also with gaps and with one series fully empty. The series that are known for the past only do change the forecast.
5. The model card gives a training cutoff of 2025-01-15, before the first night.

**Question.** With `WM`'s inputs, does Chronos-3-small predict prices better than Chronos-2?

**Position (provisional).** Yes, by 2% to 6%, and least on the third day.

**Definitions.** `t0`, `τ`, context (56 days), pooled MAE and the test (`diebold_mariano` per night, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. Prices and scoring are EXP-052's.

- **`T_WM` (PRIMARY)**: `amazon/chronos-3-small` at revision `970fce788f2d59b637d65c748afc6e6ee580a14c`, `chronos-forecasting` 3.0.0, with EXP-051's settings and exactly `WM`'s inputs, built by the code of EXP-052.
- **`T_all`**: the same model with `C_all`'s inputs.
- **`WM`** and **`C_all`**: the stored forecasts of EXP-052 and EXP-053.
- **New nights**: `t0` 2026-01-29 to 2026-08-24, 208 nights. The gates use these.
- **Autumn nights**: `t0` 2026-08-25 to 2026-12-08, 106 nights. Chronos-3's lower error there is the reason for this entry, so they are reported apart. They decide only G3.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The newer model adds nothing once the inputs are good.** **Signal:** on the new nights, `T_WM`'s pooled MAE is not below `WM`'s.
2. **Chronos-3 uses the added inputs less well.** **Signal:** on the new nights, the ratio of `T_WM`'s MAE to `T_all`'s is higher than the ratio of `WM`'s to `C_all`'s.
3. **First day only.** **Signal:** on the new nights, `T_WM`'s MAE is below `WM`'s on h1_24 and not on at least one of h25_48 and h49_72.

**Method.**

- **Harness check, before anything is scored.** `T_all` on every fifth autumn night (22) is forecast again and agrees with EXP-051's stored forecasts within 0.01 EUR/MWh. On five nights `T_WM` is finite, and two runs agree within 0.01.
- **One run, read once**: `T_WM` on all 314 nights, `T_all` on the 208 new ones.
- **G1, accuracy.** On the new nights, `T_WM`'s pooled MAE is below `WM`'s, and the test passes.
- **G2, every day.** On the new nights, `T_WM`'s MAE is at most 2% above `WM`'s on each day ahead.
- **G3, high prices.** On the autumn nights, `T_WM`'s pooled MAE is at most 2% above `WM`'s. Prices were highest there, and the new nights say little about such a period.
- **If the test fails while the MAE is lower**, the result is inconclusive, not refuted. The smallest gain that 208 nights show with 80% power is about 3% to 5%, scaled from EXP-051's replay on the assumption that the relative spread is the same. A gain within the Position can therefore stay inconclusive.
- **Reported, not gated.** All four arms, per period, month and day ahead: MAE, bias, quantile score and band coverage per side. Hours above 300 EUR/MWh apart. The new nights without the 17 for which EXP-053's weather table holds a wrong location.

**Limits, known in advance.**

- `WM`'s inputs were chosen with Chronos-2, partly on the 80 summer nights among the new ones. That favours `WM`, so a gain for `T_WM` is not flattered by it.
- All arms use the weather table of 2026-12-12, which has the location error above. The comparison stays fair because both models get the same values.

**Outcome.**

- **G1, G2 and G3 pass, or G1 is inconclusive with G2 and G3 passed:** `T_WM` gets a live arm, in a new entry with its own gates against `WM` and Chronos-Bolt, review and go. Only a live read counts for the dashboard.
- **Alternative 1 fires, or G2 or G3 fails:** no live arm. `WM` stays the best model in our records.
- A live arm needs a time limit within the 90 minutes that `wait_for_edh.sh` reserves, of which 30 seconds are left. Another step's limit then has to be shortened, which the new entry settles.

**Cost.** 554 forecasts with the harness check, about 20 minutes on situla's CPU at EXP-051's speed. No new data and no change to the nightly job.

---

## EXP-054 — Chronos-2 with regional weather and market data predicts prices better than `C_all`, live

**Drafted 2026-12-30, before the arm made any live forecast that counts.** A live arm beside EXP-047's and EXP-051's. The dashboard does not change under this entry, and the other arms, their archives and their reads stay as they are.

**Why.** EXP-052 chose this set of inputs and EXP-053 confirmed it on other nights, both offline. Only a live read counts for the dashboard.

**What is known before writing.**

1. EXP-052, 186 nights from June to December 2026: MAE 26.6 EUR/MWh, `C_all` 31.4. This is the period the inputs were chosen on.
2. EXP-053, 128 nights from January to June 2026: 17.1 against 19.4, and 25.3 for Chronos-Bolt. The gain over `C_all` is 12%, and nearly the same on each of the three days.
3. The gain differs per month, from 4% in August to 23% in October (January, with 3 nights, left out). In every 90-night window of those 314 nights it is 12% to 18%.
4. Above 300 EUR/MWh every arm is far too low, this one by about 100 EUR/MWh in EXP-052 and 170 in EXP-053.
5. The live step was run once on 2026-12-30 as a trial, on that night's inputs. It took 15 seconds and 1.1 GB on sadalsuud. The forecast was not saved, and its error is unknown. For three past nights the step's input tables equal those of EXP-052 and EXP-053 exactly.

**Question.** Does the arm predict prices better than `C_all` and than Chronos-Bolt, live?

**Position (provisional).** Yes to both. Against `C_all` the gain is 8% to 15%.

**Definitions.** `t0`, `τ`, block, context (56 days), pooled MAE and the test (`diebold_mariano` per vintage, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's.

- **`WM` (PRIMARY)**: EXP-052's arm of that name. `amazon/chronos-2` at revision `29ec3766d36d6f73f0696f85560a422f50e8498c`, with `C_all`'s inputs and 13 added series, as known at `τ`:
  - eight regional means of wind, sun and temperature, past and future (`MEANS` in `scripts/exp052_factorial.py`);
  - five market series, past only: the German day-ahead price, and ENTSO-E's forecasts of load and wind power for the Netherlands and Germany (`M_SERIES` there).
- **`B`**, **`C`** and **`C_all`**: the live forecasts of the same night, from EXP-047's archive. **`T_all`**: idem, from EXP-051's.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The offline gain does not hold live.** **Signal:** `WM`'s pooled MAE is not below `C_all`'s.
2. **First day only.** **Signal:** `WM`'s MAE is below `C_all`'s on h1_24 and not on at least one of h25_48 and h49_72.
3. **Sharper but overconfident.** **Signal:** the guardrail fails while G1 passes.

**Method.**

- **A nightly step** after EXP-051's (`ml/shadow/update_wm.py`), with its own time limit and its own alarm. A failure costs only this arm's night. It reads `C_all`'s inputs from that night's `<t0>Z.inputs.enc` and builds the added series with the code of EXP-052. It writes two files per `t0`, once, to `ml/shadow/exp054_live/`: readable forecasts, and the added series encrypted. The step has its own review and the engineer's go.
- **Fixed.** Model revision, package version, inputs and context length do not change. A change is a new arm.
- **Gaps.** A regional mean is empty where one of its points is, and the model then forecasts without it. Such a night counts. A dead feed is reported, not replaced.
- **Vintage.** One unique `t0` that qualifies for EXP-047 Stage 2, with a finite `WM` forecast of 72 hours made before `t0`, from the inputs file `C_all` has. Count: `count_exp054` in `scripts/vintage_counts.py`.
- **Read once**, at the first 90 qualifying vintages. EXP-047's and EXP-051's reads come first, on partly the same nights, and change nothing here. No interim read of price error decides anything.
- **G1, accuracy.** `WM`'s pooled MAE is at least 5% below `B`'s, and the test passes against `B`.
- **G2, every day.** For each block, `WM`'s MAE is at most 2% above `B`'s, and at most 2% above `C_all`'s.
- **G3, the added inputs.** `WM`'s pooled MAE is at least 5% below `C_all`'s, and the test passes against `C_all`. The margin is there because `WM` depends on more feeds.
- **Guardrail for the dashboard.** The CQR band's coverage is at most 0.02 worse than `B`'s on either side, over vintages with at least 3 calibration days in both arms.
- **If a test fails while the MAE is lower**, that question is inconclusive, not refuted. With 90 vintages the gain over `C_all` that shows with 80% power is about 9% to 10%, computed from the 314 offline nights. If the test passes and the gain is under 5%, the arm is better but by too little. In both cases the gate counts as not passed.
- **Reported, not gated.** All arms, `T_all` included, per block and per month: MAE, bias, quantile score, and coverage per side before and after CQR. Hours above 300 EUR/MWh, nights with a gap in a regional mean, and holidays apart.

**Limits, known in advance.** The live read covers winter and early spring, so it says nothing about summer. The gain over `C_all` belongs to weather and market data together; EXP-052 puts most of it on the weather.

**Outcome.**

- G1, G2, G3 and the guardrail pass: `WM` is the candidate for the dashboard, the engineer's call, in a new ADR. If EXP-051 made `T_all` a candidate too, both are described on their shared nights for that decision, without a gate, and Chronos-3 with `WM`'s inputs becomes a new entry.
- G1, G2 and the guardrail pass, G3 fails: a simpler arm stays the candidate, if EXP-047 or EXP-051 made it one. If neither did, `WM` is the candidate, because it beats what the dashboard shows.
- G1, G2 or the guardrail fails: `WM` is no candidate. The arm goes on as a record.

**Cost.** One more nightly step of about 15 seconds, and two small files a night, about 170 kB together.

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

---

## EXP-057 — Knowing which plants are out of service lowers Chronos-3's price error

**Drafted 2027-01-01, before any model was run on these inputs.** Offline, read once. The dashboard and the live arms do not change under this entry.

**Why.** Bidders know which plants are out of service; our models don't. Hours above 300 EUR/MWh are the open problem: the best model is about 100 EUR/MWh too low there (augur#57).

**What is known before writing.**

1. `T_WM` (Chronos-3 with regional weather and market data) has MAE 22.0 EUR/MWh over three days on the 314 nights, `WM` (Chronos-2, same inputs) 22.7. All 314 were read for both (EXP-055), none with outages.
2. Above 300 EUR/MWh, `T_WM` has MAE 111 and is 100 too low on average (723 forecast hours, 81 nights).
3. ENTSO-E gives every version of a report with its publish time. Of the versions published, fewer than 1% are missing from our copy.
4. A Swedish project found no gain from outages on top of weather (`docs/sota-2026-12.md`, point 3).
5. The outage table was looked at without prices: levels per zone, fuel and month, and how far they changed in the four days after `τ`. In the Netherlands 3.7 GW is out on average, and on the forecast days 0.4 GW more turns out to be out than was known.

**Question.** Does capacity out of service, as known the evening before, lower the price error of our best model?

**Position (provisional).** Yes, by 1% to 4%, and most above 300 EUR/MWh.

**Definitions.** `t0`, `τ`, context (56 days), pooled MAE and the test (`diebold_mariano` per night, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. Prices and scoring are EXP-052's, model settings EXP-055's.

- **`O`**: three series, in MW per hour, past and future: capacity out of service at lignite, coal, gas, oil and nuclear plants in the Netherlands, in Belgium and in Germany with Luxembourg. One total per zone, built by `scripts/build_asof_outages.py`. Known means published by 19:30 Dutch time on the evening of `τ`, when energyDataHub collects. Past hours use the same knowledge.
- **`T_WMO` (PRIMARY)**: `T_WM` with `O` added.
- **`T_WMO_placebo`**: `T_WM` with the `O` of another night: the one 157 nights further on, starting again at the beginning after the last. Hours keep their distance to `t0`.
- **`WMO`**: `WM` with `O` added.
- **`T_WM`** and **`WM`**: the stored forecasts of EXP-052, EXP-053 and EXP-055.
- **Nights**: `t0` 2026-01-29 to 2026-12-08, 314.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The price history already says it.** **Signal:** `T_WMO`'s pooled MAE is not below `T_WM`'s.
2. **Any extra series would do.** **Signal:** `T_WMO`'s pooled MAE is not below `T_WMO_placebo`'s.
3. **It doesn't help where it should.** **Signal:** in hours above 300 EUR/MWh, `T_WMO`'s MAE is not below `T_WM`'s.
4. **Only Chronos-3 can use it.** **Signal:** `WMO`'s pooled MAE is not below `WM`'s while `T_WMO`'s is below `T_WM`'s.

**Method.**

- **Harness check, before anything is scored.** On every fifteenth night (21), `T_WM` and `WM` are forecast again and agree with the stored forecasts within 0.01 EUR/MWh. On five nights the three new arms are finite, and two runs of `T_WMO` agree within 0.01. If the check fails, nothing is scored until the cause is fixed, and the Method stays as it is.
- **One run, read once**: the three new arms on all 314 nights.
- **G1, accuracy.** `T_WMO`'s pooled MAE is below `T_WM`'s, and the test passes.
- **G2, every day.** `T_WMO`'s MAE is at most 2% above `T_WM`'s on each day ahead.
- **G3, the content.** `T_WMO`'s pooled MAE is below `T_WMO_placebo`'s, and the test passes. A wrong outage series can do harm, so passing G3 does not show a gain over `T_WM`; that is G1's task.
- **If the test of G1 fails while the MAE is lower**, the result is inconclusive, not refuted. G3 has no such middle way: failing it stops the arm, also when too few nights are the cause. The smallest gain that 314 nights show with 80% power is about 3.3%, if the spread is that of `T_WM` against `WM`. Much of the Position lies below that.
- **Reported, not gated.** All five arms, per month and day ahead: MAE, bias, quantile score and band coverage per side. Hours above 300 EUR/MWh apart. The 208 nights before 2026-08-25 and the 106 after apart. The placebo against `T_WM`.

**Limits, known in advance.**

- Not new nights: the other inputs were chosen partly on these. `T_WMO` and `T_WM` share those inputs, so the choice favours neither.
- Reports are required from 100 MW per unit, so smaller plants are missing. French, British and Nordic plants are left out.
- About 1.3 GW of the Belgian total never changes: Doel 2, which is closed, and a plant at Seraing still being built.
- Gas and nuclear plants count the same per MW, though they move the price differently. Splitting by fuel would be a new entry.
- Spikes come from a few weeks, so alternative 3 rests on few independent cases.

**Outcome.**

- **G1, G2 and G3 pass, or G1 is inconclusive with a gain of at least 1% and G2 and G3 passed:** `O` gets a live arm once energyDataHub collects outages (energydatahub#112), in a new entry with its own gates, review and go.
- **Every other result:** no live arm. Another form of the outage data needs a new reason.
- **Alternatives 3 and 4 decide nothing**, because price error over all hours is the criterion. If 3 fires, outages are not the answer to the hours above 300 EUR/MWh, and augur#57 says so.

**Cost.** About 1,000 forecasts with the harness check: 20 to 25 minutes on situla's CPU for Chronos-3 at EXP-051's speed, a few for Chronos-2. No new data and no change to the nightly job.
