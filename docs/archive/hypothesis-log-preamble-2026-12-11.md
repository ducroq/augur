# hypothesis-log.md preamble and Open table, before thinning on 2026-12-11 (archive, unedited)

# Hypothesis Log

Provisional design decisions under observation. Each entry is a position we took where the evidence to confirm or revise it lives in the future. Different from:

- **`docs/TODO`** / GitHub issues — tasks with an owner, ready to execute
- **`docs/experiment-backlog.md`** — experiments *designed but not started*, each already pre-committed under ADR-007. Promoted into this file verbatim (adding only the run date) when work begins; if the Method needs changing first, that is a new entry with a new date, never an edit.
- **ADRs** — decisions accepted, with rationale frozen
- **`memory/gotcha-log.md`** — problems encountered & solved

Lifecycle: **open** → dormant → revisit (with evidence) → resolved (close or promote to ADR).

**How to use this file:**

- Add an entry when you take a provisional position you want to revisit later.
- Each entry has a `Review by:` date and a `Revisit trigger:` so Claude can surface due items at session start and in `/curate`.
- The **Method** field pins the falsification criterion *before* the data lands — that's the whole point. Don't loosen Method when the answer arrives; if you want to redefine the bet, open a new entry.
- A pre-committed Method is byte-pinned by `scripts/audit_registry.py` check 6: add its key to `HYPOTHESIS_PINS` in the commit after it lands. Status, results and "discharged" marks go in a dated note **after** the Method, never inside it; check 6 fails on any edit within the block.
- When an entry is resolved (ratified, revised, or no longer relevant), move it to the `## Resolved` section at the bottom with a one-line outcome.
- Keep entries tight. If an entry grows a plan, it becomes a TODO; if it grows a rationale, it becomes an ADR.

---

## Open

> **Counts: run `.venv/bin/python scripts/vintage_counts.py`.** Don't hand-count, and don't trust an "≈date" in any entry below; those dates are all stale. It counts fully realised 72-hour vintages per each entry's Method, plus the room left before the oldest one leaves `calibration_history` (30 vintage days, `MAX_HISTORY_DAYS`). Every pre-committed Method below is pinned by `scripts/audit_registry.py` check 6 (`HYPOTHESIS_PINS`); a new one is pinned in the commit after it lands. Eval-log days are h1–24 only and overcount: the 2026-11-06 hand count said 7 when 6 were fully realised.
>
> | Entry | Trigger | Status |
> |---|---|---|
> | [2026-11-06] CQR on unwidened scores | 28 post-deploy vintages (`t0 ≥ 2026-11-06 22:00`) | fix merged 2026-11-06; live check running. **No slack:** 28 plus two partial vintages fill the 30-day history, so read it the run the 28th is fully realised (the counter's room hits 0) |
> | [2026-10-28] product criterion | FM Stage 3 shadow reaches 14 vintages | **Read 2026-12-07 with EXP-041: FAIL** at h25_48 and h49_72 (registry EXP-041). The paired SE exceeds the difference in both, so Alternative 1 applies. **Engineer decided 2026-12-07: the FM shadow runs to 28 vintages, then the criterion is read again, bar unchanged.** An FM `p50` with the rule's bands (EXP-041 Alternative 2) is deferred until that read. **A pass reopens EXP-028a** (parked 2026-12-08; archive, `[2026-08-30 → parked 2026-12-08]`) |
>
> Vintage holes: count them at run time; do not trust a list here. Holes since 2026-09-14 have not been enumerated.

