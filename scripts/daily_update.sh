#!/bin/bash
# Augur daily model update — runs on sadalsuud via the system-level systemd
# timer at /etc/systemd/system/augur-daily.timer (05:00 Dutch time + wait_for_edh.sh
# ExecStartPre gate). Canonical unit files: scripts/systemd/. Cron was retired
# 2026-06-09 and the crontab deleted 2026-06-10 (augur#12).
#
# Order of operations:
#   1. Pull energyDataHub + Augur
#   2. Run ARF model update (kept as backup signal — see EXP-014 promotion)
#   3. Re-consolidate parquet from energyDataHub                — non-blocking
#   4. Run shadow update (LightGBM-Quantile, a shadow since ADR-009), then the
#      day-type profile forecast that drives the dashboard (ADR-009)
#   5. Run shadow evaluation (writes eval_log.jsonl) and the regret pass
#   6. Run the Chronos-Bolt live shadow (EXP-021a Stage 3) — non-fatal
#   7. Commit + push everything
#
# ADR-009 (2026-11-07): the dashboard reads static/data/augur_forecast_profile.json,
# the day-type profile rule; LightGBM keeps running as a shadow.
# EXP-014 promotion (2026-05-29): LightGBM became the production model
# driving the dashboard via static/data/augur_forecast_shadow.json. ARF
# (step 2) is kept running as a backup signal for one rolling-window
# cycle. The Model tab still reads ARF metrics (model-viz.js).
#
# Steps 4-6 still run with `set +e` so a shadow failure does NOT abort the
# ARF backup commit. A persistent shadow failure now degrades the dashboard
# forecast — the in-script pre-flight ALARM (SHADOW_PRE_AGE_H >36h) surfaces
# it in the next day's commit message; watching for missing daily commits on
# origin/main is the external alive signal.
#
# Alarms in the commit subject (all non-blocking):
#   pre-flight:  SHADOW_PRE_AGE_H >36h (stale shadow state), DEP_PROBE_OK=0
#                (broken venv imports)
#   post-run:    ARF forecast <24h (empty output despite rc=0), no new eval
#                row for >2 days (skipped vintages despite rc=0) — augur#14;
#                t0 not advancing exactly one calendar day (stale parquet
#                overwriting a vintage, or a jump that loses one for good)

set -e

# Defense-in-depth: any files this script creates inherit mode 640 (rw for owner,
# r for group, none for others). The cron log itself is created by cron's
# redirection (not this script), so we also chmod it explicitly below.
umask 027

AUGUR_DIR=$HOME/local_dev/augur
DATAHUB_DIR=$HOME/local_dev/energydatahub

# Self-correct the cron log file mode every run, in case cron's umask
# created it world-readable. Silent + non-blocking — this should never fail.
chmod 640 "$AUGUR_DIR/logs/daily_update.log" 2>/dev/null || true

echo "========================================"
echo "Augur daily update: $(date -u '+%Y-%m-%d %H:%M UTC')"
echo "========================================"

# Pull latest data
echo "Pulling energyDataHub..."
cd $DATAHUB_DIR && git pull --quiet

# Pull latest code
echo "Pulling Augur..."
cd $AUGUR_DIR && git pull --quiet

# Re-exec once on the freshly pulled script. bash reads a script from disk as it
# runs, by byte offset, so a pull that changes this file leaves the running
# shell executing misaligned text. On 2026-11-07 that silently skipped the
# ADR-009 profile step, with no alarm (gotcha-log 2026-11-08). Keep every byte
# above this block unchanged: an old shell pulling this file mid-run must land
# exactly here.
if [ -z "${AUGUR_DAILY_REEXEC:-}" ]; then
    echo "Re-executing on the pulled script ($(git rev-parse --short HEAD))..."
    export AUGUR_DAILY_REEXEC=1
    exec /bin/bash "$AUGUR_DIR/scripts/daily_update.sh" "$@"
fi

# Load environment
source $AUGUR_DIR/.venv/bin/activate
# Conventional safe pattern — handles quoted values with spaces, unlike
# `export $(cat .env | xargs)` which word-splits on whitespace. Guarded
# so a missing .env doesn't abort under `set -e` and kill the job
# (deployment-troubleshooter BLOCKER from EXP-009 M3 round-2 review).
if [ -f "$AUGUR_DIR/.env" ]; then
    set -a
    source $AUGUR_DIR/.env
    set +a
else
    echo "WARN: $AUGUR_DIR/.env not found — relying on cron-supplied env vars."
fi

