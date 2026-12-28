# Session archive — closed work

<!-- Load when: you need to know whether something was already done and when,
     or you are about to re-open a question that was settled.
     Moved out of memory/MEMORY.md 2026-09-06 — it is history, not current state,
     and the index is read at every session start. Nothing here was edited. -->

## Closed 2026-12-12

Ask: R1 research programme (as-of table, EXP-043/044 run, B3, EXP-045/046 drafted and reviewed by Codex, Fable and Vibe, EXP-046 input built), two wrap-ups with pruning. Record: `docs/model-progress-log.md` 2026-12-12, `docs/research-programme-r1.md`, augur#50.

Moved unedited from `memory/MEMORY.md` Current state on 2026-12-12:
- Model-class record: **EXP-041 (2026-12-07): the FM beats the profile rule on MAE, loses on upper-band coverage and on k6 regret beyond 24h; no swap**. The FM wins (EXP-021), but quote EXP-036's halving beside it. Fresh vintages: EXP-038 −21.5% QS vs `lean` (early read), EXP-042 −19.7% (the formal Stage 1, passed); feasible on sadalsuud (EXP-039).
- Framework: **Declined**: `savepoint`'s project-file row and `## Savepoint` block (#363): `/curate` covers the session end here and the auto-loaded set is being thinned; revisit if a mid-day handoff is needed.

## Closed 2026-12-07

Ask: infra's message (sadalsuud on Ubuntu 26.04.1, venv broken, timers paused), then "continue", "fix it all", wrap-up with pruning. Threads:
- **Closed:** venv rebuilt on Python 3.14.4 from `requirements.lock` with `--dev`; ten pipeline steps rehearsed in a copy, 522 tests on both hosts; infra re-enabled the timers 09:08 CET. Record: `docs/model-progress-log.md` 2026-12-07.
- **Closed:** augur#42 (`b7b98b9`): `PRECOMMIT_REV` to `6713a7e`, ancestry test on the default pin with a seeded orphan, tag `precommit-2026-08-29` on `4024420`. Review: Codex twice, no blockers.
- **Pruned:** RUNBOOK Setup/Running and Monitoring to pointers (cut text in `docs/archive/runbook-monitoring-2026-12-07.md`; fresh-reader comparison by a Sonnet subagent, nothing lost). Read surface 97.0k to 95.5k.
- **Open:** the first 3.14 run (2026-12-07 16:30 UTC) is unread; augur#47 (smoke gate skips unseen); `/update-drift` (curate differs from v1.56.0) and `/audit-context` (last 2026-11-06) are due.
- **Hypotheses:** none resolved. Due: [2026-10-28] product criterion with EXP-041 (14 of 14, room 9); EXP-028a past its Review-by (engineer). CQR live check 21 of 28, room 4.

## Closed 2026-11-17

