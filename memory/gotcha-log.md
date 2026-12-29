# Gotcha Log

Header markers carry entry status so a header-only scan (`grep -nE '^#{2,3} '`) is
enough to see what is still open: `[RESOLVED]` = closed, `[RESOLVED*]` = closed for
the incident with residual follow-ups named in the body, `[xN]` = recurrence count.
Markers were lifted from bodies into headers on 2026-08-26; keep new ones in the
header.

Promoted rows hold the rule and a pointer; the incident detail they carried until 2026-11-06 is in
`memory/archive/gotcha-promoted-rows-2026-11-06.md`. Rows cut on 2026-12-10 are in `memory/archive/gotcha-rows-2026-12-10.md`. Keep new rows that short.

### A finished Python step can hang while it exits (2026-12-29, open for the other steps)
**Problem**: On sadalsuud `ml.shadow.update_c3` wrote its file, logged success and then hung until its time limit (exit 124). 2 of 72 reruns hung. `update_c2`, on the nightly job's own environment, passed 12 s in 14 of 150 short reruns, with six processes at once. No nightly commit subject has carried `exit 124` so far.
**Root cause**: Not found. The process sits in Python's shutdown: one thread in `pause`, the others waiting on a lock, jemalloc's (pyarrow) among them. Python 3.14.4.
**Fix**: `exit_now` in `update_c3.py` leaves with `os._exit` once the file is synced: 150 reruns, no hang. The other steps still exit normally, and `consolidate`, `surcharge`, `update_shadow`, `update_profile`, `evaluate_shadow` and the first `regret` have no time limit in `daily_update.sh`, so a hang there would hold the commit until systemd's limit.

### The new nightly archive would have published input data (2026-12-28)
**Problem**: I built an archive with prices and weather in readable files, merged it, and only then heard from the engineer that input data may not be republished. This repo is public. The first run was hours away. The fix then leaked too: its range warning put real minimum and maximum prices into the readable file's metadata (found by the reviewer, not by me).
**Root cause**: I designed for later research and never asked who can read the file.
**Fix**: Before a job commits a new kind of file here, list each field and ask whether it is ours to publish, metadata and warning texts included. `test_no_input_or_actual_price_is_readable` guards this archive only.

### `set -e` did not stop my script, so a failed check was committed and pushed (2026-12-28)
**Problem**: On 2026-12-27 a multi-step command began with `set -e`. The audit and one test failed, and it still committed and pushed (to a draft branch; the registry was out of order).
**Root cause**: In the agent's Bash tool, `set -e; false; echo x` prints `x`: errexit has no effect at the top level there. In `bash -c 'set -e; false; echo x'` it works (both run 2026-12-28). `audit | grep … || true` hid the exit code as well.
**Fix**: Gate a commit with `&&` on the check's own exit code, or put the whole sequence in `bash -c` or a script file. Never pipe the gating check into `|| true`.

## Promoted

