# Model Progress Log

Dated investigation log tracking Augur's ML forecasting model performance, diagnosed issues, and improvements.

---

## 2026-12-28 (latest) — EXP-047 Stage 2 joins the nightly job

- **New step** `ml/shadow/update_c2.py`, after Chronos-Bolt: `C` and `C_all` on production's `t0`, archived in `ml/shadow/exp047_live/`. First nightly run planned for 2026-12-29. The dashboard doesn't change.
- **Feasibility, measured on sadalsuud**: both arms together 23 s and 1.1 GB, against limits of 10 minutes and 8 GB.
- **Same inputs as Stage 1**: on five past `t0` (2026-09-05 to 11-20) the live code built identical `C_all` inputs, and both arms' medians matched the stored ones within 0.001 EUR/MWh.
- **What counts as a vintage**: `t0` at 23:00 Amsterdam, forecast made before `t0`, all three arms finite, 72 ENTSO-E prices (`scripts/vintage_counts.py`). Fixed before the first night.
- **Output format** written down in `docs/output-formats.md`. The archive carries a schema version and is checked before it is saved. It also keeps the night's benchmarks: the profile rule, LightGBM and the last-known-day price.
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

## 2026-12-13 — ARF-free run confirmed; EDH gate probe retired; CQR read rebuilt from git snapshots

**What changed.** The first nightly run without ARF (c912bea) was clean, so augur#32 is closed. `wait_for_edh.sh` lost its `publish-failure` probe (augur#49): since EDH collects on sadalsuud, a failed collection opens no GitHub issue. Its GitHub-era header is archived in `docs/archive/wait_for_edh-header-2026-12-13.md`. The units on sadalsuud were reinstalled (Description and `alert.conf` no longer name ARF). `scripts/cqr_live_check.py` reads the [2026-11-06] check from git snapshots, and its population now starts at `t0` 2026-11-07 22:00: the 11-06 vintage was made before the fix.

**Not changed.** Gate readiness logic, the forecaster, the dashboard and every pinned Method.

## 2026-12-12 — EXP-045/046 drafted and reviewed; EXP-046's input built at production's information time

**What changed.** Both drafts are in `docs/experiment-drafts.md`, unpinned, awaiting the engineer's read (augur#50). Codex, Fable and Vibe reviewed them. The finding that mattered: production labels `t0` about 18 hours after the run that makes the forecast, so weather read at `t0` is about a day fresher than deployment has (Fable, measured on the as-of table). EXP-046 now reads weather as known at `t0 − 24h`.

**Input.** `ml/data/asof.py` gained `--horizon-hours` (`c474670`). The 96-hour commit-availability table was built on sadalsuud (`asof_commit_h96_2026-12-12.parquet`, sha256 `cabced38…`). It equals the 72-hour build on all 2,825,134 shared rows. Step 0 at `t0 − 24h`, run as a feasibility pre-check before the pin with no outcome read, covers 0.977 / 0.971 / 0.965 of 311 vintages per block (`ml/shadow/exp046_step0/summary.json`).

**Not changed.** Production, the dashboard and every pinned entry.

---

## 2026-12-12 — Metric audit: Spearman tracks cheap-hour regret, MAE weakly, amplitude not at all (R1 B3)

**What was measured.** `scripts/r1_metric_audit.py`, descriptive and never a gate, on EXP-044's population after its gated read: five arms on the same 806 blocks. Within a block, when one arm has the higher Spearman, it also has the lower k6 regret in 73% of 3,621 arm pairs; lower MAE agrees in 60% of 3,645, an amplitude ratio closer to 1 in 55%. Pooled over blocks and arms, k6 regret has rank correlation 0.64 with 1 − Spearman, 0.32 with MAE and 0.13 with the amplitude gap.

**Limit.** All five arms are profile variants with mean amplitude ratios between 0.98 and 1.09, so this population cannot show what amplitude does for a forecast that flattens the day, as LightGBM does. It need not: `score_block` depends only on the order of the hours, so a flat forecast ranks exactly as it would rescaled (found while drafting EXP-045). The amplitude gap tracks regret only as far as it travels with a wrong order. EXP-045 therefore asks whether LightGBM's ordering adds to the profile's.

