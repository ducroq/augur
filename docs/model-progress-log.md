# Model Progress Log

Dated investigation log tracking Augur's ML forecasting model performance, diagnosed issues, and improvements.

---

## 2026-12-30 — No free stand-in for power futures improves `WM` (exploratory)

- **Question (engineer):** power futures cost money (`docs/sota-2026-12.md`); is there a way around them? A futures price is an estimate of a day's mean price, so three free estimates were tried on nights already read (`scripts/own_level_check.py`). The weights were set beforehand.
- **Result.** All make `WM` worse. Moving its day mean halfway to our own ridge model on regional weather: MAE +3.3% (278 nights). Halfway to Chronos-3's: +4.3% (106 nights); to LEAR's: +11% (81 nights). Hourly averages with Chronos-3 or LEAR: +3.9% and +11.9%.
- **Reading.** `WM` already uses this information better than the stand-ins do. Lower error needs information it doesn't have, or a better model on the same inputs. An average with today's members (EXP-048) looks unpromising; Chronos-3 here had `C_all`'s inputs, so Chronos-3 with `WM`'s inputs is still open.
- **Candidates for new, free information**: planned and unplanned plant outages (ENTSO-E), and NED's wind, sun and load forecasts in MW up to 8 days ahead (collected since 2026-12-28).

## 2026-12-30 — Gas prices don't explain `WM`'s remaining error (exploratory)

