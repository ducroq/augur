# Memory

Last audit: 2026-12-12 (clean; 3 stale placeholder markers in the gotcha log fixed first)

<!-- Read at session start. POINTERS ONLY: one line per fact, depth lives in topic files.
     Rewritten lean 2026-10-16 (was 46.6k chars); the previous text is verbatim in
     memory/archive/memory-index-2026-10-16.md. Do not grow narrative back here. -->

## ON "CONTINUE" — the queue (rewritten 2026-12-11)

Direction: judge forecasters on cheap-hour regret per horizon block (`docs/hypothesis-log.md` [2026-10-28]). The profile rule (ADR-009) drives the dashboard, so it is the bar. **On "continue": run `.venv/bin/python scripts/vintage_counts.py`; a read that is due goes first.** Counts come from that script, never by hand.

**Never touch `/mnt/sadalmelik`** (the NAS holds PII; auto-memory `situla-nas-codex-sandbox`). Reviews run on Claude subagents if Codex fails (`.claude/review-profile.md`).

0. **EDH on sadalsuud: first night clean** (2026-12-12: publish 18:32Z, Augur `6d3bad7` with no ALARM; augur#46 and #25 closed, EDH session told). Keep an eye on the 14-slot count, read 2026-12-25 (`docs/hypothesis-log.md` [2026-12-11]). EDH's `grid_imbalance` came back with TenneT `balance_delta` empty (zeros), which the Grid tab plots as a flat line: the EDH session has it.
1. **CQR live check** (augur#19): read at 28 fully realised vintages, about 2026-12-16 (25 on 12-12), rebuilt from git snapshots. Room 0 in the history does not force an early read.
2. **PRUNE** (engineer, every session; `scripts/read_surface.sh`). **ARF retirement step 2 landed 2026-12-12** (augur#32; `docs/model-progress-log.md`): check the 2026-12-13 run's subject reads `Daily update … — shadow rc=…` with no ARF and no `surcharge` ALARM, then close augur#32. **Next night, separately:** augur#49's gate items (dead `publish-failure` probe, GitHub-era header in `wait_for_edh.sh`). (The Grid tab's `balance_delta` line, all EDH placeholder zeros since TenneT's 404 of 2026-06-08, was hidden 2026-12-12.)
3. **augur#48 before the 28-vintage read** (about 12-21): FM vs profile on the [2026-10-28] criterion, bar unchanged. Needs the 28 count, a committed regret-read script and the SE definition. A pass reopens EXP-028a.
4. **Decided 2026-12-11**: EXP-018a stays parked, so don't propose closing it again. **From 2026-12-18, if EDH has collected cleanly: turn off energydatahub's stale Pages site.** **Engineer decides**: ovr.news duplicate stories (mails fixed in its `7f1c75b3`, cause not); NexusMind's scorer failed 2026-12-10 08:00 (NexusMind#967): check it recovered.
5. **Infra owns** the sadalsuud resets (augur#40), which now hit EDH too. Small: augur#47 (smoke-gate skip is log-only). augur#41: never bump NumPy without pandas 3.x.
6. **Research programme R1** (approved 2026-12-12): `docs/research-programme-r1.md`, input `docs/epf-sota-review-2026-12.md`. Phase A: as-of covariate table (`ml/data/asof.py`, decrypt on sadalsuud, derived parquet to `~/lab/augur/data/asof/`), EXP-044 Step 0 coverage, optimism measure. Phase B: EXP-043 (unparked 12-12), EXP-045 amplitude diagnostic, metric audit. Phase C: write EXP-046 (profile + residual load) after coverage, EXP-047 (Chronos-2 as-of) after augur#48. **Done so far:** EXP-043 run 2026-12-12: `N7_dt` passed its gates on 122 blocks but not on the 270-block two-arm population (p 0.42); parked, adoption is the engineer's call (recommendation: no); calendar axis closed. A1 built (`~/lab/augur/data/asof/`, sadalsuud clone `~/research/augur`). EXP-044 Step 0 passed and its scoring ran 2026-12-12: rejected (weather analogs k6 5.69 vs R 4.47, p 0.96; overwritten fails too) but A_known has 11% lower MAE (G4 passed), so weather may help the level, not the shape (hypothesis). B3 metric audit done: per-block Spearman tracks k6 (73% pairwise), MAE 60%, amplitude 55% (profile-family arms only). Next: EXP-045 entry (LightGBM amplitude), then EXP-046 (profile shape + weather level). ENTSO-E load/wind forecasts stop at lead 23: EXP-046 must build residual load from weather. Wind as-of vs overwritten gap 0.31-0.45 sd. EXP-040: TabPFN-3 is non-commercial, research only. Also: augur#33 (staleness indicator).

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
- **Model-class record**: EXP-001..042 in the registry (gaps at 017 and 034; 040 is pre-committed, not run, and parked). **EXP-041 (2026-12-07): the FM beats the profile rule on MAE, loses on upper-band coverage and on k6 regret beyond 24h; no swap**. The FM wins (EXP-021), but quote EXP-036's halving beside it. Fresh vintages: EXP-038 −21.5% QS vs `lean` (early read), EXP-042 −19.7% (the formal Stage 1, passed); feasible on sadalsuud (EXP-039). <!-- verify: [ -f scripts/exp021_foundation_zeroshot.py ] && .venv/bin/python -c "import json;g=json.load(open('ml/shadow/exp021_foundation_aligned/summary.json'))['gates']['primary'];print('primary verdict',g['verdict']);raise SystemExit(0 if g['verdict'].startswith('SUPERIORITY') else 1)" -->
  <!-- verify: n=$(wc -l < experiments/registry.jsonl); last=$(tail -1 experiments/registry.jsonl | .venv/bin/python -c "import json,sys; print(json.load(sys.stdin)['id'])"); echo "$n lines, last $last"; [ "$n" = 39 ] && [ "$last" = EXP-042 ] || exit 1 -->
- **Experiment data** (gitignored dumps) lives in `/home/jeroen/lab/augur/shadow/`, linked back to its old paths; `scripts/link_lab.sh` recreates the links (2026-10-16). It isn't byte-reproducible, so treat it as data. <!-- verify: [ -L lab ] && [ -L ml/shadow/exp021_foundation_aligned/contexts.parquet ] && [ -f ml/shadow/exp028_chronos2/c2_predictions.parquet ] && echo "lab link + data links resolve" || { echo "links missing: run scripts/link_lab.sh"; exit 1; } -->
- **Tests**: 566 collected on 2026-12-12 (24 as-of builder tests added after ARF step 2 took the count to 542). The probe is a floor: a drop means tests were lost. <!-- verify: n=$(.venv/bin/python -m pytest tests/ --collect-only -q 2>&1 | grep -oE "[0-9]+ tests" | grep -oE "[0-9]+"); echo "collected ${n:-none} (floor 566)"; [ "${n:-0}" -ge 566 ] || exit 1 -->
- **Calibration (augur#19)**: the P80 band under-covers; numbers and the CQR feedback-loop fix → `docs/hypothesis-log.md` [2026-11-06]; live check is in the queue as **CQR live check** (augur#19). EXP-015/016's premise is stale.
- **Branches**: `wip/drop-epex-target` (REVIEW-class, stale number) and two April feature branches stay parked, unmerged and undeleted on purpose. Reasons in `memory/archive/memory-index-2026-10-16.md`.
- **Framework**: pinned by the `CLAUDE.md` stamp (drift-checked 2026-12-12 at v1.57.0: v1.56.1 and v1.57.0 already in force, the global skills byte-identical to v1.57.0's reference installs; audit 2026-12-12). **Declined**: `savepoint`'s project-file row and `## Savepoint` block (#363): `/curate` covers the session end here and the auto-loaded set is being thinned; revisit if a mid-day handoff is needed. <!-- verify: F=~/repos/agent-ready-projects; if [ -f "$F/scripts/stampcheck.sh" ]; then FRAMEWORK=$F bash "$F/scripts/stampcheck.sh"; else echo "CANNOT VERIFY: no stampcheck.sh in $F"; fi --> On DRIFT, `/update-drift`. History: `memory/archive/session-archive.md`.
- **Open issues**: `gh issue list`.
- **Index size**: ceiling 20k chars. Past it, move a topic out; don't compress. <!-- verify: n=$(wc -m < memory/MEMORY.md); echo "index chars: $n (ceiling 20000)"; [ "$n" -lt 20000 ] || { echo "OVER 20k: move a topic out"; exit 1; } -->

## Active decisions

- ADR-009: the dashboard shows the day-type profile rule (product decision on live regret, not an ADR-007 promotion). ADR-006: LightGBM-Quantile + CQR, now a shadow. ADR-007: promotion method (pre-commit, then existing-data test, then review batteries). ADR-008: UTC in data, browser-local at one render boundary. ADR-003: Netlify `--force`.
- Lag-0 anchor ratified 2026-09-14: `t0` = end of tomorrow local.
