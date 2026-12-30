# Experiment Backlog

Designed-but-not-run experiments, each written as a **pre-commitment under ADR-007**: Position, Alternatives with falsification signals, Method with gates fixed *before* the data is seen, and cost.

**The rule: a Method is never edited after its data is seen.** If a Method needs changing before its run, that is a new dated entry or a dated addendum, never an edit. Pre-commitment is evidenced by the section's pin in `PRECOMMIT_REV_BY_ID` (`scripts/audit_registry.py`; check 5 verifies each pinned section by sha256), or by copying the entry verbatim into `docs/hypothesis-log.md` `## Open` before the run, adding only the run date. A batch run pinned this way gets a dated entry in `docs/archive/hypothesis-log-resolved.md` once its arc closes. An id is fixed when its entry is drafted (`docs/experiment-drafts.md` holds drafts until the engineer approves them); take the next id free in the registry, the backlog files and the drafts. Neighbours, the promotion rule and its 2026-08-30 amendment → `docs/archive/experiment-backlog-preamble-2026-12-12.md`.

**An entry lives in exactly one of three files**, and check 5 covers all three:

- here, while it is next;
- `docs/archive/experiment-backlog-parked.md`, while it is pre-committed but not next. Parking is a move, not a decision: the Method stays fixed and pinned. To pick one up, move its section back here unedited (with any addendum, in the same order);
- `docs/archive/experiment-backlog-run.md`, once it has a registry row, also while its live arm still runs. Read it there before touching that arm.

Every move is the whole section, bytes unchanged, made with `scripts/move_backlog_section.py`; never keep a copy in two files.

**Open entries:**

| Entry | Cost | Runs on | Status |
|---|---|---|---|
| EXP-034 fragility-conditioned bands | minutes | CPU | Parked file. Not run; parked 2026-10-28 with the LightGBM tuning |
| EXP-040 TabPFN-2/3 (with its 2026-10-29 addendum) | GPU min–h (unverified) | b650-gpu | Parked file. Not run; license and feasibility checks first |
| EXP-045 LightGBM ordering blended with the profile | minutes | CPU, situla | Parked file. Pinned, not run; it tests cheap-hour ranking, and the criterion is price error now |
| EXP-046 hourly wind and sun correction of the profile | minutes | CPU, situla | Parked file. As EXP-045 |
| EXP-047 Chronos-2 with weather and calendar | minutes to an hour, then nightly | CPU, situla; then sadalsuud | Run file. Pinned. Stage 1 read 2026-12-27, passes. Stage 2 runs nightly from 2026-12-29 (`ml/shadow/update_c2.py`); read once, at 90 vintages |
| EXP-050 LEAR, the published baseline (with its 2026-12-30 addendum) | 25 s a night on one core | situla; then sadalsuud | Run file. Pinned. Offline replay read 2026-12-30: Chronos-2 16% below LEAR. The nightly step is not built; it needs its own review and go |
| EXP-051 Chronos-3-small with the same inputs | CPU, unmeasured; then nightly | situla; then sadalsuud | Run file. Pinned. Offline replay read 2026-12-29: 4% below Chronos-2, inconclusive; the start rule passes. Runs nightly from 2026-12-30 (`ml/shadow/update_c3.py`); read once, at 90 vintages |
| EXP-052 factorial screening of weather, gas, market and system inputs | about 25 min or more, CPU | situla | Below. Approved by the engineer 2026-12-30 |
| EXP-053 its candidate on 128 spring nights | minutes, CPU | situla | Below. Approved by the engineer 2026-12-30; runs only if EXP-052 gives a candidate |

---

## EXP-052 — Which extra inputs lower Chronos-2's price error: a factorial screening of weather, gas, market and system data

**Drafted 2026-12-30, before any model was run on these inputs.** Offline, on nights that have been read before. It picks one candidate and proves nothing: EXP-053 tests that candidate on other nights. No live arm and no change to the dashboard under this entry.

