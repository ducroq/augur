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

**Weather does help a model that can read it (EXP-047, 2026-12-27).** Chronos-2 with wind, sun and temperature as known the evening before has 24% lower MAE than Chronos-Bolt over three days (38.9 against 51.2, 83 vintages), most on day 3. Weather alone gives all of it; the calendar adds nothing measurable, but the window had no holidays. This was offline: the live read is Stage 2. The feature conclusions above hold for LightGBM only.

**Weather from the whole region helps more (EXP-052 and EXP-053, 2026-12-30).** Eight regional means plus market data lower Chronos-2's MAE by a further 12%, confirmed offline on 128 untouched spring nights. Gas and system data (plant output, flows, imbalance) add nothing measurable. Price spikes stay about 100 EUR/MWh too low.

**The newer model adds to that (EXP-055, 2026-12-31).** Chronos-3-small with the same regional inputs has 5% lower MAE than Chronos-2 on 208 nights from January to August, offline. In the expensive autumn the gain is 1% and not significant, and spikes are no better.

**Plant outages add nothing (EXP-057, 2027-01-01).** Capacity out of service in NL, BE and DE_LU, as known the evening before, leaves Chronos-3's MAE the same on 314 nights and makes Chronos-2's 1.4% higher. Above 300 EUR/MWh it makes no difference either.

**Live decisions**: `docs/hypothesis-log.md`, Open. Parked: the 112-day window (EXP-023; EXP-032 failed to reproduce it). Chronos-Bolt beat LightGBM (EXP-042) and drives the dashboard on price error (ADR-010); on cheap-hour ranking it can't be told apart from the profile rule at 28 vintages.

**Numbers not to requote:** the FM's calibration edge is **0.811 vs lean+CQR 0.788**, *not* vs the pre-conformal 0.611 (EXP-025). And EXP-021's stated mechanism (level drift) was **wrong** — it is a pretrained distributional prior plus a feature-row information bottleneck (EXP-022).

- **Paper**: `docs/paper-direction.md`.
- **Other features for LightGBM** (gas, NED production, cross-border flows, degree days): closed or demoted by EXP-018 and EXP-020. The parsed columns are in the parquet, not in `FEATURE_COLUMNS` (augur#15).
