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

EXP-057 was drafted on 2027-01-01. Its Method and its table builder were reviewed that day by a fresh Claude subagent, whose findings are worked in. The engineer approved it that day.
