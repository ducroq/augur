# Claims from the December 2026 survey

The claims our plans rest on, for `docs/sota-2026-12.md`. Before a paper or an experiment entry cites one, open the source and update its row. A paper gets a full registry of its own (template in agent-ready-papers).

**Read** is what the research agent says it read: `text` (relevant sections), `part`, `abstract`, `page` (through a summariser), `computed` (the agent's own calculation on published or public data). **Status**: `[ ]` not checked by us, `[x]` checked, `[!]` wrong or disputed. DA = day-ahead.

| ID | Claim | Source | Scope | Read | Status |
|---|---|---|---|---|---|
| L1 | Chronos-3 takes past and future covariates, 32,768 steps, Apache-2.0 | [model card](https://huggingface.co/amazon/chronos-3-base) | n/a | text | [ ] |
| L2 | Chronos-3-small has 13% lower MAE than Chronos-2, both with covariates (-30 to +7) | [EnergyBench data](https://energybench.live/data/summary.json) | NL, DA, 20 days from 2026-12-07 | computed | [ ] |
| L3 | Chronos-2's gain from covariates was -35%, -21% and +2% in October, November and December | same | NL, DA, 83 days | computed | [ ] |
| L4 | A median of five covariate models and LightGBM beats Chronos-2 by 7% (-13 to 0) | same | NL, DA, 2026-10-16 to 12-27 | computed | [ ] |
| L5 | Chronos-2 with covariates: MAE 12.43; LEAR 13.74; DNN 14.39 | [arXiv:2605.17045](https://arxiv.org/abs/2605.17045) | BE 2024, DA | text | [ ] |
| L6 | Neural model with asinh: MAE 15.94 on 56 days of training, 13.83 on 364 | [arXiv:2511.13603](https://arxiv.org/abs/2511.13603) | DE, DA, to 2024 | text | [ ] |
| L7 | Averaging short and two-year windows cuts RMSE 5-18% against 728 days alone | [arXiv:2510.15011](https://arxiv.org/abs/2510.15011) | DE, DA, 2021-24 | text | [ ] |
| L8 | Chronos-2's error levels off near 2,000 steps of context | [arXiv:2604.22328](https://arxiv.org/abs/2604.22328) | energy series incl. DE market data, 15 min | text | [ ] |
| L9 | Own wind and solar MW forecasts plus German residual load cut MAE 4.6 / 6.9 / 5.5% on days 1 / 2 / 3 | [SE3 project](https://github.com/antEVgre/Elprisprognos/blob/HEAD/docs/experiments.md) | SE3, 2025-12 to 2026-12; not peer-reviewed, test year reused | text | [ ] |
| L10 | Neighbours' residual load cuts Dutch RMSE by about 13% against a local OLS model | [arXiv:2606.07014](https://arxiv.org/abs/2606.07014) | NL, DA, 2023-10 to 2025-09 | part | [ ] Our notes cite 3.1% MAE: reconcile |
| L11 | Weather cuts LightGBM's MAE from 20.01 to 17.95 | [Czech project](https://github.com/Zednicek-Adam/cz-electricity-price-forecast/issues/94) | CZ, DA, 2025 to 2026-10 | page | [ ] |
| L12 | Adding weather cuts LightGBM's MAE from 29.96 to 19.19 | [German project](https://github.com/james-roshan/german-power-price-forecast) | DE, DA; its author says a fix requires recomputing | page | [ ] Don't cite |
| L13 | Averaging LEAR and LightGBM: about -4% (SE3, CZ), +4% (BE) against the better member | L9, L11, [DE/BE project](https://github.com/ozeripek84/Power-Price-Forecast-ML) | DA | text, page | [ ] |
| L14 | NED forecasts reach 7-8 days ahead, load included, and older versions aren't kept | NED API, measured by the EDH session 2026-12-28 | NL, morning call | n/a | [x] |
| L15 | Last year's price as forecast is 17% worse than the day-type rule at Christmas, 84% on other holidays | agent's check on public NL prices | NL, 2017-26, one day ahead; no significance test, script not kept | computed | [ ] Redo before use |
| L16 | Half of last year's holiday deviation: 13% better at Christmas, 8% worse on other holidays | same | same | computed | [ ] Redo before use |
| L17 | Chronos-2's weights date from 2025-10-30 | [repository](https://huggingface.co/amazon/chronos-2/tree/main) | n/a | text | [x] Same as our EXP-047 finding |