# Pre-flight heartbeat: surface yesterday's silent shadow failure (if any).
# Re-enabled 2026-05-29 with EXP-014 promotion — shadow now drives the
# dashboard so silent failures degrade production. Reads `last_run_utc`
# from shadow_state.json and yells if it's >36h old. Never blocks the run.
# SHADOW_WAS_STALE feeds the commit message below so a recovery shows up
# in the GitHub commit list, not just the log file.
# Why this exists: see memory/gotcha-log.md "Shadow cron failed silently
# for 7 nights" (2026-05-08).
SHADOW_WAS_STALE=0
SHADOW_PRE_AGE_H=$(python3 -c "
import json, sys
from datetime import datetime, timezone
try:
    with open('$AUGUR_DIR/ml/models/shadow/shadow_state.json') as f:
        last = json.load(f).get('last_run_utc')
    ts = datetime.fromisoformat(last)
    print(int((datetime.now(timezone.utc) - ts).total_seconds() / 3600))
except Exception:
    # File missing or last_run_utc malformed/null — treat as 'should-have-state-but-doesn't',
    # i.e. always alarm. Cost: one false alarm on the first cron after a fresh M3-style
    # deployment (before shadow_state.json exists). Gain: silent state-file deletion
    # or null'd timestamp can't go undetected.
    print(999)
" 2>/dev/null || echo 999)
if [ "${SHADOW_PRE_AGE_H:-0}" -gt 36 ]; then
    echo "ALARM: shadow_state.json is ${SHADOW_PRE_AGE_H}h stale at start of run (>36h). Likely silent failure on prior run(s)."
    SHADOW_WAS_STALE=1
fi

# Pre-flight dependency probe: catch silently corrupted venv before shadow steps run.
# Why this exists: 2026-06-10 the venv's lightgbm install became an empty husk
# (only lib/ + __pycache__/, no __init__.py) between yesterday's clean cron and
# the same-day manual smoketest; root cause unexplained. The shadow step
# import-fails at runtime, which only surfaces in the log file, not the
# commit subject. This probe alarms in the commit message so the failure is
# visible on origin/main without log inspection. river is not probed: ARF, its
# only user, left the job on 2026-12-12 (augur#32 step 2).
DEP_PROBE_OK=1
# os._exit: a finished Python process can hang while it shuts down (ml/step_exit.py).
timeout -k 30 60 python3 -c "from lightgbm import LGBMRegressor; import pandas; import lightgbm; import os; os._exit(0)" 2>/dev/null || {
    echo "ALARM: dep probe failed — lightgbm/pandas import broken in venv. Shadow steps will be skipped."
    DEP_PROBE_OK=0
}

# Pre-flight pytest smoke gate (NON-BLOCKING). The import dep-probe above
# catches an empty/husk install, but a subtly wrong environment (major
# version bump, unpicklable model) can import cleanly and still misbehave.
# A fast unit subset catches that class before it ships. Non-blocking on
# purpose: a flaky test must never freeze the dashboard — the failure
# surfaces as an ALARM in the commit subject, same as the other pre-flight
# alarms. Needs pytest (requirements-dev.txt); skipped with a WARN if absent.
SMOKE_OK=1
if timeout -k 30 60 python -c "import pytest" 2>/dev/null; then
    echo "Running pytest smoke gate..."
    timeout -k 30 240 python -c "import sys, pytest; from ml.step_exit import exit_now; exit_now(lambda: pytest.main(sys.argv[1:]))" -q -x --no-header -p no:cacheprovider \
        "$AUGUR_DIR/tests/test_secure_pickle.py" \
        "$AUGUR_DIR/tests/test_conformal.py" \
        "$AUGUR_DIR/tests/test_metrics.py" \
        "$AUGUR_DIR/tests/test_lightgbm_quantile.py" \
        > "$AUGUR_DIR/logs/smoke.log" 2>&1 || SMOKE_OK=0
    [ "$SMOKE_OK" = "0" ] && echo "ALARM: pytest smoke gate failed — see logs/smoke.log; env may be broken."
else
    echo "WARN: pytest not installed in venv — smoke gate skipped (run scripts/bootstrap_venv.sh --dev)."
fi

# ARF (`python -m ml.update`) ran here until 2026-12-12; it left the job in
# step 2 of its retirement (augur#32, docs/model-progress-log.md). The header
# (lines 1-74) still describes ARF: it is byte-frozen by the re-exec block. Its last
# committed artifacts (ml/models/state.json, river_model.pkl,
# static/data/augur_forecast.json) stay in the tree, frozen.

# --- EXP-009 shadow pipeline: non-blocking -------------------------------
# A failed step must not block the commit, so this block runs under set +e;
# set -e is restored at its end.
# Every step has a time limit, because it runs before the commit. The limits are
# far above a normal run (consolidate 30 s, the others seconds), and together stay
# under the 90 minutes wait_for_edh.sh reserves. 124 or 137 = the limit was reached.
set +e

# Parquet consolidate runs even with shadow parked — parquet has other uses
# (ad-hoc analysis, next-bet experiments) and the cost is small.
echo "Re-consolidating training_history.parquet..."
timeout -k 30 600 python -m ml.data.consolidate --data-dir $DATAHUB_DIR/data
SHADOW_CONSOLIDATE_RC=$?

# Consumer surcharge (augur#32 step 1): derived here, cached in
# ml/models/shadow/surcharge.json, read by every forecaster step. NON-FATAL:
# on failure the readers keep the last cached value. A fallback night (no
# EZ/ENTSO-E overlap) is a NOTE.
echo "Deriving consumer surcharge..."
SURCHARGE_OUT=$(timeout -k 30 240 python -m ml.shadow.surcharge --data-dir $DATAHUB_DIR/data)
SURCHARGE_RC=$?
echo "$SURCHARGE_OUT"
SURCHARGE_MARKER=""
if [ $SURCHARGE_RC -ne 0 ]; then
    echo "ALARM: surcharge step failed (rc=$SURCHARGE_RC) — forecasters keep the cached value."
    SURCHARGE_MARKER=" [ALARM: surcharge rc=${SURCHARGE_RC}]"
else
    # Contract: last line `SURCHARGE <v> derived|fallback`.
    SC_LINE=$(printf '%s\n' "$SURCHARGE_OUT" | tail -1)
    if ! [[ "$SC_LINE" =~ ^SURCHARGE\ (-?[0-9]+\.[0-9]{2})\ (derived|fallback)$ ]]; then
        echo "ALARM: surcharge step printed no valid record — check the cache."
        SURCHARGE_MARKER=" [ALARM: surcharge output malformed]"
    else
        SC_NEW=${BASH_REMATCH[1]}; SC_SRC=${BASH_REMATCH[2]}
        if [ "$SC_SRC" = "fallback" ]; then
            SURCHARGE_MARKER=" [NOTE: surcharge fallback ${SC_NEW}, no EZ/ENTSO-E overlap]"
        fi
    fi
fi

# LGBM shadow steps RE-ENABLED 2026-05-29 with EXP-014 promotion. The
# shadow now produces consumer_forecast fields too (surcharge from the step
# above), so its output drives the dashboard's price charts.
# Dep probe (above) gates this — a broken venv would import-fail the same
# way every minute, no value in running it just to fail.
if [ $SHADOW_CONSOLIDATE_RC -eq 0 ] && [ $DEP_PROBE_OK -eq 1 ]; then
    echo "Running shadow update (LightGBM-Quantile, EXP-014 production)..."
    timeout -k 30 300 python -m ml.shadow.update_shadow
    SHADOW_UPDATE_RC=$?

    if [ $SHADOW_UPDATE_RC -eq 0 ]; then
        # ADR-009: the dashboard's forecaster, the day-type profile rule on
        # production's t0 (so it needs update_shadow's last_t0 first). A
        # failure is an ALARM: the dashboard keeps yesterday's forecast.
        echo "Running profile forecast (ADR-009, dashboard)..."
        timeout -k 30 240 python -m ml.shadow.update_profile
        PROFILE_RC=$?
        if [ $PROFILE_RC -ne 0 ]; then
            echo "WARN: profile forecast failed (rc=$PROFILE_RC) — dashboard forecast will be stale"
        fi
        echo "Running shadow evaluation..."
        timeout -k 30 240 python -m ml.shadow.evaluate_shadow --shadow-dir $AUGUR_DIR/ml/models/shadow \
            --eval-log $AUGUR_DIR/ml/shadow/eval_log.jsonl
        SHADOW_EVAL_RC=$?
        if [ $SHADOW_EVAL_RC -ne 0 ]; then
            echo "WARN: shadow evaluation failed (rc=$SHADOW_EVAL_RC) — continuing"
        fi
        # Product criterion (hypothesis-log [2026-10-28]): cheap-hour regret per
        # horizon block. Its own step and rc, so a failure is an ALARM in the
        # subject rather than a log line: calibration_history holds 30 days,
        # and blocks not scored within them are lost.
        echo "Running regret pass..."
        timeout -k 30 240 python -m ml.shadow.regret --state $AUGUR_DIR/ml/models/shadow/shadow_state.json \
            --regret-log $AUGUR_DIR/ml/shadow/regret_log.jsonl
        REGRET_RC=$?
        if [ $REGRET_RC -ne 0 ]; then
            echo "WARN: regret pass failed (rc=$REGRET_RC) — continuing"
        fi
        # EXP-021a Stage 3: the FM shadow. Under a
        # timeout, because it runs before the commit: a normal run takes
        # seconds, and a hang costs the dashboard at most these minutes. A
        # failure is an ALARM because each missed
        # night is a vintage the 14-vintage read never gets back. Offline: the
        # weights are pinned in the local HF cache and the job has no reason to
        # reach the network. Regret is skipped on a failed night only; the
        # next run scores whatever is pending.
        echo "Running FM shadow (Chronos-Bolt, EXP-021a Stage 3)..."
        HF_HUB_OFFLINE=1 timeout -k 30 480 python -m ml.shadow.update_fm
        FM_UPDATE_RC=$?
        if [ $FM_UPDATE_RC -eq 0 ]; then
            timeout -k 30 300 python -m ml.shadow.regret --state $AUGUR_DIR/ml/models/shadow/fm_state.json \
                --regret-log $AUGUR_DIR/ml/shadow/fm_regret_log.jsonl --model-arm fm
            FM_REGRET_RC=$?
        else
            echo "WARN: FM shadow failed (rc=$FM_UPDATE_RC) — continuing"
        fi
        # EXP-047 Stage 2 (augur#53): the Chronos-2 arms, archived per t0 in
        # ml/shadow/exp047_live. The dashboard reads nothing from them. After
        # the FM step, whose forecast they archive too. Normal run: under a
        # minute. Exit 3 = archived, but a weather feed
        # missed forecast hours; 4 = archived, with an input warning.
        echo "Running Chronos-2 arms (EXP-047 Stage 2)..."
        HF_HUB_OFFLINE=1 timeout -k 30 600 python -m ml.shadow.update_c2 \
            --data-dir $DATAHUB_DIR/data
        C2_RC=$?
        if [ $C2_RC -ne 0 ]; then
            echo "WARN: Chronos-2 arms exit $C2_RC — continuing"
        fi
        # EXP-051: Chronos-3 on the inputs the step above archived, in its own
        # environment (requirements-chronos3.lock), because EXP-047 fixes what
        # runs in this one. Not run when that step archived nothing.
        case "$C2_RC" in 0|3|4)
            echo "Running Chronos-3 arm (EXP-051)..."
            HF_HUB_OFFLINE=1 timeout -k 30 300 "$AUGUR_DIR/local/venv-chronos3/bin/python" -m ml.shadow.update_c3
            C3_RC=$?
            if [ $C3_RC -ne 0 ]; then
                echo "WARN: Chronos-3 arm exit $C3_RC — continuing"
            fi
            # EXP-054: Chronos-2 on the same archived inputs plus regional weather
            # and market data. Exits 3 and 4 as in the Chronos-2 step.
            echo "Running regional arm (EXP-054)..."
            HF_HUB_OFFLINE=1 timeout -k 30 300 python -m ml.shadow.update_wm --data-dir $DATAHUB_DIR/data
            WM_RC=$?
            if [ $WM_RC -ne 0 ]; then
                echo "WARN: regional arm exit $WM_RC — continuing"
            fi
            # EXP-056: Chronos-3 on the inputs both steps above archived. Not run
            # when the regional step archived nothing.
            case "$WM_RC" in 0|3|4)
                echo "Running combined arm (EXP-056)..."
                HF_HUB_OFFLINE=1 timeout -k 30 300 "$AUGUR_DIR/local/venv-chronos3/bin/python" -m ml.shadow.update_c3_wm
                C3_WM_RC=$?
                if [ $C3_WM_RC -ne 0 ]; then
                    echo "WARN: combined arm exit $C3_WM_RC — continuing"
                fi ;;
            esac ;;
        esac
        # EXP-050: LEAR, the published baseline. It needs only t0, so it runs also
        # when the Chronos-2 step failed. Exit 3 = archived, with hours missing.
        echo "Running LEAR arms (EXP-050)..."
        OMP_NUM_THREADS=1 timeout -k 30 300 python -m ml.shadow.update_lear --data-dir $DATAHUB_DIR/data
        LEAR_RC=$?
        if [ $LEAR_RC -ne 0 ]; then
            echo "WARN: LEAR arms exit $LEAR_RC — continuing"
        fi
    else
        echo "WARN: shadow update failed (rc=$SHADOW_UPDATE_RC) — dashboard forecast will be stale"
    fi
