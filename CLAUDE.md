# Augur

Energy price forecasting platform for the Netherlands. Combines data from 18+ APIs (via energyDataHub), ML-based week-ahead price predictions, and an interactive dashboard for smart consumption (heat pumps, EV charging, industrial thermal).

- **Stack**: Python 3.14 (ML pipeline), Hugo + Plotly.js (dashboard). **The dashboard shows Chronos-Bolt**, with the day-type profile rule as fallback (ADR-010, 2026-12-27); LightGBM-Quantile + CQR (ADR-006) keeps running as a shadow. River ARF left the nightly job on 2026-12-12 (augur#32); the Model tab it fed is hidden.
- **Status**: Production. Dashboard live at https://energy.jeroenveen.nl; ML pipeline runs daily on sadalsuud.
- **Repo**: github.com/ducroq/augur
- **agent-ready-projects**: v1.57.0

> Thinned 2026-10-16 from 38k chars. The per-path narrative it carried is in `docs/archive/CLAUDE-2026-10-16.md`. **Keep this file to pointers.** Status and findings live in `memory/MEMORY.md`; reasoning lives in the docs it points to.

## Before You Start

| When | Read |
|------|------|
| **Starting a session — orient first** | `memory/MEMORY.md`. It opens with the **ON "CONTINUE"** queue. Not auto-loaded; read it before reconstructing state from anything deeper. |
| **Stuck or debugging something weird** | `memory/gotcha-log.md` (Promoted patterns + open entries; resolved ones in `memory/archive/`); log a fix when found. EDH publish late, short or missing → `memory/upstream-edh.md`. Already done? → `memory/archive/session-archive.md`. |
| **Anything touching experiments or model work** | `docs/experiment-results.md` **Decision state**: closed / live / standing evidence, generated from the registry by `scripts/render_results.py` (never hand-edit; per-experiment detail is in `experiment-results-detail.md`, grep by id). Then `memory/model-class-findings.md`, which **opens with the EXP-036 correction that rescales every effect size here**. Log or cite → `experiments/registry.jsonl` (schema in `experiments/README.md`). Next experiment → `docs/experiment-backlog.md`. |
| **⚠️ Before quoting any effect size** | augur#29: production `p50` doesn't reliably beat a seasonal-naive floor, and against EXP-036's profile floor it sits at **−12.4%** offline (verdict confirmed 2026-11-06). Every other metric here is *relative*. |
| **ML features, training, forecast logic** | `ml/shadow/` (production). ARF code was deleted 2026-12-13 (last at `79d9ace`); its history → `docs/river-arf-retrospective.md`, `memory/archive/ml-decisions.md`. Any pipeline/model change → a dated entry in `docs/model-progress-log.md`. |
| **Dashboard or chart rendering** | `static/js/modules/` (ES6). Time axis: ADR-008. |
| **Parsing or changing EDH data** | `memory/data-formats.md` (schema v2.2 envelope, units, timezones) |
| **Reading or changing an output** (forecast files, score logs, the Chronos archive) | `docs/output-formats.md`. A new field needs a line there; a changed archive format also raises `SCHEMA_VERSION` in `ml/shadow/update_c2.py` |
| **Deployment, build pipeline, alarms** | `docs/RUNBOOK.md`: Netlify build, `--force`, every `[ALARM:]`/`[NOTE:]` marker symptom by symptom |
| **Making or parking a decision** | ADRs → `docs/decisions/`. Provisional positions → `docs/hypothesis-log.md` (`## Open` starts with a dated trigger table; resolved entries in `docs/archive/hypothesis-log-resolved.md`). Citations → `docs/literature.md`. |
| **Session rhythm** | Before committing structural changes: `/review-changes` (tiers, guarantees and lenses in `.claude/review-profile.md`; `/code-review` is an optional extra pass for code bugs), then `python -m pytest tests/`. If `experiments/`, `docs/experiment-backlog.md` (or its archives `docs/archive/experiment-backlog-{run,parked}.md`), `docs/hypothesis-log.md` or `docs/experiment-results.md` changed, also run `scripts/audit_registry.py` and `scripts/render_results.py --check` (both exit non-zero on drift). Ending a session: `/curate`. Monthly: `/audit-context`, then `/update-drift`. |

## Hard Constraints

- Never commit encryption keys or secrets — keys are base64-encoded env vars (`ENCRYPTION_KEY_B64`, `HMAC_KEY_B64`)
- Never rebase or amend a commit pinned in `PRECOMMIT_REV_BY_ID` or `HYPOTHESIS_PINS` (`scripts/audit_registry.py`): checks 5 and 6 fail on an unreachable pin. Integrate the nightly commit by merge, not rebase, while a pin is unpushed
- Never use hardcoded +2h timezone offset — use `Intl.DateTimeFormat` with `timeZone: 'Europe/Amsterdam'`
- Never claim tests pass without running them. Never claim a file exists without reading it.
- Always verify HMAC before decryption — data integrity is non-negotiable
- ML models must use temporal train/val/test splits, never random — time series data leaks across random splits
- The `--force` flag in `decrypt_data_cached.py` must remain in the Netlify build command — without it, webhook-triggered builds reuse stale cached data

## Decision Framework

Before completing a task, self-assess:
- **PASS**: Tests pass, constraints respected, code matches project patterns
- **REVIEW**: Touches encryption, build pipeline, data schemas, or ML model architecture — flag for human review
- **FAIL**: Tests fail, constraints violated, or approach contradicts an ADR — stop and discuss

## Architecture

```
energyDataHub (separate repo, 18+ API collectors), on sadalsuud since 2026-12-11
    │ edh-collect.timer 19:30 Dutch time, retries all night; encrypted JSON → its GitHub main
    ▼
sadalsuud — augur-daily.timer 05:00 Dutch time, ExecStartPre=scripts/wait_for_edh.sh
    │   gate: content contract (newer than last consumed + entsoe ≥ p75 size) and
    │   clause (c): the report arrived WHILE waiting (augur#34). Deadline 05:00 UTC,
    │   never fail-closed.
    ├── python -m ml.data.consolidate     → training parquet
    ├── python -m ml.shadow.surcharge     → consumer surcharge cache (NON-FATAL; augur#32)
    ├── python -m ml.shadow.update_shadow → LightGBM: 56-day retrain, 72h predict, CQR (shadow; sets t0)
    ├── python -m ml.shadow.update_profile → day-type profile rule on that t0 → dashboard fallback (ADR-009)
    ├── python -m ml.shadow.evaluate_shadow → eval row (h1–24 only): vs seasonal-naive + profile floor
    ├── python -m ml.shadow.regret          → cheap-hour regret per 24h block, all 72h
    ├── python -m ml.shadow.update_fm       → Chronos-Bolt on that t0 → dashboard (ADR-010; NON-FATAL: the page falls back to the rule), own regret log
    ├── python -m ml.shadow.update_c2       → Chronos-2 arms, archive only (EXP-047 Stage 2; NON-FATAL)
    └── git push augur                    → Netlify rebuild
        Every alarm rides in the COMMIT SUBJECT: [ALARM: …] = fault, [NOTE: …] = result.
        Alerting: OnFailure= (unit dies) + augur-heartbeat.timer 06:00 UTC (no commit >20h,
        timer off, unpushed, ALARM/rc marker). It can't see sadalsuud itself being down;
        situla's edh-watch.timer (06:15) does, but only if EDH's evening slot failed too.
    ▼
Netlify build: decrypt_data_cached.py --force → hugo --minify → CDN
    ▼
Browser: 4 tabs (Prices, Weather, Grid, Market; Model hidden since 2026-12-12);
augur_forecast_fm.json, else augur_forecast_profile.json (prices); live Energy Zero every 10 min.
```

**Dashboard forecast** (ADR-010): Chronos-Bolt `p50` + CQR band, from 56 days of prices only; `static/js/modules/forecast-source.js` picks it when complete and as recent as the rule's file. **Fallback** (ADR-009): mean of the same hour over the last 5 matching day types, bands = P10/P90 of its own last-28-day errors per block.
**LightGBM (shadow)**: 9 LGBMRegressor (3 horizon groups × p10/p50/p90), 24 features, split-conformal bands targeting P80. `t0` comes from `latest_feasible_t0` (the last complete feature row), anchored lag-0 since 2026-09-13. Consumer price = wholesale × VAT + the cached surcharge (`ml/shadow/surcharge.py`, its own nightly step).

## Key Paths

Nightly steps, their order and what they write: Architecture above and `scripts/daily_update.sh`. Each module's and script's docstring states its contract.

| Path | What it is |
|------|-----------|
| `ml/data/consolidate.py` → `ml/data/training_history.parquet` | EDH history → training parquet (gitignored, rebuilt nightly on sadalsuud). Price sources rank `epex` (Austrian) < `elspot` < `entsoe`; check with `scripts/price_source_check.py` |
| `ml/shadow/update_shadow.py` | LightGBM retrain + predict + CQR + consumer fields; t0 selection and hold-back alarm state. Helpers: `lightgbm_quantile.py`, `features_pandas.py`, `conformal.py`, `metrics.py` |
| `ml/shadow/update_profile.py` → `static/data/augur_forecast_profile.json` | The dashboard's fallback forecast (ADR-009), on production's `t0` |
| `ml/shadow/update_fm.py` → `ml/models/shadow/fm_state.json`, `static/data/augur_forecast_fm.json` | Chronos-Bolt: the dashboard's forecast (ADR-010). Regret in `ml/shadow/fm_regret_log.jsonl` |
| `ml/shadow/update_c2.py` → `ml/shadow/exp047_live/` | Chronos-2 with and without weather, write-once per `t0`: readable forecasts, **encrypted** inputs and actual prices (public repo, ADR-011). Never edit or delete these: they are the EXP-047 record |
| `ml/shadow/regret.py` → `regret_log.jsonl`; `evaluate_shadow.py` → `eval_log.jsonl` | Cheap-hour regret; daily eval rows. A missing `naive_*` (from 2026-09-06) or `naive_profile_*` (from 2026-09-11) field means age, not failure; `incomplete` regret rows can never fill |
| `ml/models/shadow/shadow_state.json` | `calibration_history` (30-day cap, `MAX_HISTORY_DAYS`), CQR stats, t0 hold-back. Count vintages with `scripts/vintage_counts.py` |
| `ml/shadow/secure_pickle.py` | HMAC sidecar; verify before load |
| `ml/models/state.json`, `ml/forecasts/` | ARF artifacts, frozen (code last at `79d9ace`); archives only on sadalsuud |
| `static/js/dashboard.js`, `static/js/modules/` | Dashboard entry (swap point: `modules/forecast-source.js`) and modules |
| `decrypt_data_cached.py`, `utils/secure_data_handler.py` | Decryption with `--force` (ADR-003); AES-CBC-256 + HMAC-SHA256 |
| `scripts/daily_update.sh`, `scripts/wait_for_edh.sh` | The sadalsuud job with every commit-subject marker; the readiness gate. **Read the gate's header before changing any clause** |
| `scripts/check_gate_lag.sh` | The only detector for gate lag (augur#34); run over ssh with `bash -s` |
| `scripts/heartbeat_check.sh`, `alert_failure.sh`, `notify_email.py`, `daily_slot_done.sh`, `scripts/systemd/` | Alerting, the boot catch-up guard (augur#39) and the canonical units (install/rollback in its README) |
| `scripts/read_surface.sh` | Size of the live docs against the 100k-char ceiling; exits 1 over it |
| `experiments/registry.jsonl`, `scripts/audit_registry.py`, `scripts/render_results.py` | Experiment record, its auditor, the generated digest. Move backlog sections only with `scripts/move_backlog_section.py` |
| `scripts/exp0NN_*.py`, `ml/shadow/expNNN_*/summary.json` | One runner per experiment (its docstring states pre-commitment and host) and its committed record. Gitignored dumps beside them are **links into `/home/jeroen/lab/augur/shadow/`**, not byte-reproducible: treat them as data |
| `scripts/link_lab.sh` | Recreates those links after `git clean -xfd` or in a new worktree. New dumps: move them into the lab tree at the same relative path, then rerun |
| `docs/decisions/` | ADR-001..011 (no 005 on main; ADR-001 superseded by 008; ADR-004 by 006; ADR-006's forecaster by 009, 009's by 010) |

## Compute

- **situla** (this box): dev, CPU sweeps. **sadalsuud**: production job. **b650-gpu**: the GPU arm, a third-party machine (Arian's). Veen data there is a working copy only: pull results to `~/lab/augur`, then delete once a restic snapshot holds them. Setup trap and recipe are in the auto-memory note `gpu-tailscale-hosts`.

## How to Work Here

```bash
# Install dependencies — reproducible venv from the pinned lockfile
scripts/bootstrap_venv.sh --dev     # creates ./.venv from requirements.lock; --dev adds pytest
source .venv/bin/activate
npm install

# Set encryption keys (bash; or use a .env file the daily job sources)
export ENCRYPTION_KEY_B64="your_key"
export HMAC_KEY_B64="your_key"

# Fetch and decrypt data
python decrypt_data_cached.py --force

# Run tests
python -m pytest tests/ -v

# Dev server
hugo server -D
# Visit http://localhost:1313

# Production build
hugo --minify

# After a git clean or in a new worktree: relink the experiment data
scripts/link_lab.sh
```
