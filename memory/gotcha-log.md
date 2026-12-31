# Gotcha Log

Header markers carry entry status so a header-only scan (`grep -nE '^#{2,3} '`) is
enough to see what is still open: `[RESOLVED]` = closed, `[RESOLVED*]` = closed for
the incident with residual follow-ups named in the body, `[xN]` = recurrence count.
Markers were lifted from bodies into headers on 2026-08-26; keep new ones in the
header.

Promoted rows hold the rule and a pointer; the incident detail they carried until 2026-11-06 is in
`memory/archive/gotcha-promoted-rows-2026-11-06.md`. Rows cut on 2026-12-10, 2026-12-30 and 2026-12-31 are in `memory/archive/gotcha-rows-2026-12-10.md`. Keep new rows that short.

### A batch download failed on every request for half an hour, unseen (2026-12-31) [RESOLVED]
**Problem**: `scripts/fetch_entsoe_outages.py` sent 100 requests, three tries each, and all failed. Its log showed only a count.
**Root cause**: The period was longer than the year ENTSO-E allows, and every failure was treated as passing. The full run started without a trial of that mode.
**Fix**: a refusal is not retried, 20 failures in a row stop the run, and the reason is printed (tests in `tests/test_fetch_entsoe_outages.py`). Try each mode of a long batch for a minute before starting it.

### A saved as-of table keeps the errors of the reader that built it (2026-12-30, worked around)
**Problem**: The live LEAR arm differed from its offline replay by up to 4 EUR/MWh, which looked like a fault in the new step.
**Root cause**: The replay used a table built on 2026-12-12, before the fix of augur#55; on 27 of 370 days it held wind or sun of another place. Results from tables built before a reader fix keep the old values.
**Fix**: after a fix in how EDH files are read, list the saved tables built before it, and rerun the results on the nights they touch. EXP-053 was checked this way and stands (`scripts/exp053_old_weather.py`).

### A finished Python step can hang while it exits (2026-12-29, worked around)
**Problem**: On sadalsuud `ml.shadow.update_c3` wrote its file, logged success and then hung until its time limit (exit 124). 2 of 72 reruns hung. `update_c2`, on the nightly job's own environment, passed 12 s in 14 of 150 short reruns, with six processes at once. No nightly commit subject has carried `exit 124` so far.
**Root cause**: Not found. The process sits in Python's shutdown: one thread in `pause`, the others waiting on a lock, jemalloc's (pyarrow) among them. Python 3.14.4.
**Fix**: every step and the smoke gate leave through `ml/step_exit.py` (`os._exit`), and each has a time limit; together they fit the 90 minutes `wait_for_edh.sh` reserves (`tests/test_step_exit.py`). After it, 150 reruns each of `update_c3` and `update_c2`: no hang. Git calls in the job still have no limit. Repeat such tests one at a time on sadalsuud: four LightGBM runs at once are so slow that they look like a hang.

## Promoted

| Date | Gotcha | Occurrences | Promoted to |
|------|--------|-------------|-------------|
| 2026-06-07 | EDH schema bumps need a consumer audit on BOTH sides; neither migrates automatically. Audit (a) `static/js/modules/data-processor.js` + `tab-charts.js`, (b) `ml/data/consolidate.py` parsers, (c) any other `json.load`/`fetch` of EDH files. | 2, last 2026-06-07 (amended 06-10) | This table; incidents in `memory/archive/gotcha-log-resolved.md`; checked 2026-11-06. |
| 2026-06-12 | rc=0 is not output quality. Assert on the output artifact at the step that owns it, and ship the assertion with its reader. | 8, last 2026-12-11 **Did not take.** | `scripts/daily_update.sh` post-run guards; reader: `heartbeat_check.sh` |
| 2026-08-28 | A freshness gate must test freshness, not a proxy: state the property positively, then ask whether the test implies it. Monotonicity is not freshness. | 6, last 2026-12-08 **Did not take.** | `scripts/wait_for_edh.sh` clause (c); `daily_slot_done.sh`, `heartbeat_check.sh` |
| 2026-11-28 | **A number derived from another component's timing goes stale when that timing moves.** When a job or an upstream changes when it runs, grep for every threshold, hold and grace derived from it. | 6, last 2026-12-13 | `tests/test_daily_slot_done.py::test_timer_fires_at_the_guards_slot`; `TestAgeThreshold` |
| 2026-08-30 | A number in a durable record (registry, ADR, memory) ships with the script that regenerates it, same commit (`audit_registry.py` check 4). | 7, last 2026-12-30 (counts in the FMEA, corrected before commit) **Did not take.** | `experiments/registry.jsonl`, `scripts/posthoc_diagnostics.py`, `scripts/vintage_counts.py` |
| 2026-09-06 | **Audit an instrument in the direction of its bias**: a failure mode that enlarges your finding is the tell. Derive fixture shape from the code that writes the records. | 4, last 2026-12-19 **Did not take.** | `update_shadow.py` `t0_utc`; `evaluate_shadow.py:t0_for_eval_day`; `TestT0Resolution` |
| 2026-09-04 | **A data gate covers some of {presence, structure, span, values, recency}: name which, and what the list omits.** The EDH gate reads only `entsoe` and `load_forecast`, never span. | 3, last 2026-09-14 | No span check either side. EDH `wind_forecast` in `CRITICAL_FEEDS` is unmerged (`critical-feeds-wind-forecast`). Size expectation: per source, p75 (`docs/archive/hypothesis-log-resolved.md`). Issues: `memory/upstream-edh.md` |
| 2026-09-10 | **A probe whose "cannot tell" reads like its negative result will be inert and look healthy.** If a check may fail open, verify it end to end on the host that runs it, and prefer a dependency that cannot be absent. | 4, last 2026-12-07 **Did not take.** | Was `wait_for_edh.sh:upstream_publish_failed`, retired 2026-12-13 with its source (augur#49); checked 2026-12-13 |

## Mechanized

Review findings turned into a deterministic check (`review-changes` Step 3.1). `live` means a seeded positive made the check fail. Occurrences count sightings after it went live. Format: agent-ready-projects `templates/gotcha-log.md`. Older `live` rows and the dropped proposals are unedited in `memory/archive/gotcha-mechanized-live-2026-11-16.md` (the tests speak for themselves); a recurrence moves its row back with the count.

| Date | Finding shape | Check | Status | Occurrences |
|------|---------------|-------|--------|-------------|
| 2026-12-28 | An alarm marker without a fixed heartbeat kind mails as a new problem every morning (2026-09-11, 2026-12-04). Building the check found five more, among them `t0 backwards`, whose rule never matched | `tests/test_marker_kinds.py`, reads the markers from the scripts | live (failed on the old rules) | 0 |

---

**Resolved entries live in `memory/archive/gotcha-log-resolved.md`** (moved 2026-10-16 to cut the read surface). Grep it by mechanism before filing a new entry: a recurrence of an archived gotcha is filed here with `[xN]` and a pointer to the archived one.
