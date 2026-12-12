# State of the art for multi-day EPF: fundamentals, decisions, foundation models (2026-12-12)

**Purpose**: three literature passes run on 2026-12-12, one per question, to pick the next experiments after
the profile rule (ADR-009) became the bar. The questions: which fundamental drivers carry skill at D+2..D+4;
what forecasting for ranking (cheap hours) asks beyond accuracy; which time-series foundation models (FMs)
take covariates, under which licence. Index lines are in `docs/literature.md`.

**Read depth.** Each citation says how far it was read: *full* (full text), *abstract*, *page* (a fetched
page read through a summariser) or *snippet* (search-result text only). Most are abstract or snippet. Verify a
number in the source before quoting it outside the repo.

**One-line verdict**: forecast inputs are where the published gains are, on the condition that each input is
the version that existed at the forecast's cut-off; and the gains come from structures that keep a good daily
shape and adjust its level, or from an FM that takes covariates natively.

---

## 1. Fundamental drivers at D+2..D+4

- **Beran, Vogler & Weber, HEMF WP 02/2021** (*full*). DE 2016, D+1..D+7, information as at the cut-off. A
  parsimonious fundamental model alone is worst at every horizon: its forecasts swing too little, worse with
  horizon. The best is a hybrid that feeds the fundamental price into an autoregressive model, at least 10%
  lower MAE than the autoregressive model alone at every horizon, most at D+4 and D+5. Residual load helps
  the best model only at D+1..D+3; the authors note fundamental forecasts beyond D+1 are hardly public.
- **Week-ahead Spain**, MDPI 8(4):61 (*page*, first half). Weather forecasts as inputs: CatBoost MAE 22.93 to
  19.53 EUR/MWh; climatology gives nothing. The gain is about 0.3 EUR/MWh at day 1 and 4.4 at day 7. Its
  feature ranking uses realised values, an upper bound.
- **Uniejewski & Ziel, arXiv 2501.06180** (*abstract*). DE 2015-2023, D+1: quantiles of the load, wind and
  solar forecasts as inputs cut RMSE by up to 13% against their point forecasts.
- **Maciejowska, Nitka & Weron, Energy Economics 99 (2021)** (*abstract*). TSO load and renewable forecasts are
  biased; regressing the bias out improves DE price forecasts.
- **arXiv 2306.14186**, structural statistical EPF (*abstract*). Load, renewables and exchange forecasts pushed
  through estimated supply curves; gains mostly at day 1.
- **Van der Heijden, Lago et al., Applied Energy 2021** (*snippet*). European neighbour features improve the
  best Dutch day-ahead MAE by 3.1%; too many overfit.
- **Alfalah, arXiv 2610.25389** (*abstract*). GB 2022-2026. Choosing "the latest weather run before the gate"
  often picks a run not yet published then; the apparent accuracy gain from that error ranges from -9% to +24%.
- **Chęć, Uniejewski & Weron, arXiv 2503.02518** (*abstract*). Forecasting the long-term seasonal component
  separately cuts RMSE 3-15% against copying the last 24 values (D+1, DE and ES).

## 2. Forecasting for a decision (rank the cheap hours)

- **Maciejowska, Lipiecki & Uniejewski, arXiv 2511.13616; Energy Conversion and Management 356 (2026)**
  (*abstract*). 192 DE day-ahead forecasts: RMSE and MAE correlate only weakly with battery income; measures of
  intraday dispersion and association with the realised pattern track it better.
- **Hirsch & Ziel, arXiv 2604.19580** (*abstract*). Quantile trading rules do not reward honest probabilistic
  forecasts; they propose a stochastic programme on the full distribution. A search summary mentions top-k and
  bottom-k rank scores, close to our k3/k6 regret; unconfirmed in the abstract.
- **Serafin & Uniejewski, arXiv 2411.17743** (*snippet*). Selecting models by quantile coverage in the hours a
  strategy trades gave the highest profit per trade.
- **Decision-focused learning for prices**: Sang et al., arXiv 2305.00362 (*abstract*), training through the
  arbitrage problem with a regret surrogate beats error-only training; Smets et al. 2025, Dupont et al.,
  Tschora et al. DSAA 2023, arXiv 2509.05772 (*snippets*). Small studies, linear models, overfitting reported.
- **SPO+**, Elmachtoub & Grigas, Management Science 68(1) 2022 (*abstract*). A convex surrogate for decision
  regret when the objective is linear in predicted costs, which choosing k hours is. Gains most under
  misspecification. No price application found.
- **Differentiable top-k**: Berthet et al. NeurIPS 2020 (perturbed optimizers); arXiv 2503.05622
  (decision-aware spatiotemporal forecasting, a top-K term in the loss) (*snippets*).
