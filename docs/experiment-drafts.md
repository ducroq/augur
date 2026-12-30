# Experiment drafts

Pre-commitments written but not yet pinned. `scripts/audit_registry.py` does not read this file. Once the engineer approves (edits allowed until then), move a section to `docs/experiment-backlog.md` unedited with `scripts/move_backlog_section.py <id> --to backlog`, and pin it in `PRECOMMIT_REV_BY_ID` in the following commit. Only then is it pre-committed.

**Review record.** Drafted 2026-12-12. Reviewed that day by a doc-accuracy pass and two adversarial rounds (Claude subagents), then by Codex, Fable and Vibe. The third review moved EXP-045's primary arm to the rank blend, put EXP-046's weather at production's information time, and nested EXP-046's attribution control.

EXP-049 was drafted and approved by the engineer on 2026-12-27, without an outside review of its Method. EXP-047 was drafted that day and reviewed by a Claude subagent and by Mistral Vibe (`outside-run review`), whose findings are worked in; the engineer gave the go on 2026-12-27.

EXP-051 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-050 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-052 was drafted on 2026-12-30 and waits for the engineer's approval. No outside review yet.

---

## EXP-052 — Weather from the whole region lowers Chronos-2's price error one to three days ahead

**Drafted 2026-12-30, before any model was run on these inputs.** Offline first, then a live arm beside EXP-047's. The dashboard does not change under this entry, and the running arms stay as they are.

**Why.** Chronos-2's weather inputs are one point each: wind at Borssele, sun in Rotterdam, temperature in Arnhem. Dutch prices also depend on wind and sun elsewhere in the Netherlands and in Germany. EDH has collected those places since December 2025.

**What is known before writing, so this is part-blind.**

1. On EXP-047's 83 scored vintages `C_all` has MAE 38.9 EUR/MWh. With every 24-hour block's mean corrected it would be 24.8, with every block's shape corrected 33.1. So the price level is the larger part of the error.
2. Hours above 300 EUR/MWh are 11% of those hours and 29% of the error, with a bias of −87. The day that starts at 2026-12-03 has MAE 303.
3. Better timed weather hardly matters: `C_late` has 38.4.
4. Residual load, wind and sun in MW for the own market and Germany gave 5% to 7% on days 1 to 3 in a Swedish project (`docs/sota-2026-12.md`, not checked by us). ENTSO-E's wind forecast in MW reaches about one day ahead in our files, so it cannot serve here.
5. A coverage count without scoring: on 78 of the 83 vintages all 28 series below are complete for all 72 hours. `C_all`'s own three are complete on 78 to 80. In the development window temperature and land wind miss 22% of the context hours.

**Questions.** (a) Does Chronos-2 predict prices better with weather from the region than with one point per variable? (b) Does it then predict the expensive hours better?

**Position (provisional).** (a) Yes, by about 5% pooled. (b) Partly: scarcity also depends on gas prices and on power plants that are out of service, and no arm sees those.

