#!/bin/bash
# Block until energyDataHub (EDH) has published a usable dataset, or hit a deadline.
#
# augur#12 / augur#25. The daily update must not start before EDH has committed
# a data_quality_report.json that contains what Augur needs. Since 2026-12-11 EDH
# collects on this same host (edh-collect.timer, 19:30 Dutch time, retries all
# night) and pushes to its GitHub main, which this gate fetches. The job starts
# at 05:00 Dutch time (03:00 or 04:00 UTC). The long history of this gate (the
# GitHub-Actions era, the 2026-09-01 rewrite, the incident tables) is archived in
# docs/archive/wait_for_edh-header-2026-12-13.md.
#
# READINESS CONTRACT. Proceed when ALL THREE hold:
#   (a) the report timestamp is strictly newer than the one we last consumed:
#       monotonic, so a publish is never used twice and "t0 did not advance,
#       vintage overwritten" is stopped at its source.
#   (b) the primary dataset carries a full publish, measured against the 75th
#       percentile of recent publishes (see expected_points), not a constant:
#       a resolution change upstream is absorbed in days, and half-size
#       catch-ups do not drag the expectation down (augur#31).
#   (c) the report is CURRENT: it arrived while we were waiting, or (preferred)
#       its slot_date is the run's slot or later. Clause (a) is monotonicity, not
#       freshness; without (c) a left-over publish makes the pipeline sit one day
#       behind indefinitely (augur#34).
#
# NOT A CLOCK FLOOR. A wall-clock "published after HH:MM" test shut the gate on
# good publishes and was removed on 2026-09-01. (c) is relative to THIS RUN's
# start. On sadalsuud EDH timing still varies with retries.
#
# HOLDS, NOT REFUSALS. Refusing a short or stale publish outright would fail
# closed on the night nothing better comes. So each starts a bounded hold, then
# is accepted with an alarm: a SHORT primary waits SHORT_HOLD_HOURS (4h, augur#31),
# a STALE one STALE_HOLD_HOURS (8h, augur#34); both ride the commit subject as
# `[ALARM: ...]`. Both are cut by the 05:00 UTC deadline, and at a 05:00 Dutch
# start that leaves 1-2h, so the holds outlast the window and those cases end as
# `gate timeout`. A stale-and-short candidate waits out the longer hold. The first
# run (no state) skips the stale hold.
#
# SLOT DATE FIRST (augur#46). Arrival time is a proxy, and it broke once EDH's lag
# swung past our start. EDH writes `slot_date` D into the report (entsoe covers
# delivery D and D+1, Amsterdam; a scheduled run is dated by its slot, a manual
# dispatch by its own date). When present and well-formed, clause (c) is
# "slot_date >= this run's slot", where the run's slot is the date of the most
# recent SLOT_TIME_UTC (16:30) at or before START_TS: a 05:00 run asks for the
# evening before. Absent or malformed (older publishes; EDH's backfill writes no
# report): the arrival-time test, unchanged. A STALE_GRACE_HOURS of a year or
# more switches clause (c) off on both paths.
#
# A short SECONDARY feed (load_forecast) does NOT block, and is a `[NOTE: ...]`,
# not an `[ALARM: ...]`: heartbeat_check.sh mails every ALARM as a failure, and
# this run is allowed to proceed. latest_feasible_t0 decides what it costs.
#
# FAIL OPEN, ALWAYS. Unreadable report, missing dataset, schema change, deadline
# reached: every path exits 0 and lets the run proceed. A gate that fails closed
# freezes the dashboard with no signal. Everything it notices is written to the
# verdict file and ridden into the commit subject by daily_update.sh. The
# deadline is also capped to the unit's TimeoutStartSec, so systemd never kills
# the gate and skips the run.

set -u

DATAHUB_DIR="${DATAHUB_DIR:-$HOME/local_dev/energydatahub}"
AUGUR_DIR="${AUGUR_DIR:-$HOME/local_dev/augur}"
STATE="${EDH_GATE_STATE:-$AUGUR_DIR/logs/.edh_gate_state}"
VERDICT="${EDH_GATE_VERDICT:-$AUGUR_DIR/logs/.edh_gate_verdict}"

