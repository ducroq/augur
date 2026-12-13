# Gotcha Log

Header markers carry entry status so a header-only scan (`grep -nE '^#{2,3} '`) is
enough to see what is still open: `[RESOLVED]` = closed, `[RESOLVED*]` = closed for
the incident with residual follow-ups named in the body, `[xN]` = recurrence count.
Markers were lifted from bodies into headers on 2026-08-26; keep new ones in the
header.

Promoted rows hold the rule and a pointer; the incident detail they carried until 2026-11-06 is in
`memory/archive/gotcha-promoted-rows-2026-11-06.md`. Rows cut on 2026-12-10 are in `memory/archive/gotcha-rows-2026-12-10.md`. Keep new rows that short.

### A scripted file move truncated the destination before reading it (2026-12-12)
**Problem**: Moving EXP-044 to the run archive with `open(R, 'w').write(open(R).read() + ...)` emptied the archive first; the registry audit reported EXP-041 and EXP-043 as EDITED. Restored with `git checkout --`.
**Root cause**: `open(..., 'w')` truncates before the inner `read()` runs.
**Fix**: `scripts/move_backlog_section.py` reads all three backlog files before writing, and carries addenda with their entry, writes the destination first, and refuses unless the audit's normalised view of every other section, and the text outside sections, are unchanged (Mechanized row). It refuses layouts it cannot split safely: fenced `## ` lines, addendum ids, stray addenda. Never move a pinned section by hand.

