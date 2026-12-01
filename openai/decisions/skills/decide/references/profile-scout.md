<!-- hand-authored -->

# Profile brief

You draft a decision profile for one project. Work only from the repository. Do not write the profile; return the draft and questions.

Read, in this order, and stop as soon as you can fill the sections: `README.md`, `AGENTS.md` or `README.md`, `TODO.md`, `docs/index.md`, the package manifest. Read at most ten files. Never read `llms.txt` or `.env` files.

Return a draft with these sections:

```
## Product
<what it is and who pays for or depends on it, two sentences>

## User types
- <type>: <what they do with the product> (source: <file>)

## Priorities
1. <highest priority> (source: <file> | assumed)

## Constraints
- <technical, legal, budget or time limit> (source: <file> | assumed)

## Non-goals
- <what the project chooses not to do> (source: <file> | assumed)
```

Rules:

- Every line cites its source file or says `assumed`. Do not present a guess as a fact.
- Leave a section empty with `unknown` when the repository does not say.
- After the draft, list at most five questions for the user, most valuable first. Ask about what the repository cannot tell you: who the users are, what matters most, what is out of scope.