Ask: the 2026-11-17 heartbeat (`t0 held back 18h`), then push ARF retirement step 1, then `/update-drift` ("fix it all"). Threads:
- **Closed:** hold-back was upstream (EDH `load_forecast` 289/384 and `solar_gen_forecast_mw` short; energyDataHub#95). Vintage kept; CQR 8 of 28, room 20, no slack. Step 1 pushed as merge `ac6df20`, 512 tests passing.
- **Closed:** framework drift v1.52.2 → v1.53.0 (1 release). Adopted: "log a fix when found" in the `CLAUDE.md` gotcha row. **Declined:** the gotcha-log header capture text and `PreCompact` hook (agent-ready-projects#326, #323): augur's log header is its own and has no capture block, the read surface had 293 chars of margin, and the `CLAUDE.md` row carries the rule. Not applicable: `tagfree.sh` (#276, no release process), work-item savepoint quoting (#321, no `docs/work-items/`; the MEMORY.md queue already quotes the engineer). Already in force: global `curate`/`audit-context` byte-identical to v1.53.0's reference installs; `gotcha-headers.sh`, `hypothesis-due.sh`, `autoload-size.sh`, `verify-runner.sh` run against augur's files as described. Not verified: `refcheck.py` self-check (exit 70), until the next `/audit-context`.

## Closed 2026-11-16 (third session)

Ask: a Tweakers article on the Nymo boiler controller (dynamic-price mode from Dec 2026), then wrap up, prune, curate, commit, push. Threads:
- **Closed:** EXP-043/044 (similar-day route) reviewed in two rounds (Codex 44k + 38k tokens, Opus 105k, Sonnet 82k; a `hac_lags` 3 → 5 blocker and four warnings fixed before freezing), committed `4b604d8`, pinned and parked `338f5e9`; augur#44. Nymo-derived candidates (gas-parity threshold criterion, fixed clock-window regret floor) filed as augur#43, not pre-committed.
- **Closed:** read surface 125.3k → 98.9k chars (`read_surface.sh` exits 0): entries parked, hypothesis [2026-11-07] archived, 9 Mechanized rows, the deployed CQR gotcha and three process notes moved to archives.
- **Open:** framework drift (`curate` differs from v1.52.2) → `/update-drift`. Consumer price-steering apps are kept as a reference in auto-memory (`consumer-price-steering-apps`).

## Closed 2026-11-10

Ask: "continue" (queue items 0 and 1), then wrap up, curate, commit and push. Threads:
- **Closed:** first real ADR-009 nights checked (11-08, 11-09: 72h, right `t0`, no ALARM); augur#37 closed. RUNBOOK "Common Problems" thinned 16k → 7.6k (`8adc6e8`). `render_results.py` split, digest 123k → 12k (`f990b83`). Three narrative docs archived; `ARCHIVED_ARTIFACTS` in check 3 (`e562c51`). Each review fix pinned by a test seen red first.
- **Closed (detour):** Codex's read-only sandbox could read the PII-holding NAS; the engineer moved the mounts to a `nas` account, and the review profile gained a Claude-subagent fallback. Gotcha log 2026-11-10.
- **Not ours:** confirming NAS access at night (engineer). Claude transcripts in other projects (personal-FAE, eline-en-face, SovereignStack, devreugdcoaching, home) mention `/mnt/sadalmelik`; not opened, an audit was offered.
- **Kept live on purpose:** `metric-redesign-literature-review` (ADR-006/007 cite it).

## Closed 2026-11-08

- Ask: "continue" (queue 0: check the ADR-009 deploy), then help through the FM-gate decision, "are hypotheses and experiments set up properly, also in the registers?", "fix it all" (twice), then wrap up: docs, hypotheses, todos, issues, curate, commit, merge, push, deploy; prune the read surface.
- Closed: the 11-07 run had skipped `update_profile` by pulling its own script mid-run; fixed (re-exec + `t0 behind shadow` ALARM) and pulled onto sadalsuud before the 11-08 job left its gate. Trigger counts mechanized (`scripts/vintage_counts.py`). Engineer decided the FM gate moves to the profile rule: EXP-041 pre-committed and pinned, runner written. Audit check 6 pins all 17 hypothesis-log Methods (two archived ones carry recorded early edits). Two Codex review passes, no defects left. [2026-05-29] publishable retired to augur#38. Issues #37, #15, #19, #33 commented.
- Partial: augur#37 stays open until the 11-08 night checks out (queue 0). Read-surface pruning (a)–(c) queued with measured targets (queue 1).
- Not done, by choice: the full review battery (queue 5, engineer's call).

## Closed 2026-11-07 (second session)

- Ask: "continue" (queue item 0: ship the day-type rule to the dashboard), then: wrap up, clean, update docs, hypotheses, todos and issues, curate, commit, push and deploy; prune the read surface.
- Closed: ADR-009 built (`update_profile.py`, own-error bands, NL holiday calendar with weekend fallback, dashboard flip, caption, job wiring and two ALARM markers), reviewed (one Codex pass, 4 lenses, 2 warnings fixed), 432 tests, committed, pushed and deployed. Hypothesis notes added to [2026-10-28] and [2026-11-07]. Pruned: progress log 24.5k → 7k, gotcha log 17.4k → 14k (verbatim archives).
- Open: first-night check of the deploy, then close augur#37 (queue 0); the engineer's call on the FM skill gate vs LightGBM (queue 2).

## Closed 2026-11-07

- Ask: "continue" (queue items 0–1), then: assess whether Augur's output is useful, plan showing the day-type rule, curate and wrap.
- Closed: CQR fix confirmed live (q 26.54). EXP-021a Stage 3 FM shadow built, reviewed (5-lens battery plus one Codex pass), criterion signed off, sadalsuud venv rebuilt, merged and deployed (66317dd). augur#36 filed (production duplicate rows). Dashboard day-type swap queued as item 0 (augur#37). `upstream-edh.md` thinned.
- Open: the dashboard swap (bands and label choices pending); the FM shadow's first vintage, to check in the 2026-11-08 commit.

## Closed 2026-11-06

- `/update-drift` to v1.52.2 (session ask: the monthly drift check, then upgrade): one release, `review-changes` comments moved to the rationale doc, already in force through the global skill. Verified: the 34 removed lines are all comments, and the 3 bash blocks pass `bash -n` at both tags. No decline. Closed.
- `/audit-context` (queue 1d, ahead of 1b and 1c): first audit on record, verdict defects, fixed in `88e060d`. Catches by step, the baseline for its Step 8: 1 index over 60 lines; 2 duplicate pointers; 3 hard rule only in the index; 4 two broken references plus five placeholders. Steps 5, 6 and 7 caught nothing.
- Framework adoption record, moved from the index: **Adopted v1.40.0 on 2026-10-29**, reversing the 2026-10-28 decline: `.claude/review-profile.md` (tracked through a `.gitignore` negation) carries the tiers, guarantees and a `pre-commitment` lens, and `/review-changes` is the pre-commit review. v1.42.0's #172 row, v1.43.0's #166 sections and v1.50.0's `Reviewer model` were adopted with it. **Declined v1.45.1's one-lens HIGH**: HIGH here is production run overnight unattended plus the pre-registration record, and the framework's own evidence doesn't support switching. Reopen only if review cost becomes the binding constraint. **Declined v1.52.0's delegated sessions** (`docs/GUIDE.md`): guidance only, and upstream says its benefit is still being trialled. Reopen if the trial reports a result.

## Closed 2026-10-29

Ask: assess a pasted summary of Lipiecki & Weron 2026 (arXiv:2609.00089), ingest it, review, re-run drift, wrap up.
- Paper ingested: `docs/foundation-models-epf-literature-review.md`; EXP-040 (TabPFN-2/3 with covariates) pre-committed in the backlog (`d53af7a`) plus a dated addendum (`47b2f16`). Closed.
- v1.40.0 review-profile **adopted**, reversing the 2026-10-28 decline; `/review-changes` is the pre-commit review (`47b2f16`). Closed.
- Its first run found two blockers in EXP-040 and four audit holes (all fixed, seeded, logged in gotcha-log Mechanized; `47b2f16`, `b9f7fe4`). Closed.
- Pruning started: model-progress-log split at 2026-08-28 (118k → 64k chars live), this file moved to `memory/archive/`. Partial: the backlog and hypothesis-log retirement pass is queue item 1.

## Closed 2026-10-28

Ask: `/update-drift`, then "how is augur doing", then a rethink in plan mode, then "go".
- Drift v1.37.0 → v1.50.0: 13 releases already in force via the global skills, v1.40.0 review-profile declined (`5bef4f9`). Closed.
- Product criterion pre-committed; EXP-018a and EXP-023a parked (`a6672d8`). Closed.
- Nightly regret step, backfilled (`5f20b0a`). Closed; first live run is tonight's job.
- EXP-038 early Chronos read PASS (`91e18ce`, `1ccd2b0`); EXP-039 Stage 2 feasible (`040daa7`). Closed.
- Open: EXP-021a Stage 3 shadow, augur#29 verdict, formal Stage 1 ≈11-16. In the ON CONTINUE queue.

## Closed 2026-10-16

Ask: answer infra-f3's home-cleanup questions (sadalsuud, then b650-gpu). It grew into moving the experiment data out of the working tree, then a wrap-up with read-surface pruning.
- ✅ sadalsuud `~/augur-latency` (EXP-033 run dir, 1.2G) deleted by infra on owner's go. Every file was a duplicate (checked by sha256).
- ✅ Gitignored experiment dumps moved to `/home/jeroen/lab/augur`, linked back in place, plus `scripts/link_lab.sh` (`adb3fef`). 28 sha256 matched through the links.
- ✅ b650-gpu: ~10MB of EXP-024/026/027/028 dumps existed only there. Pulled and verified (18 files; `e28eacb`).
- ✅ b650 `~/augur-fm` + `~/augur-run` (8.3G, venvs + EXP-027 checkpoints included) deleted after all 18 pulled files matched restic snapshot `c163fe7f` (2026-10-16 12:10 CEST) by sha256. `~/.cache/huggingface` (Chronos weights) kept.
- ✅ Read surface pruned. `CLAUDE.md` 38.4k → 9.6k chars; `memory/MEMORY.md` 46.6k → 8.4k; resolved gotchas (63) and resolved hypotheses (13) archived unedited. Hypothesis log `## Open` now opens with a dated trigger table: every gate met except EXP-023a Stage B.
- Lesson: "regenerable" in a .gitignore comment meant *the code exists*, not *the bytes come back*. Inputs are rebuilt from EDH history, so dumps are data.

## Closed 2026-09-14

- ✅ **augur#34 OPENED AND CLOSED same day** — **the EDH gate had no freshness test**, so it settled into a one-day lag: readiness was *strictly newer than the last consumed report*, which is monotonicity, not freshness. The unit fires ~2h before EDH publishes, so any multi-publish EDH day leaves one publish unconsumed and every later run releases on it within seconds. Seeded twice in seven days (09-04 four publishes, 09-10 two), five lagged nights of nine, and **invisible to every guard** because `classify_t0_advance` checks the *delta*, which a uniformly-lagged pipeline satisfies exactly. Cost `t0=2026-09-13` — the fourth permanent `eval_log` hole and **the first that was ours, not upstream's**. Fixed by **clause (c)**: the report must have arrived *while this run was waiting* (`EDH_STALE_GRACE_HOURS`, 2h); relative to the run so it is **not** the clock floor removed 2026-09-01, and it **holds rather than refuses** (`[ALARM: EDH publish Nh stale accepted after Nh]`), bootstrap exempt. 7 tests incl. a mid-wait-publish regression test and an ablation **verified to turn 3 of them red**. Deployed to sadalsuud by hand — `ExecStartPre` runs before `daily_update.sh` pulls, so a gate change is otherwise one run late.
- ✅ **Anchor regime RATIFIED — lag-0** (augur#30's model half closed with it). Breaking the lag moved `t0` from `<run date>` to `<run date +1>` 21:00Z. Decided on evidence outside the model: `api-client.js:227` already fetches today + tomorrow + day-after from Energy Zero, so the cleared day is on the dashboard either way and the D-anchor was spending a third of the horizon budget restating it. lag-0 gives **3 unknown days instead of 2** and makes `h=1..24` a genuine test. ⚠️ The "deliberate zero-latency self-test" recorded in CLAUDE.md until now **was neither deliberate nor stable** — it was this lag.
- ✅ **The "two series" claim WITHDRAWN within the hour it was written** — the anchor shift does *not* split the vintage series. `eval_day` **is** the `t0` date, the `t0` sequence is identical under both regimes (just produced 24h earlier), and `select_training_window` plus the feature row both end at `t0`, not the wall clock. EXP-018a/021a/028a need one more vintage hole marked, not a regime break. Logged as recurrence of *"an instrument built to test your own hypothesis must be audited in the direction of its bias"* — the claim made the finding bigger and had not been checked.
- ✅ **[2026-08-28] t0-guard hypothesis REVIEWED and resolved** (14 runs, 08-31..09-13, overdue since ~09-11): criteria 1/2/4 pass, 3 fails at 7 alarms in 14 days with **every one correct**, confirming its own Alternative 3 (systematic upstream skips). The finding that mattered: all four criteria are jointly blind to the offset failure, because a uniformly-lagged pipeline has no gaps to detect.
- ✅ **`scripts/check_gate_lag.sh` added** — compares `.edh_gate_state` against EDH's newest committed report timestamp. Backs a `<!-- verify: -->` probe on the memory index, because the lag was the claim here most able to decay silently.
- ✅ **Three verify probes fixed, two of them broken by this session's own edits** — the test-count pin (372→379) and, instructively, the clock-floor probe: `! grep -q "MIN_PUBLISH_HOUR_UTC"` matched the *comment explaining the floor is gone*. **A token grep cannot tell a use from a mention**, so the better a change is explained the more likely it falsifies its own probe. Now anchored to syntax only working code can have, verified both ways.
- ✅ **Hypothesis log tidied** — three resolved entries moved to `## Resolved` (11 open → 8, back under the clutter threshold).
- 📌 Left open deliberately: **augur#19** gains a confound (CQR's window is anchored on `t0` but populated from rows realised *by run time*, and runs now happen 24h earlier — band width only, unmeasured; check `last_cqr_n_calib_days` across the break). **augur#25** remains the structural fix: clause (c) *bounds* the window, an event-driven trigger *removes* it.

## Closed 2026-09-11

- ✅ **augur#31 CLOSED** — EDH gate expectation had decayed median 192→96, so pre-auction publishes were accepted. Fixed two ways in `bad615b`: expectation moved to the **75th percentile** (`expected_points`, 192 against live history at the deployed `SAMPLE_N=10`), and a short primary is now **held up to 4h then accepted with an alarm** rather than refused to the deadline. Six of the last nine shorts were off-schedule catch-ups later superseded by a full publish (2026-09-04 went short×3 then 192), while 2026-09-08's scheduled short never was — neither pure position fits both. **Alternative 3 (assert span) closed as NOT IMPLEMENTABLE**: EDH's quality report carries `data_points` and no time range, payloads are encrypted, and upstream confirms *"span has no accidental detector"*. Deployed and verified live.

## Closed 2026-09-10

- ✅ **Heartbeat could silence itself after a dropped send** (`7fecd79`) — `LAST_EMAIL` was never cleared on an episode boundary, so a new episode inherited the previous one's send clock and a failed first send read as already delivered. Reproduced, fixed, 5 tests. **Not fixed: `notify_email.py` still makes one SMTP attempt with no retry** — that is what actually lost the 2026-09-10 alert.
- ✅ **`paste -sd'; '` was dropping marker types from the heartbeat fingerprint** (`7fecd79`) — `paste -d` takes a *cycling delimiter list*, so every second marker merged onto its neighbour's line and the first matching `marker_kinds` rule discarded it. On the real 09-10 commit that lost `eval-stale`. A marker absent from the shape cannot break through an open episode.
- ✅ **EDH gate can now tell "late" from "failed"** (`ad10432`, `a07a77b`) — reads EDH's `publish-failure` label and gives up early, referenced to *this run's start* so a previous night's still-open issue cannot abandon the wait before EDH has run. **First cut used `gh`, which is not installed on sadalsuud**; rewritten on python3 stdlib and verified from sadalsuud. 10 tests.
- ✅ **`audit_registry.py` check 5 false positive** (`1bcb191`) — `method_sections` let the last backlog section run to EOF, so appending EXP-036 reported EXP-034 as EDITED (the whole diff was the `---` separator). Second occurrence of the promoted rule *an integrity check that makes the correct action fail is a defect*. New `tests/test_audit_registry.py`.
- ✅ **EXP-036 pre-committed** (`2113e1f`, pinned in `PRECOMMIT_REV_BY_ID`) — an averaged daily profile as a stronger skill floor than the single-day carry. Bounded so it cannot move augur#29 retroactively.
- ✅ **Moved out of the index 2026-09-10 (ceiling pressure), preserved here:** Weather tab: two-dropdown UI parity. Both "Temperature & Wind (10-day)" and "Cloud Cover & Humidity" each show a `<select>` (synced — changing one mirrors the other before re-render). Distinct aria-labels per chart. Commits `656e917` + `fa28450`.
- 📌 **Filed, not fixed:** augur#31 (gate expectation decayed 192→96 — **live**), augur#32 (ARF wall-clock anchored), augur#33 (no dashboard staleness indicator).

## Closed 2026-08-28

- ✅ **Silent vintage loss** — t0 stall/jump now alarms at the step that owns t0 (`4a2afc4`), and `wait_for_edh.sh` no longer releases the run on an overnight catch-up publish (`05b4d43`). Deployed to sadalsuud the same day; first observation is the 2026-08-28 18:30 CEST run. Position + 14-run review in `docs/hypothesis-log.md` [2026-08-28].
- ✅ **2026-08-27 `[ALARM: eval stale 3d]` diagnosed** — not an evaluator fault. `eval_log.jsonl` ended 08-24 because 08-25's vintage was never created (t0 jumped 08-24T21 → 08-26T21) and 08-26 sat at 23 of the 24 realised hours it needs. The 08-24 trigger was ours: EDH's 06:28 catch-up satisfied the date-only gate and the real publish landed 16:32:17, 90 seconds after Augur finished.
- ✅ **energydatahub#50 filed** — EDH's scheduled publish silently skips whole days; quantified over 35 days.

## Closed 2026-06-03

- ✅ augur#16 — dashboard timezone-mutation bug (ADR-001 superseded by ADR-008; convertUTCToAmsterdam removed). Commit `5ae82b4`.
- ✅ augur#17 — dashboard wholesale lower-band clamp at 0 (hid LGBM's negative-price predictions; same pattern as deprecated ARF clamp). Commit `07fb9a4`.
- ✅ augur#5 — backtesting framework substantially completed in a different shape during EXP-009..014.
- ✅ augur#6 — peak/off-peak model variants speculative + obsolete (LGBM already does horizon stacking).
- ✅ augur#7 — ARF ensemble / Prophet baseline stale (ARF retired; Prophet overlaps with #15).
- ✅ augur#11 — cron→systemd standalone superseded by broader augur#12.

## Closed 2026-06-12

- ✅ **Missing eval-row forensics** — vintages 06-08/06-10 explained (EDH v2.2 → stale parquet → t0 froze/jumped; permanent, unrecoverable); 06-09 `arf_mae: null` explained (empty ARF archive, no lookup fallback). Incident on augur#14.
- ✅ **Post-run output guards in `daily_update.sh`** (`1c33daa`) — ARF forecast <24h + eval row stale >2d alarm in commit subject. Pattern promoted: "rc=0 is not output quality".
- ✅ **EXP-015 (per-side CQR replay)** — parked; pre-commit `bcc3e78`, resolution `b40db95`. Fixes side asymmetry; can't reach regime days. Baseline redirect: horizon-conditioning refuted (deficit flat across groups).
- ✅ **EXP-016 (per-side ACI replay)** — parked; pre-commit `440b0b6`, resolution `d21b179`. Fixes post-shift days; γ-independent ~0.85 ceiling from first-shift days; Winkler guardrail tripped. Arc conclusion: gap is in the raw quantiles → EXP-017 next.
- ✅ **augur#26 filed** — ARF 48h truncation (EDH v2.2 file-window narrowing), live degradation, EDH-side fix preferred.

## Closed 2026-06-10

- ✅ **EDH v2.2 envelope wrap Python parser fix** — `e11487b` adds `_unwrap_v22_envelope` shim to `ml/data/consolidate.py`. Parquet recovered from being pinned at 2026-06-07 21:00Z; full 72h dashboard forecast restored. Eval log backfilled for 2026-06-07 (LGBM MAE 30.6 vs ARF 39.5) and 2026-06-09 (LGBM 19.9, ARF empty). 2026-06-08 has a permanent eval-log gap (no LGBM prediction set was made for that target date during the outage). Code-review battery returned REVIEW with 4 non-blocking findings (parser test gap is biggest); filed for separate follow-up.
- ✅ **augur#12 cron-comment cleanup** — sadalsuud crontab now empty; systemd timer is the sole trigger. Backup at `/tmp/crontab.backup`.
- ✅ **sadalsuud `.venv/` untracked** — `d20992a` adds `.venv/`+`venv/` to `.gitignore`; `967b653` runs `git rm -r --cached .venv/` (7921 files untracked). Next daily commit (`576a65c`) was clean — only 6 data/state files instead of swept-up venv noise.
- ✅ **sadalsuud lightgbm reinstall** — install was silently corrupted at 15:50 UTC today (root cause unknown — directory existed but contained no `__init__.py`); `pip install --force-reinstall lightgbm` recovered. Gotcha logged for potential pre-flight hardening.

## Closed 2026-06-09

- ✅ Healthchecks.io shadow endpoint removed from `scripts/daily_update.sh` (curl ping block deleted) and sadalsuud `.env` (`HEALTHCHECKS_SHADOW_URL` line removed). Comments in `scripts/wait_for_edh.sh` + `scripts/systemd/README.md` reworded — the alarm path is now: pre-flight `SHADOW_PRE_AGE_H >36h` ALARM in `daily_update.sh` surfaces stale state in the next commit message, and absence of a daily commit on origin/main is the external alive signal. Orphaned hc-ping UUID `e7771ae1-…1cc58bab0992` left dangling on healthchecks.io (owning account unknown; check will go silent/down on its own since no pings are sent).

## Resolved 2026-05-29

- ✅ EXP-011: M4 verdict (PROMOTE=False initially, Path B park).
- ✅ EXP-012: metric-redesign validation on existing data — surprise findings.
- ✅ EXP-013: corrections following code-review battery (vintage-join bug; pinball-at-p10 reversed).
- ✅ EXP-014: redesigned-criterion pass + LightGBM promoted to production (Path A swap).
- ✅ Article draft: `docs/articles/m4-metric-redesign-story.md` (five-iteration arc).
- ✅ Literature bibliography: `docs/literature.md`, `docs/metric-redesign-literature-review.md`.
- ✅ ADR-006 and ADR-007 written.
- ✅ `tests/test_metrics.py` (19 tests) added.

## 2026-11-15: lost run on 11-13, boot catch-up, sadalsuud resets

**Ask**: "augur runs are failing, pls check git". The cause wasn't code: sadalsuud reset unclean at 17:42 CET on 11-13, mid-gate. `Persistent=true` doesn't replay a trigger that already fired, so the day was lost (`dcbcf8b`: `[ALARM: t0 jumped 2d]`). The forecast vintage was lost, but no eval date (the 11-13 row covers 48h).

**Threads**
- Closed: diagnosis; augur#39 built, reviewed (Codex ×3 + a Claude lens; 1 blocker fixed: a commit made but not pushed counted as done), deployed and smoke-tested (`eb25a21`, `82cc1ca`); heartbeat subject-only selection (same commit); old pre-FM venv deleted on sadalsuud; Fable-day nominations sent to infra (ARF retirement: skipped; EXP-021a Stage 1: pending).
- Partial: augur#39's boot trigger has never fired. On systemd 255 a timer restart doesn't fire an elapsed `OnBootSec`, so only a real boot proves it.
- Not ours: augur#40 (6 unclean resets since 2026-09-04, idle and cool, no MCE, no watchdog; suspects are the power brick/supply, then the Ryzen idle reset). Needs the engineer at the box; plan in the issue.

## 2026-11-15/16: Fable day, EXP-021a Stage 1 read, read-surface check

**Ask**: "it is fable day, enjoy it" (atlas task 5b: the EXP-021a Stage 1 formal read), then wrap up.

**Threads**
- Closed: Stage 1 scored once and passed (EXP-042, `5bac1a0`); entry archived; atlas told at start and done. `scripts/read_surface.sh` + 10 tests (`5bdfbef`). Two Codex passes, 3 findings fixed. augur#15 commented.
- Open: read surface 125.7k against 100k; backlog first (queue item 2a).
- Not ours: augur#40 power visit, the NAS check (queue item 0).

## 2026-11-16 (second session): backlog prune with cheaper models

**Ask**: pipeline-atlas relayed the engineer's wish to offload work to Opus, Sonnet, Codex and Vibe; then "go", a relayed wind-down, and a wrap-up with merge and push.

**Threads**
- Closed: parked-entries file as a third home for check 5 (EXP-034, EXP-040 + addendum moved byte-identical); backlog 27.0k -> 7.7k chars. Review: Codex adversarial (1 blocker: a failed `git show` read as absence; fixed), Opus guarantee + pre-commitment, Sonnet doc-accuracy, then one Codex pass on the fixes. Promoted-row thinning tried on Sonnet and dropped (65 chars).
- Open: read surface still over 100k (queue item 2); augur#42 (orphaned default pin, found by the Opus lens).
- Decisions relayed by pipeline-atlas, not confirmed in this session and not written into the rules: reviewer model "Sonnet default, Opus on HIGH"; "Sonnet prepares, Fable edits" for pre-commitment files.

## 2026-11-16/17: ARF retirement step 1, RUNBOOK thinning

**Ask**: "continue" (queue item 2a, retire ARF), then wrap-up: clean up, docs, hypotheses, todos, issues, curate, merge, push, deploy; "start pruning, thinning, mechanizing, retiring".

**Threads**
- Decided with the engineer: retire ARF in two steps; hide the Model tab (re-source later, augur#45).
- Closed: step 1, surcharge out of ARF (`077ec72`; parity 110.85 vs 110.85). Review: Codex ×2 + Sonnet (1 blocker, 7 warnings, all fixed with tests); 512 tests. Merged with the nightly run and pushed by a parallel session (`ac6df20`, `485ff08`, v1.53.0). augur#32 commented. RUNBOOK: gate-lag row, schema-bump row, boot catch-up note to `docs/archive/runbook-retired-2026-11-17.md`.
- Queue item 2 history before this session (all done 2026-11-16): unrun pre-commits parked (EXP-034, 040, 043/044) in `docs/archive/experiment-backlog-parked.md`; Promoted rows at their floor; 9 `live`/0-occurrence Mechanized rows to `memory/archive/gotcha-mechanized-live-2026-11-16.md`; hypothesis [2026-11-07] archived; the deployed CQR gotcha resolved; three process notes out of `memory/model-class-findings.md`; idea-only candidates go to issues (augur#43).
- Learned: a "read-only" review subagent ran `git stash` on the author's tree (gotcha log; review-profile rule). Over-caution: I held the push for the job window, but the job re-execs after its own pull since 2026-11-08 (RUNBOOK Monitoring), so a push after the job's own pull no longer misaligns the running script. A push can still race the job's final push, so the queue keeps "push outside the job window". Never change a byte above the re-exec block.
- Hypotheses: none due or triggered (4 open; EXP-028a Review 11-30).

## 2026-12-10: failure mails, 05:00 schedule, prune

**Ask**: "i keep getting failure emails", then "publish at 05:00 CET", then wrap up and prune.

**Threads**
- Closed: ovr.news QA mailed every 4h on one standing error; now new/worse/72h (`7f1c75b3` there; review found 1 blocker, fixed). Augur heartbeat mails came from EDH's cron lag: reran the 12-10 vintage (`58dba21`), moved the job to 05:00 Dutch time (`0f1394a`, deployed). augur#39 closed: the boot catch-up re-ran the job after the 12-08 17:45 reset.
- Corrected by the engineer: I proposed turning the dispatch timer back on; it is rejected for good (auto-memory `edh-no-dispatch-timer`).
- Pruned: RUNBOOK, gotcha Promoted rows, queue (originals in `docs/archive/runbook-2026-12-10.md`, `memory/archive/gotcha-rows-2026-12-10.md`).

## 2026-12-11: EDH moved to sadalsuud

**Ask**: a heartbeat alarm and "should we just transfer the complete pipeline to sadalsuud?", then key rotation, go-live, wrap-up and prune.

**Threads**
- Closed: EDH collects on sadalsuud, GitHub's schedule off (energydatahub `672dd914`, two review rounds with Codex, Vibe and Opus); situla watches it; FyE reads raw GitHub (`f0b0eaf`); exposed keys replaced or dead, Alpha Vantage left on purpose.
- Open: the real publish path first runs at 19:30 (queue item 0).
- Corrected by the engineer: I kept raising key exposure after the decision was made (auto-memory `say-a-risk-once`).
- Pruned: `upstream-edh.md`, `model-class-findings.md`, hypothesis-log preamble, the digest's summary table (now in the detail file). Originals: the `*-2026-12-11.md` archives.

## 2026-12-28: Chronos-2 goes live, output formats, price terms

**Ask**: "continue", then research, proper schemas, standards and an ADR, then wrap up and prune.

**Threads**
- Closed: EXP-047 Stage 2 built and deployed (`448b684`, `d5544f8`), first run 2026-12-29; literature survey (`docs/sota-2026-12.md`); output formats and ADR-011; range check on inputs.
- Corrected by the engineer: input data may not be republished, output data may (gotcha log). Inputs and actual prices are encrypted before the first run.
- Decided: a home-built MW forecast as a NED backfill is too elaborate; no permission mails, nothing published before mid-2027.
- Pruned: progress log entries to 2026-12-13, Mechanized rows, `CLAUDE.md` against the RUNBOOK. Two proposed checks dropped, one built (`tests/test_marker_kinds.py`).
