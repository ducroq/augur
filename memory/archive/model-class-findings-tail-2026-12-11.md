# Cut from model-class-findings.md on 2026-12-11 (archive, unedited)

## Live decisions

**Live decisions, in order of cheapness** (revisit triggers + review-by dates in `docs/hypothesis-log.md`):
1. **Chronos-2 covariates** (EXP-028, `parked`) — +8.3% QS, Augur's first positive exogenous result, **but it fails the coverage gate** and contamination is not excluded by construction (weights modified 2026-06-05, inside the window). Confirmation pre-committed as **EXP-028a** (≥28 fresh vintages ≈2026-09-23), which is also the only thing that resolves the contamination exposure by construction.
2. **112-day window** (EXP-023, `parked`) — **demoted 2026-08-30**: EXP-023a Stage A (EXP-032) found the advantage does *not* reproduce on 56 unscored vintages — 112d is **1.4% worse**, DM p=0.894, sign flipped from the discovery's −3.0%. Alternative 1 (regime artifact) fires: 112d wins in the May–Aug rising-price stretch, loses in calmer Mar–May. Stage A is a *quasi*-holdout so this does not formally refute EXP-023, but it is no longer a cheap near-certain win. Stage B (≥45 fresh vintages ≈2026-10-09) is now the real test.
3. **EXP-021a** — the confirmation ladder for the foundation model. Stage 1 passed on 14 clean vintages (EXP-042, 2026-11-15: QS −19.7% vs `lean`, all four gates), Stage 2 passed (EXP-039), the Stage 3 shadow is still collecting vintages. All of that is against LightGBM; the gate for the dashboard is EXP-041, against the profile rule.


## Feeds and product notes

- **`energydatahub/docs/weather_forecast_multi_location.json`** (consumed by augur dashboard Weather tab): Open-Meteo since 2026-06-05 (was Google Weather; collector swap in energydatahub `df1bdb8`/`6e9433e`). 6 strategic CWE+DK locations (Hamburg/Munich/Arnhem/IJmuiden/Brussels/Esbjerg), 10-day forecast, 17 fields incl. WMO `condition` text via energydatahub `WMO_CODE_MAP`.
- **`energydatahub/docs/demand_weather_forecast.json`** (NOT yet consumed; tracked at augur#20 for dashboard wire-up + augur#22 for model-feature wire-up): Open-Meteo at 11 NL/DE/BE population centers, 7-day forecast, includes pre-computed HDD/CDD.
- **`energydatahub/docs/weather_forecast_buurt.json`** (NOT consumed by augur; FyE B1 input): Open-Meteo at Elsweide + Elderveld centroids (computed from CBS Wijken en Buurten polygons), 16-day forecast, full enriched field set.
- **`energydatahub/docs/solar_forecast_buurt.json`** + **`energydatahub/docs/air_quality_buurt.json`** (NOT consumed by augur; FyE B1 inputs): Open-Meteo solar irradiance + Luchtmeetnet (RIVM) NO2/PM10/PM25/O3/AQI at the same buurt centroids.
- **Workflow defensive gate**: `energydatahub/.github/workflows/collect-data.yml` now exits 1 when `data_quality_report.json:overall_status == "critical"`. Prevents the silent-failure pattern that masked GoogleWeatherCollector returning `API_KEY_INVALID` for ~7 months (Nov 2025 → Jun 2026).
- **Storage migration**: energydatahub repo uses git as time-series archive (intentional). Tracked at energydatahub#9 — runway ~17 months until hits GitHub's 1 GB soft limit.
- **Product expansion**: augur#8 (SaaS API), #9 (ensemble forecasting — overlaps with #15), #10 (multi-country). Strategic / long-horizon.
- **agent-ready-projects#12** (framework-level, not augur): calendar-bridge skill candidate — plant `Review by:` dates from hypothesis logs into Google Calendar. Still open; the hypothesis-log and literature-index patterns this repo pioneered shipped upstream long ago.
