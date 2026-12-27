# Memory

Last audit: 2026-12-12 (clean; 3 stale placeholder markers in the gotcha log fixed first)

<!-- Read at session start. POINTERS ONLY: one line per fact, depth lives in topic files.
     Rewritten lean 2026-10-16 (was 46.6k chars); the previous text is verbatim in
     memory/archive/memory-index-2026-10-16.md. Do not grow narrative back here. -->

## ON "CONTINUE" — the queue (rewritten 2026-12-19)

Direction (engineer, 2026-12-27): **price accuracy is the criterion**, not cheap-hour regret. It replaces the [2026-10-28] product criterion for new decisions; pinned Methods stay as written. `scripts/live_accuracy_compare.py` compares the live arms: Chronos-Bolt has the lowest first-day MAE and drives the dashboard since 2026-12-27 (ADR-010). Next candidate: EXP-047 (Chronos-2 with as-of weather). The bar for a challenger is Chronos-Bolt. Start with `git pull`, `.venv/bin/python scripts/vintage_counts.py` (a read it shows as "due now" goes before items 3-8; never count by hand) and `gh issue list` (EDH files requests as augur issues, "From energyDataHub"; a new one goes in this queue).

**Never touch `/mnt/sadalmelik`** (NAS, PII). Outside reviews go through `outside-run review` (`.claude/review-profile.md`); its prompt file holds about 600 bytes, and Vibe needs a budget claim that Augur doesn't have (ask infra) and has no search tool, so inline what it reviews. **Reviewers never run a read script on live data**: brief them so (gotcha 2026-12-14).