**Why.** `C_all` (EXP-047) reads past prices, the calendar and three weather points: wind at Borssele, sun in Rotterdam, temperature in Arnhem. EDH holds much more. Chronos-2 can also read a series that is known only up to now, and no arm has used one yet.

**What is known before writing, so this is part-blind.**

1. On EXP-047's 83 scored vintages `C_all` has MAE 38.9 EUR/MWh. With every 24-hour block's mean corrected it would be 24.8, with every block's shape corrected 33.1. The price level is the larger part of the error.
2. Hours above 300 EUR/MWh are 11% of those hours and 29% of the error, with a bias of −87.
3. Over the nights of 2026 the gas price in our files ran from 27 to 104 EUR/MWh.
4. Gas, load and residual load did not help LightGBM (EXP-018, EXP-020), and gas made it worse. Seven extra inputs, load and wind and solar output among them, did help Chronos-2 on 77 summer vintages (EXP-028), but their values had been overwritten by later forecasts.
5. Coverage was counted without scoring (table under Data).

**Question.** Which of four groups of inputs lowers `C_all`'s error, and do they strengthen or weaken each other?

**Position (provisional).** Gas (G) and regional weather (W) each lower the MAE by at least 1%. Market (M) and system (S) add less, because recent prices already contain most of what they say.

### Design

A full two-level factorial design: four factors, each off or on, in all 2⁴ = 16 combinations.

| Factor | On means these series are added | Known until |
|---|---|---|
| **W** regional weather | 8 means: sea wind south and north, land wind west and east, temperature west and east, sun north and south | 96 hours after `τ` |
| **G** gas | 1: the TTF price, last close | about two days before `t0` (the last close) |
| **M** market | 5: German day-ahead price; load forecast NL and Germany; wind power forecast NL and Germany (MW) | about `t0` |
| **S** system | 13: gas, coal and nuclear output NL; gas and coal output Germany; gas output Belgium; nuclear output and availability France; net flow of NL with Belgium, Germany, Denmark and Great Britain; imbalance price | about two days before `t0` |

- **The arm with everything off is `C_all`**, rerun. Every other arm is `C_all` plus its groups. Arms are named by their letters: `WG` has weather and gas.
- **Why all 16.** The model is not trained, so a run costs minutes and a fraction of the design would save nothing that matters.
- **Why a factorial and not one group at a time.** Each factor's effect is averaged over eight pairs of arms that differ in that factor only. It also shows interactions: whether gas helps more, or less, when German weather is there too.
- **The night is the block**, in the design's sense of the word: all 16 arms forecast the same nights, and every effect is computed within a night first.
- **What the design does not give.** The forecasts have no random error of their own, so 16 arms are not 16 times the data. The uncertainty comes from the nights.

**Definitions.** `t0`, `τ`, context (56 days, prices as production reads them), calendar inputs and pooled MAE are EXP-047's. A "block" of 24 forecast hours is called a **day** here, to keep it apart from the design's block.

- **W's means.** Sea wind (80 m) south: Borssele, HollandseKust, IJmuidenVer, NorthSeaBE. North: Gemini, BorkumRiffgrund, HelgolandCluster, HornsRev, DoggerBank. Land wind (10 m) and temperature, west: Arnhem, IJmuiden, Brussels. East: Hamburg, Munich, Esbjerg. Sun north: Rotterdam, Eindhoven, Lelystad, Groningen, Antwerp. South: Munich, Stuttgart. A mean is missing when one of its points is.
- **Only what had arrived.** Every series is read as known at `τ`, from files whose commit in EDH is not later. W has values for the forecast hours. G, M and S are given for the context only, as past-only inputs.
- **Gas** counts from the Dutch date after its close and keeps its value until the next close. An hour takes the last close dated before its own date.
- **Missing values** stay NaN. No night is dropped for one.
- **Left out on purpose.** The flow with Norway (about a quarter of the hours in summer and autumn) and Belgian nuclear output (zero more than half the time, not explained). CO2: stuck on most nights from 2026-03-20 to 2026-12-28. NED's extended forecast: two days of history. City weather for demand, gas storage and gas flows: a next round, if W or G passes.
- **Model.** Chronos-2 at EXP-047's revision and package version, zero-shot. No other group, series or setting is tried under this entry.

