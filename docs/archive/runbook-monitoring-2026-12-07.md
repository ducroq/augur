# RUNBOOK Monitoring: text cut on 2026-12-07

Verbatim from `docs/RUNBOOK.md` "Monitoring the daily job" before the thinning of 2026-12-07. The same facts live in `scripts/systemd/README.md`, `scripts/alert_failure.sh`, `scripts/notify_email.py` and the re-exec comment in `scripts/daily_update.sh`.

**Channel.** `scripts/notify_email.py`, stdlib only, reading `[email_credentials]` from FluxusSource's gitignored `secrets.ini` on sadalsuud. Missing creds degrade to a line in `logs/alerts.log` and still exit 0. `AUGUR_NOTIFY_SECRETS` overrides the path so a dev-box dry-run cannot send a real email.

**Checking it by hand**

```bash
ssh sadalsuud "systemctl show augur-daily.service -p OnFailure --value"   # augur-alert@augur-daily.service.service
ssh sadalsuud "systemctl list-timers augur-heartbeat.timer"
ssh sadalsuud "sudo systemctl start augur-heartbeat.service && tail -3 ~/local_dev/augur/logs/alerts.log"
ssh sadalsuud "sudo systemctl start augur-alert@augur-daily.service"      # end-to-end: sends ONE real email
```

`alert_failure.sh` holds a 3h burst guard, armed only after a **confirmed** send — a skipped or failed email must not silence the next real alert. So a second test fire within 3h logs `email skipped (burst guard)` rather than sending; that is correct, not a fault.

**The job re-execs itself after its own pull** (2026-11-08). bash reads a script by byte offset, so a pull that changed `daily_update.sh` mid-run once skipped the profile step silently. It now re-execs once on the pulled file (`AUGUR_DAILY_REEXEC`; the log shows `Re-executing on the pulled script (<sha>)...`). **Never change a byte above that block**: an old shell pulling the change must land exactly on it.

**Reading an alert.** The email leads with 40 lines of `logs/daily_update.log`, because that is where the error text is: `augur-daily.service` sets `StandardOutput/StandardError=append:`, which **overrides** systemd's journal capture, so `journalctl -u augur-daily.service` holds only lifecycle lines — start, exit code, timeout — and never script output.

