# Gotcha Log

Header markers carry entry status so a header-only scan (`grep -nE '^#{2,3} '`) is
enough to see what is still open: `[RESOLVED]` = closed, `[RESOLVED*]` = closed for
the incident with residual follow-ups named in the body, `[xN]` = recurrence count.
Markers were lifted from bodies into headers on 2026-08-26; keep new ones in the
header.

Promoted rows hold the rule and a pointer; the incident detail they carried until 2026-11-06 is in
`memory/archive/gotcha-promoted-rows-2026-11-06.md`. Rows cut on 2026-12-10 are in `memory/archive/gotcha-rows-2026-12-10.md`. Keep new rows that short.

### A review subagent ran an interim read to prove a bypass (2026-12-14)
**Problem**: Round 1 of `/review-changes` on `scripts/product_criterion_read.py` showed the `--n` flag bypassed the no-interim-read guard by running `--n 15` on the live FM regret log. That is an interim look at a pre-registered test. The author didn't read the printed numbers; it is disclosed in `docs/hypothesis-log.md` [2026-10-28], 12-14 note.
**Root cause**: The brief said "find what breaks" without forbidding a scoring run on live data, and the bypass existed to be exercised.
**Fix**: A reviewer brief for any read script forbids scoring the real data outside the already-read population; attacks use synthetic rows (the round-2 brief did, and held). The script makes scoring private: `read_criterion` and `replay_exp041` select the cohort themselves. Delete the reviewer's console log unread.

### A scripted slice-replace deleted three tests between its markers (2026-12-14)
**Problem**: Replacing one test with `s[:s.index(A)] + new + s[s.index(B):]` also dropped the three tests that sat between A and B; the suite still passed, at 14 tests instead of 17.
**Root cause**: Earlier inserts had put other tests between the two markers; a slice replaces a range, not a function. Same class as the 12-12 truncating move (archive): a scripted edit loses text it never looked at.
**Fix**: After a scripted edit to a test file, compare the collected count with the count before (`pytest --collect-only -q`), and replace one function by its own header and the next `def test_`. The MEMORY.md collect floor catches a loss only across sessions.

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
| 2026-09-06 | **Audit an instrument in the direction of its bias**: a failure mode that enlarges your finding is the tell. Derive fixture shape from the code that writes the records. | 3, last 2026-10-28 | `update_shadow.py` `t0_utc`; `evaluate_shadow.py:t0_for_eval_day`; `TestT0Resolution` |
| 2026-09-04 | **A data gate covers some of {presence, structure, span, values, recency}: name which, and what the list omits.** The EDH gate reads only `entsoe` and `load_forecast`, never span. | 3, last 2026-09-14 | No span check either side. EDH `wind_forecast` in `CRITICAL_FEEDS` is unmerged (`critical-feeds-wind-forecast`). Size expectation: per source, p75 (`docs/archive/hypothesis-log-resolved.md`). Issues: `memory/upstream-edh.md` |
| 2026-09-10 | **A probe whose "cannot tell" reads like its negative result will be inert and look healthy.** If a check may fail open, verify it end to end on the host that runs it, and prefer a dependency that cannot be absent. | 4, last 2026-12-07 **Did not take.** | Was `wait_for_edh.sh:upstream_publish_failed`, retired 2026-12-13 with its source (augur#49); checked 2026-12-13 |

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