elif [ $DEP_PROBE_OK -eq 0 ]; then
    echo "WARN: skipping shadow steps because dep probe failed (see ALARM above)"
else
    echo "WARN: parquet re-consolidation failed (rc=$SHADOW_CONSOLIDATE_RC) — skipping shadow"
fi

set -e
# --- end shadow block ----------------------------------------------------

# Post-run output-quality guard: rc=0 does not mean good output.
# Why it exists: during the EDH v2.2 schema break (2026-06-08..10) three
# daily commits said "shadow rc=0/eval rc=0" while evaluate_shadow logged no
# rows — eval vintages 2026-06-08 and 2026-06-10 are permanently unevaluable.
# See augur#14 (comment 2026-06-12) and memory/gotcha-log.md. Non-blocking;
# it surfaces in the commit subject like the pre-flight alarms.

EVAL_LAG_DAYS=$(python3 -c "
import json
from datetime import date
try:
    dates = []
    with open('$AUGUR_DIR/ml/shadow/eval_log.jsonl') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line).get('date')
            except Exception:
                continue
            if d:
                dates.append(d)
    print((date.today() - date.fromisoformat(max(dates))).days)
except Exception:
    print(999)
" 2>/dev/null || echo 999)
EVAL_STALE_MARKER=""
if [ "${EVAL_LAG_DAYS:-999}" -gt 2 ]; then
    echo "ALARM: no new eval row for ${EVAL_LAG_DAYS} day(s) — eval vintages are being skipped despite eval rc=0."
    EVAL_STALE_MARKER=" [ALARM: eval stale ${EVAL_LAG_DAYS}d]"
