# docs/claude/ — notes, plans and drafts by and for AI agents

Last updated: 2026-12-15

Everything in this folder was written by Claude (or another AI agent) and is
not documentation for people. People should start at the root
[README.md](../../README.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md).
The human docs never link here. The one exception is the root README's link
to [drafts](#drafts).

| Folder | What it is | Lifetime |
| --- | --- | --- |
| [context/](#context) | Why the code looks the way it does, one note per source file or cluster | Permanent, kept current |
| [plans/](#plans) | Working plans for bigger tasks | Deleted when the task is done |
| [drafts/](#drafts) | First drafts of human docs, to be rewritten by hand | Moved out when finished |

Not sure where something goes? "Why this code works this way" is context.
"What we're going to build, step by step" is a plan. "A first version of a
doc for people" is a draft.

## context/

Implementation-level design rationale for an AI agent working in this
codebase.

### Why this exists

Several source files used to carry very long inline comments and
docstrings: multi-paragraph explanations of *why* a piece of code looks the
way it does, edge cases it handles, history behind a decision, gotchas that
would cause a silent bug if "cleaned up" without understanding them. That
detail is useful context for an AI changing the code, but it made the code
harder for a human to read at a glance.

So the code stays short and readable, and the deeper "why" lives here. Each
source file that needs it links to its note with a one-line pointer, e.g.:

```python
"""Per-block style overrides and their effective-value resolution.

Design rationale/history: docs/claude/context/article_block_style.md"""
```

A context note is not a draft of anything and never "graduates" into a
human doc. Think of it as the extended footnotes a human reader would skip
but an agent editing the code should read first.

### Conventions

- One file per source file or tightly-related cluster of files, named
  after what it documents (e.g. `event_models.md` for
  `ifi_home_app/models/event/`, `article_style_and_page_mixins.md`
  for the two files it covers together).
- The source file itself gets a short pointer comment/docstring back here
  — never the reverse-only link. A reader starting from the code should
  always be one line away from finding the deeper context; a reader
  starting here doesn't need to be pointed back.
- Write for an agent that hasn't seen this conversation: state the file/
  function/field being discussed by name, not "this" or "the above."
- When you trim a comment out of a source file into one of these notes,
  keep enough in the code to know *that* deeper context exists and where —
  never leave a change with zero trace, since that's indistinguishable
  from the reasoning simply never having been written down.
- Every note starts with a `Last updated: YYYY-MM-DD` line and a
  `Covers:` line listing the source files that point to it (repo-relative,
  comma-separated). Keep both current. The stale check that uses them is
  in the root `CLAUDE.md`. A wrong note is worse than no note: fix or
  delete it.
- If a human doc in `docs/` already explains something, don't repeat it
  here. Point the code at the human doc instead, or add the missing detail
  to the human doc.
- Not everything moves here. A short comment that's genuinely necessary
  to understand non-obvious or complicated logic right where it happens —
  a tricky edge case, a non-obvious ordering requirement, a gotcha —
  still belongs in the code itself. This folder is for the longer *why*
  and history that isn't needed just to read and safely modify the code;
  it isn't a place to default every comment to.

## plans/

Plans for bigger tasks, kept in the repo instead of only on one computer, so
the work can continue in another session or by someone else. Each plan
starts with `Last updated:` and says what it covers. **Delete a plan when
the task is done.**

## drafts/

Claude-written **first drafts of human docs**: a README-style guide, a
project-values writeup, a proposal. Not the final version of anything.
Nothing here is authoritative or meant to be linked to as if it were
finished. Each draft's `Last updated:` date shows when it was written or
last changed. The code and the project may have moved on since then, so
check the facts in a draft before you reuse them.

### Why drafts live here instead of just being the doc

Writing a first draft is often the slow part; getting from a rough draft
to something worth publishing is a smaller step. Keeping the draft in its
own folder, clearly labeled, means:

- No one mistakes it for the real, decided-on version of a policy or guide.
- Whoever picks it up can freely restructure, cut, or rewrite without
  worrying about "changing something official."
- It's obvious at a glance (by folder alone) which docs in this repo are
  finished and which are still someone's homework.

### What to do with a draft

Rewrite it by hand into the real thing — a root-level doc (`README.md`,
`CONTRIBUTING.md`, `TUTORIALS.md`) or a topic doc under `docs/` — using the
draft as a starting point, not something to publish as-is. Once rewritten,
**move the result out of this folder**; don't leave a finished doc living
here alongside the drafts. See each draft's own "Wishes & key points to
carry into the final version" section (if it has one) for what the person
who requested it said mattered most to keep.

### If you're Claude, asked to draft a new doc

Put it in `drafts/`, with the same header every existing draft uses: a
`# Title (Claude draft — reference only)` heading and a note pointing back
to this file. See [writing_guidelines.md](drafts/writing_guidelines.md) for
the tone, structure and audience this repo's docs are written for. Use
lowercase `snake_case.md` names, like the existing drafts.
