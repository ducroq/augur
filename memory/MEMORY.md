# Memory

Last audit: 2026-12-12 (clean; 3 stale placeholder markers in the gotcha log fixed first)

<!-- Read at session start. POINTERS ONLY: one line per fact, depth lives in topic files.
     Rewritten lean 2026-10-16 (was 46.6k chars); the previous text is verbatim in
     memory/archive/memory-index-2026-10-16.md. Do not grow narrative back here. -->

## ON "CONTINUE" — the queue (rewritten 2026-12-12)

Direction: judge forecasters on cheap-hour regret per horizon block (`docs/hypothesis-log.md` [2026-10-28]). The profile rule (ADR-009) drives the dashboard, so it is the bar. **On "continue": run `.venv/bin/python scripts/vintage_counts.py`; a read that is due goes first.** Counts come from that script, never by hand.

**Never touch `/mnt/sadalmelik`** (the NAS holds PII; auto-memory `situla-nas-codex-sandbox`). Reviews run on Claude subagents if Codex fails (`.claude/review-profile.md`).

0. **First, after 05:00 on 2026-12-13: the ARF-free run** (augur#32). The subject must read `Daily update … — shadow rc=0`, with no ARF, no ALARM of any kind (`surcharge` included) and a fresh `static/data/augur_forecast_profile.json`. Then close augur#32.
1. **EXP-045 and EXP-046: the engineer reads the drafts, then pin and run** (augur#50). Both are in `docs/experiment-drafts.md`, which the audit does not read: a committed backlog section must be pinned, and a pin freezes it. They were reviewed over two rounds; the reasoning is in the R1 doc's "while drafting" note.
   - EXP-045: does LightGBM's ordering add anything to the profile's? Its result decides LightGBM's place in EXP-048.
   - EXP-046: an hour-by-hour wind and sun correction of the profile.
   - **Regret depends only on hour order**, so a rescale or a level shift cannot move it.
   - Reviewed a third time on 2026-12-12 (Codex, Fable, Vibe). EXP-046 now reads weather as known at `t0 − 24h`, production's information time, Its input is built: the 96-hour commit-availability table (`asof_commit_h96_2026-12-12.parquet`, flag added in `c474670`). Its Step 0 pre-check passes, at 0.98 / 0.97 / 0.96 coverage per block.
   - After the engineer's OK (or edits), move each section to the backlog with `scripts/move_backlog_section.py <id> --to backlog`, pin it in `PRECOMMIT_REV_BY_ID` in the next commit, write and commit each runner before its read, then run it on situla.
2. **CQR live check** (augur#19): read at 28 fully realised vintages, about 2026-12-16 (25 on 12-12), rebuilt from git snapshots.
3. **augur#49 on a night of its own**:
   - the dead `publish-failure` probe;
   - the GitHub-era header of `wait_for_edh.sh`;
   - the systemd unit's Description and `alert.conf` comment still name ARF.
4. **augur#48, then the FM read** at 28 vintages (about 12-21), on the [2026-10-28] criterion, with the bar unchanged. augur#48 first needs three things: the 28-vintage count (the counter stops at 14 until then), a committed script for the regret read, and the SE definition. A pass reopens EXP-028a. Once read, write EXP-047 (Chronos-2 with as-of covariates) and later EXP-048 (ensemble).
5. **EDH**:
   - 14-slot read on 2026-12-25 (`docs/hypothesis-log.md` [2026-12-11]);
   - from 12-18, if EDH collects cleanly, turn off its stale Pages site;
   - TenneT `balance_delta` is empty upstream; the EDH session has it, and the Grid line is hidden.
6. **PRUNE** (engineer, every session): `scripts/read_surface.sh`.
7. **Standing decisions and owners**:
   - EXP-018a stays parked (decided 2026-12-11).
   - Infra owns the sadalsuud resets (augur#40), which now hit EDH too.
   - Small items: augur#47 (smoke-gate skip), augur#33 (staleness indicator).
   - augur#41: never bump NumPy without pandas 3.x.
   - EXP-040: TabPFN-3 is non-commercial.
   - Engineer decides: ovr.news duplicates; check that NexusMind#967 recovered.

**R1 so far** (`docs/research-programme-r1.md`, `docs/model-progress-log.md` 2026-12-12):
- EXP-043 is parked (recommendation: do not adopt); the calendar axis is closed.
- EXP-044 is rejected: weather-chosen days rank worse (k6 5.69 vs 4.47) with 11% lower MAE.
- The as-of table is in `~/lab/augur/data/asof/`, built on sadalsuud in the clone `~/research/augur`.
- ENTSO-E's load and wind forecasts stop at lead 23; weather reaches 72h.
- The B3 metric audit found that Spearman tracks k6 best.

## Topic files

| File | Load when |
|---|---|
| `memory/model-class-findings.md` | Any model work: standing conclusions, opens with the EXP-036 correction |
| `memory/upstream-edh.md` | An EDH publish is late, short or missing (EDH runs on sadalsuud since 2026-12-11) |
| `memory/gotcha-log.md` | Stuck: Promoted patterns + open entries. Resolved ones are in `memory/archive/gotcha-log-resolved.md`; grep it by mechanism |
| `memory/archive/session-archive.md` | Before re-opening a settled question: dated closed-work sections |
| `memory/data-formats.md` | Parsing or changing EDH data: schema v2.2 envelope, units, timezones |
| `memory/archive/` | Retired text, unedited: `ml-decisions.md` (ARF-era architecture, archived 2026-12-12), the 2026-10-16 index, resolved gotchas, the Promoted rows before thinning (`gotcha-promoted-rows-2026-11-06.md`) |
| `docs/archive/hypothesis-log-resolved.md` | A citation like `hypothesis-log.md [2026-09-14]` for a resolved entry |

## Current state

- **Production**: as `CLAUDE.md` Stack. Revert = `dashboard.js:loadAugurForecast`. <!-- verify: grep -q "ml.shadow.update_profile" scripts/daily_update.sh && grep -q "augur_forecast_profile.json" static/js/dashboard.js && echo PASS || { echo FAIL; exit 1; } -->
- **Daily job** on sadalsuud: as `CLAUDE.md` Architecture. A reboot re-runs a killed job since 2026-11-15 (`OnBootSec` + `scripts/daily_slot_done.sh`, augur#39; proven 2026-12-08). Unclean resets: augur#40 (infra). <!-- verify: ssh sadalsuud "systemctl is-enabled augur-daily.timer && systemctl is-active augur-daily.timer" 2>/dev/null | grep -q "enabled" && echo PASS || { echo FAIL; exit 1; } -->
- **Gate lag** (augur#34): <!-- verify: if ssh -o BatchMode=yes -o ConnectTimeout=6 sadalsuud true 2>/dev/null; then ssh -o BatchMode=yes -o ConnectTimeout=6 sadalsuud 'bash -s' < scripts/check_gate_lag.sh; else echo "CANNOT VERIFY: sadalsuud unreachable"; fi -->
- **Guards**: t0-advance alarm, content-contract gate, no clock floor. <!-- verify: grep -q "classify_t0_advance" ml/shadow/update_shadow.py && grep -q "T0_MARKER" scripts/daily_update.sh && grep -q "expected_points" scripts/wait_for_edh.sh && ! grep -qE 'MIN_PUBLISH_HOUR_UTC[=}]|[$]MIN_PUBLISH_HOUR_UTC' scripts/wait_for_edh.sh && echo "guard, marker and content-contract gate present; clock floor gone" || exit 1 -->
  Plus post-run output guards. <!-- verify: grep -q "EVAL_LAG_DAYS" scripts/daily_update.sh && grep -q "PROFILE_HOURS" scripts/daily_update.sh && ! grep -qE '^[^#]*python -m ml[.]update' scripts/daily_update.sh && echo PASS || { echo FAIL; exit 1; } -->
- **Alerting**: as `CLAUDE.md` Architecture; RUNBOOK "Monitoring". <!-- verify: [ -f scripts/notify_email.py ] && [ -f scripts/alert_failure.sh ] && [ -f scripts/heartbeat_check.sh ] && grep -q "OnFailure=augur-alert" scripts/systemd/augur-daily.service.d/alert.conf && echo PASS || { echo FAIL; exit 1; } -->
- **Cheap-hour regret** (nightly since 2026-10-28): live since 09-14 the profile floor ranks cheap hours about 2× better than production in every block. <!-- verify: grep -q "ml.shadow.regret" scripts/daily_update.sh && [ -s ml/shadow/regret_log.jsonl ] && echo "regret step wired, log present" || exit 1 -->
- **Skill floor (augur#29)**: verdict confirmed 2026-11-06 (`scripts/augur29_verdict.py`): mean skill vs the carry −0.152, 78% of it one row (2026-10-24). The eval log scores both floors daily. <!-- verify: grep -q "lightgbm_skill_vs_naive" ml/shadow/evaluate_shadow.py && grep -q "NAIVE_MARKER" scripts/daily_update.sh && grep -q "t0_utc" ml/shadow/update_shadow.py && echo "floor, reader and anchor all present" || exit 1 -->
- **Model-class record**: EXP-001..044 in the registry (gaps at 017 and 034; 040 is pre-committed, not run, and parked; 043 parked, 044 rejected on 2026-12-12). **EXP-041 (2026-12-07): the FM beats the profile rule on MAE, loses on upper-band coverage and on k6 regret beyond 24h; no swap**. The FM wins (EXP-021), but quote EXP-036's halving beside it. Fresh vintages: EXP-038 −21.5% QS vs `lean` (early read), EXP-042 −19.7% (the formal Stage 1, passed); feasible on sadalsuud (EXP-039). <!-- verify: [ -f scripts/exp021_foundation_zeroshot.py ] && .venv/bin/python -c "import json;g=json.load(open('ml/shadow/exp021_foundation_aligned/summary.json'))['gates']['primary'];print('primary verdict',g['verdict']);raise SystemExit(0 if g['verdict'].startswith('SUPERIORITY') else 1)" -->
  <!-- verify: n=$(wc -l < experiments/registry.jsonl); last=$(tail -1 experiments/registry.jsonl | .venv/bin/python -c "import json,sys; print(json.load(sys.stdin)['id'])"); echo "$n lines, last $last (floor 41)"; [ "$n" -ge 41 ] || exit 1 -->
- **Experiment data** (gitignored dumps) lives in `/home/jeroen/lab/augur/shadow/`, linked back to its old paths; `scripts/link_lab.sh` recreates the links (2026-10-16). It isn't byte-reproducible, so treat it as data. <!-- verify: [ -L lab ] && [ -L ml/shadow/exp021_foundation_aligned/contexts.parquet ] && [ -f ml/shadow/exp028_chronos2/c2_predictions.parquet ] && echo "lab link + data links resolve" || { echo "links missing: run scripts/link_lab.sh"; exit 1; } -->
- **Tests**: 580 collected on 2026-12-12 (24 as-of builder tests and 14 for `move_backlog_section.py` after ARF step 2 took the count to 542). The full suite took 30 min on situla on 2026-12-12. The probe is a floor: a drop means tests were lost. <!-- verify: n=$(.venv/bin/python -m pytest tests/ --collect-only -q 2>&1 | grep -oE "[0-9]+ tests" | grep -oE "[0-9]+"); echo "collected ${n:-none} (floor 580)"; [ "${n:-0}" -ge 580 ] || exit 1 -->
- **Calibration (augur#19)**: the P80 band under-covers; numbers and the CQR feedback-loop fix → `docs/hypothesis-log.md` [2026-11-06]; live check is in the queue as **CQR live check** (augur#19). EXP-015/016's premise is stale.
- **Branches**: `wip/drop-epex-target` (REVIEW-class, stale number) and two April feature branches stay parked, unmerged and undeleted on purpose. Reasons in `memory/archive/memory-index-2026-10-16.md`.
- **Framework**: pinned by the `CLAUDE.md` stamp (drift-checked 2026-12-12 at v1.57.0: v1.56.1 and v1.57.0 already in force, the global skills byte-identical to v1.57.0's reference installs; audit 2026-12-12). **Declined**: `savepoint`'s project-file row and `## Savepoint` block (#363): `/curate` covers the session end here and the auto-loaded set is being thinned; revisit if a mid-day handoff is needed. <!-- verify: F=~/repos/agent-ready-projects; if [ -f "$F/scripts/stampcheck.sh" ]; then FRAMEWORK=$F bash "$F/scripts/stampcheck.sh"; else echo "CANNOT VERIFY: no stampcheck.sh in $F"; fi --> On DRIFT, `/update-drift`. History: `memory/archive/session-archive.md`.
- **Open issues**: `gh issue list`.
- **Index size**: ceiling 20k chars. Past it, move a topic out; don't compress. <!-- verify: n=$(wc -m < memory/MEMORY.md); echo "index chars: $n (ceiling 20000)"; [ "$n" -lt 20000 ] || { echo "OVER 20k: move a topic out"; exit 1; } -->

## Active decisions

- ADR-009: the dashboard shows the day-type profile rule (product decision on live regret, not an ADR-007 promotion). ADR-006: LightGBM-Quantile + CQR, now a shadow. ADR-007: promotion method (pre-commit, then existing-data test, then review batteries). ADR-008: UTC in data, browser-local at one render boundary. ADR-003: Netlify `--force`.
- Lag-0 anchor ratified 2026-09-14: `t0` = end of tomorrow local.
