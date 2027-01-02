# Memory

Last audit: 2026-12-12 (clean; 3 stale placeholder markers in the gotcha log fixed first)

<!-- Read at session start. POINTERS ONLY: one line per fact, depth lives in topic files.
     Rewritten lean 2026-10-16 (was 46.6k chars); the previous text is verbatim in
     memory/archive/memory-index-2026-10-16.md. Do not grow narrative back here. -->

## ON "CONTINUE" — the queue (updated 2027-01-02)

**Price accuracy is the criterion** (engineer, 2026-12-27), not cheap-hour regret; pinned Methods stay as written. The dashboard shows Chronos-Bolt (ADR-010), the bar for a challenger. Aim: experiments that could carry a paper, `docs/paper-direction.md`.

Start with `git pull`, the last `Daily update` subjects (`git log origin/main --grep "^Daily update" -3 --format=%s`), `.venv/bin/python scripts/vintage_counts.py` (a read it shows as "due now" goes first; never count by hand) and `gh issue list` (EDH files requests here, "From energyDataHub").

**Where we stand**: offline, regional weather and market data make Chronos-2 12% better (`WM`, EXP-053), and Chronos-3 on those inputs another 3% (1% in autumn; EXP-055). Plant outages add nothing (EXP-057). Five live arms run until their read (`docs/hypothesis-log.md`). Until then their errors decide nothing and don't go on the dashboard. The engineer favours arms running in parallel.

**Then take the first item that isn't waiting:**