fi

# Seasonal-naive floor reader (2026-09-06). evaluate_shadow.py logs
# `lightgbm_skill_vs_naive` per eval row; without a consumer that assertion
# would repeat the promoted rule in memory/gotcha-log.md -- "an assertion is
# not done when it is emitted, it is done when something reads it".
#
# TWO signals, deliberately split, because they are different KINDS of thing and
# the first draft (2026-09-06, caught in review the same hour) conflated them:
#
#   NOTE   the model is below the floor         -> a RESULT. Not a fault. Must
#                                                  NOT enter the ALARM path:
#                                                  heartbeat_check.sh treats any
#                                                  `ALARM:` as a SOFT FAILURE and
#                                                  mails "pipeline FAILED". All
#                                                  eight LightGBM variants are
#                                                  currently below the floor in
#                                                  the August regime, so that
#                                                  would have mailed a failure
#                                                  nightly for a non-failure --
#                                                  and contradicted the runbook
#                                                  row added in the same commit.
#   ALARM  the floor stopped being SCORED       -> a genuine FAULT. eval rows are
#                                                  landing but carry no naive
#                                                  field, so the instrument broke
#                                                  (absent/unreadable parquet, no
#                                                  price column, duplicate
#                                                  timestamps, unresolvable
#                                                  t0_utc). Silence here is
#                                                  exactly the failure the reader
#                                                  exists to prevent.
#
# The verdict itself stays pre-committed in docs/hypothesis-log.md [2026-09-06]
# on >=21 rows and reads a MEAN, not a streak. This is visibility, not a gate.
#
# A THIRD category, added 2026-09-11: span-degenerate rows. A row is scored on
# whatever hours the baseline could pair, and that can be as few as one. The
# 2026-09-09 row paired a SINGLE hour, at horizon 25, and scored +0.762 -- one
# draw of a noisy variable, standing as a whole day next to 24-hour rows, and
# at the time it was one of only three scored rows in existence. The
# pre-commitment already refuses to average across spans ("rows whose span
# differs materially are reported separately"), but that is a reading rule
# applied at verdict time; the COUNTING here, and the >=21 trigger that admits
# the verdict, had no such floor. So a row can be counted in and then read out.
# Require MIN_NAIVE_HOURS paired hours to count. Such rows are still written
# and still readable -- excluded from the count, not from the record, and the
# exclusion is reported so it can never be silent.
MIN_NAIVE_HOURS="${MIN_NAIVE_HOURS:-12}"
# Validated HERE, in bash, and not inside the reader's try/except. The reader
# catches everything and prints zeroes, and its stderr goes to /dev/null, so a
# typo'd override (`MIN_NAIVE_HOURS=half-day`) parsed in there would zero every
# counter in the block -- including `naive unscored`, which is a fault detector
# with nothing to do with the floor. A bad value falls back to the default and
# says so, rather than silently switching off an alarm.
case "$MIN_NAIVE_HOURS" in
    ''|*[!0-9]*)
        echo "WARNING: MIN_NAIVE_HOURS='${MIN_NAIVE_HOURS}' is not a number — using 12."
        MIN_NAIVE_HOURS=12 ;;
