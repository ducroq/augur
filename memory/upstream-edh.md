# Upstream: energyDataHub

<!-- Load when: an EDH publish is late/short/missing, a feed changes shape or span,
     or you are about to cite an energydatahub issue number. -->

**Since 2026-12-11 EDH collects on sadalsuud, not in GitHub Actions.** `edh-collect.timer` opens each slot at 19:30 Dutch time, retries hourly to 04:30, then 08:30, 12:30 and 16:30, and commits `Update energy data` to energydatahub `main`. Augur pulls that commit as before. Runbook: energydatahub `scripts/systemd/README.md`. GitHub's schedule is off; no hybrid and no automatic GitHub fallback (engineer). Text from before the move: `memory/archive/upstream-edh-2026-12-11.md`.

## A publish is late, short or missing

1. `ssh sadalsuud 'cat ~/.local/state/edh-collector/last_status; systemctl list-timers edh-collect.timer; journalctl -u edh-collect -n 20 --no-pager'`. **Never paste `collect.log`**: it holds API keys.
2. ENTSO-E short: held until after 04:00 Dutch time, then published with an alarm. First ask whether ENTSO-E has the day at all: `curl "https://api.energy-charts.info/price?bzn=NL&start=D&end=D"` answers 404 when it does not (2026-12-19). Then nothing is broken on either side; Augur fills the day from `elspot`, or from the Austrian `epex` if the slot has no `elspot` for it (#34).
3. Drift gate blocked the slot: no retry until `~/.local/state/edh-collector/blocked` is deleted.

## Who detects what

| Case | Detected by |
|---|---|
| Collection failed | the collector's mail (muted 12h per distinct failure) |
| Last evening's slot missing or short, also when sadalsuud is down | `edh-watch.timer` on situla, 06:15; the only off-host check. **A crash after the evening publish stays unseen** |
| No fresh vintage reached Augur | `t0` hold-back and the heartbeat: the primary alarm |
| A feed's span got shorter | only `t0` hold-back |

<!-- verify: grep -q "t0_short_feeds" ml/shadow/update_shadow.py && grep -q "t0 held back" scripts/daily_update.sh && echo "hold-back alarm still the only span detector on this side" || exit 1 -->

**The gate's `publish-failure` probe was retired 2026-12-13 (augur#49)**: a failed collection on sadalsuud opens no GitHub issue, so `upstream_publish_failed` in `wait_for_edh.sh` could fire only on a manual GitHub run.

## Standing cautions

- **Don't gate on `_span_shortfalls.json`** (EDH #53: reporting only).
- **Never judge a feed's freshness by file mtime**: a graced feed is absent from the publish, so yesterday's file stays.
- `data/data_quality_report.json` has no published-schema contract (EDH #73); the gate reads it from git.
- EDH's Pages site is stale since the move; read raw GitHub.

## Issue numbers (state: `gh issue view N -R ducroq/energydatahub`)

#47 member-drift guard · #50 skipped publishes · #51 load-forecast horizon (closed) · #67 off-host watcher · #71 `air_quality_buurt` (Augur doesn't read it) · #73 report not published · #102 span shortfall. The "time-boxed drift block" has no number, because it doesn't exist.

Incidents: `memory/archive/upstream-edh-incidents-2026-11-07.md`.