- **Shape losses**: DILATE, arXiv 1909.09020 (*abstract*). Deep-learning only.
- **Consumers**: a simulation of 448 German households (*snippet*, citation not pinned): dynamic tariffs gain
  about 12.7% over fixed; perfect foresight adds about 6% over a previous-day or previous-week rule.

## 3. Foundation models with covariates

| Model | Covariates | Licence | Contamination for EPF |
|---|---|---|---|
| Chronos-2 (120M, Oct 2025) | native past and known-future, group attention | Apache-2.0 | no ENTSO-E price data listed in training (*page*) |
| TimesFM 2.5 | ridge "XReg" add-on | Apache-2.0 | undisclosed |
| TimesFM 3.0 (Aug 2026) | native | **non-commercial, non-production** | undisclosed |
| TiRex-2 (Jul 2026) | native past and future | code Apache-2.0, weights gated (unread) | unchecked |
| TabPFN-TS 1.3 / TabPFN-3 | known-future only; past covariates dropped | **TabPFN-3/3.5 weights non-commercial, outputs included** (*snippet*) | synthetic-only pretraining |
| Moirai-2 | none on the card | CC-BY-NC-4.0 | GIFT-Eval pretrain and internal data |
| Toto 2.0 | none found | Apache-2.0 | excludes public series (per FETS) |

- **EnergyBench, arXiv 2611.07784** (*full*). Ten FMs live for 32 issue days from 2026-10-02, six zones
  including NL, next day only, inputs frozen at the gate. Covariates cut price error 15-34% (Chronos-2 -34%);
  Chronos-2 with covariates reaches Rel. MAE 0.228 against 0.262 for a daily-retrained LightGBM (both relative
  to weekly-naive). Median ensembles of covariate models rank first, over 14 days. TimesFM 2.5's ridge route is
  the weakest covariate path.
- **Pan & Ezzat, arXiv 2607.02623 v2** (*page*). US market, 2025: Chronos-2 MAE 4.105 with covariates, 4.698
  without, CING-LEAR 4.202; the median of Chronos-2 and CING-LEAR 3.922.
- **FETS, arXiv 2604.22328** (*full*). Per-series fine-tuning of Chronos-2 helped 16 of 54 series and worsened
  the aggregate (NRMSE 0.472 to 0.599); DE load 90% coverage fell from 0.94 to 0.27. Zero-shot Chronos-2 with
  covariates beat XGBoost and random forest.
- **Lettner et al., arXiv 2604.14739** (*abstract*, results skimmed). DE-LU: a tuned NHITS with quantile
  averaging was the only model that gained from load, generation and flows; Moirai lost. Single seed.

## 4. What this means for Augur

- **Our "features do not help" rests on data that could not test it.** `ml/data/consolidate.py` keeps the
  latest forecast per hour, so backtests see fresher covariates than the nightly job (EXP-028a Alternative 4
  measured the inflation at 1.84), and the forecast columns end about 26 hours past the snapshot, short of the
  25-72h blocks. EnergyBench and Alfalah both make the information set at the cut-off the precondition.
- **Amplitude is the shared failure.** Beran's fundamental model and our LightGBM both swing too little; the
  profile rule keeps the swing. The structures that work keep a shape and adjust the level.
- **Licences close two candidates for production**: TabPFN-3 (this settles EXP-040's licence check:
  research use only) and TimesFM 3.0. Chronos-2 is Apache-2.0.
- **Fine-tuning stays closed** (EXP-027, FETS agree).

## 5. Candidate experiments, in order

Each needs a pre-committed Method in `docs/experiment-backlog.md` before its data is read (ADR-007). Items 2
and 3 overlap the parked EXP-043/044 (`docs/archive/experiment-backlog-parked.md`).

0a. **An as-of covariate table**: one row per (issue time, target hour), each covariate as the EDH snapshot
    held it at the issue time, plus the horizon each forecast reaches. Data work; prerequisite for 2-4.
0b. **Metric audit**: on the existing logs, do dispersion and rank-association measures predict k6 regret
    better than MAE? A cheap nightly proxy if they do.
1.  **Amplitude diagnostic**: rescale LightGBM's p50 per block to the profile's within-block spread and rank on
    that. Says whether LightGBM holds rank information its flattening hides. Existing logs only.
2.  **Profile plus a residual-load term** (Beran-style hybrid, ridge, per horizon group): the profile keeps the
    shape, the term moves the level on unusual wind or solar days.
3.  **Chronos-2 with as-of covariates**, zero-shot, live shadow, bands from CQR or the profile's own errors; a
    context sweep (28, 90, 365 days).
4.  **Median ensemble** of the profile, Chronos-Bolt, Chronos-2 and LightGBM, members fixed in advance.

Later, on thinner evidence: hour choice from residual scenarios (probability of being among the k cheapest);
an SPO+ stacker over the existing forecasters; TabPFN-TS offline as a research-only ceiling.