esac
NAIVE_STATS=$(MIN_NAIVE_HOURS="$MIN_NAIVE_HOURS" python3 -c "
import json, os

min_hours = int(os.environ['MIN_NAIVE_HOURS'])

def too_thin(r):
    # One rule, used by the window, the >=21 trigger and the exclusion count,
    # so they can never drift into counting different populations. A row whose
    # hour count is absent or unreadable is KEPT: the floor may only exclude
    # what it can actually measure, and treating an unknown as zero would
    # silently void history.
    n = r.get('n_naive_hours')
    return isinstance(n, (int, float)) and not isinstance(n, bool) \
        and n < min_hours

try:
    with open('$AUGUR_DIR/ml/shadow/eval_log.jsonl') as f:
        rows = []
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue

    # The WINDOW walks backwards until it has 7 qualifying rows, however far
    # back that reaches. It is 'the last 7 rows carrying a usable naive score',
    # exactly as docs/RUNBOOK.md describes it -- after an EDH outage it can
    # span weeks. It must NOT be a fixed slice of recent rows: unscored and
    # thin rows would eat the slots and the window could never fill, so the
    # sub-naive NOTE would go quiet precisely during the vintage damage that
    # produces those rows. (Pre-2026-09-11 this was rows[-10:], which was
    # already a cap the runbook did not describe; the floor made it bite.)
    scored = []
    for r in reversed(rows):
        v = r.get('lightgbm_skill_vs_naive')
        if v is not None and not too_thin(r):
            scored.append(float(v))
            if len(scored) == 7:
                break
    scored.reverse()

    # The FAULT detector stays recency-bound: 'rows are landing NOW carrying no
    # score at all'. Widening it would make it count history and alarm on an
    # outage already recovered from.
    unscored = 0
    for r in rows[-10:]:
        if r.get('lightgbm_skill_vs_naive') is not None:
            continue          # scored: instrument worked, and no reset either
        if 'n_naive_hours' in r:
            unscored += 1
        else:
            unscored = 0      # a pre-2026-09-06 row resets the run

    # Exclusions, also recency-bound: what was dropped from the window lately.
    degenerate = sum(
        1 for r in rows[-10:]
        if r.get('lightgbm_skill_vs_naive') is not None and too_thin(r)
    )

    # Cumulative qualifying rows over the WHOLE log: the >=21 trigger for the
    # augur#29 verdict, which until now nobody counted mechanically. Same floor
    # as the window, so the number that admits the verdict and the number the
    # verdict reads are the same population.
    eligible = sum(
        1 for r in rows
        if r.get('lightgbm_skill_vs_naive') is not None and not too_thin(r)
    )

    print(f'{len(scored)} {sum(1 for v in scored if v < 0)} {unscored} {degenerate} {eligible}')
except Exception:
    print('0 0 0 0 0')
" 2>/dev/null || echo "0 0 0 0 0")
NAIVE_N=$(echo "$NAIVE_STATS" | cut -d' ' -f1)
NAIVE_LOSSES=$(echo "$NAIVE_STATS" | cut -d' ' -f2)
NAIVE_UNSCORED=$(echo "$NAIVE_STATS" | cut -d' ' -f3)
NAIVE_DEGENERATE=$(echo "$NAIVE_STATS" | cut -d' ' -f4)
NAIVE_ELIGIBLE=$(echo "$NAIVE_STATS" | cut -d' ' -f5)
NAIVE_MARKER=""
# Full 7-row window only. A 5-of-5 vs 5-of-7 ramp-up made the bar 100% on day 5
# and 71% by day 7 -- inconsistent sensitivity for the same word.
if [ "${NAIVE_N:-0}" -ge 7 ] && [ "${NAIVE_LOSSES:-0}" -ge 5 ]; then
    echo "NOTE: LightGBM below the seasonal-naive floor on ${NAIVE_LOSSES} of the last ${NAIVE_N} scored days (a result, not a fault — see augur#29)."
    NAIVE_MARKER=" [NOTE: sub-naive ${NAIVE_LOSSES}/${NAIVE_N}]"
elif [ "${NAIVE_N:-0}" -gt 0 ]; then
    echo "Seasonal-naive floor: below baseline on ${NAIVE_LOSSES} of the last ${NAIVE_N} scored days."
fi
if [ "${NAIVE_UNSCORED:-0}" -ge 3 ]; then
    echo "ALARM: ${NAIVE_UNSCORED} recent eval row(s) carry no seasonal-naive score — the floor is no longer being computed (check the parquet and t0_utc)."
    NAIVE_MARKER="${NAIVE_MARKER} [ALARM: naive unscored ${NAIVE_UNSCORED}]"
fi
# A thin row is neither a fault nor a result -- it is an absence of evidence.
# One is noise; a RUN of them is the >=21 verdict trigger quietly ceasing to
# advance, which would otherwise surface only when someone opened the log by
# hand. So: always logged, and marked in the commit subject once sustained, at
# the same >=3-of-10 threshold the unscored alarm uses. NOTE and not ALARM --
# nothing failed, and heartbeat_check.sh must not mail a failure for it.
if [ "${NAIVE_DEGENERATE:-0}" -gt 0 ]; then
    echo "NOTE: ${NAIVE_DEGENERATE} recent eval row(s) scored on <${MIN_NAIVE_HOURS} paired hours — excluded from the floor count (see augur#29)."
fi
if [ "${NAIVE_DEGENERATE:-0}" -ge 3 ]; then
    NAIVE_MARKER="${NAIVE_MARKER} [NOTE: naive thin ${NAIVE_DEGENERATE}]"
fi
# The augur#29 verdict trigger, made mechanical. /curate reads this line rather
# than re-counting the log by eye, where a 1-hour row is indistinguishable from
# a 24-hour one.
echo "Seasonal-naive verdict trigger: ${NAIVE_ELIGIBLE:-0}/21 qualifying rows (>=${MIN_NAIVE_HOURS} paired hours)."

# t0-advance guard (2026-08-28). update_shadow.py records how many calendar
# days t0 moved since the previous run; anything but 1 means the vintage
# stream broke. This is the UPSTREAM signal for the eval-stale alarm above:
# on 2026-08-23/27 a late EDH publish left the parquet stale, t0 repeated,
# the prediction set was overwritten, and the only symptom three days later
# pointed at evaluate_shadow.py rather than at the stale data. Only read it
# when the shadow update actually succeeded — otherwise shadow_state.json
# still holds the previous run's values and would re-fire a stale alarm.
T0_MARKER=""
if [ "${SHADOW_UPDATE_RC:-1}" -eq 0 ]; then
    T0_ADVANCE_INFO=$(python3 -c "
import json
try:
    with open('$AUGUR_DIR/ml/models/shadow/shadow_state.json') as f:
        st = json.load(f)
    adv = st.get('t0_advance_days')
    held = st.get('t0_held_back_hours') or 0
    feeds = ','.join(st.get('t0_short_feeds') or []) or '-'
    print('none' if adv is None else adv, (st.get('last_t0') or '')[:10], held, feeds)
except Exception:
    print('none', '', 0, '-')
" 2>/dev/null || echo "none  0 -")
    T0_ADVANCE=$(echo "$T0_ADVANCE_INFO" | cut -d' ' -f1)
    T0_DATE=$(echo "$T0_ADVANCE_INFO" | cut -d' ' -f2)
    T0_HELD_BACK=$(echo "$T0_ADVANCE_INFO" | cut -d' ' -f3)
    T0_SHORT_FEEDS=$(echo "$T0_ADVANCE_INFO" | cut -d' ' -f4)
    case "$T0_ADVANCE" in
        none|1) : ;;  # first run after a state reset, or a healthy one-day step
        0)
            echo "ALARM: t0 did not advance (still ${T0_DATE}) — stale parquet; this run overwrote yesterday's vintage and produced nothing evaluable."
            T0_MARKER=" [ALARM: t0 stale ${T0_DATE}]"
            ;;
        -*)
            echo "ALARM: t0 moved backwards to ${T0_DATE} — parquet lost realised prices; check consolidate.py."
            T0_MARKER=" [ALARM: t0 backwards ${T0_DATE}]"
            ;;
        *)
            echo "ALARM: t0 jumped ${T0_ADVANCE}d to ${T0_DATE} — $((T0_ADVANCE - 1)) vintage(s) skipped and permanently unevaluable."
            T0_MARKER=" [ALARM: t0 jumped ${T0_ADVANCE}d]"
            ;;
    esac

    # Hold-back is a SEPARATE condition from advance, and can coexist with a
    # healthy +1 step. t0 is held back when a feature column's coverage ends
    # before the price column's (2026-08-31: EDH's load feed halved 48h->24h
    # while price stayed 48h). The run then succeeds with `shadow rc=0` while
    # producing a SHORTER, degraded forecast anchored in the past. Without a
    # marker that is invisible — the same soft-failure-with-no-reader shape
    # that hid the 2026-08-30 outage for a day, repeated inside its own fix.
    # Self-clears the moment upstream restores the horizon.
    if [ -n "$T0_HELD_BACK" ] && [ "$T0_HELD_BACK" != "0" ] && [ "$T0_HELD_BACK" != "0.0" ]; then
        echo "ALARM: t0 held back ${T0_HELD_BACK}h — short upstream feeds: ${T0_SHORT_FEEDS}. Forecast horizon is reduced by that much."
        T0_MARKER="${T0_MARKER} [ALARM: t0 held back ${T0_HELD_BACK}h — ${T0_SHORT_FEEDS} short]"
    fi
