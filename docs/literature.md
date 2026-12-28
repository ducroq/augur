# Literature index

Topic-indexed bibliography for Augur. Update when a research pass produces
citations that future work will likely revisit. Keep entries terse — one
line per source with author + year + topic. Deep-dive reviews go in their
own file under `docs/` and are linked here.

## How to use

- **Before starting a literature-driven task**, check this file first; an
  existing deep-dive may already cover the question.
- **After a research pass**, add any new key citations and link the deep-
  dive file if one was written.
- Don't paste the deep-dive content here — keep this an index. The point
  is fast lookup, not narrative.

---

## Topic deep-dives

- [State of the art, December 2026](sota-2026-12.md) (2026-12-28)
  — Chronos-3, last year's prices, drivers, ensembles; proposed order of experiments. Claims with
    their check status, and the three full reports: `archive/sota-2026-12/`.
- [Multi-day EPF state of the art: fundamentals, decisions, FMs with covariates](epf-sota-review-2026-12.md) (2026-12-12)
  — three passes, mostly abstracts; inputs must be as at the cut-off; keep the shape, adjust the level;
    Chronos-2 is the licensable covariate FM; TabPFN-3 and TimesFM 3.0 non-commercial. Candidate experiments 0a-4.
- [Foundation models for EPF — Lipiecki & Weron 2026](archive/foundation-models-epf-literature-review.md) (2026-10-29)
  — tabular FM (TabPFN) with covariates beats TS FMs and EPF benchmarks
    day-ahead; accuracy ≠ trading profit; input to EXP-040 and EXP-028a review.
- [Metric redesign for probabilistic EPF with negative prices](metric-redesign-literature-review.md) (2026-05-29)
  — input to EXP-012; covers CRPS/pinball/twCRPS, Diebold-Mariano,
    forecaster's dilemma, what to drop from M4 criterion (a).

---

## Citations by topic

### Probabilistic electricity-price forecasting (EPF)

- Nowotarski & Weron (2018). "Recent advances in electricity price
  forecasting: A review of probabilistic forecasting." *Renewable and
  Sustainable Energy Reviews* 81: 1548-1568. — canonical EPF probabilistic-
  review reference.
- Lago, Marcjasz, De Schutter & Weron (2021). "Forecasting day-ahead
  electricity prices: A review of state-of-the-art algorithms, best
  practices and an open-access benchmark." *Applied Energy* 293: 116983. —
  modern best-practice paper; introduces the `epftoolbox` reference impl.
- Maciejowska, Uniejewski, Weron (2022). "Forecasting Electricity Prices."
  arXiv:2204.11735. — review with focus on negative-price regimes.
- Marcjasz, Narajewski, Weron & Ziel (2023). "Distributional neural networks
  for electricity price forecasting." arXiv:2207.02832. — DDNN for EPF,
  evaluation methodology for negative-price markets.
- Uniejewski & Weron (2021). "Regularized quantile regression averaging."
  *Energy Economics*. — LQRA; quantile averaging for EPF.

- Uniejewski (2025), arXiv:2511.13603 — transforms and training length. Serafin & Nitka (2025),
  arXiv:2510.15011 — window averaging, similar training days. Chomon & Ziel (2026), arXiv:2606.07014 —
  neighbours' residual load. All: `archive/sota-2026-12/claims.md`.

### Similar-day and analog methods

- Beran, Vogler & Weber (2021), HEMF WP 02/2021 — fundamental + autoregressive hybrid, DE D+1..D+7; the
  fundamental model alone swings too little. Alfalah (2026), arXiv:2610.25389 — wrong weather-run choice
  shifts apparent accuracy -9% to +24%. Deep-dive: `epf-sota-review-2026-12.md`.

Added 2026-11-16 for EXP-043 and EXP-044. **Read from search snippets and
secondary citations only; none of these was read in full.** Verify before
citing outside the repo.

- Nogales, Contreras, Conejo & Espínola (2002), IEEE Trans. Power Systems;
  Conejo et al. (2005), Int. J. Forecasting. — cited (arXiv:1805.06649) as the
  origin of the naive similar-day benchmark: Monday, Saturday and Sunday copy
  the same hour a week earlier, other days copy yesterday. Reported there:
  poorly calibrated models often fail to beat it.
- Lago, Marcjasz, De Schutter & Weron (2021), above. — the same naive rule as a
  mandatory benchmark.
- Mandal, Srivastava & Park, IEEE Trans. Industry Applications. "An effort to
  optimize similar days parameters for ANN-based electricity price
  forecasting." — sweeps the lookback (15–60 days) and the number of similar
  days (5 or 10).
- "Short-term electricity price forecasting based on similar day-based neural
  network." *Energies* 13(17), 4408 (2020). — neighbours by Euclidean,
  Manhattan, cosine or Pearson distance on price and load; reference day is the
  day before the forecast day.
