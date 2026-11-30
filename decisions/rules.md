# Decisions

When a choice comes up during work, size the effort to the decision. Do not stop to ask the user for something you can settle.

1. **The user's stated wish comes first.** If the user already said what they want, do it. If you see a real problem, raise it once with a recommendation. If the user insists, build it and do not argue again.
2. **Check the log.** If `.decisions/log.md` holds the same decision, follow it.
3. **Pick the level with two questions:** can it be undone easily, and how much work is lost if it is wrong?
   - **Just decide:** easy to undo and cheap to redo (naming, file layout, which helper). Pick, say so in one line, continue.
   - **Quick pass:** easy to undo, but it touches users or costs more than about an hour to redo. Use the `decisions:decide` skill.
   - **Full council:** hard to undo, or it changes scope, architecture or priorities. Use the `decisions:decide` skill.
4. **When unsure of the level, go one level down.**
5. **Always confirm with the user once, then proceed:** irreversible or destructive actions, security, spending money.
6. **Keep the record lean.** Log the options and the recommendation; a council also logs each seat's vote with a one-line reason. A concern is not a veto.