# 05:00 UTC: the run starts at 05:00 Dutch time (03:00 or 04:00 UTC), so late
# data gets 1-2h, and the fallback still commits before the 06:00 heartbeat.
# It was 03:00 with a 16:30 start until 2026-12-10 (history: docs/archive/wait_for_edh-header-2026-12-13.md).
DEADLINE_HOUR_UTC="${EDH_DEADLINE_HOUR_UTC:-5}"
POLL_SEC="${EDH_POLL_SEC:-120}"
SAMPLE_N="${EDH_SAMPLE_N:-10}"
PRIMARY_DATASET="${EDH_PRIMARY_DATASET:-entsoe}"
SECONDARY_DATASET="${EDH_SECONDARY_DATASET:-load_forecast}"
# Only used when git history cannot be sampled at all.
FALLBACK_PRIMARY_PTS="${EDH_FALLBACK_PRIMARY_PTS:-192}"
# How long a SHORT primary publish is held before it is accepted anyway
# (augur#31, 2026-09-11). Not a refusal and not an instant accept -- see the
# block above record_and_go for why the two pure positions are both wrong.
# 0 disables the hold entirely (accept-and-alarm on the first short).
SHORT_HOLD_HOURS="${EDH_SHORT_HOLD_HOURS:-4}"

# How far before this run's start a report may be stamped and still count as
# "arrived while we were waiting" (augur#34). 2h absorbs a publish that landed
# just before the unit fired without admitting yesterday's, which is ~9-10h old
# at a 05:00 Dutch start (EDH collects from 19:30 the evening before) -- the two
# populations are nowhere near each other, so this is not a finely-tuned number. A value of 8760 (a year) or more disables the
# freshness clause on both paths, slot date included, and recovers the
# pre-2026-09-14 behaviour exactly.
STALE_GRACE_HOURS="${EDH_STALE_GRACE_HOURS:-2}"
# The run's slot (SLOT DATE FIRST, above): the UTC time from which that
# evening's data is the data to want. It predates the move to sadalsuud and
# still sits before EDH's 19:30 Dutch collection. It is NOT this job's start
# time: a 05:00 Dutch run asks for the slot of the evening before.
SLOT_TIME_UTC="${EDH_SLOT_TIME_UTC:-16:30}"
# Bound on the stale hold: 8h, cut short by the deadline (05:00 UTC). At a 05:00
# Dutch start the deadline is 1-2h away, so in practice the hold ends at the
# deadline. It was tied to the 4h short hold until 2026-11-28, when GitHub's
# queue began starting EDH's cron ~9h late and a 4h cutoff accepted yesterday's
# report every night (GitHub-Actions era). The two holds wait for different
# things: a short publish waits for a catch-up, which comes soon or not at all;
# a stale one waits for tonight's collection, however late it lands. Bounded by
# the deadline and the TimeoutStartSec cap below.
STALE_HOLD_HOURS="${EDH_STALE_HOLD_HOURS:-8}"

case "$SHORT_HOLD_HOURS" in
    ''|*[!0-9]*)
        echo "[wait_for_edh] WARN: EDH_SHORT_HOLD_HOURS='${SHORT_HOLD_HOURS}' is not a number — using 4."
        SHORT_HOLD_HOURS=4 ;;