1. **Check the first run with the new price fallback** (pushed 2026-12-19, augur#51): only after the 12-20 05:00 run has committed; until then it still shows 180, so start at item 2. `ssh sadalsuud 'cd ~/local_dev/augur; set -a; . ./.env; set +a; PYTHONPATH=. .venv/bin/python scripts/price_source_check.py --data-dir ~/local_dev/energydatahub/data --day 2026-12-19'` must give `stored` about 124 EUR/MWh, and the 12-20 commit subject no new alarm beyond EDH's short `entsoe`. Then close augur#51.
2. **CQR live check** (augur#19): **due**, 30 of 28 on 12-19. Run `.venv/bin/python scripts/cqr_live_check.py` once, on situla; judge it by `docs/hypothesis-log.md` [2026-11-06], resolve and archive the entry (say there that EXP-015/016's premise is stale).
3. **FM read** (augur#48), 26 of 28 on 12-19, about 12-22: `scripts/product_criterion_read.py`, bar unchanged; report the 12-19 input note with it. A pass reopens EXP-028a; then EXP-047 (Chronos-2, as-of covariates), later EXP-048 (ensemble).
4. **Run EXP-045, then EXP-046** (augur#50; approved by the engineer 12-19, pinned in `docs/experiment-backlog.md`; can run before either read above). For each: write `scripts/exp04N_*.py` from the pinned Method, review and commit it **before** its one read, run on situla, add the registry row, render, log, and `scripts/move_backlog_section.py <id> --to run`. Runner notes (review 12-19): EXP-045's population now holds 231 blocks, not the 228 in its "what is known", so assert the Population rule, not the count; EXP-046's harness must pass the 12-12 parquet path explicitly (`exp043`/`exp044` scripts take the newest); never rebuild that snapshot.
   **EXP-049 ran 2026-12-27, parked** (`docs/model-progress-log.md`); overtaken by ADR-010.
   **ADR-010 follow-ups** (nightly scripts, so reviewed, on a day of their own): `heartbeat_check.sh:177` says the output was produced when Chronos-Bolt fails; `daily_update.sh` raises no alarm when the FM step is skipped (add the `t0` check the profile step has) and calls an FM failure harmless to production.
   **EXP-047 Stage 1 passes** (2026-12-27: Chronos-2 with as-of weather, MAE 24% below Chronos-Bolt). Next: Stage 2, `C` and `C_all` in the nightly job (needs the engineer's go, its own review, feasibility on sadalsuud first). Then EXP-050 (LEAR), and Chronos-3 as its own arm. Aim: `docs/paper-direction.md`.
5. **Look once at the Prices tab**: the Austrian `epex` trace was removed 12-19 (augur#23); no EPEX line, the rest unchanged.
6. **augur#49 leftovers**, each a gate-behaviour change on a night of its own, with a review: rerun after the gate consumed its report; heartbeat threshold (~12h); holds outlasting the 1-2h window.
7. **EDH** (requests go in as EDH issues): 14-slot read on 12-25 (`docs/hypothesis-log.md` [2026-12-11]; slot 12-18 came in short); energydatahub#34 (`elspot` for the second day); #105 closed 12-19 (`tab-charts.js` draws the Grid `balance_delta` line only when its status is measured: look once that it shows on a `complete` slot); #106 (Pages can go if EDH collects cleanly).
8. **PRUNE** (every session; `scripts/read_surface.sh`). Done 12-19: CLAUDE.md Key Paths thinned, the parked EXP-018a/023a entry archived, the fallback numbers scripted, 2 gotchas and 6 Mechanized rows archived. Next, in order: (a) retire the hidden Model tab and `static/data/augur_forecast.json` (augur#45; `static/js`, so reviewed, and deploys); (b) archive the CQR and FM entries with their reads (about 8k of the hypothesis log); (c) RUNBOOK: drop its probe-alarm row after 2027-01-13; (d) CLAUDE.md Architecture against the RUNBOOK, with a fresh-reader check; (e) build or drop the gotcha log's three `proposed` Mechanized rows.
9. **Standing**: EXP-018a parked (engineer 12-11, augur#28). Infra owns sadalsuud resets (augur#40). Small: augur#47, augur#33. augur#41: no NumPy bump without pandas 3.x. EXP-040: TabPFN-3 non-commercial. Engineer decides: ovr.news duplicates; check NexusMind#967 recovered.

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

- **Production**: as `CLAUDE.md` Stack. Revert = `static/js/modules/forecast-source.js`. <!-- verify: grep -q "ml.shadow.update_fm" scripts/daily_update.sh && grep -q "augur_forecast_fm.json" static/js/modules/forecast-source.js && echo PASS || { echo FAIL; exit 1; } -->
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
- **Tests**: 589 collected on 2026-12-19. Split over six parallel pytest processes the suite takes about 45 s on situla. The probe is a floor: a drop means tests were lost. <!-- verify: n=$(.venv/bin/python -m pytest tests/ --collect-only -q 2>&1 | grep -oE "[0-9]+ tests" | grep -oE "[0-9]+"); echo "collected ${n:-none} (floor 589)"; [ "${n:-0}" -ge 589 ] || exit 1 -->
- **Branches**: `wip/drop-epex-target` (REVIEW-class, stale number, mostly overtaken by the 2026-12-19 source ranking) and two April feature branches stay parked, unmerged and undeleted on purpose. Reasons in `memory/archive/memory-index-2026-10-16.md`.
- **Framework**: pinned by the `CLAUDE.md` stamp (drift-checked 2026-12-12 at v1.57.0: v1.56.1 and v1.57.0 already in force, the global skills byte-identical to v1.57.0's reference installs; audit 2026-12-12). Declines → `memory/archive/session-archive.md` (Closed 2026-12-12). <!-- verify: F=~/repos/agent-ready-projects; if [ -f "$F/scripts/stampcheck.sh" ]; then FRAMEWORK=$F bash "$F/scripts/stampcheck.sh"; else echo "CANNOT VERIFY: no stampcheck.sh in $F"; fi --> On DRIFT, `/update-drift`. History: `memory/archive/session-archive.md`.
- **Index size**: ceiling 20k chars. Past it, move a topic out; don't compress. <!-- verify: n=$(wc -m < memory/MEMORY.md); echo "index chars: $n (ceiling 20000)"; [ "$n" -lt 20000 ] || { echo "OVER 20k: move a topic out"; exit 1; } -->

## Active decisions

- ADR-010: the dashboard shows Chronos-Bolt, the ADR-009 profile rule is the fallback (product decision on price accuracy; overrides EXP-041's no-swap). ADR-006: LightGBM-Quantile + CQR, now a shadow. ADR-007: promotion method (pre-commit, then existing-data test, then review batteries). ADR-008: UTC in data, browser-local at one render boundary. ADR-003: Netlify `--force`.
- Lag-0 anchor ratified 2026-09-14: `t0` = end of tomorrow local.
