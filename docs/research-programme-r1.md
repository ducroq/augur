# Research programme R1: beat the profile rule on cheap-hour ranking

**Closed 2026-12-28.** Its criterion, cheap-hour ranking, no longer decides (ADR-010). Next experiments: `docs/sota-2026-12.md`.

Approved by the engineer on 2026-12-12. Results
go to the registry and `docs/model-progress-log.md`, not here. Changing the plan is an edit to this file with a
dated note; a pre-committed Method is never changed through it.

## Context

**Update 2026-12-27:** the criterion is now price accuracy and the dashboard shows Chronos-Bolt (ADR-010); the bar below is the one R1 was written with.

The dashboard shows the day-type profile rule (ADR-009): the mean of the same hour over the last 5 matching
day types. It ranks cheap hours about twice as well as LightGBM, and it is the bar. The literature passes of 2026-12-12
(`docs/epf-sota-review-2026-12.md`) give the input:
- covariate gains depend on inputs as known at the cut-off;
- the structures that work keep a good daily shape and adjust the level;
- Chronos-2 is the licensable covariate FM.

The binding gap: our training table (`ml/data/consolidate.py`) keeps only the latest forecast per hour, and
its forecast columns end about 26h past the snapshot. So no covariate claim has yet been tested on honest
data, for the 25-72h blocks the product needs.

**Intended outcome of R1** (decided: foundations + cheap tests; decrypt on sadalsuud):
- an as-of covariate table;
- a coverage verdict on which blocks can carry covariates;
- read verdicts for two price-only experiments;
- the covariate experiments pre-committed, so R2 can run them.

## Fixed rules for every experiment in R1

- **One bar.** A challenger replaces the profile rule only under `docs/hypothesis-log.md` [2026-10-28]:
  mean k6 regret at or below the profile's in every block (h1_24, h25_48, h49_72). For a swap, ADR-007 adds
  its guardrails: the calibration guardrail and a level guardrail (MAE not more than 2% worse). Each entry
  names its own gates within that frame.
- **Pre-commit before reading.** Each experiment is an `## EXP-NNN` section in `docs/experiment-backlog.md`
  (or unparked unedited from `docs/archive/experiment-backlog-parked.md`). Its pin goes in
  `PRECOMMIT_REV_BY_ID` (`scripts/audit_registry.py`) in the following commit. Its runner
  `scripts/expNNN_*.py` is written before the read, with the pre-commitment in its docstring. Results go to
  `experiments/registry.jsonl` and `docs/experiment-results*` via `scripts/render_results.py`.
- **Declare what is known.** Each new entry's "What is known before writing" names the 21-vintage regret read
  of 2026-12-12 (profile 6.6/10.8/7.4, LightGBM 14.9/21.9/25.3, FM 5.3/9.4/7.0 since 11-12).
- **Shared scoring, no copies.** Use:
  - `ml/shadow/regret.py:score_block` (24 slots, k3/k6, stable ties);
  - `ml/shadow/metrics.py:diebold_mariano` (HAC lags 5 for pooled blocks, as EXP-043/044);
  - `ml/shadow/update_profile.py:predict_hour`, `nl_holidays` and `weekend_pool` for the incumbent `R`;
  - `ml/shadow/evaluate_shadow.py:naive_source_timestamp` for the walk start.
- **Production untouched.** Everything in R1 is offline. Nothing changes `scripts/daily_update.sh` or the
  dashboard. The one-pipeline-change-per-night rule therefore does not bind R1 against augur#49.

## Phase A: foundations (no outcome data read)

### A1. As-of covariate table: new module `ml/data/asof.py`

- **Definition** = EXP-044's "known at t0", so A1 is also EXP-044 Step 0's builder. For each t0 (daily
  23:00 UTC), read EDH files whose filename stamp is at or before t0. A stamp without a zone is read as UTC,
  the conservative reading. Parse them with `consolidate`'s own parsers (`parse_wind_file`,
  `parse_solar_file`, `parse_load_file`, `parse_wind_generation_file`, `parse_solar_generation_file`,
  `parse_weather_file`, `parse_gas_price_file`, `parse_price_file`). Later files overwrite earlier ones, and
  the read stops at t0.
- **Output.** A long table `(t0, target_ts_utc, column, value, source_file, source_stamp)`, plus a wide view
  for the 72 target hours after t0 and the 56 days of history before it.
