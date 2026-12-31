# Model Progress Log

Dated investigation log tracking Augur's ML forecasting model performance, diagnosed issues, and improvements.

---

## 2026-12-31 — EXP-056: Chronos-3 with `WM`'s inputs, the nightly step

- **New step** `ml/shadow/update_c3_wm.py`, after the regional one and on the inputs both earlier steps stored. It writes to `ml/shadow/exp056_live/`. A failure costs only this arm's night, and alarms as `[ALARM: combined arm failed exit N]`. The dashboard doesn't change.
- **Same forecasts as offline.** On three past nights (March, July, November) the step gives exactly EXP-055's forecasts (`scripts/exp056_check.py`).
- **Cost.** A trial on sadalsuud took 11 seconds and 1.5 GB.
- **Start.** Approved, reviewed and merged on 2026-12-31. The night of 2026-12-31 was run by hand that day, before `t0`, from the inputs stored at 05:00, so it counts. The first nightly run is that of 2027-01-01.
- **Time limits.** Chronos-Bolt's went from 15 to 8 minutes (it took 10 seconds on 2026-12-31), and the new step got 5. All limits together leave 2 of the 90 minutes.

## 2026-12-31 — EXP-055: Chronos-3 with `WM`'s inputs is 5% better than `WM`, but not in autumn

- **Result.** On 208 nights from January to August, Chronos-3-small with regional weather and market data (`T_WM`) has MAE 17.4 EUR/MWh over three days, `WM` 18.3 (95% interval of the gain: 2% to 8%; DM p below 0.001). The gain is 6% on day 1 and 5% on days 2 and 3. All three gates pass.
- **Autumn: no measurable gain.** On the 106 nights from 25 August to 8 December it is 30.9 against 31.3, 1% lower (p 0.31). In October `T_WM` is worse (28.2 against 26.7).
- **The gains add up.** Against `C_all` on the 208 nights: the inputs alone give 14%, the newer model alone 6%, both together 18%.
- **Spikes stay unsolved.** Above 300 EUR/MWh in autumn: MAE 96 against 97.
- **Next**: a live arm, in a new entry with its own review and go. The dashboard doesn't change.

## 2026-12-31 — ENTSO-E still gives past outage reports as they were published (augur#57)

- **Result.** Yes, for plant outages. Twelve read-only requests with EDH's key. A search by zone and period (`documentType=A80`, `BiddingZone_Domain`) gives only the last version of each report. The same request with the report's id (`mRID`) gives all versions, each with its publish time (`createdDateTime`). Checked on one Dutch report (4 versions) and one German (5 versions), both of March 2026.
- **The period must cover the whole report.** With one day as the period, versions 1 and 2 of the Dutch report were missing, because their expected end lay before that day.
- **Consequence.** What was known on a past night can be rebuilt: first a list of ids per zone, then one request per id. `periodStartUpdate` filters on the last version only when no id is given, so it can't replace that.
- **Cross-border capacity: not usable this way.** `documentType=A61` gives day-ahead values for NL-GB and NL-DE, but its `createdDateTime` is the time of the request. When a value was published, or whether it was changed, can't be seen.
- **Size.** 13,499 reports overlap December 2025 to December 2026 in six zones (Germany 9,157); 10,066 have more than one version. A request by id may span at most a year.
- **Open.** Whether withdrawn reports keep their earlier versions. ENTSO-E's bulk files were not checked: their guide refused automated reading.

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

---

Entries 2026-12-19..2026-12-29: `docs/archive/model-progress-log-2026-12-19-to-12-29.md` (verbatim). Entries 2026-10-28..2026-12-13: `docs/archive/model-progress-log-2026-10-28-to-12-13.md` (verbatim). 2026-08-29..2026-09-14: `docs/archive/model-progress-log-2026-08-29-to-09-14.md` (verbatim). Earlier: `docs/archive/model-progress-log-2026-03-to-08-28.md`.
