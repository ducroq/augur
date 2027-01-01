# Experiment Backlog

Designed-but-not-run experiments, each written as a **pre-commitment under ADR-007**: Position, Alternatives with falsification signals, Method with gates fixed *before* the data is seen, and cost.

**The rule: a Method is never edited after its data is seen.** If a Method needs changing before its run, that is a new dated entry or a dated addendum, never an edit. Pre-commitment is evidenced by the section's pin in `PRECOMMIT_REV_BY_ID` (`scripts/audit_registry.py`; check 5 verifies each pinned section by sha256), or by copying the entry verbatim into `docs/hypothesis-log.md` `## Open` before the run, adding only the run date. A batch run pinned this way gets a dated entry in `docs/archive/hypothesis-log-resolved.md` once its arc closes. An id is fixed when its entry is drafted (`docs/experiment-drafts.md` holds drafts until the engineer approves them); take the next id free in the registry, the backlog files and the drafts. Neighbours, the promotion rule and its 2026-08-30 amendment → `docs/archive/experiment-backlog-preamble-2026-12-12.md`.

**An entry lives in exactly one of three files**, and check 5 covers all three:

- here, while it is next;
- `docs/archive/experiment-backlog-parked.md`, while it is pre-committed but not next. Parking is a move, not a decision: the Method stays fixed and pinned. To pick one up, move its section back here unedited (with any addendum, in the same order);
- `docs/archive/experiment-backlog-run.md`, once it has a registry row or its live arm runs. Read it there before touching that arm.

Every move is the whole section, bytes unchanged, made with `scripts/move_backlog_section.py`; never keep a copy in two files.

**Open entries:**

| Entry | Cost | Runs on | Status |
|---|---|---|---|
| EXP-057 plant outages as an input | 25 min | CPU, situla | Approved 2027-01-01, not run |
| EXP-034 fragility-conditioned bands | minutes | CPU | Parked file. Not run; parked 2026-10-28 with the LightGBM tuning |
| EXP-040 TabPFN-2/3 (with its 2026-10-29 addendum) | GPU min–h (unverified) | b650-gpu | Parked file. Not run; license and feasibility checks first |
| EXP-045 LightGBM ordering blended with the profile | minutes | CPU, situla | Parked file. Pinned, not run; it tests cheap-hour ranking, and the criterion is price error now |
| EXP-046 hourly wind and sun correction of the profile | minutes | CPU, situla | Parked file. As EXP-045 |

Running arms with their section in the run file (EXP-047, EXP-050, EXP-051, EXP-054, EXP-056) and their read dates: `docs/hypothesis-log.md`. Finished experiments: `docs/experiment-results.md`.

---

## EXP-057 — Knowing which plants are out of service lowers Chronos-3's price error

**Drafted 2027-01-01, before any model was run on these inputs.** Offline, read once. The dashboard and the live arms do not change under this entry.

**Why.** Bidders know which plants are out of service; our models don't. Hours above 300 EUR/MWh are the open problem: the best model is about 100 EUR/MWh too low there (augur#57).

**What is known before writing.**

1. `T_WM` (Chronos-3 with regional weather and market data) has MAE 22.0 EUR/MWh over three days on the 314 nights, `WM` (Chronos-2, same inputs) 22.7. All 314 were read for both (EXP-055), none with outages.
2. Above 300 EUR/MWh, `T_WM` has MAE 111 and is 100 too low on average (723 forecast hours, 81 nights).
3. ENTSO-E gives every version of a report with its publish time. Of the versions published, fewer than 1% are missing from our copy.
4. A Swedish project found no gain from outages on top of weather (`docs/sota-2026-12.md`, point 3).
5. The outage table was looked at without prices: levels per zone, fuel and month, and how far they changed in the four days after `τ`. In the Netherlands 3.7 GW is out on average, and on the forecast days 0.4 GW more turns out to be out than was known.

**Question.** Does capacity out of service, as known the evening before, lower the price error of our best model?

**Position (provisional).** Yes, by 1% to 4%, and most above 300 EUR/MWh.