**Use.** Spearman per block is the better secondary metric for future entries' reporting; MAE stays the level guardrail (ADR-007). Nothing pinned changes.

## 2026-12-12 — EXP-044: weather-chosen neighbour days rank worse than recent ones

**Result.** The runner was frozen in `23d8210` before the read; it checks by sha256 that it reads the parquet and as-of table Step 0 read. Over t0 2026-02-01..12-08 (264-276 scored vintages per block, 806 blocks pooled), the five days whose wind and GHI forecast for the block most resemble the target's (`A_known`) have pooled k6 regret 5.69 against the shipped rule's 4.47, worse in every block (5.34/5.69/6.05 vs 4.32/4.37/4.74), DM p 0.96. G1 and G2 fail; the verdict is `rejected`.

**Which alternative fired.** Alternative 1, inert as a key too. The same selection on the overwritten weather (`A_overwritten`) fails the same way (5.71, p 0.97), so the honest data is not what sinks it. On the third of blocks whose forecast weather differs most from the rule's neighbours, where weather should help most, the gap is wider: 6.72 against 5.10. This is the fifth independent negative for weather inputs in this project, and the first as a similarity key.

**The level guardrail passed by a wide margin.** G4: `A_known`'s MAE is 33.1 against `R`'s 37.1 (ratio 0.89; `A_overwritten` 0.88), while it ranks worse. Read together, weather-similar days carry the price level better and the daily shape worse; that reading is an interpretation, not a test. Averaging all eligible days (`P_all`, k6 7.59) ranks worst of all, consistent with more days blurring the shape (compare EXP-043's `N7_dt`, whose edge did not survive its full population).

**Consequence for R1.** The shape should come from the recent same-type days, as now; a weather term can only earn its place on the level. That is a hypothesis for EXP-046 to pre-commit, not a finding: no level-only arm was scored here.

## 2026-12-12 — As-of covariates: weather reaches 72h, ENTSO-E's load and wind forecasts stop at lead 23

**What was built.** `ml/data/asof.py` (R1 item A1) rebuilt the seven covariate columns as known at each daily t0 from 2025-12-01 to 2026-12-08, on sadalsuud from a separate clone at `95b3283`; only the derived tables left the host (`~/lab/augur/data/asof/`, sha256 in the manifests). No parse failures, no value from a file issued after its t0. Two availability modes: the filename stamp (EXP-044's definition) and max(stamp, first commit), which also catches EDH's `_235959_` backfills.

**EXP-044 Step 0 (gated, R1 item A2).** Over 311 vintages from 2026-02-01, the share with all 24 slots of both `wind_speed_80m` and `solar_ghi` known at t0 is 0.997, 0.994 and 0.990 for h1_24, h25_48 and h49_72. All three blocks are testable, so EXP-044 continues to its scoring (`ml/shadow/exp044_step0/summary.json`).

**Reach of the other columns (reported, not gated).** `temperature` reaches 72h in most vintages (block shares 0.91-0.92). `load_forecast` and `wind_gen_forecast_mw`, ENTSO-E's day-ahead forecasts, end at lead 23 at best (median 22): known at 23:00 UTC they cover the next local day only, so no block is complete and nothing from them reaches 25-72h. `solar_gen_forecast_mw` (NED) and `gas_ttf_eur_mwh` have no hour after t0. The availability mode makes no material difference to any share.

**Optimism of the old harness (R1 item A3).** The overwritten value the parquet keeps differs from the known-at-t0 value by a mean of 1.3, 1.7 and 1.9 m/s for wind speed (0.31, 0.41 and 0.45 of its standard deviation) per block, 31-41 W/m² for GHI (0.14-0.19 sd) and 0.5-1.0 °C for temperature. ENTSO-E's day-ahead load and wind forecasts are not revised: their gap is zero. Every earlier backtest with weather columns had fresher wind than the live job; the size of that advantage is now known.

**Consequence for R1 Phase C.** A residual-load term for 25-72h cannot come from ENTSO-E's forecasts. EXP-046 has to derive it from weather (wind speed through a power curve, GHI, temperature for demand), and say so in its pre-commitment.

## 2026-12-12 — EXP-043: seven day-type matches pass the gates on a thin population, and the calendar axis closes

**Result.** Research programme R1 item B1 (`docs/research-programme-r1.md`). The runner was frozen in `eddc62a` before the read; its harness rebuilt EXP-036's `N5_dt` at MAE 24.3465 on all 15,754 rows. Stage A (t0 2025-12-08..2026-08-21, 654 blocks) put `N7_dt` below the shipped rule `R` on pooled k6 regret (2.30 vs 2.46) and `N5_dt5` (2.66) and `SL5` (3.35) above it. Stage B (t0 2026-08-25..12-08) read `N7_dt` once: k6 8.73 vs 10.17, lower in every block, DM p 0.046, MAE ratio 0.95. All three pre-committed gates pass.

**Why the recommendation is not to adopt.** Under the Method a pass makes `N7_dt` a candidate and adoption the engineer's call; it is `parked` pending that call. The Method scores only blocks where all four arms are defined. `SL5` needs 24 complete hours around each source, and the confirmation window has seven runs of missing or non-ENTSO-E prices (ten local days), so the gated population kept 122 of the 270 blocks where `R` and `N7_dt` are both defined, over 69 vintages. On all 270 (`scripts/exp043_posthoc_two_arm.py`, run after the gated read, reported and never gated), `N7_dt` is ahead by 0.09 EUR/MWh, under EXP-037's 1.0 materiality bar, with p 0.42, and is worse in h25_48. The gated pass is real under the Method and does not hold outside its population. Adopting it would take a new entry on the two-arm population with fresh vintages, after EXP-041 is read, as EXP-043's own sequencing requires.

**What it closes.** The selected arm is the one with more days, so Alternative 2 applies: what helped, where anything did, is `k`, not the calendar. A finer calendar (`N5_dt5`) and a shape/level split with the finer calendar's shape (`SL5`) rank worse than the shipped rule on both windows: Alternative 1, recency beats resemblance. The calendar axis is closed for price-only profiles at this window. `y` and every arm read `load_price_history` (ENTSO-E hours only), the series the shipped rule reads.

**Lesson for R1's entries.** A population defined as "every arm defined" lets the arm with the strictest data needs choose which blocks are scored. Phase C entries name the population per comparison instead.

## 2026-12-12 — ARF leaves the nightly job (augur#32, step 2 of 2)

**What changed.** `daily_update.sh` no longer runs `python -m ml.update` or commits ARF's artifacts; `ml/models/state.json`, `river_model.pkl` and `static/data/augur_forecast.json` stay in the tree, frozen at 2026-12-12; ARF's archives in `ml/forecasts/` are gitignored and exist only on sadalsuud. The commit subject loses its `ARF OK |` prefix and the `[ALARM: ARF forecast Nh]` guard; the heartbeat loses its two ARF patterns. `read_surcharge` drops ARF's seed (cache, else 95.0), and the surcharge line becomes `SURCHARGE <v> derived|fallback`. The Model tab is hidden (its button removed, panel `hidden`); re-sourcing it is separate work. `memory/ml-decisions.md` moved to `memory/archive/`; ADR-006's status line marks ARF's backup role superseded.

**Eval log.** Rows from 2026-12-12 omit `arf_mae`, `arf_mae_at_low_price`, `arf_peak_hour_mae` and `peak_hour_mae_delta`; absent means after the retirement, not a failure. `lightgbm_peak_hour_mae` was scored only on hours ARF also predicted; it is now scored on all of a row's hours that fall on a weekday 16–19 UTC. Since 2026-05-01 it was null on 32 of 134 weekday-dated rows (5 of 20 in November). Some of those are ARF's archive missing the peak hours, and some are rows whose 24 scored hours fall on a weekend (2026-11-19 and 2026-12-11, for example), which stay null. So its null rate drops at this date, but not to zero.

**Offline scripts.** `find_arf_archive_for_day` and `load_arf_predictions` stay in `evaluate_shadow.py` for `scripts/exp012_evaluate.py`. `scripts/m4_method_run.py` (EXP-014's closed verdict) indexes the ARF keys and raises `KeyError` on rows from 2026-12-12; it is only valid on its May window. The job now commits `--allow-empty`: ARF's pickle used to guarantee a staged change, and without one a night where every step failed would have dropped its alarms with the commit.

**Not in this batch.** The gate parts of augur#49 (the dead `publish-failure` probe, the GitHub-era header in `wait_for_edh.sh`): a second pipeline change, so a separate night.

## 2026-12-11 — EDH collects on sadalsuud

**No model or forecast logic changed.** EDH's collection moved from GitHub Actions to sadalsuud (energydatahub `672dd914`; 19:30 Dutch time, hourly retries), because GitHub started it up to 17 hours late. Test of the move: `docs/hypothesis-log.md` [2026-12-11]. The 2026-12-11 vintage was recovered by a manual rerun (`56c5517`).

## 2026-12-10 — The job publishes at 05:00 Dutch time

**No model or forecast logic changed.** The timer moves from 16:30 UTC to 05:00 Europe/Amsterdam, and the gate's deadline from 03:00 to 05:00 UTC (`0f1394a`; engineer). Why: GitHub started EDH's crons 11–15h late and two nights timed out (12-08, 12-10). The 12-10 vintage was recovered by a manual rerun at 06:57Z (`58dba21`). The dashboard no longer updates in the evening, so most of h1–6 has passed when a forecast appears; `t0` and the features are unchanged.

## 2026-12-08 — The EDH gate judges freshness by EDH's slot date (augur#46)

**No model or forecast logic changed.** `scripts/wait_for_edh.sh` clause (c) now asks "`slot_date` >= this run's slot" when EDH's report carries a valid `slot_date` (run slot = most recent 16:30Z, as `daily_slot_done.sh`), and falls back to arrival time otherwise (`50b542f`). It changes nothing until EDH ships the field (decided there 2026-12-08: `slot_date`, three cron lines, a full-publish same-slot guard; `memory/upstream-edh.md`). Stale markers name the slot (`stale (slot D < run slot R)`), and the heartbeat folds them into `edh-stale-accepted`. A grace of 8760h or more still switches clause (c) off on both paths.

**Why.** 2026-12-08's vintage was lost to the 03:00Z deadline (EDH published 03:05Z). Arrival time can't say which slot a late publish belongs to, so augur#46's own diagnosis of 12-02 was probably wrong (an 11:56Z publish was likely the 12-01 slot, published late).

**First 3.14 run (2026-12-07 16:30Z).** Every step returned rc=0; the only alarms were the EDH gate timeout and its consequences.

## 2026-12-07 — sadalsuud runs Python 3.14; the package set is unchanged

**No model or forecast logic changed.** Infra moved sadalsuud to Ubuntu 26.04.1 on 2026-12-07 (infra `0c86a6f`, record sadalsuud R8), which replaced system Python 3.12.3 with 3.14.4 and left the venv without its packages. The venv is rebuilt with `scripts/bootstrap_venv.sh --dev` from `requirements.lock`. A wheel-only install of the full lock resolves on 3.14, so the versions are the ones from before (river 0.25.0, pandas 2.3.3, numpy 2.5.0, lightgbm 4.6.0, torch 2.15.0+cpu, chronos-forecasting 2.3.1). situla already ran 3.14, so dev and production now match.

**Checked on sadalsuud, 2026-12-07.** `river_model.pkl` unpickles and `shadow_model.pkl` loads with its HMAC verified. All ten steps of `daily_update.sh` exit 0 in a copy of the repo, from the smoke gate through the Chronos-Bolt shadow and its regret pass, with a 56-day retrain on 1158 rows. `pytest tests/` gives 520 passed and 1 failed; the failure is the pin below. The first real run is the one scheduled for 2026-12-07 16:30 UTC.

**The deploy venv needs `--dev`.** The smoke gate in `daily_update.sh` needs pytest and skips with a WARN in the log when it is absent, so a runtime-only rebuild turns the gate off without an alarm.

**Audit pin.** `PRECOMMIT_REV` in `scripts/audit_registry.py` pointed at `4024420`, the pre-rebase original of `6713a7e` (same patch, and `docs/experiment-backlog.md` is the same blob at both). It was on no branch, so check 5 fails in a clone that lacks the object, as sadalsuud's does. The pin is now `6713a7e`, and the default pin takes the same ancestry test as the per-entry pins (augur#42; it was seeded into the cache and skipped it). Tag `precommit-2026-08-29` (pushed) keeps `4024420` reachable for the registry and hypothesis-log entries that cite it by hash.

**Open.** Under numpy 2.5, pandas 2.3.3 raises a DeprecationWarning ("the 'generic' unit for NumPy timedelta") inside its own `pd.Timedelta(days=N)` and `pd.Timedelta(hours=N)` constructors, so these calls warn throughout the repo (90,485 warnings in `pytest tests/` on sadalsuud, the same count on situla). It was not measured under 3.12. numpy announces it as a future error; the lock has to move pandas before it moves numpy.

## 2026-12-04 — Heartbeat dedup covers the EDH gate markers; the gate's freshness clause is next

**What changed.** `scripts/heartbeat_check.sh` `marker_kinds` maps `EDH publish Nh stale accepted`, `EDH <feed> short N/M accepted` and `EDH publish FAILED upstream` to one kind each (`82dc16e`, tests in `TestEdhAcceptedMarkerShapes`). Their numbers had entered the fingerprint, so each morning mailed as a new episode.

**Not fixed.** From 11-24 to 12-04 it mailed on 10 of 11 mornings (9 alerts, 1 recovery), and most alerts were real changes of kind, driven by EDH's swinging start lag. Clause (c) of the gate misreads a same-day publish that lands before 16:30Z as stale (12-02: held 8h, then `t0 jumped 2d`): augur#46. Option C (late-but-complete as `[NOTE:]`) is the engineer's call.

## 2026-11-28 — The EDH gate holds a stale report 8h, not 4h

**What changed.** `scripts/wait_for_edh.sh`: `STALE_HOLD_HOURS` defaults to 8, no longer tied to the 4h short hold. GitHub started EDH's new 13:23 cron ~9h late (publishes 22:09–22:39Z on 11-25..11-27), so the old 20:30Z cutoff accepted the previous night's report every night (`[ALARM: EDH publish 17h stale accepted after 4h]`) and the dashboard ran a day behind. The hold now ends ~00:30Z; the 03:00 deadline and the reserve-adjusted timeout cap (~03:30Z) stay. A report both stale and short now waits out the stale hold too (it was taken at the 4h short hold). Hours knobs parse as decimal (`08` used to exit the gate with 1). **Heartbeat** 30h → 20h: a run can now commit after midnight, and 30h then missed the next silent slot (Codex review). Cost: a night with only yesterday's report gets its forecast ~4h later. The real fix is external dispatch (their #67, augur#25). No model changed.

## 2026-11-16 — The consumer surcharge leaves ARF (augur#32, step 1 of 2)

**What changed.** `ml.update.derive_surcharge` moved (same rule; non-finite results now rejected) to `ml/shadow/surcharge.py`, run as its own non-fatal step after consolidate. It caches `ml/models/shadow/surcharge.json`; `update_shadow`, `update_profile` and `update_fm` read it via `read_surcharge` (cache, else ARF's `state.json` seed, else 95.0). While ARF still runs, a mismatch with ARF's same-night value is a `[NOTE:]`, as is a fallback night (no overlap; `derived_at` keeps the last real derivation); a failed step or malformed output is an `[ALARM:]`. A valid cache never reads ARF, and non-finite values are rejected (review 2026-11-16, Codex).

**Parity (sadalsuud, read-only, 2026-11-16).** 110.85 from `261115_204418_energy_price_forecast.json`, ARF's cache 110.85.

**Step 2 (engineer, 2026-11-16: two steps, hide the Model tab).** After a few NOTE-free nights: drop `ml.update` from the job, the `arf_*` eval arm, ARF markers and heartbeat patterns, the seed fallback; hide the Model tab; archive `memory/ml-decisions.md`; mark ADR-006's ARF role superseded.

## 2026-11-08 — The first ADR-009 night skipped the profile step; the FM gate moves to the profile rule (EXP-041)

**What happened.** The 2026-11-07 run pulled the ADR-009 commit at `daily_update.sh:62`, resumed misaligned in the changed script (bash reads by byte offset) and never ran `update_profile`. The unset `PROFILE_RC` read as OK, so there was no alarm. The dashboard kept the manual-deploy forecast (`t0` 11-07 22:00). Fix: the job re-execs once on its pulled script, and `[ALARM: profile forecast t0 behind shadow]` asserts on the artifact. Deployed to sadalsuud by hand pull before the 2026-11-08 run started (gotcha-log 2026-11-08, RUNBOOK "Monitoring").

**Decision (engineer, 2026-11-08).** The FM's skill gate and band guardrail compare against the profile rule, the incumbent since ADR-009, not the LightGBM shadow: EXP-041 in the backlog, runner `scripts/exp041_fm_vs_profile.py`. LightGBM is reported, not gated. No model or forecast changed.

**Instruments.** `scripts/vintage_counts.py` replaces the hand-counted trigger table (the 11-06 count read eval days, 7, where 6 vintages were fully realised). Audit check 6 pins all 17 pre-committed hypothesis-log Methods.

## 2026-11-07 — The dashboard shows the day-type profile rule (ADR-009)

**What changed.** A new step, `python -m ml.shadow.update_profile`, runs right after `update_shadow` on its `t0`. It writes `static/data/augur_forecast_profile.json` (shadow schema, consumer fields), and `dashboard.js:loadAugurForecast` now reads it. LightGBM keeps running unchanged as a shadow. Failure is `[ALARM: profile forecast failed rc=N]`. Why: live k6 regret 11.6/11.0/10.0 (LightGBM) vs 5.8/5.6/5.9 (rule) per block since 2026-09-14 (ADR-009, augur#37).

**Choices worth keeping.** The rule is `naive_profile_prediction` itself, so the dashboard shows the scored arm. Bands are P10/P90 of the rule's own errors over the last 28 days per block. A built-in NL calendar covers the forecast window, because the parquet's holiday flag stops at `t0`; it's pinned to the parquet's flagged dates. Holidays with fewer than 5 earlier holidays in reach (Christmas, New Year) pool with weekends instead of leaving a 24h hole.

**Rehearsal (situla, sadalsuud's parquet and state, `t0` 2026-11-07T22:00Z).** 72 of 72 hours, 1.2s, 672 residuals per block. Band P10/P90 about −85/+120 EUR/MWh, mean width 207 vs LightGBM's 106. Rendered in headless Chromium with the legend and caption line. The seed file committed with the change is this run's output.

## 2026-11-07 — Chronos-Bolt live shadow built (EXP-021a Stage 3)

**The dashboard reads nothing new.** A new last step in the shadow block, `python -m ml.shadow.update_fm`, forecasts on production's `t0` and writes `static/data/augur_forecast_fm.json`, `ml/models/shadow/fm_state.json` and, through `regret.py --model-arm fm`, `ml/shadow/fm_regret_log.jsonl`. The forecast JSON is committed, so Hugo serves it publicly like its siblings. The step is non-fatal, runs under `timeout -k 30 900`, and reports `[ALARM: FM shadow failed exit N]`.

**Choices worth keeping.** The context ends at t0 − 1h because production's features are shifted one row, the offset EXP-038/039 measured. Weights are pinned to revision `5d9f166` and loaded offline. FM regret has its own log because a block is logged once, so a shared row would hold a null for good after one failed night. `augur_forecast_fm.json` needed a `.gitignore` negation: `git add` on an ignored path fails, and under `set -e` that would have lost the production commit.

**Rehearsal (situla, 2026-11-07, Python 3.12, clean bootstrap from `requirements.lock`, sadalsuud's parquet and state).** One real forecast took 6.4s including imports and model load, peak 1.4 GB, offline, with lightgbm and torch in one process. Same schema, `t0` and 72 timestamps as production; context 1319 present, 24 missing. No existing pin changed (33 added, venv 1.7G, no CUDA packages). torch stays out of `requirements.txt` because Netlify may install that file (augur#35). This doesn't yet cover sadalsuud's own venv.

**Reading it.** The first vintages run at q = 0, so FM band width isn't comparable with production's until CQR warms up. See the 2026-11-07 addendum in `docs/archive/hypothesis-log-resolved.md` [2026-08-29] and the promotion criterion at [2026-11-07] (archived there 2026-11-16).

## 2026-11-06 — CQR stops scoring its own widening

`compute_cqr_q` scored the stored bands, which already included each day's `q`. EXP-015 recorded this on 2026-06-12, but it dropped out of the index on 2026-10-16 and its cost was never measured. After a wide spell the scores went negative, `q` clipped to 0 and the band collapsed: `last_cqr_q` went from 72 on 10-29 to 0 from 11-03.

The fix scores the sorted, unwidened quantiles (`unwidened_bands`). `p50`, the forecast and the widening step don't change. On a 130-day replay, pooled band coverage goes from 0.703 to 0.788, lower side 0.852 to 0.887, upper side 0.851 to 0.901. Median width rises 17% (113 to 132 EUR/MWh) and Winkler is level (216.2 to 214.6). Since the 2026-09-13 anchor shift width rises 24% (144 to 178) with Winkler level; on November's 288 rows it rises 84% and Winkler worsens (185.7 to 198.2). This removes a defect; it doesn't improve the score. The pre-committed guardrail passes by construction, so it isn't evidence: `docs/hypothesis-log.md` [2026-11-06]. Live check after 28 post-deploy vintages.

**Reading across a deploy:** coverage in `eval_log.jsonl` and band width in `calibration_history` change at the deploy date for this reason, not because the model changed. The confound also touches augur#19 and any before/after coverage comparison. On the first run `q` steps from 0 to about 27. A rollback would probably collapse `q` for up to 7 days, because the old code would score the newly wider stored bands (reasoned, not measured).

## 2026-10-28 — Live cheap-hour regret: hours 25–72 were never scored, and the profile floor ranks twice as well everywhere

**No model or forecast logic changed.** A new nightly step, `python -m ml.shadow.regret`, appends k3/k6 cost regret per 24-slot horizon block (h1_24, h25_48, h49_72) for the shipped `p50`, the carry and the EXP-036 profile to `ml/shadow/regret_log.jsonl`. It is its own step in `daily_update.sh`, and a failure rides the subject as `[ALARM: regret pass failed rc=N]`. It serves the product criterion pre-committed in `docs/hypothesis-log.md` [2026-10-28].

**Why it could not live in `eval_log.jsonl`.** A day is logged once, as soon as 24 hours are realised, so every eval row covers horizons 1–24 (`naive_min/max_horizon_h` = 1/24 on every recent row). Hours 25–72, where EXP-037 found the amplitude collapse, have never been scored live. Every live MAE or skill number quoted from `eval_log` is an h1_24 number.

**First reading** (backfilled from the committed states of 2026-10-14 and 2026-10-28; vintages with t0 ≥ 2026-09-14 where all three arms are complete; 36–38 per block; mean k6 regret, EUR/MWh):

| block | LightGBM | carry | profile | LightGBM amplitude | realised amplitude |
|---|---|---|---|---|---|
| h1_24 | 12.32 | 10.68 | 6.37 | 31.6 | 51.8 |
| h25_48 | 11.03 | 11.09 | 6.25 | 23.8 | 54.1 |
| h49_72 | 9.65 | 11.63 | 6.40 | 20.5 | 54.4 |

Descriptive, not a gate (the criterion gates a future shadow, not the incumbent). It reproduces EXP-037's mechanism live: the shipped forecast carries 40–60% of the real daily swing, and the seven-line profile floor picks cheap hours about twice as well as production in every block. Re-derive from the log: rows with `date >= 2026-09-14`, not `incomplete`, and non-null `naive_regret_k6` and `profile_regret_k6`.

**Blocks that can never complete** (a withheld or non-ENTSO-E hour) are logged once as `incomplete: true` with their slot count, 48h after the block's last hour, rather than dropped silently. 9 of 126 rows at backfill.

---

Entries 2026-08-29..2026-09-14: `docs/archive/model-progress-log-2026-08-29-to-09-14.md` (verbatim). Earlier: `docs/archive/model-progress-log-2026-03-to-08-28.md`.