### Nights

`t0` 2026-06-06 to 2026-12-08: 186 nights in two periods, **summer** (to 2026-08-24, 80 nights) and **autumn** (106 nights).

- EXP-047 scored 83 nights of autumn, because a day without ENTSO-E price in our file takes up to three nights with it. Here a missing ENTSO-E hour is scored with the SMARD price, which equals ENTSO-E's within 0.01 EUR/MWh on at least 99.6% of the hours in every shared month (EXP-050's addendum). The context is not filled, so the model reads what production read.
- These nights have been read before, by EXP-028, 047, 050 and 051. That is why they serve to choose and not to confirm.

### Method

1. **Harness check.** The arm with everything off reproduces EXP-047's stored `C_all` on its 83 vintages within 0.5 EUR/MWh mean absolute difference, and all 16 arms are finite on five nights. No error is printed. A mismatch stops the run until its cause is written down.
2. **One run** of all 16 arms on the 186 nights.
3. **Main effect** of a factor: the mean MAE of the eight arms that have it, minus that of the eight that don't, as a percentage of the latter. Computed per period and over all nights.
4. **Interaction** of two factors: half the difference between the effect of the first with the second on and with the second off. Six pairs. Three-way and four-way terms are reported as one figure, their largest.
5. **Uncertainty.** Each effect is computed per night first. Its standard error over the nights is the one in `diebold_mariano`, at `hac_lags` 5 and 14. The intervals are reported and decide nothing.

**Selection rule, fixed here.**

- **A factor passes** if its main effect is −1% or lower in summer and in autumn.
- **The candidate** is the arm with exactly the passing factors on.
- **Check for interactions.** If switching off one or more of the candidate's factors gives an arm whose MAE over all nights is lower than the candidate's by more than 1%, the best of those arms becomes the candidate.
- **No factor passes:** no candidate, EXP-053 does not run, and `C_all` stays as it is.
- An arm that has a non-passing factor and still does best is recorded. It is a reason for a new entry, never the candidate here.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **`C_all` has what it needs.** **Signal:** no factor passes.
2. **More inputs, more noise.** **Signal:** `WGMS` has a higher MAE than `C_all`.
3. **The level is not in the fuel.** **Signal:** G's effect on the error of the day means is not below zero.
4. **It depends on the season.** **Signal:** a factor's main effect is −1% or lower in one period and above zero in the other.

**Reported, not gated.** For every arm: MAE and bias per day ahead, per period and for prices above 300 and below 50 EUR/MWh; the error split into day mean and shape; quantile score and raw coverage. Main effects for each of those. All 16 arms are published in the summary, the bad ones too.

**What can be detected.** EXP-051's replay put the smallest gain that 90 nights can show at 5% to 7%. If the variance is the same, 186 nights show 3.5% to 5%. An effect of 1% to 3% can therefore pass the rule by chance. EXP-053 exists for that reason.

**Data.** All in `~/lab/augur/data`, built on 2026-12-30 by `scripts/build_asof_wide.py`; the runner verifies the checksums.

| File | sha256 |
|---|---|
| `training_history_2026-12-12.parquet` (prices) and EXP-047's as-of weather | as in EXP-047 |
| `asof/asof_wide_h96_2026-12-08.parquet` (W) | `a2a4ed70740d9d2cb155098728054bb1ee50e7a28a8523254a9350f7db637ea6` |
| `asof/asof_market_h96_2026-12-08.parquet` (G, M, S) | `3de6f5aac2fa804e2a67f27a0bf14df013b2b85109ffa6903b6807a5037048d4` |
| `smard/nl_day_ahead_2026-12-30.parquet` (scoring) | `5cc3de6a2fcf532b0e470f628553d34fc50399c2f8668931dd4383675725b5be` |

Share of the context hours that have a value, averaged over the nights (counted with period limits that differ by up to three nights from the ones above):

