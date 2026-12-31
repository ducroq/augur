# Output formats

What the nightly job writes, field by field. EDH's input data is in `memory/data-formats.md`.

Unless a row says otherwise: prices and errors are in EUR/MWh, wholesale and without VAT; times are UTC, and a timestamp marks the **start** of its hour; `t0` is the forecast origin, normally the last hour with a known price: 23:00 in Amsterdam on the day of the run (the job starts at 05:00). It is earlier when a feed is short; horizon `h` counts hours after `t0`.

`tests/test_output_formats.py` fails when an output carries a field this page doesn't name.

## Chronos archive: `ml/shadow/exp047_live/`

This repo is public, and the prices and weather the models read aren't ours to republish. Forecasts are readable; inputs and actual prices are encrypted with EDH's keys (AES-256-CBC, HMAC checked first).

| File | Holds | Readable |
|---|---|---|
| `<t0>Z.parquet` | The forecasts, `h` 1 to 72, and the metadata | Yes |
| `<t0>Z.inputs.enc` | What the models read: the columns marked *input* below, from about 56 days before `t0` to `t0` + 72 h | With keys |
| `realised-<month>.enc` | Actual ENTSO-E prices after the first archived `t0`. An hour, once recorded, keeps its value | With keys |
| `realised_hours.csv` | `timestamp_utc`: the hours whose actual price is known, without the price | Yes |

Schema version 1, since the first file. One pair per `t0` (the name is `t0` in UTC, to the hour), written once and never changed. Writer: `ml/shadow/update_c2.py`. `load_night(path)` there gives forecasts and inputs in one frame, `read_realised(folder)` the prices; both need `ENCRYPTION_KEY_B64` and `HMAC_KEY_B64`. `check_schema` runs before saving: a frame that fails isn't saved, and the commit subject carries `[ALARM: Chronos-2 arms failed exit 1]`. Any change to the format raises `schema_version` and gets a line here.

| Column | Type | Meaning |
|---|---|---|
| `timestamp_utc` | UTC timestamp | Start of the hour |
| `h` | integer | Hours after `t0`: negative in the context, 0 at `t0`, 1 to 72 for the forecast |
| `context_price` | float | *Input.* Price the models read, up to `t0` - 1 h. Empty from `t0` on, and where a price was missing |
| `is_free_day`, `is_holiday` | float, 0 or 1 | *Input.* Saturday, Sunday or Dutch public holiday; public holiday. By Dutch local date |
| `dow_sin`, `dow_cos` | float | *Input.* Day of the week as sine and cosine, by Dutch local date |
| `wind_speed_80m` | float, m/s | *Input.* Forecast wind at 80 m, as known at `tau`, at one point: `Borssele_NL`. If EDH's newest file lacks it, the value is from an earlier file (augur#55). Empty where unknown. |
| `solar_ghi` | float, W/m² | *Input.* Forecast global horizontal irradiance, idem, at `Rotterdam_NL` |
| `temperature` | float, °C | *Input.* Forecast temperature, idem, at `Arnhem_NL` |
| `C_p10`, `C_p50`, `C_p90` | float | Chronos-2, prices only. Sorted quantiles **without** the CQR widening; only for `h` ≥ 1 |
| `C_all_p10`, `C_all_p50`, `C_all_p90` | float | Chronos-2 with weather and calendar, idem |
| `B_p10`, `B_p50`, `B_p90` | float | Chronos-Bolt's live forecast of that night, idem. All empty if it made none |
| `R_p10`, `R_p50`, `R_p90` | float | Benchmark: the day-type profile rule, as in its forecast file, with its **final** band. `R_p50` is a mean, not a median. Can have holes |
| `L_p10`, `L_p50`, `L_p90` | float | Benchmark: LightGBM. Sorted quantiles without the CQR widening |
| `N_p50` | float | *Input.* Benchmark: the price of the same hour on the last day known at `t0`. No band; empty where that price isn't from ENTSO-E |

`R` and `N` can use the price at `t0` itself; the Chronos arms read up to `t0` - 1 h. Benchmarks are no part of the EXP-047 read. One that couldn't be read is empty, and the night is still saved.

Metadata, in the file's pandas `attrs`:

| Key | Meaning |
|---|---|
| `schema_version` | 1 |
| `columns` | Per column: `units`, and the CF `standard_name` where one fits (ADR-011) |
| `interval` | `label` = `beginning`: a timestamp marks the start of its hour. `length` = `PT1H` |
| `experiment` | `EXP-047 Stage 2` |
| `t0`, `tau` | Forecast origin; moment up to which weather forecasts count (23:00 UTC on the day before `t0`'s Dutch date) |
| `t0_advance_days`, `t0_held_back_hours` | Copied from `shadow_state.json`: days `t0` moved since the last run; hours held back by a short feed |
| `made_at` | When the forecast was made |
| `models` | Model name and revision, for `B` and for `C` (both Chronos-2 arms) |
| `benchmarks` | What `R`, `L` and `N` are |
| `cqr` | For `C` and `C_all`, and for `B` and `L` if they have a forecast: `q` (EUR/MWh to subtract from p10 and add to p90) and `n_calib_days` |
| `weather_hours` | Per weather column, how many of the 72 forecast hours have a value |
| `weather_newest_file` | Per weather column, the newest EDH file used |
| `input_warnings` | Inputs outside wide limits (usually a changed unit), or an unreadable price file that was refilled. It names the limit, never a value. Empty is normal. The night is saved, with `[ALARM: Chronos-2 input warning]` |

## Chronos-3 archive: `ml/shadow/exp051_live/`

One readable file per `t0`, `<t0>Z.parquet`, written once (EXP-051). Writer: `ml/shadow/update_c3.py`. Its inputs are the ones in EXP-047's `<t0>Z.inputs.enc`, so they aren't stored again. Schema version 1. Columns: `timestamp_utc`, `h` (1 to 72) and `T_all_p10`, `T_all_p50`, `T_all_p90`: Chronos-3-small with weather and calendar, sorted quantiles **without** the CQR widening.

Metadata: `schema_version`, `experiment` (`EXP-051`), `columns`, `interval`, `t0`, `tau`, `made_at` and `cqr` as above; `models` also names the package version; `inputs_sha256` is the checksum of the inputs file it read. `scripts/vintage_counts.py` skips a night where that file has since been rebuilt.

## Combined arm archive: `ml/shadow/exp056_live/`

One readable file per `t0`, `<t0>Z.parquet`, written once (EXP-056). Writer: `ml/shadow/update_c3_wm.py`. Its inputs are the ones in EXP-047's and EXP-054's `<t0>Z.inputs.enc`, so they aren't stored again. Schema version 1. Columns: `timestamp_utc`, `h` (1 to 72) and `T_WM_p10`, `T_WM_p50`, `T_WM_p90`: Chronos-3-small with regional weather and market data, sorted quantiles **without** the CQR widening.

Metadata: `schema_version`, `experiment` (`EXP-056`), `columns`, `interval`, `t0`, `tau`, `made_at`, `models`, `cqr` and `inputs_sha256` as for the Chronos-3 archive; `added_inputs_sha256` is the checksum of EXP-054's inputs file.

## LEAR archive: `ml/shadow/exp050_live/`

One readable file per `t0`, `<t0>Z.parquet`, written once (EXP-050). Writer: `ml/shadow/update_lear.py`. Schema version 1. Columns: `timestamp_utc`, `h` (1 to 72), `E_px` (LEAR on prices and calendar) and `E_wx` (plus weather). Point forecasts, no band. An hour whose inputs were incomplete is empty; so is `h` 72 on the three nights before the spring clock change.

Metadata: `schema_version`, `experiment` (`EXP-050`), `columns`, `interval`, `t0`, `tau`, `made_at`, `models` and `weather_newest_file` as above; `weather_days` is the number of training days with complete weather, tonight's three forecast days counted as one; `older_prices_sha256` is the checksum of the SMARD price file. The inputs aren't stored: they are rebuilt from EDH's git history, the prices and that file.

## Regional arm archive: `ml/shadow/exp054_live/`

Chronos-2 with `C_all`'s inputs plus regional weather and market data (EXP-054). Writer: `ml/shadow/update_wm.py`. Two files per `t0`, written once, schema version 1:

- `<t0>Z.parquet`, readable: `timestamp_utc`, `h` (1 to 72) and `WM_p10`, `WM_p50`, `WM_p90`, sorted quantiles **without** the CQR widening.
- `<t0>Z.inputs.enc`, encrypted: the added series below, on the hours of EXP-047's inputs file of that night. `load_added(path)` reads it. `C_all`'s own inputs aren't stored again.

| Column | Meaning |
|---|---|
| `sea_wind_south`, `sea_wind_north` | Forecast wind at 80 m, m/s, mean of 4 and of 5 points at sea |
| `land_wind_west`, `land_wind_east` | Forecast wind at 10 m, **km/h**, mean of 3 cities each |
| `temp_west`, `temp_east` | Forecast temperature, °C, the same cities |
| `sun_north`, `sun_south` | Forecast global horizontal irradiance, W/m², mean of 5 and of 2 points |
| `price_de` | German day-ahead price, EUR/MWh. This and the next four only before `t0` |
| `load_nl`, `load_de` | ENTSO-E's load forecast, MW |
| `wind_power_nl`, `wind_power_de` | ENTSO-E's wind power forecast, MW |

All as known at `tau`. The points of each mean: `MEANS` in `scripts/exp052_factorial.py`. A mean is empty when one of its points is.

Metadata: `schema_version`, `experiment` (`EXP-054`), `columns`, `interval`, `t0`, `tau`, `made_at`, `models`, `cqr`, `inputs_sha256` (of EXP-047's inputs file), `weather_hours` (per mean) and `input_warnings` as above; `newest_file` is the newest EDH file used per feed, and `context_hours` counts the hours before `t0` with a value, per added series (1,343 is complete).

## Common layout

To the common long layout, one row per forecast value (Hubverse, ADR-011): `scripts/archive_to_hubverse.py`.

Which files count for the EXP-047 read: `count_exp047` in `scripts/vintage_counts.py`.

## Forecast files: `static/data/augur_forecast_{fm,profile,shadow}.json`

Chronos-Bolt (dashboard), the profile rule (fallback) and LightGBM (shadow). Overwritten every night; older ones are in git history.

Seven blocks. `metadata`, and six maps from timestamp to price, for the 72 hours after `t0`:

| Block | Meaning |
|---|---|
| `forecast`, `forecast_lower`, `forecast_upper` | The forecast and the band meant to hold 80% of the prices. `fm` and `shadow`: median, band with CQR. `profile`: mean of the last 5 matching days, band from the P10 and P90 of its own errors over 28 days |
| `consumer_forecast`, `consumer_forecast_lower`, `consumer_forecast_upper` | The same as a consumer price: price × VAT + surcharge. The lower one is never below 0 |

In every file's `metadata`: `model`, `last_updated`, `t0`, `consumer_surcharge_eur_mwh`, `consumer_vat_rate` (a factor, 1.21).

| Only in | Fields |
|---|---|
| `fm` and `shadow` | `window_days`; `cqr_q`, `cqr_calib_days_used`, `cqr_calib_window_days`, `cqr_target_coverage` |
| `fm` | `model_revision`, `context_end_offset_h`, `n_context`, `n_context_missing` (hours) |
| `shadow` | `n_train_samples`, `horizon_groups` |
| `profile` | `display_name`, `n_hours` (filled, of 72), `n_holiday_fallback_hours`, `band_quantiles`, `band_residual_days`, `band_residuals` (per block: `n`, `q_lo`, `q_hi`) |

`static/data/augur_forecast.json` is the River model's last file, frozen since 2026-12-12.

## Score logs

One JSON object per line, only ever added to. Rows aren't rewritten when a field is added, so a missing field usually means the row is older than the field. `null` means it couldn't be computed.

**`ml/shadow/eval_log.jsonl`**: LightGBM, one row per vintage, scored as soon as 24 hours are known. It normally covers `h` 1-24, and more after a skipped night (see `naive_max_horizon_h`). Definitions: docstring of `ml/shadow/evaluate_shadow.py`.

| Fields | In rows dated |
|---|---|
| `date` (UTC date of `t0`), `n_overlap_hours`, `n_low_price_hours`, `lightgbm_mae`, `lightgbm_mae_at_low_price`, `lightgbm_band_coverage_p80`, `lightgbm_peak_hour_mae` | from 2026-05-08 |
| `n_naive_hours`, `naive_mae`, `lightgbm_mae_on_naive_hours`, `lightgbm_skill_vs_naive`, `naive_min_horizon_h`, `naive_max_horizon_h` | from 2026-09-06 |
| `n_naive_profile_hours`, `naive_profile_mae`, `lightgbm_mae_on_profile_hours`, `lightgbm_skill_vs_naive_profile` | from 2026-09-10 |
| `arf_mae`, `arf_mae_at_low_price`, `arf_peak_hour_mae`, `peak_hour_mae_delta` | until the River model stopped, 2026-12-12 |

**`ml/shadow/regret_log.jsonl`** (LightGBM, from 2026-09-10) and **`ml/shadow/fm_regret_log.jsonl`** (Chronos-Bolt, from 2026-11-08): one row per vintage and 24-hour block. Definitions: docstring of `ml/shadow/regret.py`.

| Field | Meaning |
|---|---|
| `date`, `t0_utc`, `block`, `n_slots` | UTC date of `t0`, `t0`, `h1_24` / `h25_48` / `h49_72`, hours known |
| `mean_price`, `realised_amplitude` | Mean and standard deviation of the actual prices in the block |
| `lightgbm_amplitude`, `fm_amplitude` | Standard deviation of the model's forecast |
| `<arm>_regret_k3`, `<arm>_regret_k6` | Extra cost of the 3 or 6 hours the arm calls cheapest over the truly cheapest ones |
| `<arm>_hit_k6`, `<arm>_spearman` | Share of the 6 cheapest hours found; rank correlation with the actual prices |
| `incomplete` | `true` if the block never got 24 known hours. The row then has no scores |

`<arm>` is `lightgbm` or `fm`, and in both logs `naive` (same hour, last known day) and `profile` (day-type rule).

## State files: `ml/models/shadow/{shadow_state,fm_state}.json`

Internal to the job, capped at 30 vintage days, without a fixed format. In their rows `p10` and `p90` include the CQR widening, and `p10_raw`, `p50_raw`, `p90_raw` are the model's own output, which can be unsorted. For analysis, use the archive above where it covers the night.
