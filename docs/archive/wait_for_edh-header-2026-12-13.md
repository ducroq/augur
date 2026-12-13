# wait_for_edh.sh header, archived 2026-12-13

This is the pre-sadalsuud header of scripts/wait_for_edh.sh (lines 1-144), archived on 2026-12-13 for augur#49 when the publish-failure probe was retired and the header rewritten. It describes the GitHub-Actions era (16:30 UTC start, 03:00 deadline).

```bash
#!/bin/bash
# Block until energyDataHub publishes a usable dataset, or hit a deadline.
#
# augur#12 / augur#25. The daily LGBM update must not start before EDH has
# committed a data_quality_report.json that actually contains what Augur needs.
#
# WHY THIS WAS REWRITTEN (2026-09-01). The previous gate read one field of the
# report -- `timestamp` -- and decided readiness from the CLOCK: date must be
# today, publish hour must be >= 12 UTC. Two things were wrong with that.
#
#   1. The window was fixed (16:30 UTC + 4h). GitHub Actions defers this cron
#      unpredictably: over 56 days the scheduled run STARTED anywhere from 00:18
#      to 21:14 UTC, median 16:51. A real publish landing at 21:20 is invisible
#      to a window that shut at 20:30. No such miss has been recorded yet only
#      because the late-starting runs also happened to fail for other reasons.
#
#   2. The clock was a proxy for a question the report already answers. Compare
#      what the sentinel actually said on the days that hurt:
#
#        2026-08-22 16:17   entsoe=192  load=384   normal
#        2026-08-24 06:28   entsoe= 96  load=192   catch-up (correctly rejected)
#        2026-08-24 16:32   entsoe=192  load=384   the real one, 90s later
#        2026-08-26 16:44   entsoe= 96  load=384   short ENTSO-E at a NORMAL hour
#        2026-08-28 00:44   entsoe= 96  load=192   catch-up
#        2026-08-30 19:02   entsoe=192  load=192   halved load feed
#
#      Every catch-up is exactly half size. ⚠️ CORRECTED 2026-09-10 (augur#31):
#      the converse does NOT hold, and this comment asserted it for nine days.
#      Half-size does not imply catch-up -- the 08-26 row four lines above is a
#      SCHEDULED 16:44 run that is short anyway, and 2026-09-08T19:15 is another.
#      8 of the last 14 publishes are half-size and at least two are scheduled
#      evening runs, so point count cannot separate "pre-auction" from
#      "genuinely degraded" and EXPECTED_PTS keeps absorbing the latter. The
#      table below refuted the sentence it was used to justify. Upstream is
#      investigating the two scheduled shorts as energydatahub#74; the fix on
#      this side is to assert the day-ahead SPAN, which is decidable without
#      classifying the cause. And the two anomalies were both real incidents
#      the hour rule waved through: 08-26 is the day 2 hours of the training target came
#      from a fallback source, and 08-30 is the run whose halved load feed
#      crashed update_shadow and forced latest_feasible_t0. Both were described
#      in the report at publish time. Nothing was reading them.
#
# READINESS CONTRACT. Proceed when ALL THREE hold:
#   (a) the report timestamp is strictly newer than the one we last consumed --
#       monotonic, so a publish is never used twice. This is also what stops the
#       "t0 did not advance, vintage overwritten" shape at its source: if EDH
#       has published nothing new, we do not treat yesterday's data as ready.
#   (b) the primary dataset carries a full publish, measured against the median
#       of recent publishes rather than a hardcoded constant -- see EXPECTED_PTS.
#   (c) the report arrived while we were WAITING, rather than already sitting
#       there when we started -- see FRESHNESS, below. Added 2026-09-14.
#
# FRESHNESS (augur#34, 2026-09-14). Clause (a) is MONOTONICITY, NOT FRESHNESS,
# and for nine days nothing here knew the difference. It stops a publish being
# used twice; it does not require the publish to be the one upstream made for
# today. The unit fires at 16:30 UTC and EDH publishes ~18:00-18:56 UTC, so at
# gate time there is ALWAYS a candidate that satisfies (a) and (b) if any
# publish was left unconsumed -- and an EDH day carrying more than one publish
# leaves exactly that. The run then releases on it within seconds and the whole
# pipeline sits one day behind, indefinitely:
#
#   09-04  consumed 10:16  0    4 publishes that day; 18:46 left over  [SEEDED]
#   09-05  consumed 09-04T18:46  1d
#   ...
#   09-08  consumed 09-08T19:15  0    EDH missed 09-07, gate had to wait
#   09-10  consumed 07:41  0    2 publishes that day; 18:53 left over  [RE-SEEDED]
#   09-11  consumed 09-10T18:53  1d
#   09-12  consumed 09-11T18:56  1d
#   09-13  consumed 09-13T18:29  0    short-hold ran past 18:29       [CLEARED]
#
# Seeded twice in seven days. It never clears on its own -- both clearings were
# accidents of something DELAYING a run past ~18:30 -- and clearing it costs a
# vintage, because the publish it was still owed gets superseded. Invisible the
# whole time: `classify_t0_advance` asserts t0 moves one day per run, which a
# uniformly-lagged pipeline satisfies exactly. A guard on a DELTA cannot see a
# constant OFFSET.
#
# ⚠️ NOT A CLOCK FLOOR. `MIN_PUBLISH_HOUR_UTC` was removed on 2026-09-01 for
# good reason -- GitHub defers EDH's cron unpredictably (00:18-21:14 UTC
# observed) and a wall-clock test shut the gate on good publishes. This test is
# relative to THIS RUN's start, so cron deferral is irrelevant to it: the
# question is only "did this arrive while I was waiting, or was it already
# here?". STALE_GRACE_HOURS tolerates a publish that landed just before we
# fired.
#
# ⚠️ AND IT HOLDS, IT DOES NOT REFUSE -- the augur#31 shape, one level over.
# Refusing a stale publish outright would fail closed on the night EDH never
# publishes at all. So a stale candidate starts a bounded hold of its own
# (STALE_HOLD_HOURS, longer than the short hold since 2026-11-28); if nothing
# fresher arrives it is accepted with an alarm, and the 03:00 deadline still
# backstops everything. A candidate both stale and short waits out the longer
# of the two holds. Cost of being wrong is a delay,
# never a lost vintage.
#
# SLOT DATE FIRST (augur#46, 2026-12-08). Arrival time is a proxy, and it broke
# once EDH's lag swung past our start: a publish for THIS run's slot that landed
# at 11:56Z was held as yesterday's, and the 12-07 slot's 03:05Z publish would
# have counted as tonight's had it landed during a wait. EDH is adding
# `slot_date` D to the report (agreed 2026-12-08; entsoe covers delivery D and
# D+1, Amsterdam; a scheduled run is dated by its cron slot, a manual dispatch
# by its own date). When it is present and well-formed, clause (c) is
# "slot_date >= this run's slot", where the run's slot is the date of the most
# recent 16:30 UTC at or before START_TS: a 05:00 run asks for the evening
# before. (`daily_slot_done.sh` has its own slot, the 05:00 run itself.)
# Absent or malformed (older publishes; EDH's backfill script writes no report):
# the arrival-time test below, unchanged. Holds and fail-open behaviour are the
# same on both paths; a stale marker names the slot instead of an age. A grace
# of a year or more (STALE_GRACE_HOURS) still switches clause (c) off on both.
#
# A short SECONDARY feed (load_forecast) does NOT block. 08-26 proves blocking
# would be wrong: that day's only publish was short, so refusing it would have
# cost the vintage outright rather than costing two hours of provenance. We
# proceed and name it, and latest_feasible_t0 handles the rest. Because it does
# not block, it is emitted as `[NOTE: ...]` and not `[ALARM: ...]` -- see the
# comment at the emission site.
#
# GIVING UP EARLY (2026-09-10). The contract above answers "has a good publish
# landed?" but cannot distinguish "EDH is running late" from "EDH has FAILED and
# nothing is coming tonight" -- so both spend the whole window polling to the
# 03:00 deadline. EDH's alert job opens exactly one issue labelled
# `publish-failure` on ducroq/energydatahub when a publish fails and closes it on
# recovery (#69 opened 09-07 19:51 and closed 09-08 19:16, 27s after the
# recovery publish). Reading that label turns an 8-hour blind wait into a
# definite answer: on 2026-09-09 the issue opened at 19:13 UTC while this gate
# sat polling until 03:00, then let the run retrain on an unchanged parquet and
# republish a byte-identical vintage over a still-evaluable one.
#
# The reference point is this run's START, not the last consumed report, and the
# difference matters: an issue from a PREVIOUS night can still be open when we
# start (EDH only closes it on the next successful publish), and comparing
# against the last consumed report would then make the gate give up at 16:30
# before EDH's run -- deferred to 17:50-19:30 -- had even begun. Only a failure
# reported WHILE we were waiting says anything about tonight.
#
# This never blocks and never adds a wait: it can only end one early, and every
# way of not knowing (offline, rate limit, non-200, schema change) falls
# through to the existing deadline path. Read with python3 stdlib, not `gh`,
# which is not installed on sadalsuud.
#
# FAIL OPEN, ALWAYS. Unreadable report, missing dataset, schema change, deadline
# reached -- every path exits 0 and lets the run proceed. A gate that fails
# closed freezes the dashboard with no signal. Everything it notices is written
# to the verdict file and ridden into the commit subject by daily_update.sh,
# which is where every other alarm in this pipeline already lives.
```