| Series | Spring (EXP-053) | Summer | Autumn |
|---|---|---|---|
| M: German price, load, wind power | 93–99% | 97–100% | 92–95% |
| S: plant output NL, Germany, Belgium | 30–31% | 93% | 86% |
| S: French nuclear | 67% | 75% | 70% |
| S: flows with Belgium, Germany, Denmark, Great Britain | 92% | 93% | 85–86% |
| S: imbalance price | 89% | 63% | 86% |

G has a close on 306 of the 315 nights counted. S ends about two days before `t0`, which costs it 3 to 4 points.

**Outcome.** One candidate, or none. A registry row either way.

**Cost.** 2,976 forecasts on situla's CPU. At EXP-047's speed that is about 25 minutes; more inputs per forecast will make it slower (unmeasured).

---

## EXP-053 — The inputs chosen in EXP-052 lower Chronos-2's price error on nights nobody chose them on

**Drafted 2026-12-30, before EXP-052 was run.** Offline, read once. It runs only if EXP-052 gives a candidate. The dashboard does not change under this entry.

**Why.** EXP-052 picks the best of several options on nights that were read before, so its gain is flattered. This entry tests one arm on nights that played no part in the choice.

**What is known before writing.** On these nights EXP-047 made holiday tables for Chronos-Bolt, `C` and `C_all`, for the holidays from 2026-04-03 to 2026-05-25. Nothing else on them has been scored for a Chronos-2 arm. Chronos-2's weights date from 2025-10-30, before the first night.

**Question.** Does the candidate predict prices better than `C_all` on these nights?

**Position (provisional).** Yes, by less than EXP-052 shows.

**Definitions.** EXP-052's.

- **Nights**: `t0` 2026-01-29 to 2026-06-05, 128 nights. Stored weather starts in December 2025 and the context takes 56 days, so there are no earlier ones. On 101 of them the regional weather is complete for all 72 hours.
- **`X`**: EXP-052's candidate, unchanged. **`C_all`**: the arm with everything off.
- **`X_placebo`**: `X`, with every added series replaced by its own values from 168 hours earlier. The inputs that `C_all` has stay right.
- **The test**: EXP-047's, `diebold_mariano` on each night's mean absolute error, one-sided p < 0.05 at `hac_lags` 5 and 14.

**Alternatives (falsification signals).**

1. **Chosen by luck.** **Signal:** `X`'s pooled MAE is not below `C_all`'s.
2. **Any extra series would do.** **Signal:** `X`'s pooled MAE is not below `X_placebo`'s.
3. **First day only.** **Signal:** `X`'s MAE is below `C_all`'s on the first day and not on at least one of the other two.

**Method.** One run of the three arms, read once.

- **G1.** `X`'s pooled MAE is below `C_all`'s, and the test passes.
- **G2.** For each day ahead, `X`'s MAE is at most 2% above `C_all`'s.
- **If the test fails while the MAE is lower**, the result is inconclusive, not refuted. With 128 nights the smallest gain that shows is about 4% to 6%, on the same assumption as in EXP-052.
- **Reported, not gated.** As in EXP-052, plus Chronos-Bolt on the same nights.

**Limits, known in advance.**

- Spring was calmer and cheaper than autumn: monthly mean prices of 85 to 108 EUR/MWh from January to May, against 153 to 234 from September to November. This entry says little about price spikes.
- If the candidate contains S: plant output is stored from 2026-03-27, so most of these nights have little of it. The result then also gets reported for the nights with at least half of the context filled, and only the live arm can settle S.

**Outcome.**

- **G1 and G2 pass, or inconclusive with G2 passed:** the candidate gets a live arm beside EXP-047's, in a new entry with its own gates against `C_all` and Chronos-Bolt, review and go. Only a live read counts for the dashboard.
- **Alternative 1 or 2 fires, or G2 fails:** no live arm. The factor that led to the candidate is not tried again without a new reason.

**Cost.** 512 forecasts, minutes on situla's CPU.
