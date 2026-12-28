# Research report 2026-12-28: drivers-and-ensembles

Unedited report of a Claude research agent. Its claims are not checked by us; the summary is `docs/sota-2026-12.md`.

**Short answer:** the best-supported gain outside foundation models is wind, solar and residual load in MW for the Netherlands *and Germany*, trained on one to two years. Gas, outages and flow-based data show no gain. Averaging gives about 4% at best and can hurt. Multi-day evidence is thin: the best source is a self-published Swedish project.

"Read" means I read the text or README; "page" means a fetched page read through a summariser.

## Findings, by usefulness

1. **Residual load helps on days 1-3.** [SE3 project](https://github.com/antEVgre/Elprisprognos/blob/HEAD/docs/experiments.md) (Sweden, test Dec 2025-Dec 2026, read; not peer-reviewed, test year reused about 15 times).
   - Its own wind/solar MW forecasts plus German residual load cut the MAE of a LEAR+LightGBM mean by 4.6% / 6.9% / 5.5% on days 1/2/3. That model already had weather.
   - MAE by day: 17.4 / 22.4 / 24.9.

2. **Weather does help LightGBM elsewhere**, which qualifies our "closed" finding.
   - [Czech](https://github.com/Zednicek-Adam/cz-electricity-price-forecast/issues/94) (2025-Oct 2026, day-ahead, 72 h-old weather, page): 20.01 to 17.95.
   - [Germany](https://github.com/james-roshan/german-power-price-forecast) (Sep 2025-Sep 2026, day-ahead, 48 h-old weather, page): 29.96 to 19.19; the author says a clock-change fix requires recomputing.
   - *Inference:* our 56-day window and single-point weather may explain our null result. `consolidate.py` takes only the first NL location for wind and solar.

3. **Neighbours matter more for NL than our notes say.** [Chomon & Ziel](https://arxiv.org/abs/2606.07014) (June 2026, day-ahead, test Oct 2023-Sep 2025, read in part): neighbours' residual load cuts Dutch RMSE by about 13% against a local OLS model. Our notes cite 3.1% MAE.
   - *Inference:* this is optimistic for us, because it uses operators' day-ahead forecasts.

4. **LEAR needs a long window and a transform.**
   - SE3: 56 days gives MAE 23.0, 728 days 18.5; averaging windows was worse.
   - [Uniejewski](https://arxiv.org/abs/2511.13603) (DE/ES/FR, 2015-2024, day-ahead, abstract): variance-stabilising transforms cut LEAR errors by up to 14.6%.
   - [El Mahtout & Ziel](https://arxiv.org/abs/2601.02856) (DE/ES, day-ahead, read in part): a linear+neural hybrid with online averaging has 14-17% lower MAE than the benchmarks.

5. **Averaging is not a safe win.**
   - LEAR+LightGBM against the better member: SE3 and Czech about -4%.
   - [DE/BE project](https://github.com/ozeripek84/Power-Price-Forecast-ML) (Nov 2025-Nov 2026, day-ahead, read): Germany -3%, Belgium +4%. Adding trees to Chronos-3 worsened it (13.41 to 13.77).
   - Probabilistic: [GB study](https://arxiv.org/abs/2611.03661) (2026, day-ahead, abstract and excerpts): quantile regression averaging cut CRPS 19.8% against LEAR-QRA. Conformal correction fixed overall coverage, not spike coverage.

6. **15-minute products:** [confirmed](https://energy.ec.europa.eu/news/eu-electricity-trading-day-ahead-markets-becomes-more-dynamic-2025-10-01_en) for delivery from 1 October 2025 (snippet). [Dutch thesis](https://zenodo.org/records/24418103) (139 days, Dec 2025-Apr 2026, read in part): repeating hourly forecasts over quarters costs 0.7-0.9 EUR/MWh. *Inference:* hourly models stay valid for hourly means.

7. **No gain (SE3, day-ahead):** gas (p=0.40), nuclear outages (p=0.37), transmission outages (p=0.86), flow-based limits. *Inference:* gas may matter more in NL. [Ghelasi & Ziel](https://arxiv.org/abs/2406.00326) (DE, 2024, read in part) find fuels important up to 30 days.

8. **Negative prices:** in the DE/BE project, a three-model mean was best in those hours (19.5 against 21.0). I found no proven dedicated method.

## Free forecast at about 23:00 UTC?

| Input | Available |
|---|---|
| Weather, NL and DE | Yes. My API probe found Open-Meteo's archived runs filled for April 2024, not wind in February. Free tier is non-commercial |
| NL wind, solar, load | [NED](https://ned.nl/datacatalogus) lists a 7-day horizon. Our collector asks only up to tomorrow, so R1's "no forward hours" is probably our own limit. Past vintages unverified |
| Belgian wind, load | Yes, Elia; my query returned values six days out |
| German wind/solar | Build from weather. Operators' forecasts are due by 18:00 the day before delivery, too late for us |
| Neighbour prices | Only as far as our own known prices |
| Planned outages | Yes, ENTSO-E |
| Gas | Last close only; CO2 and coal not verified |
| Flow-based | No; published the morning before delivery (seen for the Nordics, assumed for Core) |

## Experiments

1. **EXP-050, extended:** LEAR and LightGBM, one model per day ahead, 1-2 years, asinh. Arms: prices; plus weather; plus NL/DE residual load.
   - *Expected:* about 10% from weather, then 5-7%.
   - *Data:* Open-Meteo archive, ENTSO-E generation and prices.
   - *Risk:* only 2.7 years of archived weather. It may still lose to Chronos-2.
2. **Residual load in Chronos-2**, replacing point weather.
   - *Expected:* 3-7%, my extrapolation.
   - *Data:* as above; widen the NED request now, since vintages may not be recoverable.
   - *Risk:* weather already carries most of it.
3. **EXP-048:** fixed equal-weight mean of Chronos-2 with weather and the best model from 1, against Chronos-2 alone.
   - *Expected:* 0-4%.
   - *Data:* stored forecasts from both.
   - *Risk:* a weaker member dilutes the stronger; recalibrate the band afterwards.

**Not found:** a peer-reviewed 2025-26 study of days 2-3 for NL, European competition results, or commercial forecasters' error figures.