- **Scope.** First the two EXP-044 variables (`wind_speed_80m`, `solar_ghi`). Then the remaining
  covariates: load forecast, wind and solar generation forecasts, TTF, and DE price if the price file carries
  it (to check in `_merge_wholesale`).
- **Where it runs.** On sadalsuud, which holds the keys (engineer's choice):
  - a separate clone `~/research/augur` at the commit under test, using production's venv read-only;
  - reads `~/local_dev/energydatahub/data`;
  - `nice -n 19`, never inside 04:00-06:30 Dutch time.
  - Only decrypted, derived parquet leaves the host: `rsync` to situla
    `~/lab/augur/data/asof/asof_<date>.parquet` with a manifest of sha256, commit and file count.
  - Scoring runs on situla.
- **Tests (`tests/test_asof.py`).**
  - No row uses a file stamped after its t0. A seeded positive must fail it: a file one minute after t0.
  - Overwrite order holds.
  - A zone-less stamp is read as UTC.
  - Reuse fixtures in the style of `tests/test_surcharge.py`.

### A2. EXP-044 Step 0 (unpark EXP-044 unedited; Method fixed 2026-11-16)

- Per block, the share of vintages whose 24 slots have both variables. A block is testable iff the share is
  at least 0.90.
- If neither h25_48 nor h49_72 is testable, EXP-044 stops there, as written.
- **Descriptive extension, not gated:** the same coverage table for every A1 covariate. Coverage is not
  outcome data, so the Phase C entries may be written after reading it.

### A3. Optimism measure (descriptive)

On the A1 covariates, report the gap between as-of and overwritten values per horizon (MAE between them).
That is the "freshness" every earlier covariate backtest carried. Record it in `docs/model-progress-log.md`.

## Phase B: price-only experiments (independent of A; run in parallel)

### B1. EXP-043, unparked unedited

Finer calendar, more days, and the `SL5` shape/level split, against `R`. Stage A discovery runs on
2025-12-08..2026-08-21, Stage B confirmation from 2026-08-25. Its harness check must first reproduce
EXP-036's `N5_dt` MAE of 24.3465. Data: the newest parquet snapshot in `~/lab/augur/data/`, refreshed from
sadalsuud first, with name and sha256 recorded. Minutes on situla.

### B2. EXP-045, new entry: amplitude diagnostic

- **Question:** does LightGBM hold ranking information its flattening hides?
- **Arm:** LightGBM p50 z-scored within each block, times the profile's within-block standard deviation;
  ranked against `R`.
- **Data:** vintage p50 from the git history of `ml/models/shadow/shadow_state.json`, `calibration_history`.
  `scripts/replay_cqr_unwidened.py` already rebuilds from git snapshots; reuse its loader. The profile comes
  from `predict_hour`.
- **Use of the result:** diagnostic only. A pass opens a new entry for a rescaled-LightGBM arm; it never
  swaps anything.

### B3. Metric audit (descriptive, no entry)

- Across arms and days in `ml/shadow/regret_log.jsonl` and `fm_regret_log.jsonl`, find whether amplitude
  ratio (arm/realised) and Spearman predict k6 regret better than MAE does. Most fields are already logged;
  the profile's amplitude is computed from its snapshots.
- It cannot change any pre-committed gate. At most it proposes a gate metric for a future entry.

## Phase C: write the covariate entries (end of R1; run in R2)

Written only after A2's coverage table. Each new entry declares the coverage it was written against.

- **Note 2026-12-12, after A2:** ENTSO-E's day-ahead load and wind forecasts known at t0 end at lead 23, and NED solar and TTF have no forward hours (`ml/shadow/exp044_step0/summary.json`). Weather (wind speed, GHI, temperature) reaches 72h. So EXP-046's residual load is built from weather, not from ENTSO-E's forecasts.
- **Note 2026-12-12, after EXP-044:** weather as a neighbour-selection key ranks worse than recency (k6 5.69 vs 4.47), while the weather-chosen days have 11% lower MAE (G4). The working hypothesis for EXP-046, to be stated as one in its pre-commitment: keep `R`'s shape and let weather move only the level.
- **Note 2026-12-12, while drafting EXP-045 and EXP-046:** `score_block` ranks hours with `argsort` alone, so k6 regret is unchanged by any positive rescale or shift of a block. Two consequences. B2's rescaled LightGBM would score exactly as LightGBM does, so EXP-045 asks instead whether LightGBM's ordering adds to the profile's. A level-only weather term cannot move regret, so the note above is superseded: EXP-046's correction varies by hour. The B2 bullet's rescaled-LightGBM arm and the EXP-046 bullet below are superseded by the draft entries (`docs/experiment-drafts.md` until pinned): EXP-046 uses two separate drivers (a wind power proxy and GHI), no composite residual load and no temperature. EXP-048 sets its members by its own pre-committed rule; EXP-045's result is evidence for it, not the decision. After the third review (Codex, Fable, Vibe), EXP-046 reads weather as known at `t0 − 24h`, production's information time, nests its hour-of-day control and adds a 7-day placebo; that needs a 96-hour as-of build.
- **EXP-046, profile plus a residual-load term.** Beran-style hybrid:
  - `price = R + β·(residual-load anomaly as known at t0)`;
  - ridge fitted on a rolling window per block, blocks limited to the A2-testable ones;
  - alternatives: β unstable, gain only on overwritten covariates, level worse.
- **EXP-047, Chronos-2 with as-of covariates, zero-shot.**
  - Offline replay on A1's table first; then a live shadow via its own entry and the engineer's call.
  - Context sweep 28/90/365 days. Bands from CQR or the profile's own errors.
  - Pre-committed after the augur#48 read (about 12-21), so its population does not mix with the running
    FM read.
- **EXP-048, median ensemble** (candidate members profile, Chronos-Bolt, Chronos-2, LightGBM; members set by its own pre-committed rule, informed by EXP-045). Written
  once EXP-047 has stored forecasts.
- **EXP-044**: pulled forward and run 2026-12-12 (rejected; see the registry).

## Sequence and calendar

| When | Work | Blocks on |
|---|---|---|
| 12-13 | (queue) read the 05:00 run, close augur#32 | |
| 12-13..12-15 | A1 module + tests on situla; B1 runner written and run | |
| 12-14 night | (queue) augur#49 gate change, its own night | |
| 12-15..12-17 | A1 run on sadalsuud, pull; A2 + A3 read; B2 entry written, runner, run | A1 |
| 12-16 | (queue) CQR live check, augur#19 | |
| 12-17..12-19 | B3 audit; EXP-046 entry written | A2 |
| about 12-21 | (queue) augur#48 FM read; then EXP-047 entry, EXP-048 drafted | augur#48 |
| R1 close | registry rows, results render, `docs/model-progress-log.md` entry, queue rewritten for R2 | |

## Critical files

- **New:** `ml/data/asof.py`, `tests/test_asof.py`, `scripts/exp043_*.py`, `scripts/exp044_step0.py`,
  `scripts/exp045_*.py`.
- **Edited:**
  - `docs/experiment-backlog.md` (unparked 043/044 move here unedited; new 045, 046, later 047/048);
  - `docs/archive/experiment-backlog-parked.md` (remove the moved sections);
  - `scripts/audit_registry.py` (`PRECOMMIT_REV_BY_ID`);
  - `experiments/registry.jsonl`;
  - `docs/model-progress-log.md`;
  - `memory/MEMORY.md` (queue).
- **Read-only reuse:** `ml/data/consolidate.py` parsers; `ml/shadow/regret.py`; `ml/shadow/metrics.py`;
  `ml/shadow/update_profile.py`; `scripts/exp037_rank_metric.py`; `scripts/exp036_profile_floor.py`;
  `scripts/replay_cqr_unwidened.py`.

## Verification

- `python -m pytest tests/` passes, including the seeded-leak test in `tests/test_asof.py`.
- `scripts/audit_registry.py` and `scripts/render_results.py --check` pass after every backlog or registry
  commit. Check 5 confirms the unparked EXP-043/044 sections are byte-identical to their pins.
- **A1 spot check.** For three t0s, hand-decrypt the newest pre-t0 file on sadalsuud and compare five values.
  Confirm no `source_stamp > t0` in the whole table.
- **Harness checks.**
  - B1: the EXP-036 reproduction (24.3465).
  - B2: the rebuilt LightGBM vintages reproduce the logged `lightgbm_regret_k6` for 5 blocks.
  - B3: the recomputed profile regret matches `regret_log` rows.
- **Review.** `/review-changes` before each commit with code: Codex adversarial, Claude subagents if its
  sandbox fails. Each backlog entry gets a pre-commit review before its pin, as EXP-040's addendum did.
