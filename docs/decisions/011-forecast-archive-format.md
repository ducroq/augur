# ADR-011: The forecast archive follows CF names, the Solar Forecast Arbiter's time labels and Hubverse quantiles

**Status**: Accepted (2026-12-28; the engineer asked to adopt the standards that apply)
**Date**: 2026-12-28
**Context**: From 2026-12-29 the nightly job keeps every Chronos forecast, its inputs and the benchmarks for good, in `ml/shadow/exp047_live/` (EXP-047 Stage 2). The files are never rewritten, so their format has to serve later research, a paper and possibly publication.

## Decision

We found no common standard for archived electricity price forecasts. Three conventions from neighbouring fields cover what a later reader needs:

| Convention | What we take from it | Where |
|---|---|---|
| [CF conventions](https://cfconventions.org/Data/cf-conventions/cf-conventions-1.12/cf-conventions.html) (weather and climate) | A forecast has a reference time, a forecast period and a valid time. Unit notation (`m s-1`), and standard names where one fits | `t0`, `h`, `timestamp_utc`; `attrs["columns"]` |
| [Solar Forecast Arbiter](https://forecastarbiter.epri.com/definitions/) (energy) | State whether a time marks the beginning or the end of its interval, and the interval's length | `attrs["interval"]` |
| [Hubverse](https://github.com/hubverse-org/hubDocs/blob/main/docs/source/user-guide/model-output.md) (epidemic forecasting) | The layout for sharing: one row per value, with `output_type`, `output_type_id` (the quantile level) and `value` | `scripts/archive_to_hubverse.py` |

The archive itself stays one row per hour with a column per model and quantile. It holds inputs too, which the Hubverse layout has no place for.

**Forecasts are public, inputs are not.** The engineer, 2026-12-28: we may not republish input data, but we could publish output data. This repo is public. So each night is a readable file with forecasts and an encrypted one with what the models read, and actual prices are encrypted too. `N`, the last-known-day benchmark, is itself a past price and counts as input.

`docs/output-formats.md` describes every field. `check_schema` in `ml/shadow/update_c2.py` refuses a file that deviates. A change to the format raises `schema_version`.

## Deviations

- **Column names are ours.** `t0` and `h` are used in every script and Method here. The CF name is in the metadata.
- **`t0` is the hour from which `h` counts**, about 18 hours after the run. In CF the reference time is that of the analysis. The time of the run is `made_at`.
- **Temperature is in °C**, as EDH delivers it; CF's canonical unit is K. CF allows any convertible unit.
- **Hubverse expects dates and one file per model.** We use times, because the data is hourly, and one table with `model_id`.

## Not adopted

- **NetCDF**, CF's usual file type: our readers are pandas, and Parquet carries types and metadata.
- **A Frictionless [Table Schema](https://datapackage.org/standard/table-schema/) or Data Package file**: useful when we publish the data, and it can be generated from `attrs["columns"]` then.
- **More quantiles.** We keep P10, P50 and P90. The stored inputs and the pinned model revisions allow a rerun with more.

## Price terms (read at the source, 2026-12-28; not legal advice)

- **ENTSO-E doesn't clear day-ahead prices for free re-use.** Its [list](https://transparencyplatform.zendesk.com/hc/article_attachments/40921869379729) (18 October 2023, CC BY 4.0) has no item 12.1.d. For data that may be someone else's, the [Terms of Use](https://transparencyplatform.zendesk.com/hc/article_attachments/40921869376401) (in force since 1 November 2023, section 3.1) say: "In case of a risk to cause prejudice to said right, the Data User shall seek the prior agreement of the holder". They don't mention forecasts or averages. The day-ahead load forecast is on the list.
- **EPEX SPOT draws the line at what can be calculated back.** Under its [General Conditions](https://www.epexspot.com/sites/default/files/download_center_files/20251101_EPEX%20SPOT%20GENERAL%20CONDITIONS_Market%20Data%20%28mark-up%20version%29.pdf) (1 November 2025), derived data still counts as its product if the prices "can be determined through calculation", or if it can replace them. They bind its customers; we have no contract with EPEX. By that test the model forecasts are derived data, and `R` probably isn't.
- The same conditions forbid customers to use the data for training or validating machine learning without written consent (3.1.2).

## Consequences

- A forecast file can be read without this repo: units, time labels, model revisions and the moment of the forecast are inside it.
- The forecast files can be shared as they are, or through the converter, with one reservation. `R`, the profile rule, is the plain mean of five past prices, so someone with a few known prices can work out others from it. The dashboard's own `augur_forecast_profile.json` has published the same numbers since November. See Price terms. A data licence is still to be chosen. Scoring them needs the actual prices, which a reader gets from ENTSO-E.
- Reading the inputs needs EDH's keys. If those are lost, so are the inputs; forecasts stay readable.
- **Not covered here**: `shadow_state.json` and `fm_state.json` hold 30 days of actual prices in readable form, and so do three files in `ml/shadow/backtest_results/` (672 rows each). Git history holds older ones. The dashboard itself serves the decrypted price file at `/data/energy_price_forecast.json`, to draw its price chart. The engineer, 2026-12-28: leave all of this as it is and ask nobody for permission yet, since we publish nothing for the next half year. Look at the price terms again before publishing a dataset or paper, not earlier than mid-2027.
- The dashboard's forecast files and the score logs keep their format.