### Two planned arms could not move the metric they were scored on (2026-12-12)
**Problem**: R1 planned EXP-045 (rescale LightGBM's flat p50) and an EXP-046 level-only weather term. Both are invisible to k6 regret, which depends only on the order of the 24 hours. Found while drafting, before any pin.
**Root cause**: The arms were designed from the literature's framing (amplitude, level) without checking the criterion's invariances.
**Fix**: Before designing an arm, list what the scoring function is invariant to (`score_block`: any order-preserving map within a block) and reject arms that are such a map.

## Promoted

| Date | Gotcha | Occurrences | Promoted to |
|------|--------|-------------|-------------|
| 2026-06-07 | EDH schema bumps need a consumer audit on BOTH sides; neither migrates automatically. Audit (a) `static/js/modules/data-processor.js` + `tab-charts.js`, (b) `ml/data/consolidate.py` parsers, (c) any other `json.load`/`fetch` of EDH files. | 2 — 2026-06-07, amended 2026-06-10 | This table; incidents in `memory/archive/gotcha-log-resolved.md`; checked 2026-11-06. |
| 2026-06-12 | rc=0 is not output quality. Assert on the output artifact at the step that owns it, and ship the assertion with its reader. | **8** — last 2026-12-11 (EDH: `data_fetcher` exited 0 on a crash and the previous report was still there, so my no-publish test could have passed on it). **The promotion did not take.** | `scripts/daily_update.sh` post-run guards; reader: `heartbeat_check.sh` |
| 2026-07-03 | A demoted/backup component must NEVER abort or gate the production path. When demoting, audit every `set -e`, "must succeed" and import-probe site. | 2 — both 2026-07-03 (ARF under `set -e`; `DEP_PROBE` gating on `import river`) | `scripts/daily_update.sh`: every step under `set +e` with rc in the commit subject; dep-probe is lightgbm/pandas only (ARF itself left the job 2026-12-12) |
| 2026-08-28 | A freshness gate must test freshness, not a proxy: state the property positively, then ask whether the test implies it. Monotonicity is not freshness. | **6** — last 2026-12-08. **The promotion did not take; the fix is the property itself (`slot_date`, live since 2026-12-09)** | `scripts/wait_for_edh.sh` clause (c); `daily_slot_done.sh`, `heartbeat_check.sh` |
| 2026-11-28 | **A number derived from another component's timing goes stale when that timing moves.** When a job or an upstream changes when it runs, grep for every threshold, hold and grace derived from it. | **6** — last 2026-12-13 (the CQR live check's population started at the deploy day's 22:00 `t0`, but the runs were evening runs then, so that vintage came from the pre-fix run; augur#19) | `tests/test_daily_slot_done.py::test_timer_fires_at_the_guards_slot`; `TestAgeThreshold` |
| 2026-08-28 | A data-derived cursor needs an assertion on its rate AND its place: a check on the delta cannot see a constant offset (augur#34). | 1 — 2026-08-28. **The promotion took** (caught the 2026-09-04 outage recovery); limit found 2026-09-14 | `ml/shadow/update_shadow.py:classify_t0_advance` + `scripts/daily_update.sh` t0 marker; place is only probed by hand: `scripts/check_gate_lag.sh` compares report timestamps, not `t0` |
| 2026-08-30 | A number in a durable record (registry, ADR, memory) ships with the script that regenerates it, same commit (`audit_registry.py` check 4). | **6** — last 2026-12-12 (EXP-043's post-hoc two-arm numbers reached the docs before `scripts/exp043_posthoc_two_arm.py`; the doc review caught it). **The promotion did not take** | `experiments/registry.jsonl`, `scripts/posthoc_diagnostics.py`, `scripts/vintage_counts.py` |
| 2026-08-31 | **An integrity check that makes the correct action fail is a defect, not strictness.** Enumerate the legitimate changes an immutability check must permit, give each an auditable route, and keep a hashed slice's boundary independent of what follows it. | **2** — 2026-08-31, 2026-09-10 | `scripts/audit_registry.py:PRECOMMIT_REV_BY_ID`, `method_sections`; `tests/test_audit_registry.py` |
| 2026-09-06 | **A comparison harness needs an absolute floor, not only pairwise tests.** Add the cheapest baseline as a permanent arm, keep "not computed" distinct from "no edge" (null, never 0.0), and ask what the floor's own variance is: a noisy floor manufactures skill (EXP-036: +5.1% became −12.4%). | 1 — 2026-09-06; 2026-09-11 (EXP-036) | `ml/shadow/evaluate_shadow.py` naive fields; `scripts/exp035_naive_floor.py`; `docs/archive/hypothesis-log-resolved.md` [2026-09-06]; augur#29 |
| 2026-09-06 | **Audit an instrument in the direction of its bias**: a failure mode that enlarges your finding is the tell. Derive fixture shape from the code that writes the records. | **3** — 2026-09-06; 2026-09-14; 2026-10-28 (`eval_log` scored only h1_24 → `regret.py`) | `update_shadow.py` `t0_utc`; `evaluate_shadow.py:t0_for_eval_day`; `TestT0Resolution` |
| 2026-09-04 | **A data gate covers some of {presence, structure, span, values, recency}: name which, and what the list omits.** The EDH gate reads only `entsoe` and `load_forecast`, never span. | **3** — 2026-09-04; 2026-09-11 (augur#31); 2026-09-14 (augur#34) | No span check either side. EDH `wind_forecast` in `CRITICAL_FEEDS` is unmerged (`critical-feeds-wind-forecast`). Size expectation: per source, p75 (`docs/archive/hypothesis-log-resolved.md`). Issues: `memory/upstream-edh.md` |
| 2026-09-10 | **A probe whose "cannot tell" reads like its negative result will be inert and look healthy.** If a check may fail open, verify it end to end on the host that runs it, and prefer a dependency that cannot be absent. | **4** — last 2026-12-07 (augur#47). **The promotion did not take.** | Was `wait_for_edh.sh:upstream_publish_failed`, retired 2026-12-13 with its source (augur#49); checked 2026-12-13 |

## Mechanized

Review findings turned into a deterministic check (`review-changes` Step 3.1). `live` means a seeded positive made the check fail. Occurrences count sightings after it went live. Format: agent-ready-projects `templates/gotcha-log.md`. Rows `live` with 0 occurrences moved unedited to `memory/archive/gotcha-mechanized-live-2026-11-16.md` (the tests speak for themselves); a recurrence moves its row back with the count.

| Date | Finding shape | Check | Status | Occurrences |
|------|---------------|-------|--------|-------------|
| 2026-12-12 | A hand-scripted move of a pinned backlog section corrupted the destination file | `scripts/move_backlog_section.py` + `tests/test_move_backlog_section.py::test_a_corrupting_cut_writes_nothing` | live (seeded: disabling the section check turns the test red) | 0 |
| 2026-11-16 | A pre-committed pooled DM set `hac_lags` below the lag at which the same realised hours recur (blocks of one vintage overlap blocks of later ones) | a helper in `ml/shadow/metrics.py` that derives the minimum lag from the rows' realised timestamps, asserted by each runner | proposed | 1 |
| 2026-11-06 | A scripted row edit left a table with broken `> ` prefixes, invisible in the diff | Blockquote-continuity rule in `~/repos/agent-ready-projects/scripts/md-structure-check.sh` | proposed | 1 |
| 2026-11-15 | A "slot done" check that reads local HEAD counts a commit that never pushed (reboot between commit and push) | `tests/test_daily_slot_done.py::test_unpushed_slot_commit_reruns` | proposed | 1 |
| 2026-11-15 | A vintage window described as "fully realised" held a 71-hour last vintage (EXP-042); the count of vintages said 14, the count of hours did not | `contexts` mode of `scripts/exp021_foundation_zeroshot.py` prints every vintage with fewer than 72 targets | proposed | 1 |
| 2026-10-29 | An amended or rebased pin still resolves from the reflog, so `git show` alone can't detect it | `scripts/audit_registry.py` check 5: each pin must pass `git merge-base --is-ancestor <pin> HEAD` | live (seeded orphan commit) | 1 (2026-11-16: the default pin skipped it, augur#42; closed 2026-12-07, row above) |
| 2026-11-07 | Heavy Python deps added to `requirements.txt` could reach the Netlify build (augur#35) | `tests/test_update_fm.py`: `test_torch_stays_out_of_what_netlify_may_install` | proposed | 1 |
| 2026-11-07 | A shadow step's `rc=N` marker read as production down in the heartbeat mail | `tests/test_heartbeat_check.py`: `test_fm_failure_is_not_reported_as_production_down` | proposed | 1 |
| 2026-11-08 | A pipeline step that never ran leaves its rc unset, and `${RC:-0}` reads it as OK | `scripts/daily_update.sh`: `[ALARM: profile forecast t0 behind shadow]` compares the artifact's `t0` with the shadow's | live | 1 |
| 2026-12-04 | A gate marker with no `marker_kinds` rule put its numbers in the heartbeat fingerprint, so every morning mailed as a new episode (2nd time; 1st: gate timeout, 2026-09-11) | a test that renders every `[ALARM:` emitter in `wait_for_edh.sh`/`daily_update.sh` and asserts a canonical kind <!-- placeholder --> | proposed | 1 |
| 2026-11-08 | Hypothesis-log Methods that gate live swaps were pinned by convention only | `scripts/audit_registry.py` check 6 (`HYPOTHESIS_PINS`, 17 Methods, both files) | live | 1 |

---

**Resolved entries live in `memory/archive/gotcha-log-resolved.md`** (moved 2026-10-16 to cut the read surface). Grep it by mechanism before filing a new entry: a recurrence of an archived gotcha is filed here with `[xN]` and a pointer to the archived one.