fi

# Commit and push
echo "Committing and pushing..."
cd $AUGUR_DIR

# Shadow artifacts (best-effort: only add if they exist)
[ -f ml/models/shadow/shadow_state.json ] && git add ml/models/shadow/shadow_state.json
[ -f ml/models/shadow/surcharge.json ] && git add ml/models/shadow/surcharge.json
[ -f static/data/augur_forecast_shadow.json ] && git add static/data/augur_forecast_shadow.json
[ -f static/data/augur_forecast_profile.json ] && git add static/data/augur_forecast_profile.json
[ -f ml/shadow/eval_log.jsonl ] && git add ml/shadow/eval_log.jsonl
[ -f ml/shadow/regret_log.jsonl ] && git add ml/shadow/regret_log.jsonl

# FM shadow artifacts (EXP-021a Stage 3). The forecast needs its .gitignore
# negation: `git add` on an ignored path fails, and under set -e that would
# lose the production commit.
[ -f static/data/augur_forecast_fm.json ] && git add static/data/augur_forecast_fm.json
[ -f ml/models/shadow/fm_state.json ] && git add ml/models/shadow/fm_state.json
[ -f ml/shadow/fm_regret_log.jsonl ] && git add ml/shadow/fm_regret_log.jsonl
# EXP-047 Stage 2 archive. This repo is public: only these patterns, because
# inputs and realised prices may leave this host encrypted only (ADR-011).
for C2_FILE in ml/shadow/exp047_live/*Z.parquet ml/shadow/exp047_live/*.enc \
               ml/shadow/exp047_live/realised_hours.csv; do
    [ -f "$C2_FILE" ] && git add "$C2_FILE"
done

for C3_FILE in ml/shadow/exp051_live/*Z.parquet; do
    [ -f "$C3_FILE" ] && git add "$C3_FILE"
done

for WM_FILE in ml/shadow/exp054_live/*Z.parquet ml/shadow/exp054_live/*.enc; do
    [ -f "$WM_FILE" ] && git add "$WM_FILE"
done

for C3_WM_FILE in ml/shadow/exp056_live/*Z.parquet; do
    [ -f "$C3_WM_FILE" ] && git add "$C3_WM_FILE"
done

for LEAR_FILE in ml/shadow/exp050_live/*Z.parquet; do
    [ -f "$LEAR_FILE" ] && git add "$LEAR_FILE"
done

# Compose status string from per-step return codes — replaces the
# hardcoded status message that hid the May 1-7 silent failures. "skip" indicates the step was gated off by an earlier failure.
SHADOW_STATUS="shadow rc=${SHADOW_UPDATE_RC:-skip}/eval rc=${SHADOW_EVAL_RC:-skip}"
STALE_MARKER=""
[ "$SHADOW_WAS_STALE" = "1" ] && STALE_MARKER=" [recovered after stale state ${SHADOW_PRE_AGE_H}h]"
DEP_MARKER=""
[ "$DEP_PROBE_OK" = "0" ] && DEP_MARKER=" [ALARM: dep probe failed — shadow skipped]"
REGRET_MARKER=""
[ "${REGRET_RC:-0}" -ne 0 ] && REGRET_MARKER=" [ALARM: regret pass failed rc=${REGRET_RC}]"
PROFILE_MARKER=""
[ "${PROFILE_RC:-0}" -ne 0 ] && PROFILE_MARKER=" [ALARM: profile forecast failed rc=${PROFILE_RC}]"
# rc=0 with holes: update_profile writes as long as it fills 24 of 72 hours, so
# a short dashboard forecast needs its own ALARM (review 2026-11-07).
if [ "${PROFILE_RC:-1}" -eq 0 ]; then
    PROFILE_HOURS=$(python3 -c "
import json
try:
    with open('$AUGUR_DIR/static/data/augur_forecast_profile.json') as f:
        print(int(json.load(f)['metadata']['n_hours']))
except Exception:
    print(-1)
" 2>/dev/null || echo -1)
    [ "${PROFILE_HOURS:--1}" -lt 72 ] && PROFILE_MARKER=" [ALARM: profile forecast ${PROFILE_HOURS}h of 72]"
fi
# A step that never ran leaves PROFILE_RC unset, which reads as OK above. On
# 2026-11-07 the step was skipped that way (see the re-exec block). Assert on
# the artifact instead: after a good shadow run, the profile must share its t0.
if [ "${SHADOW_UPDATE_RC:-1}" -eq 0 ] && [ -z "$PROFILE_MARKER" ]; then
    PROFILE_T0_MATCH=$(python3 -c "
import json
try:
    t = [json.load(open('$AUGUR_DIR/static/data/' + n))['metadata']['t0']
         for n in ('augur_forecast_profile.json', 'augur_forecast_shadow.json')]
    print(1 if t[0] == t[1] else 0)
except Exception:
    print(0)
" 2>/dev/null || echo 0)
    [ "$PROFILE_T0_MATCH" = "1" ] || PROFILE_MARKER=" [ALARM: profile forecast t0 behind shadow]"
fi
# Chronos-Bolt drives the dashboard (ADR-010). `exit N`, not `rc=N`: on a
# failure the page falls back to the profile rule, and heartbeat_check.sh has
# its own sentence for that.
FM_MARKER=""
[ "${FM_UPDATE_RC:-0}" -ne 0 ] && FM_MARKER=" [ALARM: FM shadow failed exit ${FM_UPDATE_RC}]"
# A step that never ran leaves FM_UPDATE_RC unset, which reads as OK above. As
# for the profile: after a good shadow run, the FM file must share its t0.
if [ "${SHADOW_UPDATE_RC:-1}" -eq 0 ] && [ -z "$FM_MARKER" ]; then
    FM_T0_MATCH=$(python3 -c "
import json
try:
    t = [json.load(open('$AUGUR_DIR/static/data/' + n))['metadata']['t0']
         for n in ('augur_forecast_fm.json', 'augur_forecast_shadow.json')]
    print(1 if t[0] == t[1] else 0)
except Exception:
    print(0)
" 2>/dev/null || echo 0)
    [ "$FM_T0_MATCH" = "1" ] || FM_MARKER=" [ALARM: FM forecast t0 behind shadow]"
fi
[ "${FM_REGRET_RC:-0}" -ne 0 ] && FM_MARKER="${FM_MARKER} [ALARM: FM regret failed exit ${FM_REGRET_RC}]"
# EXP-047 Stage 2. A skipped step is an alarm too: C2_RC unset after a good
# shadow run.
C2_MARKER=""
if [ "${SHADOW_UPDATE_RC:-1}" -eq 0 ]; then
    case "${C2_RC:-skipped}" in
        0) : ;;
        3) C2_MARKER=" [ALARM: Chronos-2 weather incomplete]" ;;
        4) C2_MARKER=" [ALARM: Chronos-2 input warning]" ;;
        *) C2_MARKER=" [ALARM: Chronos-2 arms failed exit ${C2_RC:-skipped}]" ;;
    esac
fi
# EXP-051. Silent when the Chronos-2 step archived nothing: that has its own alarm.
C3_MARKER=""
case "${C2_RC:-skipped}" in
    0|3|4) [ "${C3_RC:-skipped}" = "0" ] || C3_MARKER=" [ALARM: Chronos-3 arm failed exit ${C3_RC:-skipped}]" ;;
esac
# EXP-054. Silent when the Chronos-2 step archived nothing, as above.
WM_MARKER=""
case "${C2_RC:-skipped}" in
    0|3|4)
        case "${WM_RC:-skipped}" in
            0) : ;;
            3) WM_MARKER=" [ALARM: regional weather incomplete]" ;;
            4) WM_MARKER=" [ALARM: regional input warning]" ;;
            *) WM_MARKER=" [ALARM: regional arm failed exit ${WM_RC:-skipped}]" ;;
        esac ;;
esac
# EXP-056. Silent when the regional step archived nothing: that has its own alarm.
C3_WM_MARKER=""
case "${WM_RC:-skipped}" in
    0|3|4) [ "${C3_WM_RC:-skipped}" = "0" ] || C3_WM_MARKER=" [ALARM: combined arm failed exit ${C3_WM_RC:-skipped}]" ;;
esac
# EXP-050. A skipped step is an alarm too, after a good shadow run.
LEAR_MARKER=""
if [ "${SHADOW_UPDATE_RC:-1}" -eq 0 ]; then
    case "${LEAR_RC:-skipped}" in
        0) : ;;
        3) LEAR_MARKER=" [ALARM: LEAR forecast incomplete]" ;;
        *) LEAR_MARKER=" [ALARM: LEAR arms failed exit ${LEAR_RC:-skipped}]" ;;
    esac
fi
SMOKE_MARKER=""
[ "${SMOKE_OK:-1}" = "0" ] && SMOKE_MARKER=" [ALARM: smoke tests failed]"

# Verdict from scripts/wait_for_edh.sh (ExecStartPre). It rides the commit
# subject like every other alarm here, because that is the only channel the
# heartbeat reads. Consumed and CLEARED: a verdict left over from a previous
# run must never leak into a later manual invocation that skipped the gate.
EDH_MARKER=""
EDH_VERDICT_FILE="${EDH_GATE_VERDICT:-$AUGUR_DIR/logs/.edh_gate_verdict}"
if [ -f "$EDH_VERDICT_FILE" ]; then
    EDH_MARKER=$(cat "$EDH_VERDICT_FILE" 2>/dev/null || true)
    : > "$EDH_VERDICT_FILE" 2>/dev/null || true
    [ -n "$EDH_MARKER" ] && echo "EDH gate verdict:${EDH_MARKER}"
fi

# Always commit, empty if need be: the subject is the only channel the heartbeat
# reads, and a run where every step failed stages nothing. Until 2026-12-12
# ARF's nightly pickle guaranteed a staged change; without it, "nothing to
# commit" would drop that night's alarms with the commit (review 2026-12-12).
if git diff --cached --quiet; then
    echo "No artifact changes; committing the run's status anyway"
fi
git commit --allow-empty -m "Daily update $(date -u '+%Y-%m-%d') — ${SHADOW_STATUS}${STALE_MARKER}${DEP_MARKER}${SMOKE_MARKER}${REGRET_MARKER}${PROFILE_MARKER}${FM_MARKER}${C2_MARKER}${C3_MARKER}${WM_MARKER}${C3_WM_MARKER}${LEAR_MARKER}${SURCHARGE_MARKER}${EVAL_STALE_MARKER}${NAIVE_MARKER}${T0_MARKER}${EDH_MARKER}"
git push

echo "Done!"
