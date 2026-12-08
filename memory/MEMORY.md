# Memory

Last audit: 2026-11-06 (defects)

<!-- Read at session start. POINTERS ONLY: one line per fact, depth lives in topic files.
     Rewritten lean 2026-10-16 (was 46.6k chars); the previous text is verbatim in
     memory/archive/memory-index-2026-10-16.md. Do not grow narrative back here. -->

## ON "CONTINUE" — the queue (rewritten 2026-12-07)

Direction: judge forecasters on cheap-hour regret per horizon block (`docs/hypothesis-log.md` [2026-10-28]). The profile rule (ADR-009) drives the dashboard, so it is the bar. **On "continue": run `.venv/bin/python scripts/vintage_counts.py`; a read that is due goes first.** Counts come from that script, never by hand.

**Never touch `/mnt/sadalmelik`** (the NAS holds PII; auto-memory `situla-nas-codex-sandbox`). Reviews run on Claude subagents if Codex fails (`.claude/review-profile.md`).

0. **First: the 2026-12-07 run was the first on Python 3.14** (sadalsuud on Ubuntu 26.04.1; `docs/model-progress-log.md` 2026-12-07). Read its commit subject and the nights after it for an `[ALARM:]` or a non-zero rc. The smoke gate's skip only prints to the log (augur#47, small, REVIEW-class). **Infra owns** the sadalsuud resets (augur#40) and the NAS permission check. augur#39's boot check is still unproven: both 2026-12-07 boots ran with the timers disabled. **sadalsuud did not answer ssh at 11:31Z on 2026-12-07** (banner timeout over a Tailscale relay; it answered at 11:02Z with both timers enabled): check it first.
1. **EXP-041 is read (2026-12-07, registry): no swap.** The FM shadow runs to **28 vintages**, then the [2026-10-28] product criterion is read again, bar unchanged (about 2026-12-21). **Before that read, augur#48**: the 28 count in `scripts/vintage_counts.py`, a committed regret-read script, the SE definition. An FM `p50` with the rule's bands waits for that read. `3b1b7d8` and the curate commit have had no `/review-changes`.
2. **Engineer decided 2026-12-08**: EXP-028a **parked** (archive; reopens if the FM passes the ~12-21 read). Heartbeat option C **declined**: a lost vintage keeps mailing as `[ALARM:]`. EDH external dispatch (their #67, augur#25): **live 2026-12-08** as `edh-dispatch.timer` on sadalsuud (infra `cb29b88`, engineer's choice of host), 13:30Z, no inputs; a failed dispatch fails the unit (estate page, no mail). **Until EDH's `slot_date` ships, expect `[ALARM: EDH publish ~3h stale accepted after 8h]` nightly**: the ~13:35Z publish predates the 16:30Z start by more than the 2h grace. The engineer chose to wait rather than widen the grace (2026-12-08).
3. **EDH gate (augur#46)**: the report carries no slot date (only `timestamp`, checked 2026-12-08) and the data files are encrypted, so the gate cannot tell a late publish's slot. EDH (2026-12-08, awaiting the engineer's approval there) will add top-level `slot_date` D (entsoe covers delivery D and D+1) plus a guard so a late cron skips an already-published slot; backfills write no report, so none carry it. Gate (built 2026-12-08, inert until the field appears): current iff `slot_date` >= the run's slot (most recent 16:30Z, as `daily_slot_done.sh`), arrival time when absent. A rescue dispatch after 00:00Z is dated the new day, so it cannot save the previous slot; asked EDH. REVIEW-class. 2026-12-08's loss was the 03:00Z deadline (publish 03:05Z), not clause (c). The heartbeat dedup fix (`82dc16e`, 2026-12-04) should show `suppressed` in sadalsuud's `logs/alerts.log` on a repeated EDH marker.
4. **PRUNE FIRST** (engineer, every session: "pruning, thinning, mechanizing, retiring"). Run `scripts/read_surface.sh`; anything that grows the live docs must cut as much. In order: (a) **ARF retirement step 2** (augur#32, gate met 2026-11-24): the list in `docs/model-progress-log.md` 2026-11-16; REVIEW-class, push outside the job window. It retires `memory/ml-decisions.md`, ARF's RUNBOOK rows and CLAUDE.md lines. (b) **RUNBOOK**: the longest Common Problems rows; keep symptom, cause, fix (Monitoring and Setup thinned 2026-12-07). (c) `docs/experiment-results.md`: shorten the renderer, not the file. augur#41: never bump NumPy without pandas 3.x.
5. **CQR live check** (augur#19): read on the run the script's room hits 0 (room 4 on 2026-12-07, so about 2026-12-11); a night with no vintage costs the read.
6. **Later**: EXP-043/044 (augur#44), EXP-040 (TabPFN; license check first), augur#33 (staleness indicator).

## Topic files

| File | Load when |
|---|---|
| `memory/model-class-findings.md` | Any model work: standing conclusions, opens with the EXP-036 correction |
| `memory/upstream-edh.md` | An EDH publish is late, short or missing; you're citing an energydatahub issue number |
| `memory/gotcha-log.md` | Stuck: Promoted patterns + open entries. Resolved ones are in `memory/archive/gotcha-log-resolved.md`; grep it by mechanism |
| `memory/archive/session-archive.md` | Before re-opening a settled question: dated closed-work sections |
| `memory/data-formats.md` | Parsing or changing EDH data: schema v2.2 envelope, units, timezones |
| `memory/ml-decisions.md` | ARF-era architecture (archival, frozen 2026-05-29) |
| `memory/archive/` | Retired text, unedited: the 2026-10-16 index, resolved gotchas, the Promoted rows before thinning (`gotcha-promoted-rows-2026-11-06.md`) |
| `docs/archive/hypothesis-log-resolved.md` | A citation like `hypothesis-log.md [2026-09-14]` for a resolved entry |

## Current state

- **Production**: as `CLAUDE.md` Stack. Revert = `dashboard.js:loadAugurForecast`. <!-- verify: grep -q "ml.shadow.update_profile" scripts/daily_update.sh && grep -q "augur_forecast_profile.json" static/js/dashboard.js && echo PASS || { echo FAIL; exit 1; } -->
- **Daily job** on sadalsuud: as `CLAUDE.md` Architecture. A reboot re-runs a killed job since 2026-11-15 (`OnBootSec` + `scripts/daily_slot_done.sh`, augur#39; boot path unproven: the 2026-12-07 boots ran with the timers disabled). Unclean resets: augur#40 (infra). <!-- verify: ssh sadalsuud "systemctl is-enabled augur-daily.timer && systemctl is-active augur-daily.timer" 2>/dev/null | grep -q "enabled" && echo PASS || { echo FAIL; exit 1; } -->
- **Gate lag** (augur#34): <!-- verify: if ssh -o BatchMode=yes -o ConnectTimeout=6 sadalsuud true 2>/dev/null; then ssh -o BatchMode=yes -o ConnectTimeout=6 sadalsuud 'bash -s' < scripts/check_gate_lag.sh; else echo "CANNOT VERIFY: sadalsuud unreachable"; fi -->
- **Guards**: t0-advance alarm, content-contract gate, no clock floor. <!-- verify: grep -q "classify_t0_advance" ml/shadow/update_shadow.py && grep -q "T0_MARKER" scripts/daily_update.sh && grep -q "expected_points" scripts/wait_for_edh.sh && ! grep -qE 'MIN_PUBLISH_HOUR_UTC[=}]|[$]MIN_PUBLISH_HOUR_UTC' scripts/wait_for_edh.sh && echo "guard, marker and content-contract gate present; clock floor gone" || exit 1 -->
  Plus post-run output guards. <!-- verify: grep -q "ARF_FC_HOURS" scripts/daily_update.sh && grep -q "EVAL_LAG_DAYS" scripts/daily_update.sh && echo PASS || { echo FAIL; exit 1; } -->
- **Alerting**: as `CLAUDE.md` Architecture; RUNBOOK "Monitoring". <!-- verify: [ -f scripts/notify_email.py ] && [ -f scripts/alert_failure.sh ] && [ -f scripts/heartbeat_check.sh ] && grep -q "OnFailure=augur-alert" scripts/systemd/augur-daily.service.d/alert.conf && echo PASS || { echo FAIL; exit 1; } -->
- **Cheap-hour regret** (nightly since 2026-10-28): live since 09-14 the profile floor ranks cheap hours about 2× better than production in every block. <!-- verify: grep -q "ml.shadow.regret" scripts/daily_update.sh && [ -s ml/shadow/regret_log.jsonl ] && echo "regret step wired, log present" || exit 1 -->
- **Skill floor (augur#29)**: verdict confirmed 2026-11-06 (`scripts/augur29_verdict.py`): mean skill vs the carry −0.152, 78% of it one row (2026-10-24). The eval log scores both floors daily. <!-- verify: grep -q "lightgbm_skill_vs_naive" ml/shadow/evaluate_shadow.py && grep -q "NAIVE_MARKER" scripts/daily_update.sh && grep -q "t0_utc" ml/shadow/update_shadow.py && echo "floor, reader and anchor all present" || exit 1 -->
- **Model-class record**: EXP-001..042 in the registry (gaps at 017 and 034; 040 is pre-committed, not run, and parked). **EXP-041 (2026-12-07): the FM beats the profile rule on MAE, loses on upper-band coverage and on k6 regret beyond 24h; no swap**. The FM wins (EXP-021), but quote EXP-036's halving beside it. Fresh vintages: EXP-038 −21.5% QS vs `lean` (early read), EXP-042 −19.7% (the formal Stage 1, passed); feasible on sadalsuud (EXP-039). <!-- verify: [ -f scripts/exp021_foundation_zeroshot.py ] && .venv/bin/python -c "import json;g=json.load(open('ml/shadow/exp021_foundation_aligned/summary.json'))['gates']['primary'];print('primary verdict',g['verdict']);raise SystemExit(0 if g['verdict'].startswith('SUPERIORITY') else 1)" -->
  <!-- verify: n=$(wc -l < experiments/registry.jsonl); last=$(tail -1 experiments/registry.jsonl | .venv/bin/python -c "import json,sys; print(json.load(sys.stdin)['id'])"); echo "$n lines, last $last"; [ "$n" = 39 ] && [ "$last" = EXP-042 ] || exit 1 -->
- **Experiment data** (gitignored dumps) lives in `/home/jeroen/lab/augur/shadow/`, linked back to its old paths; `scripts/link_lab.sh` recreates the links (2026-10-16). It isn't byte-reproducible, so treat it as data. <!-- verify: [ -L lab ] && [ -L ml/shadow/exp021_foundation_aligned/contexts.parquet ] && [ -f ml/shadow/exp028_chronos2/c2_predictions.parquet ] && echo "lab link + data links resolve" || { echo "links missing: run scripts/link_lab.sh"; exit 1; } -->
- **Tests**: 522 collected on 2026-12-07. The probe is a floor: a drop means tests were lost. <!-- verify: n=$(.venv/bin/python -m pytest tests/ --collect-only -q 2>&1 | grep -oE "[0-9]+ tests" | grep -oE "[0-9]+"); echo "collected ${n:-none} (floor 522)"; [ "${n:-0}" -ge 522 ] || exit 1 -->
- **Calibration (augur#19)**: the P80 band under-covers; numbers and the CQR feedback-loop fix → `docs/hypothesis-log.md` [2026-11-06]; live check is in the queue as **CQR live check** (augur#19). EXP-015/016's premise is stale.
- **Branches**: `wip/drop-epex-target` (REVIEW-class, stale number) and two April feature branches stay parked, unmerged and undeleted on purpose. Reasons in `memory/archive/memory-index-2026-10-16.md`.
- **Framework**: pinned by the `CLAUDE.md` stamp (drift-checked 2026-11-28 at v1.56.0; **DRIFT on 2026-12-07: `curate` differs, run `/update-drift`**; `/audit-context` is due too, last 2026-11-06). **Declined**: `savepoint`'s project-file row and `## Savepoint` block (#363): `/curate` covers the session end here and the auto-loaded set is being thinned; revisit if a mid-day handoff is needed. <!-- verify: F=~/repos/agent-ready-projects; if [ -f "$F/scripts/stampcheck.sh" ]; then FRAMEWORK=$F bash "$F/scripts/stampcheck.sh"; else echo "CANNOT VERIFY: no stampcheck.sh in $F"; fi --> On DRIFT, `/update-drift`. History: `memory/archive/session-archive.md`.
- **Open issues**: `gh issue list` (28 open on 2026-12-07).
- **Index size**: ceiling 20k chars. Past it, move a topic out; don't compress. <!-- verify: n=$(wc -m < memory/MEMORY.md); echo "index chars: $n (ceiling 20000)"; [ "$n" -lt 20000 ] || { echo "OVER 20k: move a topic out"; exit 1; } -->

## Active decisions

- ADR-009: the dashboard shows the day-type profile rule (product decision on live regret, not an ADR-007 promotion). ADR-006: LightGBM-Quantile + CQR, now a shadow. ADR-007: promotion method (pre-commit, then existing-data test, then review batteries). ADR-008: UTC in data, browser-local at one render boundary. ADR-003: Netlify `--force`.
- Lag-0 anchor ratified 2026-09-14: `t0` = end of tomorrow local.