- Gab-SSDS, *Frontiers in Energy Research* (2022). — load forecasting; a
  genetic algorithm weights the similarity factors (weather, calendar, price).

### Foundation models for EPF

- EnergyBench (2026). arXiv:2611.07784. — ten FMs live 32 days, six zones incl. NL, next day; covariates
  cut price error 15-34%. Pan & Ezzat (2026), arXiv:2607.02623 — Chronos-2 + covariates, median ensemble
  with CING-LEAR. FETS (2026), arXiv:2604.22328 — per-series Chronos-2 fine-tuning hurts. Deep-dive:
  `epf-sota-review-2026-12.md`.

Deep-dive: [`docs/archive/foundation-models-epf-literature-review.md`](archive/foundation-models-epf-literature-review.md).

- Lipiecki & Weron (2026). "Foundation models for electricity price
  forecasting and battery arbitrage: Can they replace market-specific
  forecasting models?" arXiv:2609.00089. — nine zero-shot FMs vs LEAR+CP and
  DDNN-JSU, DE/PL/ES 2021–2025, **day-ahead only**. Only TabPFN beats the
  benchmarks everywhere; synthetic-only pretraining (TabPFN, Chronos-2-synth)
  costs nothing measurable and rules out contamination; the most accurate model loses to
  DDNN-JSU under risk-averse battery trading.
- Hornek, Sartipi, Tchappi & Fridgen (2025). "Benchmarking pre-trained time
  series models for electricity price forecasting." EEM 2025. — six TS FMs
  incl. Chronos-Bolt on five markets **incl. NL**, 2024; none beats MSTL significantly.
- Grinsztajn et al. (2026). "TabPFN-3: technical report." arXiv:2605.13986;
  Hollmann et al. (2025), *Nature* 637: 319–326 (TabPFN-2). — tabular
  in-context learners, synthetic prior.
- Hirsch & Ziel (2026). arXiv:2604.19580. — battery trading strategies as the
  economic evaluation of probabilistic EPF.

### Proper scoring rules and metric theory

- Maciejowska, Lipiecki & Uniejewski (2026), arXiv:2511.13616 — MAE/RMSE weakly linked to battery income;
  dispersion and association track it. Elmachtoub & Grigas (2022), SPO+. Deep-dive:
  `epf-sota-review-2026-12.md`.

- Gneiting & Raftery (2007). "Strictly proper scoring rules, prediction,
  and estimation." *JASA* 102: 359-378. — CRPS, interval score, the
  CRPS=MAE degeneracy for point forecasts (§4.2, §6.2).
- Gneiting & Ranjan (2011). "Comparing density forecasts using threshold-
  and quantile-weighted scoring rules." *JBES* 29: 411-422. — twCRPS;
  the canonical tool for slice-evaluation without forecaster's-dilemma trap.
- Gneiting (2011). "Making and evaluating point forecasts." *JASA* 106:
  746-762. — pinball as the elicitable scoring rule for individual
  quantiles.
- Lerch, Thorarinsdottir, Ravazzolo & Gneiting (2017). "Forecaster's
  dilemma: Extreme events and forecast evaluation." *Statistical Science*
  32: 106-127. — the trap that bit M4 criterion (a); why
  conditional-on-extreme-y scoring is not proper.

### Statistical significance for forecast comparison

- Diebold & Mariano (1995). "Comparing predictive accuracy." *JBES* 13:
  253-263. — paired loss-difference test; the field default.
- Diebold (2015). "Comparing predictive accuracy, twenty years later."
  *JBES*. — robustness commentary; clarifies what DM does and does not
  test.
- Giacomini & White (2006). "Tests of conditional predictive ability."
  *Econometrica* 74: 1545-1578. — generalisation for rolling-retraining
  setups; recommended over plain DM when model state changes.

### Conformal prediction / calibration

- Romano, Patterson & Candès (2019). "Conformalized quantile regression."
  NeurIPS. — CQR, the basis of Augur's split-conformal band correction
  (`ml/shadow/conformal.py`).
- Gibbs & Candès (2021). "Adaptive conformal inference under distribution
  shift." NeurIPS. — ACI; principled replacement for static-window CQR
  when single-day regime shifts break coverage. Candidate for any
  next-bet shadow.

### LightGBM and quantile regression

- Chung et al. (2021). "Beyond Pinball Loss: Quantile Methods for
  Calibrated Uncertainty Quantification." OpenReview. — known caveat
  that minimising aggregate pinball at training can leave individual
  quantiles miscalibrated.

### GEFCom competitions (benchmarks)

- Hong et al. (2016). "Probabilistic energy forecasting: Global Energy
  Forecasting Competition 2014 and beyond." *International Journal of
  Forecasting* 32: 896-913. — GEFCom2014; 99-quantile pinball-based
  evaluation; benchmark of probabilistic EPF.
