# FMEA of the experiment record

What could make a result here unusable in a paper, and what to do about it. Made on 2026-12-30, for a possible paper after mid-2027 (`docs/paper-direction.md`). It covers the record: the entries, the registry, the data and the live forecasts. It does not cover whether the models are good, or the terms for sharing data (ADR-011).

**Scores**, 1 to 5. **S**: damage to a paper (5 = the result can't be used). **O**: how likely before mid-2027 (5 = it is happening now). **D**: how hard to notice in time (5 = nothing would show it). Risk = S × O × D, at most 125. The scores are one person's estimate and only set the order of work. "After" counts what is in place since 2026-12-30.

## Failure modes

| # | What goes wrong | Evidence, checked 2026-12-30 | S | O | D | Risk | After | Action |
|---|---|---|---|---|---|---|---|---|
| 1 | Nights that chose a model are later quoted as proof that it is good | Eight experiments scored nights from t0 2026-08-25 to 12-08 (table below). The entries say so; no list did | 5 | 4 | 3 | 60 | 20 | **Done:** the table below. A paper uses the live reads and EXP-053 |
| 2 | Three live entries each have their own gates, and the paper reports whichever wins | EXP-047, 051 and 054 are read on partly the same nights. None says which comparison is the main one of a paper | 5 | 4 | 3 | 60 | 60 | **Open, engineer:** fix one main comparison before the first live read, late March 2027 at the earliest |
| 3 | The record points to a commit nobody can find | 12 rows from EXP-008 to EXP-039 cite none. 9 rows cited 4 commits that were rebased and are on no branch | 3 | 4 | 4 | 48 | 12 | **Done:** a map to the identical commits on `main`, and check 7 of `scripts/audit_registry.py`. The 12 empty rows stay empty |
| 4 | Data outside git changes or disappears | 214 files in `lab/`. They are in the daily off-site backup (last run that day, success). Nothing recorded what they should contain | 4 | 2 | 5 | 40 | 8 | **Done:** `experiments/data-manifest.json`, checked by `scripts/data_manifest.py` |
| 5 | The software changes during the live period and the files don't show it | The Chronos-2 files name the model revision, not the package version or our code. That day sadalsuud ran the versions in `requirements.lock` for the five main packages | 5 | 2 | 4 | 40 | 40 | **Open:** a nightly line with code commit and package versions. It changes the nightly job, so it needs a go |
| 6 | A reader doubts that a forecast was stored before the prices were known | The only evidence is the commit time, which our own machine sets. `main` on GitHub accepts a forced push that rewrites history | 5 | 2 | 4 | 40 | 20 | **Done:** GitHub refuses forced pushes and deletion of `main`, for administrators too. Later, consider an outside timestamp per month |
| 7 | A number in the registry doesn't match its source file | The check skipped 9 experiments that had a source file, EXP-050 to 053 among them, and all lists of numbers per day. All 629 numbers it covers now are right | 4 | 3 | 3 | 36 | 8 | **Done:** the check covers them, and a new row without a source fails. Six older rows have derived numbers; see Older rows |
| 8 | Nights are missing for a reason linked to the price, and the paper doesn't say so | A night drops out when a feed is late or a step fails. `scripts/vintage_counts.py` counts the good nights, not the lost ones or why | 3 | 4 | 3 | 36 | 36 | **Open:** a table of lost nights with the reason, ready before the first live read |
| 9 | A feed changes meaning halfway | The nightly step checks for impossible values. A change of weather model within the normal range passes. Since 2027-01-01 the German load and onshore wind forecasts are missing; only the hour counts in the night's file show it | 4 | 3 | 3 | 36 | 36 | **Open:** ask EDH to log source changes with a date |
| 10 | An analysis can't be repeated because its code was thrown away | The split of `C_all`'s error in EXP-052's entry, and the planning numbers of EXP-054 | 3 | 4 | 3 | 36 | 9 | **Done:** `scripts/error_split.py` gives the quoted 38.9, 24.8 and 33.1; `scripts/exp054_power.py`. Rule: a number in an entry has a script in the repo |
| 11 | The model weights can no longer be downloaded | 1.5 GB for the three models, only in `~/.cache`, which the backup leaves out, and on sadalsuud | 4 | 2 | 4 | 32 | 8 | **Done:** copied to `~/lab/augur/models`, in the backup and the manifest |
| 12 | The weather "as known that night" can't be rebuilt | It rests on commit times in EDH's git history (1.2 GB and growing). A cleaned-up history loses them. EDH's session was told on 2026-12-30, no answer yet | 5 | 2 | 3 | 30 | 30 | **Open:** save the list of file names and commit times next to the data, monthly |
| 13 | The standard baseline is missing from the live period | LEAR was replayed (EXP-050) and does not run live. Each night without it can be replayed, not repeated live | 4 | 5 | 1 | 20 | 4 | **Done:** live from 2026-12-31 |
| 14 | Encrypted inputs can't be opened any more | The inputs and actual prices of every live night need two keys. Where the keys are kept besides the two machines was not checked | 5 | 1 | 4 | 20 | 20 | Done 2026-12-30: the engineer has both outside the repo and confirmed they are right (`scripts/check_keys.py`) |
| 15 | A journal asks who decided and what AI did | Approvals are in `docs/archive/experiment-draft-reviews.md`, commits name the assistant. No summary | 2 | 4 | 2 | 16 | 16 | At the time of writing |
| 16 | A pretrained model has seen the prices it is tested on | Chronos-2's weights date from 2025-10-30 and the first night scored with it from December 2025. Chronos-3's card gives 2025-01-15 | 5 | 1 | 2 | 10 | 10 | None. State the dates in the paper |

## Nights used so far

| Nights (`t0`) | Read by | Use in a paper |
|---|---|---|
| 2025-12-05 to 2026-08-21 | EXP-018 to 037, tuning | Development only |
| 2026-08-25 to 2026-12-08 | EXP-038 (to 10-25), 043, 044, 047, 049, 050, 051, 052, 055, 057 | Exploratory. EXP-047 stage 1 was the first Chronos-2 read of it |
| 2026-06-06 to 2026-08-24 | EXP-052, EXP-055, EXP-057, and EXP-047's harness | Development only |
| 2026-01-29 to 2026-06-05 | EXP-053; EXP-055; EXP-057; earlier LightGBM and Chronos-Bolt experiments | Confirmation of `WM` against `C_all`: it played no part in that choice. Not fresh for Chronos-Bolt, or for Chronos-2 as such (EXP-028). For Chronos-3 against Chronos-2: used once, by EXP-055 |
| 2026-10-30 to 2026-12-01 | EXP-041, 042, live or first reads of Chronos-Bolt | For Chronos-Bolt against the rule. Too few nights to carry a claim |
| From 2026-12-29, live | EXP-047, 051 (from 12-30), 050, 054 and 056 (from 12-31) | **The main evidence.** Unread until 90 nights |

A new experiment adds its nights here.

## Older rows

EXP-018, 019, 020, 032, 033 and 035 contain derived numbers (percentages, test results, ratios) that are not in their source files. They concern LightGBM variants and speed. A paper that quotes one recomputes it first.

## Next review

Before the first live read, together with the choice of the main comparison. The open actions are in the queue in `memory/MEMORY.md`.
