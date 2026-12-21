---
name: decide
description: Make a project decision with effort sized to its cost - a quick pass, or a council of Skeptic, Visionary and Operator seats with a Chair. Use when a choice is hard to undo, changes scope, architecture or priorities, or touches users, and before asking the user a question you could settle from the project profile. Also use to create or update the project profile ("set up decisions", "build the decision profile") or to add a stakeholder persona.
---

# Decide

The council advises. The user decides. The default answer to what the user wants is yes; the council's job is "how do we do this well", not "should we".

Project files (create the directory on first write):

| File                            | Content                                                                   |
| ------------------------------- | ------------------------------------------------------------------------- |
| `.decisions/profile.md`         | User types, ranked priorities, constraints, non-goals, stated preferences |
| `.decisions/personas/<slug>.md` | One stakeholder seat per file                                             |
| `.decisions/log.md`             | Append-only decision log                                                  |

## 1. Before anything

1. If the user already stated what they want for this choice, do it. The only exception is a hard-stop item (step 5). Log it (step 6) only if it would have been a quick-pass or council decision, or if you raised a concern.
2. Grep `.decisions/log.md` for the topic. If the same decision is logged, follow it and stop.
3. State the decision in one sentence and list the options. For a structured question, the options are exactly the ones offered.

## 2. Pick the level

Ask two questions: can it be undone easily, and how much work is lost if it is wrong?

| Level        | When                                                                     | What runs                                                  |
| ------------ | ------------------------------------------------------------------------ | ---------------------------------------------------------- |
| Just decide  | Easy to undo, cheap to redo                                              | Nothing. Pick, say so in one line, continue. No log entry. |
| Quick pass   | Easy to undo, but touches users or costs more than about an hour to redo | Step 3                                                     |
| Full council | Hard to undo, or changes scope, architecture or priorities               | Step 4                                                     |

When unsure, go one level down. A wrong reversible choice is cheap to fix.

## 3. Quick pass

Do this yourself, with no subagent. Read `.decisions/profile.md` if it exists. Write four lines: the options, the pick with a one-line why, the main risk with its mitigation, the first step. Then go to step 5.

## 4. Full council

One round only. Seats never see each other's answers, and the council never runs twice on one decision.

0. Before dispatching, note the option you would pick yourself. It goes in the log as `Own pick`, and it is the only measure of whether the council earns its cost.
1. Dispatch three `decisions:seat` agents in one message so they run in parallel. Each brief holds: the role (`skeptic`, `visionary` or `operator`), the decision sentence, the options, the known facts, and the absolute project root.
2. If the decision touches a user group, add at most two persona seats: `decisions:seat` with `role: persona` and the persona file path. Pick personas by the `decides:` line in each file. If no persona covers the group and a profile exists, write a new persona file first (see "Personas").
3. Skip the Chair only when the Skeptic and the Operator both returned, every seat picked the same option, none reported a missing fact, and the Skeptic's risk names a mitigation. Then take that pick, the Skeptic's risk and the Operator's first step. Otherwise dispatch `decisions:chair` with the decision, the options, every seat's answer verbatim, and the project root. Keep each seat's `Pick` and one-line `Reason` in both paths; step 6 records them. When the Chair runs, its `Why` becomes the `Recommendation`; otherwise the agreed pick plus its one-line reason does.
4. Time cap: if a seat has not returned after about two minutes, continue without it. If the Chair has not returned, take the Operator's pick, the Skeptic's risk and the Operator's first step; the Operator's `Reason`, shortened to 12 words, becomes the `Recommendation`. If the Operator or the Skeptic is also missing, send the decision to the user with the picks that did return.

Do not research before or during the council. Seats work from the brief, the profile and the log. A seat that lacks a fact says so. If that fact changes the pick, the Chair sends the decision to the user.

## 5. Act on the result

Send the decision to the user, with the recommendation attached when one exists, when any of these holds:

