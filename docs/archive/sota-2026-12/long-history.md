# Research report 2026-12-28: long-history

Unedited report of a Claude research agent. Its claims are not checked by us; the summary is `docs/sota-2026-12.md`.

**Answer.** Yes, but only modestly, and not as raw prices from last year.
- The best-supported form is training a model on one to four years, with a variance-stabilising transform and averaging across short and long windows.
- Longer context for Chronos looks like a small gain at best.
- For holidays, a damped correction from earlier years looks promising, on thin evidence.
- I found no paper that isolates last-year prices or yearly features at 1–72 h.

## Findings, most useful first
"Read" means I read the relevant sections and tables.

1. **Longer training helps, if prices are transformed.** [Uniejewski, 2025/26](https://arxiv.org/abs/2511.13603), read. Day-ahead; Germany (DE), Spain, France; test of about six years to end 2024.
   - DE neural model (NARX) with asinh: MAE 15.94 at 56 days, 14.34 at 182, 13.83 at 364, 14.28 at 1,456.
   - DE LEAR, averaged over transforms: 14.13 at 56 days, 13.58 at 364, 13.55 at 1,456.
   - DE LEAR, untransformed: 15.38 at 56 days, worse at 728 (16.57).
   - *Inference:* EXP-023's plateau at 112–168 days need not hold at 364, or for other models.

2. **Averaging windows and selecting similar days beat one long window.** [Serafin & Nitka, 2025](https://arxiv.org/abs/2510.15011), read. Day-ahead, 2021–24.
   - In DE, averaging three short and three roughly two-year windows cut RMSE 5–18% a year against 728 days alone.
   - Nearest-neighbour selection of training days gained a further 2–5%.
   - [Marcjasz et al., 2018](https://www.mdpi.com/1996-1073/11/9/2364), tables read, found the same direction before the crisis.

3. **Pre-crisis data can still help.** [Norway, 2026](https://arxiv.org/abs/2604.26634), read. LightGBM trained on 2019–23 beat 2022–23 on MAE in all five zones (NO2: 5.32 against 5.43). This is *next-hour* forecasting in a hydro market, so weak support here.

4. **Foundation-model context saturates.**
   - [FETS, 2026](https://arxiv.org/abs/2604.22328), read: Chronos-2 error levels off near 2,000 steps on energy data including DE market data. That is three weeks at 15 minutes; whether the limit is steps or elapsed time is unclear.
   - [Chronos-2 paper, 2026](https://arxiv.org/abs/2610.41956), read: long-context gains come mainly from higher-frequency data.
   - Limits are 2,048 steps for Bolt and 8,192 for Chronos-2, or 85 and 341 days hourly. Neither reaches the same date last year, so that must enter as a covariate.

5. **Retrieval is unproven for prices.** [RAF, 2026](https://arxiv.org/abs/2411.08249), partly read: 12–16% average gain for Chronos-Base on eight non-price datasets, with contexts of 21–100 steps.

6. **Holidays: no price study found.** [Ziel, 2018](https://link.springer.com/article/10.1007/s40565-018-0385-5), abstract/snippet only, reports over 80% lower error on holidays for German *load*.

7. **Gas normalisation: thin.** [Sgarlato, 2023](https://arxiv.org/abs/2306.14186), partly read, shows long windows carry outdated gas levels. I found no clean test of price divided by gas.

## My quick check on Dutch prices
Exploratory: several variants tried, no significance test, and an approximate day-type rule as baseline, not Chronos. One day ahead unless stated.

| Method | Christmas/New Year, 30 days, 2017–26 | Other holidays, 72 days |
|---|---|---|
| Last year's raw price | +17% MAE | +84% |
| Rule + half of last year's deviation | −13% | +8% |
| Rule + mean deviation, all earlier years | −12% | −4% |

On ordinary days in 2023–26, a 25% weight on last year's level-adjusted seasonal profile gained 0.8% one day ahead and 1.8% three days ahead. Full weight lost 17–24%.

## Data (endpoints tested)
- **Prices:** the [Energy-Charts API](https://api.energy-charts.info/) serves NL from 5 January 2015, without a key, but rate-limits. It labels NL CC BY 4.0 via SMARD, though [SMARD](https://www.smard.de/en/datennutzung) says wholesale-price licensing is under review.
- **ENTSO-E:** the platform launched 5 January 2015. Day-ahead prices (12.1.d) are not on its [free re-use list](https://transparencyplatform.zendesk.com/hc/article_attachments/40921869379729) of 18 October 2023, read 2026-12-28. What that means for us: ADR-011, Price terms.
- **Forecasts as issued:** Open-Meteo [Single Runs](https://open-meteo.com/en/docs/single-runs-api) has ECMWF HRES from 14 March 2024, most others from 2 April 2026. [Previous Runs](https://open-meteo.com/en/docs/previous-runs-api) starts around January 2024; 100 m wind was missing in my February 2024 samples and present in July.
- **Avoid for this:** the [Historical Forecast API](https://open-meteo.com/en/docs/historical-forecast-api) stitches the first hours of each run, so it understates forecast error.
- **Terms:** [free tier](https://open-meteo.com/en/terms) is non-commercial, under 10,000 calls a day, CC BY 4.0.

## Experiments
Expected gains are my estimates.

1. **Multi-year LEAR, blended with Chronos-2.** Average 56-, 84-, 364- and 728-day windows with asinh and as-issued weather.
   - *Gain:* 2–5% MAE over Chronos-2 with weather, from the blend.
   - *Data:* prices from 2015, HRES runs from March 2024.
   - *Risk:* LEAR alone may lose, and the published gains are day-ahead only. Weather history caps the longest window.

2. **Holiday correction.** Add a shrunken mean of earlier years' holiday deviations to the forecast, fixing the shrinkage on pre-2023 data.
   - *Gain:* 5–10% on holidays, near zero on the yearly average.
   - *Data:* prices from 2015, plus Chronos-2 backcasts.
   - *Risk:* about 10–11 holidays a year, and Chronos-2 with a calendar may already capture it.

I wouldn't prioritise a raw "price 364 days ago" feature. No repo files were changed.