esac
# Seconds override: finer granularity than the hours knob, for tests and for
# an operator who wants a hold shorter than an hour. Hours remains the
# documented dial; this is the same value in the unit the code compares in.
SHORT_HOLD_SEC="${EDH_SHORT_HOLD_SEC:-$(( 10#$SHORT_HOLD_HOURS * 3600 ))}"
case "$SHORT_HOLD_SEC" in
    ''|*[!0-9]*) SHORT_HOLD_SEC=$(( 10#$SHORT_HOLD_HOURS * 3600 )) ;;
esac
FIRST_SHORT_TS=""

case "$STALE_HOLD_HOURS" in
    ''|*[!0-9]*)
        echo "[wait_for_edh] WARN: EDH_STALE_HOLD_HOURS='${STALE_HOLD_HOURS}' is not a number — using 8."
        STALE_HOLD_HOURS=8 ;;
esac
STALE_HOLD_SEC="${EDH_STALE_HOLD_SEC:-$(( 10#$STALE_HOLD_HOURS * 3600 ))}"
case "$STALE_HOLD_SEC" in
    ''|*[!0-9]*) STALE_HOLD_SEC=$(( 10#$STALE_HOLD_HOURS * 3600 )) ;;
esac
case "$STALE_GRACE_HOURS" in
    ''|*[!0-9]*)
        echo "[wait_for_edh] WARN: EDH_STALE_GRACE_HOURS='${STALE_GRACE_HOURS}' is not a number — using 2."
        STALE_GRACE_HOURS=2 ;;
esac
FIRST_STALE_TS=""

START_TS=$(date -u +%s)
# Anything stamped at or after this counts as "arrived while we were waiting".
STALE_CUTOFF_TS=$(( START_TS - 10#$STALE_GRACE_HOURS * 3600 ))
# This run's slot date. Empty on any failure, which sends every report down the
# arrival-time path: never a reason to hold. EDH_SLOT_NOW_EPOCH replaces
# START_TS in this computation only, so tests can pin the 16:30 boundary.
SLOT_NOW_TS="${EDH_SLOT_NOW_EPOCH:-$START_TS}"
printf '%s' "$SLOT_NOW_TS" | grep -qE '^[0-9]+$' || SLOT_NOW_TS="$START_TS"
RUN_SLOT_DATE=""
_day=$(date -u -d "@$SLOT_NOW_TS" +%Y-%m-%d 2>/dev/null || true)
_slot=$(date -u -d "$_day $SLOT_TIME_UTC UTC" +%s 2>/dev/null || true)
if printf '%s' "${_slot:-}" | grep -qE '^[0-9]+$'; then
    [ "$SLOT_NOW_TS" -lt "$_slot" ] && _slot=$(( _slot - 86400 ))
    RUN_SLOT_DATE=$(date -u -d "@$_slot" +%Y-%m-%d 2>/dev/null || true)
fi
printf '%s' "$RUN_SLOT_DATE" | grep -qE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' || RUN_SLOT_DATE=""
# The documented off switch for clause (c) covers the slot path too.
[ "$STALE_GRACE_HOURS" -ge 8760 ] 2>/dev/null && RUN_SLOT_DATE=""
mkdir -p "$(dirname "$VERDICT")" 2>/dev/null || true
: > "$VERDICT"

# EDH_MAX_WAIT_SEC overrides the wall-clock deadline with a relative one. Used
# by the tests, and available as an operator escape hatch for a one-off run that
# should not sit until the 05:00 UTC deadline.
if [ -n "${EDH_MAX_WAIT_SEC:-}" ]; then
    DEADLINE_TS=$(( START_TS + EDH_MAX_WAIT_SEC ))
else
    DEADLINE_TS=$(date -u -d "today ${DEADLINE_HOUR_UTC}:00" +%s 2>/dev/null || echo 0)
    if [ "$DEADLINE_TS" -le "$START_TS" ]; then
        DEADLINE_TS=$(date -u -d "tomorrow ${DEADLINE_HOUR_UTC}:00" +%s 2>/dev/null || echo $(( START_TS + 37800 )))
    fi
fi

# Never let the wait outlive the unit's own TimeoutStartSec. If this script is
# still polling when systemd's start timeout expires, the unit is KILLED and the
# run is skipped entirely — fail-CLOSED, the one outcome this gate exists to
# avoid. That happens the moment the script is deployed ahead of the updated
# augur-daily.service, which is an easy ordering mistake to make. So cap the
# deadline against whatever the running unit actually allows, minus room for the
# run itself. Unparseable or absent (standalone runs, tests): no cap.
RUN_RESERVE_SEC="${EDH_RUN_RESERVE_SEC:-5400}"
UNIT_TIMEOUT_RAW=$(systemctl show augur-daily.service -p TimeoutStartUSec --value 2>/dev/null || true)
UNIT_TIMEOUT_SEC=$(printf '%s' "${UNIT_TIMEOUT_RAW:-}" | awk '
    /infinity/ { exit }
    {
        total = 0
        n = split($0, part, /[[:space:]]+/)
        for (i = 1; i <= n; i++) {
            p = part[i]
            if      (p ~ /^[0-9]+d$/)   { sub("d","",p);   total += p * 86400 }
            else if (p ~ /^[0-9]+h$/)   { sub("h","",p);   total += p * 3600 }
            else if (p ~ /^[0-9]+min$/) { sub("min","",p); total += p * 60 }
            else if (p ~ /^[0-9]+s$/)   { sub("s","",p);   total += p }
        }
        if (total > 0) print total
    }')
if printf '%s' "${UNIT_TIMEOUT_SEC:-}" | grep -qE '^[0-9]+$'; then
    UNIT_CAP_TS=$(( START_TS + UNIT_TIMEOUT_SEC - RUN_RESERVE_SEC ))
    if [ "$UNIT_CAP_TS" -lt "$DEADLINE_TS" ]; then
        echo "[wait_for_edh] WARN: capping deadline at $(date -u -d "@$UNIT_CAP_TS" '+%H:%M UTC') — augur-daily.service TimeoutStartSec is ${UNIT_TIMEOUT_RAW}, too short for the intended window. Deploy scripts/systemd/augur-daily.service and daemon-reload to get the full wait."
        DEADLINE_TS="$UNIT_CAP_TS"
    fi
fi

LAST_CONSUMED=""
[ -f "$STATE" ] && LAST_CONSUMED=$(head -n1 "$STATE" 2>/dev/null || true)

# Parse one report into "timestamp|primary_points|secondary_points|slot_date".
# slot_date is blank unless it is a real YYYY-MM-DD date.
#
# The delimiter is "|" and NOT a tab on purpose. Tab is IFS *whitespace*, so
# bash collapses runs of it: "ts<TAB><TAB>384" reads back as two fields,
# silently shifting load_forecast's count into the entsoe slot and making a
# report with no ENTSO-E data at all look like a full publish. A non-whitespace
# delimiter preserves empty fields. Caught by
# tests/test_wait_for_edh.py::test_missing_primary_dataset_still_exits_zero.
# Blank fields on any failure -- the caller treats blanks as "not ready yet",
# and the deadline guarantees we still run.
parse_report() {
    python3 -c '
import sys, json
try:
    r = json.load(sys.stdin)
except Exception:
    print("|||"); sys.exit(0)
d = {x.get("dataset_name"): x for x in r.get("dataset_reports", []) if isinstance(x, dict)}
def pts(name):
    v = d.get(name, {}).get("data_points")
    return str(v) if isinstance(v, int) else ""
slot = r.get("slot_date")
try:
    import datetime
    slot = datetime.date.fromisoformat(slot).isoformat() if isinstance(slot, str) and len(slot) == 10 else ""
except Exception:
    slot = ""
print("|".join([str(r.get("timestamp", "")), pts(sys.argv[1]), pts(sys.argv[2]), slot]))
' "$PRIMARY_DATASET" "$SECONDARY_DATASET" 2>/dev/null || printf '|||'
}

expected_points() {
    # $1 = dataset name. The 75th PERCENTILE of primary-dataset size over the
    # last SAMPLE_N publishes. Deriving the expectation instead of hardcoding
    # 192 means a resolution change upstream (15-min -> hourly) is absorbed in
    # a few days instead of making every publish read as short forever.
    #
    # It was the MEDIAN until 2026-09-11 (augur#31), and the median broke: a
    # run of degraded and catch-up publishes took it from 192 to 96, so the
    # gate stopped recognising a short publish as short at all. Over the last
    # 20 publishes 11 were 192 and 9 were 96 -- a median that close to the
    # boundary is one bad week away from flipping, in either direction.
    #
    # The catch-ups are the reason it is so close: EDH republishes several
    # times on a recovery day (three on 2026-09-04 alone), so short publishes
    # are over-represented per DAY, not just per day-with-a-problem. Per-day
    # dedup was measured and refuted as the fix. The 75th percentile is the
    # blunter and more honest one: the expectation should sit where a HEALTHY
    # publish sits, and healthy publishes are the majority of a normal week.
    local name="$1" rev
    for rev in $(git -C "$DATAHUB_DIR" log --format=%H --grep='^Update energy data' \
                     -n "$SAMPLE_N" origin/main 2>/dev/null); do
        git -C "$DATAHUB_DIR" show "$rev:data/data_quality_report.json" 2>/dev/null \
          | python3 -c '
import sys, json
try:
    r = json.load(sys.stdin)
except Exception:
    sys.exit(0)
for x in r.get("dataset_reports", []):
    if isinstance(x, dict) and x.get("dataset_name") == sys.argv[1]:
        v = x.get("data_points")
        if isinstance(v, int):
            print(v)
        break
' "$name" 2>/dev/null
    done | sort -n | awk '{a[NR]=$1} END {if (NR) print a[int((NR*3+3)/4)]}'
}

git -C "$DATAHUB_DIR" fetch --quiet origin main 2>/dev/null || true

EXPECTED_PTS=$(expected_points "$PRIMARY_DATASET")
EXPECTED_SECONDARY=$(expected_points "$SECONDARY_DATASET")
if ! printf '%s' "${EXPECTED_PTS:-}" | grep -qE '^[0-9]+$'; then
    EXPECTED_PTS="$FALLBACK_PRIMARY_PTS"
    echo "[wait_for_edh] WARN: could not sample ${PRIMARY_DATASET} history; using fallback expectation ${EXPECTED_PTS}"
fi

echo "[wait_for_edh] Started $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo "[wait_for_edh] Ready when report is newer than '${LAST_CONSUMED:-<none, bootstrapping>}' and ${PRIMARY_DATASET} >= ${EXPECTED_PTS} points (75th pct of last ${SAMPLE_N})"
echo "[wait_for_edh] Run slot ${RUN_SLOT_DATE:-<unknown>}: a report with slot_date >= it is current; one without slot_date is judged by arrival time"
echo "[wait_for_edh] Deadline $(date -u -d "@$DEADLINE_TS" '+%Y-%m-%d %H:%M UTC'); proceeding anyway at that point"

# Sets SECONDARY_MARKER (possibly empty) and logs. A function rather than an
# inline block because BOTH accept paths need it -- the full-publish path and
# the short-publish-accepted-after-hold path -- and duplicating it is how the
# two would drift.
#
# NOTE, not ALARM (demoted 2026-09-11). heartbeat_check.sh treats every
# `ALARM:` in the commit subject as a SOFT FAILURE and mails "pipeline FAILED",
# so this marker mailed a failure for a run that is explicitly allowed to
# proceed -- 2026-09-10 published load_forecast=288/384 and the run finished
# `shadow rc=0/eval rc=0` with t0_held_back_hours=0.0. Same split the
# seasonal-naive floor got on 2026-09-06: a condition worth recording is not a
# fault.
#
# And the gate cannot say t0 WILL be held back -- it sees a point count, not a
# feature row. Whether the short feed actually costs anything is
# `latest_feasible_t0`'s call, and when it does the answer arrives as
# `[ALARM: t0 held back Nh — <feeds> short]` from a place that measured it.
# That alarm is the fault detector; this is the early warning beside it.
#
# A short SECONDARY never holds, in either accept path: 2026-08-26's only
# publish was short and refusing it would have cost the vintage outright.
SECONDARY_MARKER=""
check_secondary() {
    SECONDARY_MARKER=""
    if printf '%s' "$SECONDARY_PTS" | grep -qE '^[0-9]+$' \
       && printf '%s' "${EXPECTED_SECONDARY:-}" | grep -qE '^[0-9]+$' \
       && [ "$SECONDARY_PTS" -lt "$EXPECTED_SECONDARY" ]; then
        echo "[wait_for_edh] NOTE: ${SECONDARY_DATASET} short at publish (${SECONDARY_PTS} < ${EXPECTED_SECONDARY}) — may cost horizon; the t0 guard decides. Proceeding."
        SECONDARY_MARKER=" [NOTE: EDH ${SECONDARY_DATASET} short at publish ${SECONDARY_PTS}/${EXPECTED_SECONDARY}]"
    fi
}

record_and_go() {
    # $1 = upstream timestamp, $2 = marker to ride the commit subject
    printf '%s\n' "$1" > "$STATE" 2>/dev/null || true
    printf '%s' "$2" > "$VERDICT" 2>/dev/null || true
    exit 0
}

while : ; do
    git -C "$DATAHUB_DIR" fetch --quiet origin main 2>/dev/null || true
    REPORT=$(git -C "$DATAHUB_DIR" show "origin/main:data/data_quality_report.json" 2>/dev/null || true)
    PARSED=$(printf '%s' "$REPORT" | parse_report)
    IFS='|' read -r UPSTREAM_TS PRIMARY_PTS SECONDARY_PTS SLOT_DATE <<< "$PARSED"
    UPSTREAM_TS="${UPSTREAM_TS:-}"; PRIMARY_PTS="${PRIMARY_PTS:-}"; SECONDARY_PTS="${SECONDARY_PTS:-}"
    SLOT_DATE="${SLOT_DATE:-}"

    IS_NEW=0
    if [ -n "$UPSTREAM_TS" ]; then
        if [ -z "$LAST_CONSUMED" ]; then
            IS_NEW=1   # bootstrap: no state yet, any readable report counts as new
        elif [[ "$UPSTREAM_TS" > "$LAST_CONSUMED" ]]; then
            IS_NEW=1
        fi
    fi

    IS_FULL=0
    if printf '%s' "$PRIMARY_PTS" | grep -qE '^[0-9]+$' && [ "$PRIMARY_PTS" -ge "$EXPECTED_PTS" ]; then
        IS_FULL=1
    fi

    # (c) Did this report arrive while we were waiting? augur#34. An
    # unparseable timestamp counts as CURRENT: this clause must never be the
    # reason a run is held, and every other way of not knowing in this script
    # falls through to proceeding.
    IS_CURRENT=1
    REPORT_AGE_H=""
    if [ -n "$UPSTREAM_TS" ]; then
        UPSTREAM_EPOCH=$(date -u -d "$UPSTREAM_TS" +%s 2>/dev/null || true)
        if printf '%s' "${UPSTREAM_EPOCH:-}" | grep -qE '^[0-9]+$'; then
            REPORT_AGE_H=$(( (START_TS - UPSTREAM_EPOCH) / 3600 ))
            [ "$UPSTREAM_EPOCH" -lt "$STALE_CUTOFF_TS" ] && IS_CURRENT=0
        fi
    fi
    # Slot date, when both sides have one, replaces the arrival test (augur#46).
    # ISO dates compare correctly as strings. A slot AFTER ours is newer data
    # still, so it counts as current.
    # STALE_DESC goes into log lines and markers; the heartbeat folds every
    # "EDH publish ... stale accepted" shape into one episode.
    FRESH_BY="arrival"
    [ -n "$REPORT_AGE_H" ] && [ "$REPORT_AGE_H" -lt 0 ] && REPORT_AGE_H=0
    STALE_DESC="${REPORT_AGE_H:-?}h stale"
    if [ -n "$SLOT_DATE" ] && [ -n "$RUN_SLOT_DATE" ]; then
        FRESH_BY="slot ${SLOT_DATE} vs run slot ${RUN_SLOT_DATE}"
        STALE_DESC="stale (slot ${SLOT_DATE} < run slot ${RUN_SLOT_DATE})"
        if [[ "$SLOT_DATE" < "$RUN_SLOT_DATE" ]]; then IS_CURRENT=0; else IS_CURRENT=1; fi
    fi

    # Bounded hold on a SHORT primary (augur#31, 2026-09-11). Neither pure
    # position is right, and the publish record says so plainly:
    #
    #   2026-09-04  06:53 / 08:13 / 10:16 short, then 18:46 FULL (192)
    #   2026-09-08  19:15 short, and nothing better ever came
    #
    # Refusing outright wins the first case -- the gate held ~2h from its 16:30
    # start and got the good publish. Accepting instantly wins the second --
    # EDH's root-cause (their d3e540f) is that upstream answered a four-day
    # query with one day, silently, so nothing better is coming and the next
    # publish is 24h away. Six of the nine shorts in the last twenty publishes
    # are off-schedule catch-ups of the first kind, so a design that always
    # accepts throws away the commoner save.
    #
    # So: hold, but bound it. A superseding publish gets its chance; a genuine
    # short-delivery costs SHORT_HOLD_HOURS instead of burning to the deadline
    # (~5h saved on the 09-08 shape, in the 16:30-start era). At a 05:00 Dutch
    # start the deadline is 1-2h away and ends the hold first. The bound runs from the first
    # short seen IN THIS RUN and is never reset by a later one -- upstream
    # republishing shorts hourly must not extend the hold indefinitely.
    #
    # A short that is ALSO stale (from before this run) waits out the longer
    # stale hold as well: otherwise yesterday's short report is accepted
    # after the short hold, before tonight's full one (2026-11-28 review; the
    # 20:30 UTC accept time was the 16:30-start era).
    SHORT_NEED_SEC="$SHORT_HOLD_SEC"; SHORT_NEED_H="$SHORT_HOLD_HOURS"
    if [ "$IS_CURRENT" = "0" ] && [ -n "$LAST_CONSUMED" ] \
       && [ "$STALE_HOLD_SEC" -gt "$SHORT_HOLD_SEC" ]; then
        SHORT_NEED_SEC="$STALE_HOLD_SEC"; SHORT_NEED_H="$STALE_HOLD_HOURS"
    fi
    if [ "$IS_NEW" = "1" ] && [ "$IS_FULL" = "0" ] \
       && printf '%s' "$PRIMARY_PTS" | grep -qE '^[0-9]+$'; then
        if [ -z "$FIRST_SHORT_TS" ]; then
            FIRST_SHORT_TS=$(date -u +%s)
            echo "[wait_for_edh] SHORT primary: ${PRIMARY_DATASET}=${PRIMARY_PTS} < ${EXPECTED_PTS}. Holding up to ${SHORT_NEED_H}h for a fuller publish, then accepting anyway."
        fi
        HELD_SEC=$(( $(date -u +%s) - FIRST_SHORT_TS ))
        if [ "$HELD_SEC" -ge "$SHORT_NEED_SEC" ]; then
            check_secondary
            echo "[wait_for_edh] ACCEPTING short publish after $(( HELD_SEC / 60 ))min: no fuller one arrived. The vintage is degraded, not lost — t0 guards mark the consequence."
            echo "[wait_for_edh] READY: ${UPSTREAM_TS}, ${PRIMARY_DATASET}=${PRIMARY_PTS} (< ${EXPECTED_PTS}, accepted after hold), ${SECONDARY_DATASET}=${SECONDARY_PTS:-?}."
            record_and_go "$UPSTREAM_TS" \
                " [ALARM: EDH ${PRIMARY_DATASET} short ${PRIMARY_PTS}/${EXPECTED_PTS} accepted after ${SHORT_NEED_H}h]${SECONDARY_MARKER}"
        fi
    fi

    # Bounded hold on a STALE publish (augur#34, 2026-09-14). A report that is
    # new and full but was already sitting there when we started is the lag's
    # signature: it is yesterday's, left unconsumed by a multi-publish day.
    # Holding gives tonight's publish its chance. Never refusing means the
    # night EDH publishes nothing still gets a forecast, degraded and named.
    #
    # Bootstrap is exempt. With no prior state there is nothing to be behind
    # OF, and holding a first run for hours to re-learn that would be pure cost.
    if [ "$IS_NEW" = "1" ] && [ "$IS_FULL" = "1" ] && [ "$IS_CURRENT" = "0" ] \
       && [ -n "$LAST_CONSUMED" ]; then
        if [ -z "$FIRST_STALE_TS" ]; then
            FIRST_STALE_TS=$(date -u +%s)
            echo "[wait_for_edh] STALE publish: ${UPSTREAM_TS} (${STALE_DESC}; judged by ${FRESH_BY}). Holding up to ${STALE_HOLD_HOURS}h for tonight's, then accepting anyway. (augur#34 — this is how the one-day lag seeds.)"
        fi
        STALE_HELD_SEC=$(( $(date -u +%s) - FIRST_STALE_TS ))
        if [ "$STALE_HELD_SEC" -ge "$STALE_HOLD_SEC" ]; then
            check_secondary
            echo "[wait_for_edh] ACCEPTING stale publish after $(( STALE_HELD_SEC / 60 ))min: nothing fresher arrived."
            echo "[wait_for_edh] READY: ${UPSTREAM_TS} (${STALE_DESC}, accepted after hold), ${PRIMARY_DATASET}=${PRIMARY_PTS}, ${SECONDARY_DATASET}=${SECONDARY_PTS:-?}."
            record_and_go "$UPSTREAM_TS" \
                " [ALARM: EDH publish ${STALE_DESC} accepted after ${STALE_HOLD_HOURS}h]${SECONDARY_MARKER}"
        fi
    fi

    if [ "$IS_NEW" = "1" ] && [ "$IS_FULL" = "1" ] \
       && { [ "$IS_CURRENT" = "1" ] || [ -z "$LAST_CONSUMED" ]; }; then
        check_secondary
        MARKER="$SECONDARY_MARKER"
        [ -z "$LAST_CONSUMED" ] && echo "[wait_for_edh] NOTE: no prior state — bootstrapping from this publish. Subsequent runs require a strictly newer one."
        echo "[wait_for_edh] READY: ${UPSTREAM_TS}, ${PRIMARY_DATASET}=${PRIMARY_PTS} (>= ${EXPECTED_PTS}), ${SECONDARY_DATASET}=${SECONDARY_PTS:-?}. Proceeding."
        record_and_go "$UPSTREAM_TS" "$MARKER"
    fi

    NOW_TS=$(date -u +%s)
    if [ "$NOW_TS" -ge "$DEADLINE_TS" ]; then
        if [ -z "$UPSTREAM_TS" ]; then
            REASON="report unreadable"
        elif [ "$IS_NEW" != "1" ]; then
            REASON="no new publish since ${LAST_CONSUMED}"
        elif [ "$IS_CURRENT" != "1" ] && [ "$IS_FULL" = "1" ]; then
            if [ "$FRESH_BY" = "arrival" ]; then
                REASON="newest publish is ${STALE_DESC} — nothing arrived tonight"
            else
                REASON="newest publish is ${STALE_DESC} — none for this run's slot"
            fi
        else
            REASON="${PRIMARY_DATASET} only ${PRIMARY_PTS:-?} points (want >= ${EXPECTED_PTS})"
        fi
        echo "[wait_for_edh] DEADLINE reached after $(( (NOW_TS - START_TS) / 60 ))min — ${REASON}. Proceeding on possibly stale data; t0 guards will mark the result."
        # Deliberately NOT recording this timestamp as consumed: we never got an
        # adequate publish, so the next run must still be allowed to accept it.
        printf '%s' " [ALARM: EDH gate timeout — ${REASON}]" > "$VERDICT" 2>/dev/null || true
        exit 0
    fi

    echo "[wait_for_edh] not ready (ts=${UPSTREAM_TS:-<empty>} slot=${SLOT_DATE:-none} new=${IS_NEW} current=${IS_CURRENT} ${PRIMARY_DATASET}=${PRIMARY_PTS:-?}/${EXPECTED_PTS}); $(( (DEADLINE_TS - NOW_TS) / 60 ))min to deadline; sleeping ${POLL_SEC}s"
    sleep "$POLL_SEC"
done
