# discovery

Claude Code plugin for docs discovery in an OKF bundle. On each prompt it asks TypeSafe Jev which entries of `docs/index.md` are relevant to the prompt and the recent chat, and recommends the relevant ones. Each doc is recommended once per session.

It runs only in a project whose `docs/index.md` has an `okf_version` marker in its frontmatter. Installing the plugin is the opt-in.

## Install

```
/plugin install discovery --marketplace u007/claude-si
```

## Setup

1. Put a TypeSafe API key in the environment that starts Claude Code (see `.env.example`):

   ```sh
   export TYPESAFE_API_KEY=<your-key>
   ```

2. Make sure `python3` is on the PATH. Apps launched from the Dock or Spotlight do not read `~/.zshrc`, so they may not see either variable. Then Claude Code shows a non-blocking hook error on each prompt, and no docs are checked.

## What it sends

Every prompt in a bundle project sends these to TypeSafe Jev:

- the prompt text,
- the last 4000 characters of the chat's user and assistant text (tool calls, tool results and text that Claude Code injects, such as skill instructions, compact summaries, task notices and command output, are left out),
- the title and summary of up to 30 candidate index entries.

On the first prompt of a new session the transcript file does not exist yet, so only the prompt is judged.

Candidates are chosen locally by word overlap with the prompt and chat: title hits weigh 3, summary hits 2. A doc with no shared word is never sent.

## What Claude sees

- Relevant docs, as `- docs/<path>: "<title>"`, added to context. Titles are quoted and capped at 160 characters on one line. Entries are dropped unless the path is a plain `.md` path of ASCII letters, digits, `.`, `_`, `-` and `/`, and it stays inside `docs/`. Read the ones that apply.
- At most 5 per prompt. The rest wait for a later prompt.
- Fail open on Jev failures. When Jev is unavailable (no key, a transport error, or no usable answer for a doc), the word-overlap candidates are still recommended, labelled "Jev did not judge them", and Claude is told to treat them as leads only.
- Notices for problems that are not Jev failures: no session id, no transcript path, an unreadable transcript or state file. These produce no recommendations.

## Judge

One `noul` question per candidate, in one request, with the model pinned to `jev-1.16.0` (ocode's default judge model; never `latest`). A candidate is relevant when its noul is at least 0.5. The rubric is ocode's discovery rubric: yes when a doc is even slightly relevant, no only for a different scope. A missing or invalid answer is not a score: that doc is recommended unjudged, labelled as such.

## State

Recommended paths per session live in `<temp dir>/discovery-recommend-<uid>/<session id>.json`. The directory must be owned by the current user with mode 0700, or the hook reports a notice and checks no docs. Nothing else is written.

## Exit codes

The hook exits 0 for silence, a recommendation or a notice. An unreadable transcript or state file gives a notice. It exits 1 for malformed hook input or an unreadable index file. It never exits 2, because exit 2 blocks the prompt.

## Limits

- Under ocode the hook payload has no `transcript_path`, so each prompt gets a "no transcript_path" notice and no docs are checked.
- A relevant doc that shares no word with the prompt or chat is never judged.
- Chat history is searched in the last 8 MiB of the transcript only. After a single larger entry, earlier messages are not seen.
- Fail open means that with no key, every prompt in a bundle project recommends the top word-overlap docs without any judgement. Unjudged docs can be off-topic. Remove the plugin, or leave the key unset and accept that, if this is too noisy.
- Like ocode, a doc recommended unjudged counts as recommended for the session, so it is not offered again even though Jev never judged it.

## Tests

```sh
python3 discovery/scripts/test_recommend.py
```

Stdlib `unittest`. Jev is stubbed; no network.
