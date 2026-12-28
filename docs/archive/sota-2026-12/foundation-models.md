# Research report 2026-12-28: foundation-models

Unedited report of a Claude research agent. Its claims are not checked by us; the summary is `docs/sota-2026-12.md`.

**State of the art, checked 2026-12-28.** Weather-aware zero-shot models now lead live day-ahead tests that include NL. Chronos-3 is a stronger challenger than Chronos-2. I found no published price test at 25-72 h with archived weather forecasts, so your offline result has no external check there.

"Read" = I read the relevant sections of the source. "Computed" = my calculation from EnergyBench's published daily scores (mean MAE; 95% intervals from resampling days).

## Findings, most useful first

**1. The covariate gain faded in December.** [EnergyBench data](https://energybench.live/data/summary.json), next day only, inputs frozen at 11:30. Computed, NL price, Chronos-2 with vs without covariates:

| 2026 | Days | MAE change |
|---|---|---|
| Oct | 29 | -35% |
| Nov | 28 | -21% |
| Dec | 26 | +2% [-23, +37] |

- Over all 83 days: -18% [-29, -6].
- Against Chronos-Bolt: -31% (47 days, ending 19 Nov).
- Covariates are weather forecasts, load forecast and fuel cost.
- *Inference:* both versions missed the 2 December spike (MAE above 220), and the covariate version then forecast too high. Expect your live gain to vary by month.

**2. Chronos-3 is real, but dated 4 December, not 6.** [Model card](https://huggingface.co/amazon/chronos-3-base), [blog](https://www.amazon.science/blog/introducing-chronos-3-steering-forecasts-with-natural-language), read.
- Native past and future covariates; context 32,768 steps (Chronos-2: 8,192); Apache-2.0.
- Sizes: 25M, 46M, 156M, 473M, 1.5B. Base and large need a GPU. Fine-tuning is "coming soon".
- Training data ends 2025-01-15. Synthetic-only versions followed on 18 December.
- Amazon claims fev-bench skill of 52.6 (small) against 47.3 (Chronos-2). I found no technical report.
- Computed, Chronos-3-small vs Chronos-2, both with covariates, 20 live days from 7 December: NL -13% [-30, +7]; six zones -18% [-29, -8].
- Without covariates it was no better in NL (+11% [-2, +26]).
- Its 80% band covered 74% in NL, against 80% for Chronos-2.

**3. Ensembles beat single models.** Computed, 16 October to 27 December: the median of five covariate models plus LightGBM beat Chronos-2 with covariates by 7% in NL [-13, 0] and 12% across zones [-17, -6]. One member, TimesFM 3.0, is non-commercial.

**4. Against LEAR/DNN, Chronos-2 wins modestly, and only with covariates.** [KU Leuven](https://arxiv.org/abs/2605.17045), May 2026, read; Belgium 2024, next day.
- Chronos-2 with covariates: MAE 12.43. LEAR 13.74, DNN 14.39, their average 13.22.
- Without covariates 15.61; Chronos-Bolt 16.03.
- Inputs are labelled forecasts (load, wind, solar, temperature, humidity); their issue times aren't stated.
- The best context, 8,192 hours, appears to have been picked on reported performance.

**5. Fine-tuning is mixed, not closed.**
- [Lettner et al.](https://arxiv.org/abs/2604.14739), April 2026, read; DE-LU 2024, next day. Trained on 2018-2022 prices plus calendar, CRPS fell from 16.25 to 13.86 (ChronosX-small) and 16.63 to 14.22 (Moirai). Adding market data made Moirai worse.
- [Gated LoRA](https://arxiv.org/abs/2608.11359), August 2026, read; four Chinese markets. An adapter trained on other markets cut Chronos-2's MAE by 3.3%, the gated version by 6.2%; band coverage worsened.
- *Inference:* your failure with about 3,600 points doesn't rule out multi-year, multi-zone training.

**6. Calendar encoding matters on holidays.** [KIT](https://arxiv.org/abs/2610.13676), October 2026, partly read; no price data identified. Chronos-2 did best with separate target-encoded weekday/hour and holiday inputs. Your sine/cosine plus flags may undersell the calendar.

## Corrections to your docs
- Chronos-2's weights file dates from **2025-10-30**; the 2026-06-05 commit was documentation ([repository](https://huggingface.co/amazon/chronos-2/tree/main)). Later vintages are clean by date, so EXP-028's window could be widened.
- [TiRex-2](https://huggingface.co/NX-AI/TiRex-2) weights are now ungated and Apache-2.0. It trails Chronos-2 by 16% in NL (computed, 78 days).

Moirai-2 remains non-commercial. I found no newer price evidence for Toto or TabPFN that changes your notes.

## Experiments
Leave the pinned live arms unchanged.

1. **Chronos-3-small with `C_all`'s inputs**, offline and then as a separate live arm.
   - *Gain:* 5-15% over Chronos-2 on day 1; unknown on days 2-3.
   - *Data:* what you already have.
   - *Risk:* 20 days of evidence, narrow bands, and a scored window you have already read, so offline is exploratory.
2. **Fixed median of Chronos-2, Chronos-3 and LightGBM**, members set beforehand.
   - *Gain:* 3-8%.
   - *Data:* stored forecasts from each.
   - *Risk:* your LightGBM is weaker than EnergyBench's, and two Chronos models may err together.
3. **LoRA on Chronos-2 with multi-year, multi-zone prices** (lowest priority).
   - *Gain:* 0-10%, a guess.
   - *Data:* ENTSO-E history from several zones, ideally archived weather forecasts, and a GPU.
   - *Risk:* worse calibration. Fine-tuning also has [open bugs](https://github.com/amazon-science/chronos-forecasting/issues/586).

No repo files were changed.