**Definitions.** `t0`, `τ`, context (56 days), pooled MAE and the test (`diebold_mariano` per night, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. Prices and scoring are EXP-052's, model settings EXP-055's.

- **`O`**: three series, in MW per hour, past and future: capacity out of service at lignite, coal, gas, oil and nuclear plants in the Netherlands, in Belgium and in Germany with Luxembourg. One total per zone, built by `scripts/build_asof_outages.py`. Known means published by 19:30 Dutch time on the evening of `τ`, when energyDataHub collects. Past hours use the same knowledge.
- **`T_WMO` (PRIMARY)**: `T_WM` with `O` added.
- **`T_WMO_placebo`**: `T_WM` with the `O` of another night: the one 157 nights further on, starting again at the beginning after the last. Hours keep their distance to `t0`.
- **`WMO`**: `WM` with `O` added.
- **`T_WM`** and **`WM`**: the stored forecasts of EXP-052, EXP-053 and EXP-055.
- **Nights**: `t0` 2026-01-29 to 2026-12-08, 314.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The price history already says it.** **Signal:** `T_WMO`'s pooled MAE is not below `T_WM`'s.
2. **Any extra series would do.** **Signal:** `T_WMO`'s pooled MAE is not below `T_WMO_placebo`'s.
3. **It doesn't help where it should.** **Signal:** in hours above 300 EUR/MWh, `T_WMO`'s MAE is not below `T_WM`'s.
4. **Only Chronos-3 can use it.** **Signal:** `WMO`'s pooled MAE is not below `WM`'s while `T_WMO`'s is below `T_WM`'s.

**Method.**

- **Harness check, before anything is scored.** On every fifteenth night (21), `T_WM` and `WM` are forecast again and agree with the stored forecasts within 0.01 EUR/MWh. On five nights the three new arms are finite, and two runs of `T_WMO` agree within 0.01. If the check fails, nothing is scored until the cause is fixed, and the Method stays as it is.
- **One run, read once**: the three new arms on all 314 nights.
- **G1, accuracy.** `T_WMO`'s pooled MAE is below `T_WM`'s, and the test passes.
- **G2, every day.** `T_WMO`'s MAE is at most 2% above `T_WM`'s on each day ahead.
- **G3, the content.** `T_WMO`'s pooled MAE is below `T_WMO_placebo`'s, and the test passes. A wrong outage series can do harm, so passing G3 does not show a gain over `T_WM`; that is G1's task.
- **If the test of G1 fails while the MAE is lower**, the result is inconclusive, not refuted. G3 has no such middle way: failing it stops the arm, also when too few nights are the cause. The smallest gain that 314 nights show with 80% power is about 3.3%, if the spread is that of `T_WM` against `WM`. Much of the Position lies below that.
- **Reported, not gated.** All five arms, per month and day ahead: MAE, bias, quantile score and band coverage per side. Hours above 300 EUR/MWh apart. The 208 nights before 2026-08-25 and the 106 after apart. The placebo against `T_WM`.

**Limits, known in advance.**

- Not new nights: the other inputs were chosen partly on these. `T_WMO` and `T_WM` share those inputs, so the choice favours neither.
- Reports are required from 100 MW per unit, so smaller plants are missing. French, British and Nordic plants are left out.
- About 1.3 GW of the Belgian total never changes: Doel 2, which is closed, and a plant at Seraing still being built.
- Gas and nuclear plants count the same per MW, though they move the price differently. Splitting by fuel would be a new entry.
- Spikes come from a few weeks, so alternative 3 rests on few independent cases.

**Outcome.**

- **G1, G2 and G3 pass, or G1 is inconclusive with a gain of at least 1% and G2 and G3 passed:** `O` gets a live arm once energyDataHub collects outages (energydatahub#112), in a new entry with its own gates, review and go.
- **Every other result:** no live arm. Another form of the outage data needs a new reason.
- **Alternatives 3 and 4 decide nothing**, because price error over all hours is the criterion. If 3 fires, outages are not the answer to the hours above 300 EUR/MWh, and augur#57 says so.

**Cost.** About 1,000 forecasts with the harness check: 20 to 25 minutes on situla's CPU for Chronos-3 at EXP-051's speed, a few for Chronos-2. No new data and no change to the nightly job.