| Date | Gotcha | Occurrences | Promoted to |
|------|--------|-------------|-------------|
| 2026-06-07 | EDH schema bumps need a consumer audit on BOTH sides; neither migrates automatically. Audit (a) `static/js/modules/data-processor.js` + `tab-charts.js`, (b) `ml/data/consolidate.py` parsers, (c) any other `json.load`/`fetch` of EDH files. | 2, last 2026-06-07 (amended 06-10) | This table; incidents in `memory/archive/gotcha-log-resolved.md`; checked 2026-11-06. |
| 2026-06-12 | rc=0 is not output quality. Assert on the output artifact at the step that owns it, and ship the assertion with its reader. | 8, last 2026-12-11 **Did not take.** | `scripts/daily_update.sh` post-run guards; reader: `heartbeat_check.sh` |
| 2026-07-03 | A demoted/backup component must NEVER abort or gate the production path. When demoting, audit every `set -e`, "must succeed" and import-probe site. | 2, last 2026-07-03 | `scripts/daily_update.sh`: every step under `set +e` with rc in the commit subject; dep-probe is lightgbm/pandas only (ARF itself left the job 2026-12-12) |
| 2026-08-28 | A freshness gate must test freshness, not a proxy: state the property positively, then ask whether the test implies it. Monotonicity is not freshness. | 6, last 2026-12-08 **Did not take.** | `scripts/wait_for_edh.sh` clause (c); `daily_slot_done.sh`, `heartbeat_check.sh` |
| 2026-11-28 | **A number derived from another component's timing goes stale when that timing moves.** When a job or an upstream changes when it runs, grep for every threshold, hold and grace derived from it. | 6, last 2026-12-13 | `tests/test_daily_slot_done.py::test_timer_fires_at_the_guards_slot`; `TestAgeThreshold` |
| 2026-08-28 | A data-derived cursor needs an assertion on its rate AND its place: a check on the delta cannot see a constant offset (augur#34). | 1, last 2026-08-28. Took; limit found 2026-09-14 | `ml/shadow/update_shadow.py:classify_t0_advance` + `scripts/daily_update.sh` t0 marker; place is only probed by hand: `scripts/check_gate_lag.sh` compares report timestamps, not `t0` |
| 2026-08-30 | A number in a durable record (registry, ADR, memory) ships with the script that regenerates it, same commit (`audit_registry.py` check 4). | 6, last 2026-12-12 **Did not take.** | `experiments/registry.jsonl`, `scripts/posthoc_diagnostics.py`, `scripts/vintage_counts.py` |
| 2026-08-31 | **An integrity check that makes the correct action fail is a defect, not strictness.** Enumerate the legitimate changes an immutability check must permit, give each an auditable route, and keep a hashed slice's boundary independent of what follows it. | 2, last 2026-09-10 | `scripts/audit_registry.py:PRECOMMIT_REV_BY_ID`, `method_sections`; `tests/test_audit_registry.py` |
| 2026-09-06 | **A comparison harness needs an absolute floor, not only pairwise tests.** Add the cheapest baseline as a permanent arm, keep "not computed" distinct from "no edge" (null, never 0.0), and ask what the floor's own variance is: a noisy floor manufactures skill (EXP-036: +5.1% became −12.4%). | 1, last 2026-09-06 (EXP-036 on 09-11) | `ml/shadow/evaluate_shadow.py` naive fields; `scripts/exp035_naive_floor.py`; `docs/archive/hypothesis-log-resolved.md` [2026-09-06]; augur#29 |
| 2026-09-06 | **Audit an instrument in the direction of its bias**: a failure mode that enlarges your finding is the tell. Derive fixture shape from the code that writes the records. | 4, last 2026-12-19 **Did not take.** | `update_shadow.py` `t0_utc`; `evaluate_shadow.py:t0_for_eval_day`; `TestT0Resolution` |
| 2026-09-04 | **A data gate covers some of {presence, structure, span, values, recency}: name which, and what the list omits.** The EDH gate reads only `entsoe` and `load_forecast`, never span. | 3, last 2026-09-14 | No span check either side. EDH `wind_forecast` in `CRITICAL_FEEDS` is unmerged (`critical-feeds-wind-forecast`). Size expectation: per source, p75 (`docs/archive/hypothesis-log-resolved.md`). Issues: `memory/upstream-edh.md` |
| 2026-09-10 | **A probe whose "cannot tell" reads like its negative result will be inert and look healthy.** If a check may fail open, verify it end to end on the host that runs it, and prefer a dependency that cannot be absent. | 4, last 2026-12-07 **Did not take.** | Was `wait_for_edh.sh:upstream_publish_failed`, retired 2026-12-13 with its source (augur#49); checked 2026-12-13 |
| 2026-12-19 | **Simulate with production's own loader, on tonight's file.** Before quoting an impact, reproduce the published artifact to rounding; for a change to a nightly merge, add a simulated next file. | 1, last 2026-12-19 | This table; incidents in `memory/archive/gotcha-log-resolved.md` |

## Mechanized

Review findings turned into a deterministic check (`review-changes` Step 3.1). `live` means a seeded positive made the check fail. Occurrences count sightings after it went live. Format: agent-ready-projects `templates/gotcha-log.md`. Older `live` rows and the dropped proposals are unedited in `memory/archive/gotcha-mechanized-live-2026-11-16.md` (the tests speak for themselves); a recurrence moves its row back with the count.

| Date | Finding shape | Check | Status | Occurrences |
|------|---------------|-------|--------|-------------|
| 2026-12-28 | An alarm marker without a fixed heartbeat kind mails as a new problem every morning (2026-09-11, 2026-12-04). Building the check found five more, among them `t0 backwards`, whose rule never matched | `tests/test_marker_kinds.py`, reads the markers from the scripts | live (failed on the old rules) | 0 |

---

**Resolved entries live in `memory/archive/gotcha-log-resolved.md`** (moved 2026-10-16 to cut the read surface). Grep it by mechanism before filing a new entry: a recurrence of an archived gotcha is filed here with `[xN]` and a pointer to the archived one.