1. **Check: German load and onshore wind are missing since 2027-01-01** (`docs/model-progress-log.md`, energydatahub#113). EXP-054 and EXP-056 read them; their nights still count. Expect `[ALARM: regional input warning]` from about 4 January: known, nothing to fix here. If EDH changes the series, a changed input is a new arm.
2. **START HERE: record for a paper** (`docs/paper-logging-fmea.md`, rows 5, 8, 12): a nightly line with code commit and package versions first, because those can't be recovered later. It changes the nightly job, so it gets a review and the engineer's go. Then a table of lost nights with the reason, and EDH's commit times saved monthly.
3. **Small, in this order**: augur#47, augur#36, augur#35; then augur#33 (also covers empty charts). augur#41: no NumPy bump without pandas 3.x.
4. **augur#49 leftovers**, each a gate change on a night of its own, with a review. With them, augur#52 (fewer mails).
5. **Waiting: border capacity** (augur#57), the remaining idea for hours above 300 EUR/MWh. EDH collects it since 2027-01-01, so 56 nights are there around 2027-02-26. Cautions, such as placeholder values and whether DE_LU and BE are from before the auction: energydatahub#112. No paid futures data (engineer, 2026-12-30).
6. **Later**, in the order of `docs/sota-2026-12.md`: residual load (about three months of `*_ned_forecast_extended.json`; first file 2026-12-28, contents not checked), a holiday correction, gas and CO2 as a LEAR arm. A scoreboard in place of the Model tab (augur#45; retires `static/data/augur_forecast.json`), filled after the first read.
7. **Engineer decides**: how the best method is chosen (March 2027, before the first read); ovr.news duplicates; whether NexusMind#967 recovered. Infra owns sadalsuud resets (augur#40).

**Heavy jobs don't run on situla by day**: another machine, booked through infra (relayed by another session, 2027-01-01). At night it was fine for EXP-057.

**Nothing is published before mid-2027** (engineer, 2026-12-28). Don't raise price licensing again before then; the findings are in ADR-011.

**Every session**: prune, also when `scripts/read_surface.sh` is under its ceiling. Next: thin `CLAUDE.md`, Architecture included, which repeats `scripts/daily_update.sh` (engineer's go, 2027-01-02, for that protected section; keep every Hard Constraint, and have a fresh reader compare old and new). Then the generated `docs/experiment-results.md`. **Never touch `/mnt/sadalmelik`** (NAS, PII). Outside reviews go through `outside-run review` (`.claude/review-profile.md`). Vibe has a standing claim since 2026-12-27: add `--parent augur-vibe-standing --go "<engineer's words>"`, at most USD 5 a month and USD 2 a run; anything more goes to infra first. Its prompt file holds about 600 bytes and it has no search tool, so inline what it reviews. **Reviewers never run a read script on live data, and delete nothing they didn't create**: brief them so.

## Topic files

| File | Load when |
|---|---|
| `memory/model-class-findings.md` | Any model work: standing conclusions, opens with the EXP-036 correction |
| `docs/runbook-rare.md` | An alarm that `docs/RUNBOOK.md` doesn't list |
| `memory/upstream-edh.md` | An EDH publish is late, short or missing (EDH runs on sadalsuud since 2026-12-11) |
| `memory/gotcha-log.md` | Stuck: Promoted patterns + open entries. Resolved ones are in `memory/archive/gotcha-log-resolved.md`; grep it by mechanism |
| `memory/archive/session-archive.md` | Before re-opening a settled question: dated closed-work sections |
| `memory/data-formats.md` | Parsing or changing EDH data: schema v2.2 envelope, units, timezones |
| `memory/archive/` | Retired text, unedited: `ml-decisions.md` (ARF-era architecture, archived 2026-12-12), the 2026-10-16 index, resolved gotchas, the Promoted rows before thinning (`gotcha-promoted-rows-2026-11-06.md`) |
| `docs/archive/hypothesis-log-resolved.md` | A citation like `hypothesis-log.md [2026-09-14]` for a resolved entry |

## Current state

- **Production**: as `CLAUDE.md` Stack. Revert = `static/js/modules/forecast-source.js`. <!-- verify: grep -q "ml.shadow.update_fm" scripts/daily_update.sh && grep -q "augur_forecast_fm.json" static/js/modules/forecast-source.js && echo PASS || { echo FAIL; exit 1; } -->
- **Daily job** on sadalsuud: as `CLAUDE.md` Architecture. A reboot re-runs a killed job since 2026-11-15 (`OnBootSec` + `scripts/daily_slot_done.sh`, augur#39; proven 2026-12-08). Unclean resets: augur#40 (infra). <!-- verify: ssh sadalsuud "systemctl is-enabled augur-daily.timer && systemctl is-active augur-daily.timer" 2>/dev/null | grep -q "enabled" && echo PASS || { echo FAIL; exit 1; } -->
- **Gate lag** (augur#34): <!-- verify: if ssh -o BatchMode=yes -o ConnectTimeout=6 sadalsuud true 2>/dev/null; then ssh -o BatchMode=yes -o ConnectTimeout=6 sadalsuud 'bash -s' < scripts/check_gate_lag.sh; else echo "CANNOT VERIFY: sadalsuud unreachable"; fi -->
- **Guards**: t0-advance alarm, content-contract gate, no clock floor. <!-- verify: grep -q "classify_t0_advance" ml/shadow/update_shadow.py && grep -q "T0_MARKER" scripts/daily_update.sh && grep -q "expected_points" scripts/wait_for_edh.sh && ! grep -qE 'MIN_PUBLISH_HOUR_UTC[=}]|[$]MIN_PUBLISH_HOUR_UTC' scripts/wait_for_edh.sh && echo "guard, marker and content-contract gate present; clock floor gone" || exit 1 -->
  Plus post-run output guards. <!-- verify: grep -q "EVAL_LAG_DAYS" scripts/daily_update.sh && grep -q "PROFILE_HOURS" scripts/daily_update.sh && ! grep -qE '^[^#]*python -m ml[.]update' scripts/daily_update.sh && echo PASS || { echo FAIL; exit 1; } -->
- **Alerting**: as `CLAUDE.md` Architecture; RUNBOOK "Monitoring". <!-- verify: [ -f scripts/notify_email.py ] && [ -f scripts/alert_failure.sh ] && [ -f scripts/heartbeat_check.sh ] && grep -q "OnFailure=augur-alert" scripts/systemd/augur-daily.service.d/alert.conf && echo PASS || { echo FAIL; exit 1; } -->
- **Cheap-hour regret** (nightly since 2026-10-28): live since 09-14 the profile floor ranks cheap hours about 2× better than production in every block. <!-- verify: grep -q "ml.shadow.regret" scripts/daily_update.sh && [ -s ml/shadow/regret_log.jsonl ] && echo "regret step wired, log present" || exit 1 -->
- **Skill floor (augur#29)**: verdict confirmed 2026-11-06 (`scripts/augur29_verdict.py`): mean skill vs the carry −0.152, 78% of it one row (2026-10-24). The eval log scores both floors daily. <!-- verify: grep -q "lightgbm_skill_vs_naive" ml/shadow/evaluate_shadow.py && grep -q "NAIVE_MARKER" scripts/daily_update.sh && grep -q "t0_utc" ml/shadow/update_shadow.py && echo "floor, reader and anchor all present" || exit 1 -->
- **Model-class record**: EXP-001..057 in the registry; 017, 034, 040, 045, 046, 048, 054 and 056 have no row (not run or not used). Verdicts → `docs/experiment-results.md`. <!-- verify: [ -f scripts/exp021_foundation_zeroshot.py ] && .venv/bin/python -c "import json;g=json.load(open('ml/shadow/exp021_foundation_aligned/summary.json'))['gates']['primary'];print('primary verdict',g['verdict']);raise SystemExit(0 if g['verdict'].startswith('SUPERIORITY') else 1)" -->
  <!-- verify: n=$(wc -l < experiments/registry.jsonl); last=$(tail -1 experiments/registry.jsonl | .venv/bin/python -c "import json,sys; print(json.load(sys.stdin)['id'])"); echo "$n lines, last $last (floor 44)"; [ "$n" -ge 44 ] || exit 1 -->
- **Chronos environment**: `local/venv-chronos` on situla (gitignored; `uv` from `requirements.lock`), with both models cached. The main `.venv` has no `chronos`. <!-- verify: if [ -d local/venv-chronos ]; then local/venv-chronos/bin/python -c "import chronos; print('chronos', chronos.__version__)"; else echo "CANNOT VERIFY: no local/venv-chronos here"; fi -->
- **Experiment data** (gitignored dumps) lives in `/home/jeroen/lab/augur/shadow/`, linked back to its old paths; `scripts/link_lab.sh` recreates the links (2026-10-16). It isn't byte-reproducible, so treat it as data. <!-- verify: [ -L lab ] && [ -L ml/shadow/exp021_foundation_aligned/contexts.parquet ] && [ -f ml/shadow/exp028_chronos2/c2_predictions.parquet ] && echo "lab link + data links resolve" || { echo "links missing: run scripts/link_lab.sh"; exit 1; } -->
- **Tests**: 904 collected on 2027-01-01. Run them in eight parts split by test id (`awk NR%8`), each under `taskset -c` on its own two cores: 30 s on situla. Some ids hold spaces, so read each part with `mapfile -t`. Without pinning, LightGBM's threads fight and it takes 25 minutes. The probe is a floor: a drop means tests were lost. <!-- verify: n=$(.venv/bin/python -m pytest tests/ --collect-only -q 2>&1 | grep -oE "[0-9]+ tests" | grep -oE "[0-9]+"); echo "collected ${n:-none} (floor 904)"; [ "${n:-0}" -ge 904 ] || exit 1 -->
- **Branches**: `wip/drop-epex-target` (REVIEW-class, stale number, mostly overtaken by the 2026-12-19 source ranking) and two April feature branches stay parked, unmerged and undeleted on purpose. Reasons in `memory/archive/memory-index-2026-10-16.md`.
- **Framework**: pinned by the `CLAUDE.md` stamp (drift-checked 2026-12-12). Declines → `memory/archive/session-archive.md` (Closed 2026-12-12). <!-- verify: F=~/repos/agent-ready-projects; if [ -f "$F/scripts/stampcheck.sh" ]; then FRAMEWORK=$F bash "$F/scripts/stampcheck.sh"; else echo "CANNOT VERIFY: no stampcheck.sh in $F"; fi --> On DRIFT, `/update-drift`.
- **Index size**: ceiling 20k chars. Past it, move a topic out; don't compress. <!-- verify: n=$(wc -m < memory/MEMORY.md); echo "index chars: $n (ceiling 20000)"; [ "$n" -lt 20000 ] || { echo "OVER 20k: move a topic out"; exit 1; } -->

## Active decisions

- ADR-010: the dashboard shows Chronos-Bolt, the ADR-009 profile rule is the fallback (product decision on price accuracy; overrides EXP-041's no-swap). ADR-006: LightGBM-Quantile + CQR, now a shadow. ADR-007: promotion method (pre-commit, then existing-data test, then review batteries). ADR-008: UTC in data, browser-local at one render boundary. ADR-003: Netlify `--force`. ADR-011: archive format; forecasts readable, inputs encrypted.
- Lag-0 anchor ratified 2026-09-14: `t0` = end of tomorrow local.
