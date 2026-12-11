# Model-class findings — standing conclusions

Moved out of `memory/MEMORY.md` on 2026-09-11 when the index passed its 50k ceiling. This is the judgement layer for model work: read it before proposing any, alongside the *Decision state* section of `docs/experiment-results.md` (generated from the registry, so it cannot drift).

⚠️ **Read this correction first — it re-scales every number below.** EXP-036 (2026-09-11) replaced the single-day carry these conclusions are measured against with an honest profile floor, and the carry turned out to be **15.8% too weak**. Consequences:

- **The foundation model's headline halves.** Chronos-bolt-base is **+24.8%** over the carry but **+10.7%** over the profile floor — **57%** of the margin was ordinary profile smoothing that a seven-line baseline also has. Anywhere below says −20.3% or +25.0%, quote this beside it. The *direction* is unchanged: Chronos still clears every arm in every month, on MAE and on cost regret.
- **The incumbent is further under water than stated.** LightGBM `full` goes from +5.1% over the carry to **−12.4%** below the profile floor, and from 2 of 9 months below to **7 of 9**.
- **A scalar floor is the wrong shape.** The profile's advantage is horizon-dependent (+7.1% at 1–24h, +19.8% at 49–72h). Successor criteria are per horizon group.
- **The product lens is harsher, not kinder** (EXP-037): the incumbent ranks cheap hours *worse* than the carry — regret 7.99 vs 5.01 EUR/MWh, worse in 6 of 9 months. Mechanism is **amplitude collapse**: beyond 24h it forecasts ~⅓ of the true diurnal spread, which improves MAE and destroys ranking. The training objective is buying MAE by destroying the product value.

## Standing conclusions after EXP-021..031 (as written 2026-08-30)

**Settled, do not re-litigate** (each closed by a test that could have refuted it; ADR-007 forbids re-running a refuted position with a looser Method — a new bet needs a new Position and a mechanism explaining why the earlier test could not have seen the effect):
- **Feature engineering is closed for LightGBM at 56 days.** Adding exogenous columns buys nothing (EXP-018/020); adding *level* columns actively costs — confirmed four independent ways: internal rolling mean (EXP-019), exogenous gas (EXP-020), residual-regression level columns (EXP-029), and matched-count derived columns (EXP-024).
- **The FM's context advantage is not recoverable inside LightGBM.** Widening the 14-number feature row fails (EXP-024, +2.5% worse). The bottleneck is model class, not feature-row width.
- **Do not fine-tune Chronos on this asset.** Both skill and calibration degrade (EXP-027: MAE +19%, coverage 0.825→0.394). Only ~3.6k pre-cutoff points exist. Zero-shot is the deployment mode. *Caveat: naive recipe, no early stopping — a careful recipe was never tried.*
- **Model size is not a constraint, and neither is latency.** tiny retains 93.5% (EXP-026); base runs a 72h forecast in 0.52s on 4 threads (EXP-030). Deployment cost is the torch dependency, not compute.

**Live decisions**: `docs/hypothesis-log.md`. Parked: Chronos-2 covariates (EXP-028: +8.3% QS but fails the coverage gate, and contamination is not excluded, which only EXP-028a can settle; EXP-028a reopens if the FM passes the product criterion) and the 112-day window (EXP-023; EXP-032 failed to reproduce it). The FM passed its ladder against LightGBM (EXP-042, EXP-039); against the profile rule it did not win the dashboard at 14 vintages (EXP-041); re-read at 28.

**Numbers not to requote:** the FM's calibration edge is **0.811 vs lean+CQR 0.788**, *not* vs the pre-conformal 0.611 (EXP-025). And EXP-021's stated mechanism (level drift) was **wrong** — it is a pretrained distributional prior plus a feature-row information bottleneck (EXP-022).

- **Publishability backlog** (augur#38 since 2026-11-08; the entry is archived in `docs/archive/hypothesis-log-resolved.md`, review-by 2026-12-31): ADR-006 + the M4 → EXP-014 arc is publishable with ~2-3 weeks of empirical follow-up (naive baseline, PIT, multi-window robustness, canonical CRPS at 9-19 quantiles, canonical twCRPS integral). Or ~3-4 days of polish for a blog post.
- **Deferred ML features**: **#3 (gas/carbon) is CLOSED 2026-08-29** — EXP-020 tested TTF gas and it *degrades* (+3.2% QS, DM p=0.991). #2 (NED production), #4 (cross-border flows) and #22 (HDD/CDD) stay open but are further demoted: EXP-020 also found residual load inert (p=0.648 / p=0.899 on two windows) and plain `load_forecast` inert (p=0.851). The parsers are no longer banked on a branch — `wind_gen_forecast_mw`, `solar_gen_forecast_mw`, `gas_ttf_eur_mwh` and `is_holiday_nl` landed on `main` in `ml/data/consolidate.py` and are in the parquet, just not in `FEATURE_COLUMNS`. Revisit only if the window length or model class changes (augur#15).
