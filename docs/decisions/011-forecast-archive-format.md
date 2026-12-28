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

The archive itself stays one row per hour with a column per model and quantile. It holds inputs too, which the Hubverse layout has no place for, and one night fits in one table that is easy to check.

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

## Consequences

- A file can be read without this repo: units, time labels, model revisions and the moment of the forecast are inside it.
- Publishing needs the converter, a licence for the data and a check of the price source's terms. The last is open: ENTSO-E's free re-use list may not include day-ahead prices (`docs/archive/sota-2026-12/long-history.md`).
- The dashboard's forecast files and the score logs keep their format.
