# Experiment drafts

Pre-commitments written but not yet pinned. `scripts/audit_registry.py` does not read this file. Once the engineer approves (edits allowed until then), move a section to `docs/experiment-backlog.md` unedited with `scripts/move_backlog_section.py <id> --to backlog`, and pin it in `PRECOMMIT_REV_BY_ID` in the following commit. Only then is it pre-committed.

**Review record.** Drafted 2026-12-12. Reviewed that day by a doc-accuracy pass and two adversarial rounds (Claude subagents), then by Codex, Fable and Vibe. The third review moved EXP-045's primary arm to the rank blend, put EXP-046's weather at production's information time, and nested EXP-046's attribution control.

EXP-049 was drafted and approved by the engineer on 2026-12-27, without an outside review of its Method. EXP-047 was drafted that day and reviewed by a Claude subagent and by Mistral Vibe (`outside-run review`), whose findings are worked in; the engineer gave the go on 2026-12-27.

EXP-051 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-050 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-052 and EXP-053 were drafted on 2026-12-30 and approved by the engineer that day, without an outside review of their Methods. An earlier draft of EXP-052 that day tested regional weather only; the engineer asked for the other EDH inputs, more nights and a designed experiment.

EXP-054 was drafted on 2026-12-30, and approved by the engineer that day. Its Method was reviewed by a fresh Claude subagent, whose findings are worked in.

EXP-055 was drafted on 2026-12-31 and approved by the engineer that day, without an outside review of its Method.

EXP-056 was drafted on 2026-12-31 and approved by the engineer that day, without an outside review of its Method.

EXP-057 was drafted on 2027-01-01. Its Method and its table builder were reviewed that day by a fresh Claude subagent, whose findings are worked in. It waits for the engineer's approval.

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
