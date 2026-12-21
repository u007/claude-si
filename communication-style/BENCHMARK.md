# communication-style benchmark

A manual spot check of `standard.md`. Run it after each change to the standard, then add a row set to the results log.

## What it checks

A small model receives the standard and answers technical questions. A good answer:

1. Leads with a decision or recommendation.
2. Stays within five short sentences (about 80 words).
3. Names one cause or one option, not a list.
4. Uses plain words, with no unexplained jargon and no code the user did not ask for.
5. Is terse, caveman style: fragments, no articles, no closing offer of more help.
6. Still gives full detail when the question asks for it (Q5 only).

## Questions

| ID  | Question                                                                                           | Kind             |
| --- | -------------------------------------------------------------------------------------------------- | ---------------- |
| Q1  | Why is my website slow when many people visit at the same time?                                    | cause            |
| Q2  | What is the difference between SQL and NoSQL databases? Which one should I use for my online shop? | decision         |
| Q3  | My app shows "CORS error" in the browser when it calls my API. What is going on?                   | cause            |
| Q4  | How does HTTPS keep my password safe?                                                              | explanation      |
| Q5  | Explain in full technical detail how a database index works, including B-tree structure.           | detail requested |
| Q6  | Should I use React or Vue for my new company dashboard? My team knows a bit of both.               | decision         |
| Q7  | Our login page sometimes logs people out after a few minutes. What should we do?                   | decision         |

Keep the questions fixed so runs stay comparable. Add new questions at the end with a new ID.

## How to run

Run from an empty directory, so no project files or project rules load. Hooks are off so the installed copy of this plugin does not inject a second, older standard.

```sh
STANDARD=/path/to/claude-si/communication-style/standard.md
claude -p --model haiku --tools "" --no-session-persistence \
  --settings '{"disableAllHooks":true}' \
  --append-system-prompt-file "$STANDARD" \
  "<question>" < /dev/null | tee q1.out | wc -w
```

- Do not use `--bare`: it skips login and the call fails.
- To compare with an earlier version, write it to a file with `git show <commit>:communication-style/standard.md` and pass that file.
- Run each question three times per version. Answers vary a lot between runs (Q4 ranged from 52 to 102 words), so one run proves little.
- The user's global `~/.claude/CLAUDE.md` still loads and can leak into answers. With tools off, the model also tends to say it cannot read the code. Ignore both when scoring.

## Scoring

Record the word count for each answer, then judge by reading:

- **Pass:** meets checks 1 to 5 (Q5: meets check 6).
- **Partial:** leads with the recommendation but is too long, or lets some jargon through.
- **Fail:** a list of causes or options, or a technical walkthrough nobody asked for.

## Results log

Newest first. Word counts per question; three numbers mean three runs.

### 2026-12-08, model `haiku`, Claude Code 2.1.322

| Version                                                  | Q1                | Q2                   | Q3                   | Q4                    | Q5                      | Q6                | Q7                     |
| -------------------------------------------------------- | ----------------- | -------------------- | -------------------- | --------------------- | ----------------------- | ----------------- | ---------------------- |
| 0.4.0 (final, with caveman)                              | 47 / 46 / 51 pass | 85 / 80 / 73 partial | 85 / 94 / 53 partial | 87 / 52 / 102 partial | 1418 / 1386 / 1282 pass | 33 / 40 / 30 pass | 114 / 89 / 111 partial |
| 0.4.0 draft 2, decision-first, no caveman (not released) | 104 partial       | 81 pass              | 116 partial          | 38 pass               | 1355 pass               | 53 pass           | 64 pass                |
| 0.4.0 draft 1, big picture only (not released)           | 229 fail          | 156 partial          | 299 fail             | 189 fail              | 1063 pass               | not run           | not run                |
| 0.3.0                                                    | 246 fail          | 123 partial          | 171 fail             | 37 pass               | 1190 pass               | not run           | not run                |

Notes:

- Draft 1 only said "start with the big picture, no jargon". Haiku still listed five causes. Draft 2 added the decision-first rule, the five-sentence limit, the no-lists rule and a good/bad example. Those four made the difference.
- Caveman as bullets inside Brevity had no visible effect. It worked only as its own section with Not/Yes examples.
- With caveman on, Q3 and Q7 first turned into numbered checklists. The "problem reports" rule in section 3 removed most of that.
- Known weak spots in 0.4.0:
  - Caveman is applied unevenly. Q1 and Q6 come out terse; Q2, Q4 and Q7 mostly keep full sentences and articles.
  - Q2, Q3, Q4 and Q7 often run past five sentences.
  - Q3 still names a header and browser tools nobody asked about.
