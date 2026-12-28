# Gotcha log: Mechanized rows, live with no sightings (archive)

Moved out of `memory/gotcha-log.md` ## Mechanized on 2026-11-16, unedited, to cut the read surface. Each check is live (a seeded positive made it fail) and had 0 occurrences at the move. A sighting moves its row back with the count.

| Date | Finding shape | Check | Status | Occurrences |
|------|---------------|-------|--------|-------------|
| 2026-11-16 | Check 5 read a failed `git show` of an archive as an absent file, and kept only the last of two same-id sections in one file | `tests/test_audit_registry.py::test_an_unreadable_home_at_head_fails_closed`, `::test_two_copies_in_one_file_fail` | live (seeded both) | 0 |
| 2026-11-15 | `git log --grep='^X'` matches any message line, so a body quoting a daily subject counts as that day's commit; a word-split awk also accepts `Daily   update` | `tests/test_daily_slot_done.py::test_body_line_does_not_count`, `::test_only_literal_prefix_counts` | live (seeded word-split awk) | 0 |
| 2026-11-15 | The heartbeat's freshness check uses the same `--grep='^Daily update'` (body lines count) | `tests/test_heartbeat_check.py::TestDailyCommitSelection::test_body_quote_does_not_mask_the_last_runs_alarm` | live (seeded: old `--grep` heartbeat) | 0 |
| 2026-11-10 | A staleness check that skips whole lines to ignore a commit hash also ignores what else is on them, or the same text in free-form notes | `tests/test_render_results.py::test_check_catches_tampered_registry_state_line`, `::test_hash_mask_does_not_hide_note_drift` | live | 0 |
| 2026-11-07 | A dashboard forecast step exits 0 with only some of its 72 hours filled, and the commit subject stays clean | `PROFILE_HOURS` guard in `scripts/daily_update.sh` (`[ALARM: profile forecast Nh of 72]`); seeded 24h file made it fire | live | 0 |
| 2026-10-29 | An unreachable pre-commit pin skipped check 5 for **every** entry with a WARN and still exited 0 | `scripts/audit_registry.py` check 5: `CalledProcessError` is a FAIL naming the unread revision | live (seeded `deadbee`) | 0 |
| 2026-10-29 | Run before committing, check 5 hashed HEAD only, so an uncommitted edit to a pinned Method passed | `scripts/audit_registry.py` check 5: the working-tree backlog is hashed too | live (seeded G2 30 → 25) | 0 |
| 2026-10-29 | A dated addendum that supersedes a pinned Method sat in a section check 5 never hashed, so it could be edited after results landed | `scripts/audit_registry.py` `method_sections`: `## Addendum YYYY-MM-DD to EXP-NNN` is keyed `EXP-NNN/addendum-DATE` and must be pinned | live (seeded 28 → 14 days) | 0 |
| 2026-11-06 | A pinned entry added after `PRECOMMIT_REV`, lost from the backlog, was in no key set and passed unchecked | `scripts/audit_registry.py` check 5: `PRECOMMIT_REV_BY_ID` joins the key set; `tests/test_audit_registry.py` seeds the loss | live | 0 |

## Moved 2026-12-19

Older rows unedited. Three rows marked `proposed` with a test in `tests/` do have it (found 2026-12-19; no seeded failure recorded). The fourth `proposed` row, the blockquote rule, was never built and is dropped here: it belongs to the framework repo (agent-ready-projects). The 2026-12-19 row is new and went straight here.

| Date | Finding shape | Check | Status | Occurrences |
|------|---------------|-------|--------|-------------|
| 2026-12-19 | A later file put a worse source back over a good price | `tests/test_consolidate.py::TestEpexIsMarkedNotDropped::test_consolidate_itself_merges_by_rank` | live (seeded: last-file-wins turns it red) | 0 |
| 2026-12-12 | A hand-scripted move of a pinned backlog section corrupted the destination file | `scripts/move_backlog_section.py` + `tests/test_move_backlog_section.py::test_a_corrupting_cut_writes_nothing` | live (seeded: disabling the section check turns the test red) | 0 |
| 2026-11-06 | A scripted row edit left a table with broken `> ` prefixes, invisible in the diff | Blockquote-continuity rule in `~/repos/agent-ready-projects/scripts/md-structure-check.sh` | proposed | 1 |
| 2026-11-15 | A "slot done" check that reads local HEAD counts a commit that never pushed (reboot between commit and push) | `tests/test_daily_slot_done.py::test_unpushed_slot_commit_reruns` | proposed | 1 |
| 2026-11-07 | Heavy Python deps added to `requirements.txt` could reach the Netlify build (augur#35) | `tests/test_update_fm.py`: `test_torch_stays_out_of_what_netlify_may_install` | proposed | 1 |
| 2026-11-07 | A shadow step's `rc=N` marker read as production down in the heartbeat mail | `tests/test_heartbeat_check.py`: `test_fm_failure_is_not_reported_as_production_down` | proposed | 1 |

## Moved 2026-12-28, unedited

| Date | Finding shape | Check | Status | Occurrences |
|------|---------------|-------|--------|-------------|
| 2026-10-29 | An amended or rebased pin still resolves from the reflog, so `git show` alone can't detect it | `scripts/audit_registry.py` check 5: each pin must pass `git merge-base --is-ancestor <pin> HEAD` | live (seeded orphan commit) | 1 (2026-11-16: the default pin skipped it, augur#42; closed 2026-12-07, row above) |
| 2026-11-08 | A pipeline step that never ran leaves its rc unset, and `${RC:-0}` reads it as OK | `scripts/daily_update.sh`: `[ALARM: profile forecast t0 behind shadow]` compares the artifact's `t0` with the shadow's | live | 1 |
| 2026-11-08 | Hypothesis-log Methods that gate live swaps were pinned by convention only | `scripts/audit_registry.py` check 6 (`HYPOTHESIS_PINS`, 17 Methods, both files) | live | 1 |

## Dropped 2026-12-28: proposed for six weeks, never built, never seen again

| Date | Finding shape | Check | Status | Occurrences |
|------|---------------|-------|--------|-------------|
| 2026-11-16 | A pre-committed pooled DM set `hac_lags` below the lag at which the same realised hours recur (blocks of one vintage overlap blocks of later ones) | a helper in `ml/shadow/metrics.py` that derives the minimum lag from the rows' realised timestamps, asserted by each runner | proposed | 1 |
| 2026-11-15 | A vintage window described as "fully realised" held a 71-hour last vintage (EXP-042); the count of vintages said 14, the count of hours did not | `contexts` mode of `scripts/exp021_foundation_zeroshot.py` prints every vintage with fewer than 72 targets | proposed | 1 |
