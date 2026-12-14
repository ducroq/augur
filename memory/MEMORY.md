# Memory

Last audit: 2026-12-12 (clean; 3 stale placeholder markers in the gotcha log fixed first)

<!-- Read at session start. POINTERS ONLY: one line per fact, depth lives in topic files.
     Rewritten lean 2026-10-16 (was 46.6k chars); the previous text is verbatim in
     memory/archive/memory-index-2026-10-16.md. Do not grow narrative back here. -->

## ON "CONTINUE" — the queue (rewritten 2026-12-14)

Direction: judge forecasters on cheap-hour regret per horizon block (`docs/hypothesis-log.md` [2026-10-28]). The profile rule (ADR-009) drives the dashboard, so it is the bar. **On "continue": run `.venv/bin/python scripts/vintage_counts.py`; a read it shows as "due now" goes first.** Counts and read dates come from that script, never by hand. Then `gh issue list`: EDH files its requests as augur issues ("From energyDataHub"); one new since the last session goes in this queue (augur#51 sat a day unseen).

**Never touch `/mnt/sadalmelik`** (NAS, PII; auto-memory `situla-nas-codex-sandbox`). Codex's sandbox fails on it by day: fall back to Claude subagents (`.claude/review-profile.md`). Vibe runs read-only and has no search tool, so inline what it reviews (auto-memory `vibe-headless-review`). **Reviewers never run a read script on a population of live data**: brief them so (gotcha 2026-12-14).

1. **CQR live check** (augur#19), due at 28 vintages: `scripts/cqr_live_check.py`. Status and disclosure: `docs/hypothesis-log.md` [2026-11-06].
2. **FM read** (augur#48), due at 28: `scripts/product_criterion_read.py`, bar unchanged. Population, SE (plain paired, engineer 12-14) and what was known (R1 21-vintage read; a reviewer's 15-vintage run) are in the entry's 12-14 note. A pass reopens EXP-028a; then EXP-047 (Chronos-2, as-of covariates), later EXP-048 (ensemble).
3. **EXP-045 and EXP-046 wait on the engineer's read** of `docs/experiment-drafts.md` (augur#50); can run before either read. After the OK: `scripts/move_backlog_section.py <id> --to backlog`, pin in `PRECOMMIT_REV_BY_ID`, commit each runner before its read, run on situla.
4. **augur#51 item 1**: `WHOLESALE_SOURCES` lets `epex` (the AT price) beat `elspot` on hours `entsoe` misses. Fix `("epex", "elspot", "entsoe")` in `ml/data/consolidate.py`: REVIEW-class (training target), its own night, `/review-changes`; check EDH's Elspot first-quarter hypothesis in the same change. Items 2-3 answered 12-14 (nothing reads `generation_mix`).
5. **augur#49 leftovers**, each a gate-behaviour change on a night of its own, with a review: rerun after the gate consumed its report; heartbeat threshold (~12h); holds outlasting the 1-2h window.
6. **EDH** (requests go in as EDH issues): 14-slot read on 12-25 (`docs/hypothesis-log.md` [2026-12-11]); energydatahub#105 (TenneT `balance_delta`: 429; Grid line hidden); energydatahub#106 (Pages can go from 12-18 if EDH collects cleanly).
7. **PRUNE** (every session; `scripts/read_surface.sh`, 70k of 100k on 12-14). Done 12-14: read dates mechanized into `vintage_counts.py`, the retired pairing count removed. Next, in order: (a) thin CLAUDE.md (12.1k): Architecture and Key Paths duplicate RUNBOOK and the code, with a fresh-reader check; (b) retire the hidden Model tab and `static/data/augur_forecast.json` (augur#45; `static/js`, so reviewed, and deploys); (c) RUNBOOK (9k); drop its probe-alarm row after 2027-01-13; (d) hypothesis log (13.6k): resolve entries the moment they are read, archive with the resolution.
8. **Standing**: EXP-018a parked (12-11). Infra owns sadalsuud resets (augur#40). Small: augur#47, augur#33. augur#41: no NumPy bump without pandas 3.x. EXP-040: TabPFN-3 non-commercial. Engineer decides: ovr.news duplicates; check NexusMind#967 recovered.

**R1 so far**: `docs/research-programme-r1.md` and `docs/model-progress-log.md` (EXP-043 parked, calendar axis closed; EXP-044 rejected; as-of table in `~/lab/augur/data/asof/`).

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
- **Model-class record**: EXP-001..044 in the registry (gaps at 017 and 034; 040 is pre-committed, not run, and parked; 043 parked, 044 rejected on 2026-12-12). Per-experiment verdicts → `docs/experiment-results.md`. <!-- verify: [ -f scripts/exp021_foundation_zeroshot.py ] && .venv/bin/python -c "import json;g=json.load(open('ml/shadow/exp021_foundation_aligned/summary.json'))['gates']['primary'];print('primary verdict',g['verdict']);raise SystemExit(0 if g['verdict'].startswith('SUPERIORITY') else 1)" -->
  <!-- verify: n=$(wc -l < experiments/registry.jsonl); last=$(tail -1 experiments/registry.jsonl | .venv/bin/python -c "import json,sys; print(json.load(sys.stdin)['id'])"); echo "$n lines, last $last (floor 41)"; [ "$n" -ge 41 ] || exit 1 -->
- **Experiment data** (gitignored dumps) lives in `/home/jeroen/lab/augur/shadow/`, linked back to its old paths; `scripts/link_lab.sh` recreates the links (2026-10-16). It isn't byte-reproducible, so treat it as data. <!-- verify: [ -L lab ] && [ -L ml/shadow/exp021_foundation_aligned/contexts.parquet ] && [ -f ml/shadow/exp028_chronos2/c2_predictions.parquet ] && echo "lab link + data links resolve" || { echo "links missing: run scripts/link_lab.sh"; exit 1; } -->
- **Tests**: 576 collected on 2026-12-14. The full suite took about 2 min on situla on 2026-12-14. The probe is a floor: a drop means tests were lost. <!-- verify: n=$(.venv/bin/python -m pytest tests/ --collect-only -q 2>&1 | grep -oE "[0-9]+ tests" | grep -oE "[0-9]+"); echo "collected ${n:-none} (floor 576)"; [ "${n:-0}" -ge 576 ] || exit 1 -->
- **Calibration (augur#19)**: the P80 band under-covers; numbers and the CQR feedback-loop fix → `docs/hypothesis-log.md` [2026-11-06]; live check is in the queue as **CQR live check** (augur#19). EXP-015/016's premise is stale.
- **Branches**: `wip/drop-epex-target` (REVIEW-class, stale number) and two April feature branches stay parked, unmerged and undeleted on purpose. Reasons in `memory/archive/memory-index-2026-10-16.md`.
- **Framework**: pinned by the `CLAUDE.md` stamp (drift-checked 2026-12-12 at v1.57.0: v1.56.1 and v1.57.0 already in force, the global skills byte-identical to v1.57.0's reference installs; audit 2026-12-12). Declines → `memory/archive/session-archive.md` (Closed 2026-12-12). <!-- verify: F=~/repos/agent-ready-projects; if [ -f "$F/scripts/stampcheck.sh" ]; then FRAMEWORK=$F bash "$F/scripts/stampcheck.sh"; else echo "CANNOT VERIFY: no stampcheck.sh in $F"; fi --> On DRIFT, `/update-drift`. History: `memory/archive/session-archive.md`.
- **Open issues**: `gh issue list`.
- **Index size**: ceiling 20k chars. Past it, move a topic out; don't compress. <!-- verify: n=$(wc -m < memory/MEMORY.md); echo "index chars: $n (ceiling 20000)"; [ "$n" -lt 20000 ] || { echo "OVER 20k: move a topic out"; exit 1; } -->

## Active decisions

- ADR-009: the dashboard shows the day-type profile rule (product decision on live regret, not an ADR-007 promotion). ADR-006: LightGBM-Quantile + CQR, now a shadow. ADR-007: promotion method (pre-commit, then existing-data test, then review batteries). ADR-008: UTC in data, browser-local at one render boundary. ADR-003: Netlify `--force`.
- Lag-0 anchor ratified 2026-09-14: `t0` = end of tomorrow local.