- The Chair says `send to user`.
- A seat reported a missing fact that changes the pick (the Chair decides this).
- The pick is irreversible or destructive, touches security, or spends money. Ask for confirmation once, then proceed.

Otherwise act on the pick, starting with the smallest reversible step.

Tell the user what was decided in at most five lines. Do not show only the result:

```
Options: <a> / <b> / <c>
Recommendation: <pick> — <one-line why>
Debate: skeptic <pick> (<reason, 12 words or fewer>) · visionary <pick> (<reason>) · operator <pick> (<reason>)
Risk: <risk and its mitigation>
First step: <smallest reversible step>
```

- A quick pass omits `Debate` and keeps the other four lines.
- Write one line per seat. Never paste the full seat answer; shorten each `Reason` to 12 words or fewer.
- A seat that did not answer is `<role>: no answer`. Do not drop it silently.
- Name persona seats by their slug.
- A concern is not a veto. If the user's wish carries a real risk, recommend it with the mitigation.

If you raise a concern about something the user wants, raise it once. If the user insists, build it. Record the preference in `.decisions/profile.md` under `## Stated preferences` so it is not raised again.

## 6. Log it

Append to `.decisions/log.md` for quick-pass and council decisions, and for user-stated choices at those levels:

```markdown
## <YYYY-MM-DD> <decision in one line>

- Level: quick | council | user-stated
- Options: <a> / <b> / <c>
- Recommendation: <pick> — <one-line why>
- Debate:
  - skeptic: <pick> — <reason, 12 words or fewer>
  - visionary: <pick> — <reason, 12 words or fewer>
  - operator: <pick> — <reason, 12 words or fewer>
  - persona <slug>: <pick> — <reason> (only when a persona seat ran)
- Picked: <option> (by: agent | council | user)
- Risk: <biggest risk and its mitigation>
- First step: <smallest reversible step>
- Concern raised: yes | no
- Own pick: <option you noted before the council> (council entries only)
- User verdict: <kept | overrode to <option>> (add later, when the user reacts)
```

- A quick pass records `Recommendation` but no `Debate` lines.
- A `user-stated` entry has no `Debate` lines. It records `Recommendation` only when a concern was raised.
- When the Chair says `send to user`, record `Recommendation: none, sent to user`.
- `Recommendation` is the council's or agent's advice. `Picked` is what was done; it differs only when the user overrode the advice.
- Keep each `Debate` line to one seat and its shortened reason. Never paste the full seat answer. A seat that did not answer is `<role>: no answer`.

## Is the council worth its cost?

A council costs three to six subagent runs (three seats, up to two personas, the Chair); deciding alone costs a few lines. The council only pays when it changes the pick and the change holds.

When the user asks, or after every ten new council entries in `.decisions/log.md`, count them:

- **Changed:** `Picked` differs from `Own pick`.
- **Held:** a changed pick the user kept.

Report both counts to the user. If fewer than two in ten are changed and held, tell the user the council is not paying for itself in this project and that the quick pass should be the top level.

## Project profile

Build it when the user asks, or offer it once when a full council runs with no profile.

1. Dispatch `decisions:profile-scout` with the project root. It returns a draft and at most five questions.
2. Ask the user those questions in one batch.
3. Write `.decisions/profile.md` with these sections: `## Product`, `## User types`, `## Priorities` (ranked, highest first), `## Constraints`, `## Non-goals`, `## Stated preferences`.
4. Show the user the file path and ask them to correct anything wrong. Mark every line the user did not confirm with `(assumed)`.

## Personas

A persona is a stakeholder seat. Write one only from facts in the profile; never invent a user group.

```markdown
---
name: <slug>
decides: <one line: the kinds of decision this person cares about>
---

Who: <role, context, skill level>
Wants: <top three outcomes>
Avoids: <top three frustrations>
Trade-offs: <what they give up for what>
```

Reuse an existing persona whenever its `decides:` line covers the question.
