# ADR-010: The dashboard shows Chronos-Bolt, with the profile rule as fallback

**Status**: Accepted (engineer, 2026-12-27)
**Date**: 2026-12-27
**Context**: The engineer made price accuracy the criterion for the dashboard's forecast, in place of cheap-hour regret (`docs/hypothesis-log.md` [2026-10-28]).
**Supersedes**: the forecaster choice in ADR-009. The profile rule keeps running nightly as the fallback.

## Decision

The dashboard's price forecast is Chronos-Bolt's `p50` with its CQR band, the file `ml/shadow/update_fm.py` already writes every night (`static/data/augur_forecast_fm.json`).

- **Choice and fallback**: `static/js/modules/forecast-source.js:pickForecast`, in the browser. Chronos-Bolt is shown when its file holds 72 finite prices and its `t0` is not older than the profile rule's. Otherwise the rule is shown, under its own name. A failed Chronos-Bolt night therefore needs no action to keep a current forecast on the page.
- **Nightly job**: unchanged. `[ALARM: FM shadow failed exit N]` now means the page shows the rule, unless `t0` did not advance: then the previous Chronos-Bolt file has the same `t0` and stays.
- **Revert**: let `loadForecast` in that module pass `null` for `chronos`.

## Evidence

`scripts/live_accuracy_compare.py`, live vintages t0 2026-11-08..12-25, MAE in EUR/MWh on the same blocks:

| Block | n | Profile rule | LightGBM | Chronos-Bolt |
|---|---|---|---|---|
| h1_24 | 39 | 66.4 | 51.3 | 39.4 |
| h25_48 | 38 | 74.4 | 66.5 | 64.9 |
| h49_72 | 38 | 72.0 | 70.4 | 72.7 |

Against the rule, one-sided DM p is below 0.001 on h1_24, 0.09 on h25_48 and 0.53 on h49_72. EXP-041 found the same direction on 14 of these vintages (56.1 against 72.1, p 0.006). Its shipped band held 0.86 / 0.80 / 0.76 of the prices per block, on vintages with at least 3 calibration days.

This is a product decision on evidence already seen, not an ADR-007 promotion. **It overrides EXP-041's pre-committed verdict, which was no swap**: there the upper band covered 0.844 against the rule's 0.944 (guardrail), and cheap-hour regret was worse on h25_48 and h49_72. The table above comes from a later descriptive comparison without a gate.

## Consequences

- **Cheap hours.** On EXP-041's 14 vintages Chronos-Bolt ranked cheap hours better than the rule on h1_24 and worse beyond. The engineer accepts that.
- **Third day.** Its price error there is no better than the rule's.
- **Fallback prices.** Chronos-Bolt's context includes hours filled from `elspot` or the Austrian `epex` when ENTSO-E has none; the rule skips those hours. On such a night the shown forecast rests partly on them, and the page does not switch to the rule.
- **No weather or holiday input.** On 2026-12-26 its first-day mean was 140 against an actual 82.
- **Weather next.** EXP-028 found that covariates help Chronos-2; that is the next candidate (EXP-047).
- **Same t0.** Both forecasts depend on `update_shadow`'s `t0`. If that step fails, both go stale, as before.

## References

- ADR-009, ADR-007, EXP-021, EXP-041, EXP-049; `docs/model-progress-log.md` 2026-12-27
