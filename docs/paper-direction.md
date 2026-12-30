# Direction: experiments that could carry a paper

**Decided 2026-12-27 (engineer):** nothing is published now. Experiments are set up so that a paper is possible in six to twelve months. This page is a plan, not a norm. Pre-committed Methods win over it.

## The question

Do weather and calendar inputs make a pretrained forecasting model better at Dutch electricity prices one to three days ahead, when it runs live and sees only what was known that night?

**Aim (engineer, 2026-12-30):** publish our best method, compared with the state of the art. How "best" is chosen is decided in March 2027, before the first live read. The options: pick it on the first 90 live nights and test it on the next 90, or name the method beforehand. The comparison is with Chronos-2 with ordinary weather inputs (`C_all`), Chronos-3 and LEAR; Chronos-Bolt sees prices only and is too easy a bar.

## What exists already

`docs/epf-sota-review-2026-12.md` holds the sources. The closest is EnergyBench (arXiv 2611.07784): ten pretrained models, live for 32 issue days, six zones including the Netherlands, next day only. It already reports that covariates cut Chronos-2's price error by 34%. A paper that repeats that adds little. The points below are partly covered elsewhere: Alfalah (arXiv 2610.25389) on when weather runs become available, and Beran, Vogler and Weber (2021) on horizons of several days. The possible addition is a long live Dutch record that combines them:

- horizons of two and three days, where our models are weakest;
- six months or more of live forecasts, across seasons and price regimes;
- public holidays, reported apart;
- the gap between a backtest on overwritten weather forecasts and one on forecasts as known at the time.

Before any claim of novelty, repeat the literature search.

## What to keep in order from now on

What can go wrong with the record, scored, with open actions: `docs/paper-logging-fmea.md`.

| Need | State |
|---|---|
| Every forecast stored before its prices are known | Done: nightly commits hold the forecast files |
| Forecasts of all arms kept for good | Done from 2026-12-29: `ml/shadow/exp047_live/`, with inputs and benchmarks. Older ones are rebuilt from git |
| Fixed model versions; a change starts a new arm | Chronos-Bolt is pinned. The rule applies to every new arm |
| A standard published baseline (LEAR, from Lago et al. 2021) | Built and replayed 2026-12-30 (EXP-050), not live yet |
| Pass conditions fixed in advance, failures kept | Done: backlog pins and `experiments/registry.jsonl` |
| Error relative to a weekly-naive forecast, next to MAE | Not logged live |
| Permission to share the price and weather data | Prices checked 2026-12-28: not cleared for free re-use, forecasts look fine (ADR-011, Price terms). Weather not checked |

## Order

1. EXP-047: Chronos-2 with weather and calendar, offline, then live every night.
2. EXP-050: LEAR as a live baseline.
3. A scoreboard on the dashboard: price error per model for day 1, 2 and 3.
4. Review around 2027-06-27: enough live nights and holidays (Easter, King's Day, Ascension, Whitsun) to decide on a paper.
