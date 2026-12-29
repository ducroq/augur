# Experiment drafts

Pre-commitments written but not yet pinned. `scripts/audit_registry.py` does not read this file. Once the engineer approves (edits allowed until then), move a section to `docs/experiment-backlog.md` unedited with `scripts/move_backlog_section.py <id> --to backlog`, and pin it in `PRECOMMIT_REV_BY_ID` in the following commit. Only then is it pre-committed.

**Review record.** Drafted 2026-12-12. Reviewed that day by a doc-accuracy pass and two adversarial rounds (Claude subagents), then by Codex, Fable and Vibe. The third review moved EXP-045's primary arm to the rank blend, put EXP-046's weather at production's information time, and nested EXP-046's attribution control.

EXP-049 was drafted and approved by the engineer on 2026-12-27, without an outside review of its Method. EXP-047 was drafted that day and reviewed by a Claude subagent and by Mistral Vibe (`outside-run review`), whose findings are worked in; the engineer gave the go on 2026-12-27.

EXP-051 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-050 was drafted on 2026-12-29 and is waiting for the engineer's approval. It has had no outside review.

---

## EXP-050 — Chronos-2 with weather beats LEAR, the standard published baseline, on Dutch prices one to three days ahead

**Drafted 2026-12-29, before any LEAR model was run on our data.** A baseline arm that runs live beside EXP-047 and EXP-051. The dashboard does not change under this entry.

**Why.** Our record compares models with each other and with simple rules. LEAR, a LASSO-regularised linear model (Lago et al. 2021), is the usual baseline in papers on electricity prices. A claim that a foundation model predicts well needs it. It is also a real contender: it is trained on Dutch prices, and it can use more than a year of them.

**What is known before writing.**

1. EXP-047 Stage 1, 83 vintages from 2026-08-25 to 2026-12-08: `C_all` had MAE 38.9 EUR/MWh over three days, Chronos-Bolt 51.2, the profile rule 60.8.
2. Published results for Germany, next day only (`docs/archive/sota-2026-12/long-history.md`, not checked by us): longer training helps LEAR a little if prices are transformed, and averaging short and long windows helps more.
3. Our prices start on 2025-09-28 and our weather forecasts as issued on 2025-12-03. Older Dutch prices are available from the Energy-Charts API. Older weather forecasts as issued are not in our files.

**Question.** Does `C_all` beat LEAR by a margin that matters, live?

**Position (provisional).** Yes, by at least 5% pooled. LEAR comes closest on the first day.

**Definitions.** `t0`, `τ`, block, pooled MAE, weather inputs, `is_free_day`, `is_holiday` and the test (one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. `D` is the Dutch date that starts at `t0 + 1h`; the forecast covers `D`, `D+1` and `D+2`.

- **Model.** One LASSO regression per target hour of the day and per day ahead, so 72, each fitted directly for its own lead time. Refitted every night.
- **Transform.** Prices are centred on the median and scaled by the median absolute deviation (times 1.4826) of the training window, then asinh. The forecast is transformed back. The other inputs are standardised.
- **Price inputs.** All 24 prices of `D-1`, `D-2`, `D-3` and `D-7`. The price at `t0` is one of them, because production knows it. The Chronos arms do not read that hour, so any advantage here is LEAR's.
- **Calendar inputs.** Day of the week as dummies, `is_free_day` and `is_holiday`, for the target date.
- **Penalty.** Chosen per regression by AIC with `LassoLarsIC`, then refitted with `Lasso`.
- **Clock changes.** Days are Dutch local days. A missing hour takes the mean of its neighbours, a doubled hour its mean.
- **Arms.**
  - `E_px`: prices and calendar only, the mean of four fits on the last 56, 84, 364 and 728 days.
  - `E_wx` (PRIMARY): as `E_px`, plus the 24 hourly values of wind, sun and temperature for the target date, as known at that training day's own `τ`. The mean of three fits, on the last 56 and 84 days and on all days since 2025-12-04, at most 728. A training day without complete weather is left out.
- **Price history.** Before 2025-09-28 from Energy-Charts, stored outside git because we may not republish it. It is used only if it equals our ENTSO-E prices within 0.01 EUR/MWh on at least 99% of the hours in a shared month.
- **Point forecast only.** LEAR gives no band, so no coverage or quantile score is reported.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The standard model is as good.** **Signal:** `E_wx`'s pooled MAE is not above `C_all`'s.
2. **Weather does the work, whatever the model.** **Signal:** `E_wx`'s MAE is below Chronos-Bolt's, and the test passes.
3. **Good only on the first day.** **Signal:** `E_wx`'s MAE is below `C_all`'s on h1_24 and above it on the other two blocks.

**Method.**

- **Step 1, implementation check.** The code, with the settings of Lago et al., reproduces their published LEAR forecasts for the German market within 2% MAE on the first 60 days of their test period. If it does not, the run stops until the cause is written down.
- **Step 2, offline replay, exploratory.** `E_px` and `E_wx` run once on EXP-047's scored window and its 83 vintages. That window has been read before, so the replay confirms nothing and changes no setting. The live arms start whatever it shows, because a baseline is needed also when it is weak.
- **Step 3, live.** A nightly step on sadalsuud after the Chronos arms, with its own time limit and alarm, under 10 minutes and under 8 GB. It writes one readable forecast file per `t0`, once, to `ml/shadow/exp050_live/`. The step has its own review and the engineer's go. Settings and inputs do not change; a change is a new arm.
- **Vintage.** One unique `t0` that qualifies for EXP-047 Stage 2, with a finite `E_wx` forecast of 72 hours made before `t0`.
- **Read once**, at the first 90 qualifying vintages. No interim read of price error decides anything.
- **G1.** `C_all`'s pooled MAE is at least 5% below `E_wx`'s, and the test passes.
- **G2.** For each block, `C_all`'s MAE is at most 2% above `E_wx`'s.
- **If the test fails while `C_all`'s MAE is lower**, the comparison is inconclusive, not refuted.
- **Reported, not gated.** Both LEAR arms against Chronos-Bolt, the profile rule and, if it runs, EXP-051's `T_all`, per block and per month: MAE, bias, and MAE relative to the price one week earlier. Holidays apart.

**Outcome.**

- G1 and G2 pass: the claim that `C_all` beats the standard baseline stands for this period.
- Alternative 1 fires: `E_wx` becomes a candidate next to `C_all`, in a new entry, and the average of the two is the first thing to test.
- Anything else is recorded as it is. The arms go on.

**Cost.** Code for the model and its check, CPU only. The nightly run is 504 small regressions; the time is unmeasured. A one-time download of prices from Energy-Charts.