- **Question (engineer):** could economic information lower the error further? EXP-052 gave the model the TTF gas price without effect. This checks whether the error still follows it.
- **Result** (`scripts/gas_residual_check.py`, 306 nights already read): the correlation between `WM`'s mean error per day and the gas price change over 7 or 28 days, or its level against the context, is 0.07 at most. A linear correction fitted on earlier nights makes MAE 0.5% to 1.0% worse.
- **Not tested:** CO2 (EDH's series was stuck for most of the period), power futures (not collected), and monthly indicators (56 days hold about two values).

## 2026-12-30 — EXP-050: LEAR joins the nightly job; older weather table checked

- **New step** `ml/shadow/update_lear.py`: `E_px` and `E_wx` on production's `t0`, archived in `ml/shadow/exp050_live/`. It rebuilds the weather of every training day each night. A trial on sadalsuud took 41 seconds and 0.3 GB. Approved and merged on 2026-12-30; first nightly run planned for 2026-12-31. It needs the SMARD price file, now in `local/smard/` there.
- **Not the same inputs as the replay.** `E_px` equals the replay exactly on its last night. `E_wx` differs by up to 4 EUR/MWh, because the replay's as-of table (2026-12-12) predates the fix of augur#55. On 27 of 370 days it holds wind or sun of another place than Borssele or Rotterdam. The live step uses the corrected values, as the live `C_all` does. All other values are equal. The training file has also replaced 163 older prices since that snapshot (ENTSO-E or Dutch day-ahead prices for fallback ones).
- **EXP-053 stands.** 17 of its 128 nights are among those days. Without them `WM`'s MAE is still 0.880 of `C_all`'s, and the test passes (`scripts/exp053_old_weather.py`). No scored night of EXP-047 or EXP-052 is among them. Some contexts and LEAR's training days in the replay hold such hours; those were not rerun.
- **Time limits.** Chronos-3's went from 10 to 5 minutes (a normal run takes about 15 seconds), and LEAR got 5. 30 seconds of the 90 minutes are left.

## 2026-12-30 — EXP-054: regional weather and market data join the nightly job

- **New step** `ml/shadow/update_wm.py`: `C_all`'s stored inputs of the night, plus the regional weather and market data of EXP-052. It writes to `ml/shadow/exp054_live/`. Approved and merged on 2026-12-30; first nightly run planned for 2026-12-31. The dashboard doesn't change.
- **Same inputs as offline.** For three past nights (March, July, December) its tables equal the ones EXP-052 and EXP-053 used, all 140,580 values. A test compares the model input with that of EXP-052's runner.
- **Cost.** A trial on sadalsuud took 15 seconds and 1.1 GB. It reads only the EDH files of the last 72 days before `tau`.
- **Time limits.** The nightly limits already filled the 90 minutes that `wait_for_edh.sh` reserves. The Chronos-2 step's limit went from 15 to 10 minutes (a normal run takes under a minute), and the new step got 5.
- **A failure** costs only this arm's night, and alarms as `[ALARM: regional arm failed exit N]`.
- **The planning numbers in the entry** (gain per window and per month, detectable gain) come from `scripts/exp054_power.py`.

## 2026-12-30 (latest) — EXP-052 and EXP-053: weather from the whole region lowers Chronos-2's error by 12%

- **Confirmed result (EXP-053)**: on 128 spring nights that played no part in the choice, Chronos-2 with regional weather and market data (`WM`) has MAE 17.1 EUR/MWh over three days, `C_all` 19.4, Chronos-Bolt 25.3. `WM` is 12% below `C_all` (DM p below 0.001), 11% to 13% on each day ahead, and better in every month. The added series taken from a week earlier make `C_all` worse, so their content does the work.
- **Screening (EXP-052)**: 16 combinations of four input groups on 186 nights, June to December. Main effects on MAE: regional weather −14.2%, market data −1.9%, system data −0.6%, gas −0.1%. Weather and market data pass the rule set in advance. No interaction exceeds 1%. In that period `WM` has MAE 26.6 and `C_all` 31.4.
- **What the groups are**: weather is 8 means over 28 series in NL, Germany, Belgium, Denmark and the North Sea; market is the German price and the load and wind power forecasts of NL and Germany, known up to about `t0`.
- **Gas was the wrong guess**: it does not lower the error of the day means either. A possible reason, not tested: recent power prices already carry it.
- **Spikes stay unsolved**: above 300 EUR/MWh `WM` is still about 100 too low (MAE 111 against 121).
- **Next**: a live arm for `WM`, in a new entry with its own review and go. The dashboard doesn't change.

## 2026-12-30 — EXP-050 replay: Chronos-2 with weather beats LEAR, the published baseline

- **Result**, exploratory, on 81 of EXP-047's 83 vintages: `C_all` has MAE 39.1 EUR/MWh over three days, LEAR with weather (`E_wx`) 46.5, Chronos-Bolt 51.6, LEAR on prices only (`E_px`) 55.1. `C_all` is 16% below `E_wx`, and 15% to 17% below it on each day (DM p 0.012 and 0.020).
- **LEAR forecasts too low**: bias −16 with weather and −25 without. The monthly mean price rose from 75 to 233 EUR/MWh between August 2025 and November 2026, and the bias grows with the training window: −13 at 56 days, −41 at 728 (`E_px`, every fifth vintage). So the replay says little about LEAR in a steady market. In December (8 vintages) `E_wx` equals `C_all`.
- **Weather helps LEAR too**: `E_wx` is 16% below `E_px`. Its 10% gain over Chronos-Bolt doesn't pass the test (p 0.21).
- **Settings stay as pinned**, and the live arms start whatever this shows. The nightly step isn't built; one night takes 25 s on one core.
- **Correction to the addendum**: it says 5 replay vintages lack complete weather. It's 2. The other 3 miss only the doubled hour of 2026-10-25, which the Method averages.

## 2026-12-30 — An unreadable newest price file stops the run

- **Why**: energyDataHub compresses its files from slot 2026-12-30 (energyDataHub#9). In a test on copies, a reader from before augur#56 lost the last day, or every row with the whole archive compressed, and still exited 0. The nightly job was never affected.
- **Change**: `consolidate` now fails, and keeps the old parquet, when the newest price file is unreadable or holds no wholesale price. `decrypt_data_cached.py` no longer falls back to its cache when a correctly signed file is unreadable; it stops the build, as a bad signature does. Failed and garbled downloads still use the cache.
- **Rerunning a commit from before augur#56** needs the current `utils/secure_data_handler.py` copied in.

## 2026-12-29 — Nightly steps leave without Python's shutdown

- **Change**: every nightly step and the smoke gate end through `ml/step_exit.py`, because a finished step could hang while Python shut down. Every step now has a time limit; together they fit the 90 minutes reserved for the run. `consolidate` replaces the parquet in one move, so a killed run leaves the old one whole.
- **No effect on forecasts**: on sadalsuud old and new code gave identical forecasts, score logs, state and parquet, timestamps aside. `update_c2` went from 14 of 150 runs over 12 s to none.

## 2026-12-29 — EXP-051: Chronos-3 joins the nightly job

- **New step** `ml/shadow/update_c3.py`, after the Chronos-2 arms and on their stored inputs, archived in `ml/shadow/exp051_live/`. First nightly run planned for 2026-12-30. The dashboard doesn't change.
- **Its own environment**, `local/venv-chronos3`, so the arms of EXP-047 keep the package versions they started with.
- **What counts as a vintage**: one that counts for EXP-047, with a finite `T_all` made before `t0` from the same inputs file (`scripts/vintage_counts.py`). Fixed before the first night.
- **A failure** costs only this arm's night, takes at most 10.5 minutes, and alarms as `[ALARM: Chronos-3 arm failed exit N]`.

## 2026-12-29 — EXP-051 replay: Chronos-3-small is a little better than Chronos-2, not proven

- **Result**, exploratory, on EXP-047's 83 vintages with the same inputs: MAE 30.6 / 38.8 / 42.8 EUR/MWh on days 1 / 2 / 3, against Chronos-2's 32.4 / 41.1 / 43.4 and Chronos-Bolt's 37.0 / 53.9 / 62.7. Pooled 4% below Chronos-2 (DM p 0.088 and 0.027, so not passed) and 27% below Chronos-Bolt.
- **The start rule passes**, so the live arm may start once its nightly step is reviewed and approved.
- **Power**: 90 live vintages detect a gain over Chronos-2 of 5% to 7%. If the true gain is 4%, the live read will probably be inconclusive on that question.
- **Environment**: `requirements-chronos3.lock` (`chronos-forecasting` 3.0.0), in `local/venv-chronos3` on situla and sadalsuud. The nightly job's environment is unchanged.

## 2026-12-29 — Weather inputs pinned to one location each (augur#55)

- **Change**: wind is always `Borssele_NL`, solar `Rotterdam_NL`, temperature `Arnhem_NL` (`ml/data/consolidate.py`). Before, the parsers took the first Dutch location in the file, so a failed location was silently replaced by the next one. Now that file is skipped for the column, with a warning in the log, and the hours keep the value of an earlier file.
- **Effect on history**, measured on all EDH files: temperature 0 hours changed, wind 382 of 9599 (last on 2026-05-20), solar 146 of 9575 (last on 2026-04-26). No hours lost. EXP-047's inputs start later, so its arms and Stage 1 result are unchanged. Offline experiments on older data won't reproduce exactly from a rebuilt parquet.

## 2026-12-28 — EXP-047 Stage 2 joins the nightly job

- **New step** `ml/shadow/update_c2.py`, after Chronos-Bolt: `C` and `C_all` on production's `t0`, archived in `ml/shadow/exp047_live/`. First nightly run planned for 2026-12-29. The dashboard doesn't change.
- **Feasibility, measured on sadalsuud**: both arms together 23 s and 1.1 GB, against limits of 10 minutes and 8 GB.
- **Same inputs as Stage 1**: on five past `t0` (2026-09-05 to 11-20) the live code built identical `C_all` inputs, and both arms' medians matched the stored ones within 0.001 EUR/MWh.
- **What counts as a vintage**: `t0` at 23:00 Amsterdam, forecast made before `t0`, all three arms finite, 72 ENTSO-E prices (`scripts/vintage_counts.py`). Fixed before the first night.
- **Output format** written down in `docs/output-formats.md`. The archive carries a schema version and is checked before it is saved. It also keeps the night's benchmarks: the profile rule, LightGBM and the last-known-day price.
- **Public and encrypted**: forecasts are readable; inputs and actual prices are encrypted (ADR-011). An input outside wide limits raises an alarm and the night is still saved.
- **Alarms** (augur#54): a skipped Chronos-Bolt step now alarms, and the heartbeat says when the dashboard's forecast is missing.

## 2026-12-28 — Three overdue reads done; the cheap-hour experiments are parked

- **Band fix [2026-11-06]: holds, narrowly.** Coverage 0.757 on 28 live vintages (limits 0.75 to 0.85). The upper side stays low, 0.844 against 0.90.
- **Cheap-hour criterion [2026-10-28]: fails at 28 vintages**, on day 3 only (k6 8.34 against 7.93), within the noise. It no longer decides the dashboard (ADR-010).
- **EDH on sadalsuud [2026-12-11]: 12 of 14 slots, one short of the bar.** ENTSO-E itself had no prices on both missed nights. The move stands.
- **EXP-045 and EXP-046 parked unread.** Both test cheap-hour ranking.
- **Alarm of 12-28 (`t0 jumped 2d`)**: the recovery after EDH's late slot of 12-26. One vintage was lost.

## 2026-12-27 — EXP-047 Stage 1: weather forecasts make Chronos-2 a much better predictor

**Result.** On 83 vintages (t0 2026-08-25..12-08), with weather as known the evening before the run, Chronos-2 with weather and calendar has MAE 32.4 / 41.1 / 43.4 EUR/MWh on days 1 / 2 / 3. Chronos-Bolt has 37.0 / 53.9 / 62.7, the profile rule 55.7 / 62.0 / 64.7. All three gates pass (DM p 0.006 and 0.008 against Chronos-Bolt).

**Where it comes from.** The weather. Chronos-2 without inputs has pooled MAE 48.1, with the calendar alone 48.3, with weather alone 38.6, with both 38.9. Last week's weather makes it worse (55.4). This is the first weather gain here on forecasts as they were known at the time.

**Holidays.** None in the window. On the spring 2026 holidays (not gated) MAE is 24.9 against 33.0.

**Correction.** Chronos-2's weights date from 2025-10-30, not 2026-06-05: that change was a README edit. EXP-028's contamination caveat was stricter than needed.

**Next.** Stage 2 runs `C` and `C_all` nightly, on the engineer's go. Amazon released Chronos-3 on 2026-12-06; it would be a new arm with its own entry.

## 2026-12-27 — EXP-049: a fading shift to the last known price improves the price line, not the cheap hours

**Result.** `S24` adds the profile rule's miss on the last known hour, fading over 24 hours. On t0 2026-08-25..12-08 its MAE is 42.9 / 56.3 / 59.8 EUR/MWh (h1_24 / h25_48 / h49_72) against the rule's 54.7 / 59.3 / 60.5. The first-day gain is 22% (DM p < 0.001 at both lags) and holds in every month. Cheap-hour regret (k6) on h1_24 is 6.32 against 6.12, and equal pooled. G1 and G2 pass, G3 fails: parked, as pre-committed.

**What it leaves open.** `C50`, half the miss as a constant over all 72 hours, was reported and not gated. It cannot change the order of the hours, and its MAE is 44.4 / 55.4 / 60.0. On the discovery window it cost 3-4% on the later days; here it gained there too. The size of the miss follows the price regime, so a new entry should judge it on t0 after 2026-12-08.

**Same day: the engineer made price accuracy the criterion**, in place of cheap-hour regret. `scripts/live_accuracy_compare.py` (descriptive, no gate) scores the live arms on the same 38-39 vintages per block, t0 2026-11-08..12-25. MAE h1_24 / h25_48 / h49_72: profile rule 66.4 / 74.4 / 72.0, `S24` 53.3 / 71.0 / 71.1, LightGBM 51.3 / 66.5 / 70.4, Chronos-Bolt 39.4 / 64.9 / 72.7. Chronos-Bolt against the rule on h1_24: DM p < 0.001, lower on 87% of vintages; on h25_48 p 0.09; on h49_72 no difference.

**The dashboard switched to Chronos-Bolt** (ADR-010), with the profile rule as fallback, chosen in `static/js/modules/forecast-source.js`.

**Not changed.** The nightly job and every pinned Method.

## 2026-12-19 — Price fallback: the best source wins, not the last file (augur#51 item 1)

**What happened.** ENTSO-E published no NL day-ahead prices for delivery day 2026-12-19 (EDH confirmed it with a direct query). Augur filled the day from `epex`, which is the Austrian price: mean 180 EUR/MWh against `elspot`'s 124. It went into LightGBM's target and lags and the FM context. The dashboard's profile rule and all scoring skip fallback hours, so neither was affected.

**What changed.** `ml/data/consolidate.py` ranks `epex` < `elspot` < `entsoe`, within a file and across files (`_combine_prices`). A later file replaces a price only if its source ranks at least as high. Reordering alone was not enough: with a simulated 12-20 file, 12-19 went back to the Austrian price.

**Effect on a full rebuild** (archive plus that simulated file, old code against new): 187 of 10,580 hours change price, none of which had a full ENTSO-E price before. 48 hours (2026-02-15/16 and 03-01/02) move from a fallback to ENTSO-E and become scoreable. Against ENTSO-E's hourly mean, `elspot` has MAE 10.0 and `epex` 26.5 EUR/MWh; `elspot` carries only the first quarter of each hour. LightGBM and FM inputs shift from the 12-20 run on (11-20/21 and 12-19 are in their windows).

**Still open.** EDH fetches `elspot` for the run day only (energydatahub#34), so `epex` can still fill the second day of a slot published before midnight.

**Not changed.** The forecasters, the dashboard's forecast, the gate and every pinned Method.

**Same day, two decisions by the engineer.** The dashboard no longer draws the `epex` trace (augur#23). EXP-045 and EXP-046 are approved and pinned (c932260); neither has run.

---

Entries 2026-10-28..2026-12-13: `docs/archive/model-progress-log-2026-10-28-to-12-13.md` (verbatim). 2026-08-29..2026-09-14: `docs/archive/model-progress-log-2026-08-29-to-09-14.md` (verbatim). Earlier: `docs/archive/model-progress-log-2026-03-to-08-28.md`.
