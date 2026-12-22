# swarm-loop

Parallel sub-agent swarm loop over a tracked markdown todo list and progress ledger: record validation checklists, then repeat fresh verification and fixer sub-agents until every checklist item and caveat is verified or parked.

One skill, `skills/swarm-loop/SKILL.md`. Run it as `/swarm-loop:swarm-loop` in Claude Code (or `swarm-loop:swarm-loop` in ocode). With no argument it plans the request, records a checklist per todo item, and dispatches ready independent items as a parallel sub-agent swarm.

Records: the ledger's `## Todo` section is the canonical todo list; under ocode it is also mirrored to the session's persistent plan (`todowrite` / `todoread` / `todo_update`, `<project-root>/.ocode/todo/<session-id>.md`). The progress ledger at `<project-root>/.superpowers/swarm/<task-slug>/progress.md` holds the per-item acceptance checklists, the validation log with evidence for every ticked item, verification rounds, fix rounds and caveats; a per-task `.gitignore` keeps the task folder untracked. Sub-agent briefs and reports live in its `briefs/` and `reports/` folders.

Flow:

1. **Plan** — split the request into independently verifiable todo items, write each item's checklist and per-slice brief, scan for file conflicts.
2. **Swarm execute** — dispatch ready independent items as `2+` parallel sub-agent calls in one batch; the main agent runs every checklist check itself and records the evidence.
3. **Verification rounds** — fresh read-only verifier sub-agents go through each checklist item, confirm or fail it with evidence, and report potential issues/caveats; failed checks go through the serialized fixer path and fresh verifiers until every slice is `CONFIRMED`.
4. **Caveat/fix loop** — fixer sub-agents resolve open issues/caveats (overlapping files serialized) and fresh verifiers re-check changed slices; out-of-scope or user-decision caveats are parked with a ruling and reported.
5. **Exit gate** — done only when no stop awaits the user, every item has validation evidence, every slice's latest verification is `CONFIRMED`, every issue/caveat is fixed-and-verified or parked, and no fix round is open.

Guards: shared 5-round counter covering retry, verification and caveat rounds (a parallel retry batch counts as one round; 2 retries and 1 split per item), `UNVERIFIED` for failed/cancelled agents, read-only fresh-eyes verifiers, sequential handling of overlapping files, and recorded rulings instead of silent guesses.

Derived from superpowers' `subagent-driven-development` and `dispatching-parallel-agents` skills (MIT, Copyright 2025 Jesse Vincent).

Install:

```
/plugin install swarm-loop@claude-si
```
