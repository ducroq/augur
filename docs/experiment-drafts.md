# Experiment drafts

Pre-commitments written but not yet pinned. `scripts/audit_registry.py` does not read this file. Once the engineer approves (edits allowed until then), move a section to `docs/experiment-backlog.md` unedited with `scripts/move_backlog_section.py <id> --to backlog`, and pin it in `PRECOMMIT_REV_BY_ID` in the following commit. Only then is it pre-committed.

**Review record.** Drafted 2026-12-12. Reviewed that day by a doc-accuracy pass and two adversarial rounds (Claude subagents), then by Codex, Fable and Vibe. The third review moved EXP-045's primary arm to the rank blend, put EXP-046's weather at production's information time, and nested EXP-046's attribution control.

EXP-049 was drafted and approved by the engineer on 2026-12-27, without an outside review of its Method. EXP-047 was drafted that day and reviewed by a Claude subagent and by Mistral Vibe (`outside-run review`), whose findings are worked in; the engineer gave the go on 2026-12-27.

EXP-051 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-050 was drafted on 2026-12-29 and approved by the engineer that day, without an outside review of its Method.

EXP-052 and EXP-053 were drafted on 2026-12-30 and approved by the engineer that day, without an outside review of their Methods. An earlier draft of EXP-052 that day tested regional weather only; the engineer asked for the other EDH inputs, more nights and a designed experiment.

EXP-054 was drafted on 2026-12-30, and approved by the engineer that day. Its Method was reviewed by a fresh Claude subagent, whose findings are worked in.

EXP-055 was drafted on 2026-12-31 and waits for the engineer's approval. Its Method has had no outside review.

---

## EXP-055 — Chronos-3-small predicts prices better than Chronos-2 when both get regional weather and market data

**Drafted 2026-12-31, before Chronos-3 was run on these inputs.** Offline, read once. The dashboard and the live arms do not change under this entry.

**Why.** `WM`, which is Chronos-2 with regional weather and market data, is the best model in our records. Chronos-3 was a little better than Chronos-2 on the smaller set of inputs. This entry tests whether the newer model and the larger set of inputs add up.

**What is known before writing.**

1. EXP-053, 128 nights from January to June 2026: `WM` has MAE 17.1 EUR/MWh over three days, `C_all` 19.4. EXP-052, 186 nights from June to December: 26.6 against 31.4. The inputs of `WM` were chosen on those 186 nights.
2. EXP-051's replay, 83 vintages from 2026-08-25 to 2026-12-08: `T_all`, which is Chronos-3 with `C_all`'s inputs, has MAE 37.4 and `C_all` 38.9. That is 4% lower, 5% on days 1 and 2 and 1% on day 3. The test passes at lag 14 and not at lag 5.
3. Chronos-3 has made no forecast for the 208 nights before 2026-08-25, except for harness checks on every fourth night from 2026-06-06 to 2026-08-21, which reported no error against prices.
4. A run on random numbers in the shape of `WM`'s inputs (2026-12-31) gave finite forecasts, also with gaps and with one series fully empty. The series that are known for the past only do change the forecast.
5. The model card gives a training cutoff of 2025-01-15, before the first night.

**Question.** With `WM`'s inputs, does Chronos-3-small predict prices better than Chronos-2?

**Position (provisional).** Yes, by 2% to 6%, and least on the third day.

**Definitions.** `t0`, `τ`, context (56 days), pooled MAE and the test (`diebold_mariano` per night, one-sided p < 0.05 at `hac_lags` 5 and 14) are EXP-047's. Prices and scoring are EXP-052's.

- **`T_WM` (PRIMARY)**: `amazon/chronos-3-small` at revision `970fce788f2d59b637d65c748afc6e6ee580a14c`, `chronos-forecasting` 3.0.0, with EXP-051's settings and exactly `WM`'s inputs, built by the code of EXP-052.
- **`T_all`**: the same model with `C_all`'s inputs.
- **`WM`** and **`C_all`**: the stored forecasts of EXP-052 and EXP-053.
- **New nights**: `t0` 2026-01-29 to 2026-08-24, 208 nights. The gates use these.
- **Autumn nights**: `t0` 2026-08-25 to 2026-12-08, 106 nights. Chronos-3's lower error there is the reason for this entry, so they are reported apart. They decide only G3.

**Alternatives (falsification signals).** Every signal that fires is recorded.

1. **The newer model adds nothing once the inputs are good.** **Signal:** on the new nights, `T_WM`'s pooled MAE is not below `WM`'s.
2. **Chronos-3 uses the added inputs less well.** **Signal:** on the new nights, the ratio of `T_WM`'s MAE to `T_all`'s is higher than the ratio of `WM`'s to `C_all`'s.
3. **First day only.** **Signal:** on the new nights, `T_WM`'s MAE is below `WM`'s on h1_24 and not on at least one of h25_48 and h49_72.

**Method.**

- **Harness check, before anything is scored.** `T_all` on every fifth autumn night (22) is forecast again and agrees with EXP-051's stored forecasts within 0.01 EUR/MWh. On five nights `T_WM` is finite, and two runs agree within 0.01.
- **One run, read once**: `T_WM` on all 314 nights, `T_all` on the 208 new ones.
- **G1, accuracy.** On the new nights, `T_WM`'s pooled MAE is below `WM`'s, and the test passes.
- **G2, every day.** On the new nights, `T_WM`'s MAE is at most 2% above `WM`'s on each day ahead.
- **G3, high prices.** On the autumn nights, `T_WM`'s pooled MAE is at most 2% above `WM`'s. Prices were highest there, and the new nights say little about such a period.
- **If the test fails while the MAE is lower**, the result is inconclusive, not refuted. The smallest gain that 208 nights show with 80% power is about 3% to 5%, scaled from EXP-051's replay on the assumption that the relative spread is the same. A gain within the Position can therefore stay inconclusive.
- **Reported, not gated.** All four arms, per period, month and day ahead: MAE, bias, quantile score and band coverage per side. Hours above 300 EUR/MWh apart. The new nights without the 17 for which EXP-053's weather table holds a wrong location.

**Limits, known in advance.**

- `WM`'s inputs were chosen with Chronos-2, partly on the 80 summer nights among the new ones. That favours `WM`, so a gain for `T_WM` is not flattered by it.
- All arms use the weather table of 2026-12-12, which has the location error above. The comparison stays fair because both models get the same values.

**Outcome.**

- **G1, G2 and G3 pass, or G1 is inconclusive with G2 and G3 passed:** `T_WM` gets a live arm, in a new entry with its own gates against `WM` and Chronos-Bolt, review and go. Only a live read counts for the dashboard.
- **Alternative 1 fires, or G2 or G3 fails:** no live arm. `WM` stays the best model in our records.
- A live arm needs a time limit within the 90 minutes that `wait_for_edh.sh` reserves, of which 30 seconds are left. Another step's limit then has to be shortened, which the new entry settles.

**Cost.** 554 forecasts with the harness check, about 20 minutes on situla's CPU at EXP-051's speed. No new data and no change to the nightly job.
