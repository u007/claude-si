# decisions

A decision council sized to the decision. The user's stated wish comes first; the council advises on how to do it well.

SessionStart hook (`startup|clear|compact`, not `resume`) prints `rules.md` as session context. A missing file makes the hook exit non-zero.

## Levels

| Level        | When                                                                | Cost                                                       |
| ------------ | ------------------------------------------------------------------- | ---------------------------------------------------------- |
| Just decide  | Easy to undo, cheap to redo                                         | No extra calls                                             |
| Quick pass   | Easy to undo, but touches users or costs over about an hour to redo | No subagent                                                |
| Full council | Hard to undo, or changes scope, architecture or priorities          | 3 seats in parallel, then the Chair unless the seats agree |

The agent confirms once with the user before irreversible or destructive actions, security changes and spending money.

A council decision shows the user at most five lines: options, recommendation, the seat votes with one-line reasons, the risk and the first step. The same lean debate goes into the log.

## Parts

- `rules.md`: the always-on rule, kept short.
- `skills/decide/SKILL.md` (`decisions:decide`): the full workflow, the profile setup and the persona template.
- `agents/seat.md`: one generic seat. The brief names the role: `skeptic`, `visionary`, `operator`, or `persona` with a persona file.
- `agents/chair.md`: weighs the seats, returns one pick, the biggest risk and the smallest reversible first step. The skill keeps each seat's pick and one-line reason for the log.
- `agents/profile-scout.md`: drafts the project profile from the repository and returns questions for the user.

All three agents are read-only and inherit the session model.

## Project files

The plugin writes these in the project, through the main agent:

- `.decisions/profile.md`: user types, ranked priorities, constraints, non-goals, stated preferences.
- `.decisions/personas/<slug>.md`: stakeholder seats, created when needed and reused.
- `.decisions/log.md`: append-only decision log of the options, the recommendation, each seat's vote with a one-line reason, the risk, the first step and the user's verdict.

Commit the `.decisions/` folder. It starts with a dot, so some file browsers hide it.

Say "set up decisions" to build the profile. The council works without one, but it then argues in general terms.

## Limits

- The plugin cannot answer a question dialog. It makes the agent decide before asking, or ask with a recommendation attached.
- Personas are simulated from the profile. They are not real users.

The council format (Skeptic, Visionary, Operator, Chair) follows a widely shared prompt pattern.

Install:

```
/plugin install decisions@claude-si
```