**Definitions.** `t0`, `τ`, block, context, calendar inputs, pooled MAE and the test (one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. Weather is read as known at `τ`.

- **The 28 series.** Wind at 80 m at nine points at sea: Borssele, HollandseKust, IJmuidenVer, NorthSeaBE, Gemini, BorkumRiffgrund, HelgolandCluster, HornsRev, DoggerBank. Wind at 10 m and temperature at six points on land: Arnhem, IJmuiden, Brussels, Hamburg, Munich, Esbjerg. Sun at seven points: Rotterdam, Eindhoven, Lelystad, Groningen, Antwerp, Munich, Stuttgart.
- **`P28`**: `C_all`'s calendar with all 28 series, in place of its three weather inputs.
- **`P8`**: the calendar with eight plain means of those series:
  - sea wind south (the first four points) and north (the other five);
  - land wind, and temperature, each west (Arnhem, IJmuiden, Brussels) and east (Hamburg, Munich, Esbjerg);
  - sun north (the first five points) and south (Munich, Stuttgart).
  A mean is missing when one of its points is missing. A missing value stays NaN.
- **`C_wide` (PRIMARY)**: `P8` or `P28`, chosen in Step 1.
- **`T_wide`**: Chronos-3-small, EXP-051's revision and environment, on `C_wide`'s inputs. Reported, not gated.
- **Models**: EXP-047's Chronos-2 revision and EXP-051's Chronos-3 revision, zero-shot. No other input set is tried under this entry.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **One point is enough.** **Signal:** `C_wide`'s pooled MAE is not below `C_all`'s.
2. **It helps only on ordinary days.** **Signal:** `C_wide`'s MAE is below `C_all`'s over all hours and not below it on the hours with a price above 300 EUR/MWh.
3. **More series, not more weather.** **Signal:** in Step 2, `C_wide` is not below `C_wide_placebo`: the same arm with each future value outside `C_all`'s own three points replaced by the one 168 hours earlier.

**Method.**

- **Step 1, choice of inputs.** `P8` and `P28` run on EXP-047's development window (`t0` 2026-06-06 to 2026-08-21, all vintages with 72 known prices). `P28` becomes `C_wide` if its pooled MAE is more than 1% below `P8`'s, otherwise `P8`. The window lies in summer, so the choice may not hold in winter. It is made once. `C_all` runs there too, for the report.
- **Step 2, offline replay, exploratory.** `C_wide`, `C_wide_placebo` and `T_wide` run once on EXP-047's 83 scored vintages, against the stored `C_all`, Chronos-Bolt and `T_all`. That window has been read three times, so the replay confirms nothing. The replay reports the gain that 90 vintages can detect with 80% power.
- **Start rule.** The live arms start if `C_wide`'s pooled MAE is below `C_all`'s. Otherwise the entry ends there.
- **Step 3, live.** A nightly step after the Chronos arms with its own time limit and alarm, under 10 minutes and under 8 GB. It stores forecasts readable and inputs encrypted (ADR-011), once per `t0`, in `ml/shadow/exp052_live/`. The step has its own review and the engineer's go. Models, inputs and context do not change; a change is a new arm.
- **Vintage.** One unique `t0` that qualifies for EXP-047 Stage 2, with a finite `C_wide` forecast of 72 hours made before `t0`.
- **Read once**, at the first 90 qualifying vintages. No interim read of price error decides anything.
- **G1.** `C_wide`'s pooled MAE is below `C_all`'s, and the test passes.
- **G2.** For each block, `C_wide`'s MAE is at most 2% above `C_all`'s.
- **G3, against the dashboard.** `C_wide`'s pooled MAE is at least 5% below Chronos-Bolt's, and the test passes.
- **Guardrail for the dashboard.** The CQR band's coverage is at most 0.02 worse than Chronos-Bolt's on either side, over vintages with at least 3 calibration days in both arms.
- **If a test fails while the MAE is lower**, that question is inconclusive, not refuted.
- **Reported, not gated.** Every arm per block, per month and for prices above 300 and below 50 EUR/MWh: MAE, bias, quantile score, coverage before and after CQR. The error split into block mean and shape, as in point 1. Holidays apart.

**Data for Steps 1 and 2.** EXP-047's price file. Weather: `~/lab/augur/data/asof/asof_wide_h96_2026-12-08.parquet` (sha256 `a2a4ed70740d9d2cb155098728054bb1ee50e7a28a8523254a9350f7db637ea6`), built by `scripts/build_asof_wide.py`. For Borssele, Rotterdam and Arnhem it equals EXP-047's table.

**Outcome.**

- G1, G2, G3 and the guardrail pass: `C_wide` is the candidate for the dashboard, the engineer's call, in a new ADR.
- G1 or G2 fails: `C_all` keeps its place, because it needs fewer inputs.
- `T_wide` has a lower MAE than `C_wide`: a reason for a new entry, no decision here.

**Cost.** Steps 1 and 2 are CPU runs on situla. Step 3 adds one nightly step and one encrypted input file a night.
