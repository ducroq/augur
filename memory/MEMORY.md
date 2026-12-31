# Memory

Last audit: 2026-12-12 (clean; 3 stale placeholder markers in the gotcha log fixed first)

<!-- Read at session start. POINTERS ONLY: one line per fact, depth lives in topic files.
     Rewritten lean 2026-10-16 (was 46.6k chars); the previous text is verbatim in
     memory/archive/memory-index-2026-10-16.md. Do not grow narrative back here. -->

## ON "CONTINUE" — the queue (updated 2026-12-31)

**Price accuracy is the criterion** (engineer, 2026-12-27), not cheap-hour regret; pinned Methods stay as written. The dashboard shows Chronos-Bolt (ADR-010), and it's the bar for a challenger. Aim: experiments that could carry a paper, `docs/paper-direction.md`.

Start with `git pull`, the last `Daily update` subjects (`git log origin/main --grep "^Daily update" -3 --format=%s`), `.venv/bin/python scripts/vintage_counts.py` (a read it shows as "due now" goes first; never count by hand) and `gh issue list` (EDH files requests here, "From energyDataHub").

**Where we stand**: Chronos-2 with regional weather and market data (`WM`) is 12% below `C_all` offline (EXP-053) and live from the night of 2026-12-31 (EXP-054). Chronos-3 on the same inputs is 3% better still offline, and 1% in autumn (EXP-055). Five arms run until their read (`docs/hypothesis-log.md`): EXP-047, EXP-050 (LEAR), EXP-051 (Chronos-3), EXP-054, EXP-056 (Chronos-3 with `WM`'s inputs). Until then their errors decide nothing and don't go on the dashboard. The engineer favours arms running in parallel. Findings: `docs/model-progress-log.md`.

1. **Check the first nightly run of EXP-056** (2027-01-01, 05:00): `ml/shadow/exp056_live/` has a file for that night and the subject has no `combined arm` marker. That run is also the first on EDH's rewritten git history (energydatahub#9): tell EDH if anything looks off (it asked). Its gate reads EDH's commits, so look at `logs/daily_update.log` too.
2. **Plant outages as an input (augur#57)**. Every version of past reports is being fetched with `scripts/fetch_entsoe_outages.py` into `~/lab/augur/data/entsoe_outages/`: all zones but Germany on 2026-12-31 (user service `augur-outages`, log `local/outages-versions.log`; it stops at 19:00), Germany's thermal and nuclear plants on 2027-01-01 from 09:00 (user timer `augur-outages-de` on situla, gone after a reboot). **Use `list/` and `versions/` together**: a request by id leaves out withdrawn versions (A13), which `list/` has; that is nearly all of what `count` calls incomplete (NL: 1 of 1,040 left). Check with `count`; rerun `versions` for what failed (add `--fuels B02 B03 B04 B05 B06 B14` for Germany), and hold it if EDH's evening publish is missing. Then draft it as EXP-057: what was known at `tau` about capacity out of service, as an extra input beside `WM`'s, on past nights. Hours above 300 EUR/MWh are the open problem.
   EDH builds two feeds (energydatahub#112): border capacity first, then outages, wanted whatever our test shows (engineer, 2026-12-31). No dates. **To check before using capacity**: for Germany and Belgium the values may be what was left after the auction (flow-based coupling), not what bidders saw. No paid futures data (engineer, 2026-12-30).
3. **Record for a paper** (`docs/paper-logging-fmea.md`): list lost nights with their reason; a nightly line with code commit and package versions; EDH commit times saved monthly. For the engineer: how the best method is chosen (March 2027, before the first read; `docs/paper-direction.md`).
4. **Later**, in the order of `docs/sota-2026-12.md`: residual load (about three months of EDH's `*_ned_forecast_extended.json`; first file 2026-12-28, contents not checked yet, format in `memory/data-formats.md`), a holiday correction, gas and CO2 as a LEAR arm (Yahoo has the history). EXP-048 (ensemble, augur#9) looks unpromising with today's members. A scoreboard in place of the hidden Model tab (augur#45; retires `static/data/augur_forecast.json`), filled after the first read.
5. **augur#49 leftovers**, each a gate change on a night of its own, with a review: rerun after the gate consumed its report; heartbeat threshold (~12h); holds outlasting the 1-2h window. With them, augur#52 (fewer mails; the varying alarm texts are fixed since 2026-12-28).
6. **Small, ready to pick up, in this order**: augur#47, augur#36, augur#35; then augur#33 (now also covers empty charts). augur#41: no NumPy bump without pandas 3.x.
7. **Engineer decides**: ovr.news duplicates; whether NexusMind#967 recovered. Parked: EXP-018a (augur#28, closed 2026-12-28), EXP-040 (TabPFN-3 is non-commercial), EXP-045 and EXP-046. Infra owns sadalsuud resets (augur#40).

**Nothing is published before mid-2027** (engineer, 2026-12-28). Don't raise price licensing again before then; the findings are in ADR-011.

**Every session**: prune, also when `scripts/read_surface.sh` is under its ceiling. Next: `docs/RUNBOOK.md` (rows whose alarm never fired) and `docs/output-formats.md`. **Never touch `/mnt/sadalmelik`** (NAS, PII). Outside reviews go through `outside-run review` (`.claude/review-profile.md`). Vibe has a standing claim since 2026-12-27: add `--parent augur-vibe-standing --go "<engineer's words>"`, at most USD 5 a month and USD 2 a run; anything more goes to infra first. Its prompt file holds about 600 bytes and it has no search tool, so inline what it reviews. **Reviewers never run a read script on live data, and delete nothing they didn't create**: brief them so.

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

- **Production**: as `CLAUDE.md` Stack. Revert = `static/js/modules/forecast-source.js`. <!-- verify: grep -q "ml.shadow.update_fm" scripts/daily_update.sh && grep -q "augur_forecast_fm.json" static/js/modules/forecast-source.js && echo PASS || { echo FAIL; exit 1; } -->
- **Daily job** on sadalsuud: as `CLAUDE.md` Architecture. A reboot re-runs a killed job since 2026-11-15 (`OnBootSec` + `scripts/daily_slot_done.sh`, augur#39; proven 2026-12-08). Unclean resets: augur#40 (infra). <!-- verify: ssh sadalsuud "systemctl is-enabled augur-daily.timer && systemctl is-active augur-daily.timer" 2>/dev/null | grep -q "enabled" && echo PASS || { echo FAIL; exit 1; } -->
- **Gate lag** (augur#34): <!-- verify: if ssh -o BatchMode=yes -o ConnectTimeout=6 sadalsuud true 2>/dev/null; then ssh -o BatchMode=yes -o ConnectTimeout=6 sadalsuud 'bash -s' < scripts/check_gate_lag.sh; else echo "CANNOT VERIFY: sadalsuud unreachable"; fi -->
- **Guards**: t0-advance alarm, content-contract gate, no clock floor. <!-- verify: grep -q "classify_t0_advance" ml/shadow/update_shadow.py && grep -q "T0_MARKER" scripts/daily_update.sh && grep -q "expected_points" scripts/wait_for_edh.sh && ! grep -qE 'MIN_PUBLISH_HOUR_UTC[=}]|[$]MIN_PUBLISH_HOUR_UTC' scripts/wait_for_edh.sh && echo "guard, marker and content-contract gate present; clock floor gone" || exit 1 -->
  Plus post-run output guards. <!-- verify: grep -q "EVAL_LAG_DAYS" scripts/daily_update.sh && grep -q "PROFILE_HOURS" scripts/daily_update.sh && ! grep -qE '^[^#]*python -m ml[.]update' scripts/daily_update.sh && echo PASS || { echo FAIL; exit 1; } -->
- **Alerting**: as `CLAUDE.md` Architecture; RUNBOOK "Monitoring". <!-- verify: [ -f scripts/notify_email.py ] && [ -f scripts/alert_failure.sh ] && [ -f scripts/heartbeat_check.sh ] && grep -q "OnFailure=augur-alert" scripts/systemd/augur-daily.service.d/alert.conf && echo PASS || { echo FAIL; exit 1; } -->
- **Cheap-hour regret** (nightly since 2026-10-28): live since 09-14 the profile floor ranks cheap hours about 2× better than production in every block. <!-- verify: grep -q "ml.shadow.regret" scripts/daily_update.sh && [ -s ml/shadow/regret_log.jsonl ] && echo "regret step wired, log present" || exit 1 -->
- **Skill floor (augur#29)**: verdict confirmed 2026-11-06 (`scripts/augur29_verdict.py`): mean skill vs the carry −0.152, 78% of it one row (2026-10-24). The eval log scores both floors daily. <!-- verify: grep -q "lightgbm_skill_vs_naive" ml/shadow/evaluate_shadow.py && grep -q "NAIVE_MARKER" scripts/daily_update.sh && grep -q "t0_utc" ml/shadow/update_shadow.py && echo "floor, reader and anchor all present" || exit 1 -->
- **Model-class record**: EXP-001..055 in the registry; 017, 034, 040, 045, 046, 048 and 054 have no row (not run or not used). Verdicts → `docs/experiment-results.md`. <!-- verify: [ -f scripts/exp021_foundation_zeroshot.py ] && .venv/bin/python -c "import json;g=json.load(open('ml/shadow/exp021_foundation_aligned/summary.json'))['gates']['primary'];print('primary verdict',g['verdict']);raise SystemExit(0 if g['verdict'].startswith('SUPERIORITY') else 1)" -->
  <!-- verify: n=$(wc -l < experiments/registry.jsonl); last=$(tail -1 experiments/registry.jsonl | .venv/bin/python -c "import json,sys; print(json.load(sys.stdin)['id'])"); echo "$n lines, last $last (floor 44)"; [ "$n" -ge 44 ] || exit 1 -->
- **Chronos environment**: `local/venv-chronos` on situla (gitignored; `uv` from `requirements.lock`), with both models cached. The main `.venv` has no `chronos`. <!-- verify: if [ -d local/venv-chronos ]; then local/venv-chronos/bin/python -c "import chronos; print('chronos', chronos.__version__)"; else echo "CANNOT VERIFY: no local/venv-chronos here"; fi -->
- **Experiment data** (gitignored dumps) lives in `/home/jeroen/lab/augur/shadow/`, linked back to its old paths; `scripts/link_lab.sh` recreates the links (2026-10-16). It isn't byte-reproducible, so treat it as data. <!-- verify: [ -L lab ] && [ -L ml/shadow/exp021_foundation_aligned/contexts.parquet ] && [ -f ml/shadow/exp028_chronos2/c2_predictions.parquet ] && echo "lab link + data links resolve" || { echo "links missing: run scripts/link_lab.sh"; exit 1; } -->
- **Tests**: 883 collected on 2026-12-31. Run them in eight parts split by test id (`awk NR%8`), each under `taskset -c` on its own two cores: 30 s on situla. Without pinning, LightGBM's threads fight and it takes 25 minutes. The probe is a floor: a drop means tests were lost. <!-- verify: n=$(.venv/bin/python -m pytest tests/ --collect-only -q 2>&1 | grep -oE "[0-9]+ tests" | grep -oE "[0-9]+"); echo "collected ${n:-none} (floor 883)"; [ "${n:-0}" -ge 883 ] || exit 1 -->
- **Branches**: `wip/drop-epex-target` (REVIEW-class, stale number, mostly overtaken by the 2026-12-19 source ranking) and two April feature branches stay parked, unmerged and undeleted on purpose. Reasons in `memory/archive/memory-index-2026-10-16.md`.
- **Framework**: pinned by the `CLAUDE.md` stamp (drift-checked 2026-12-12). Declines → `memory/archive/session-archive.md` (Closed 2026-12-12). <!-- verify: F=~/repos/agent-ready-projects; if [ -f "$F/scripts/stampcheck.sh" ]; then FRAMEWORK=$F bash "$F/scripts/stampcheck.sh"; else echo "CANNOT VERIFY: no stampcheck.sh in $F"; fi --> On DRIFT, `/update-drift`.
- **Index size**: ceiling 20k chars. Past it, move a topic out; don't compress. <!-- verify: n=$(wc -m < memory/MEMORY.md); echo "index chars: $n (ceiling 20000)"; [ "$n" -lt 20000 ] || { echo "OVER 20k: move a topic out"; exit 1; } -->

## Active decisions

- ADR-010: the dashboard shows Chronos-Bolt, the ADR-009 profile rule is the fallback (product decision on price accuracy; overrides EXP-041's no-swap). ADR-006: LightGBM-Quantile + CQR, now a shadow. ADR-007: promotion method (pre-commit, then existing-data test, then review batteries). ADR-008: UTC in data, browser-local at one render boundary. ADR-003: Netlify `--force`. ADR-011: archive format; forecasts readable, inputs encrypted.
- Lag-0 anchor ratified 2026-09-14: `t0` = end of tomorrow local.
