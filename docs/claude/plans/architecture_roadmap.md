# Architecture roadmap (Claude plan)

Last updated: 2026-12-30

The big architecture changes planned in December 2026: what each part is,
what it needs first, and when it happens, before and after semester start
(Monday 11 January 2027, when contributors start picking issues). Each part
has its own plan, or gets one before it starts. Delete this file when the
last part is done.

## Goal

The project lead stops coding and hands out GitHub issues. For that the code
must be:

- **simpler:** less code, fewer special cases, one clear way to do each thing
- **more general:** a new block, page type or interactive box copies an
  existing pattern instead of inventing a new one
- **free of known debt:** the old Editor mode, the index page that does three
  jobs
- **safe to change:** tests, and a rehearsal on a copy of the production
  database before every risky migration

Decided by the user (2026-12-30): **structure first.** Before semester
start, do the changes that would make issues written against today's code go
stale. The Editor mode panel and the to-do leftovers become contributor
issues.

## The parts

| Part | What changes | Plan |
| --- | --- | --- |
| 1. Safety net | Tests for how articles, index, category and union pages render. A command that opens every live page in Norwegian and English and lists errors, for rehearsals on a production copy. | this file |
| 2. Page tree | One page type per job: `SiteRootPage`, `InfoIndexPage`, `NewsIndexPage`, `UnionIndexPage`; `section` removed. Two steps. | `page_tree_redesign.md` |
| 3. React setup | Vite + django-vite, Node in CI and the dev container, one small example island to copy. | `react_islands.md` |
| 4. Editor mode | Named choices in one `styles` field, React panel, grid, hero image as a block. Replaces about 7,400 lines. | `editor_mode_redesign.md` |
| 5. Production on Docker | The real site moves to the Docker setup the Halloween site used. React gets built inside the image. | `docker_servers.md` (phase 2) |
| 6. Banners | Banner styling for the new index pages, on the new panel. The last old editor code goes. | not written (parked) |
| 7. Folders | Files sorted by feature (articles, unions, tools, events, home) inside `ifi_home_app`. | not written |
| 8. Leftovers | `to_fix.md` entries that no part fixes become issues. | `docs/to_fix.md` |

## What each part needs first

| Part | Needs first | Why |
| --- | --- | --- |
| Page tree | Safety net | Forward-only migrations change page types; rehearse on a production copy. |
| React setup | nothing | Tooling only. |
| Editor mode storage | Safety net | Adds the `styles` field and the save endpoint. |
| Editor mode panel | React setup, Editor mode storage | The panel is an island that saves through the new endpoint. |
| Editor mode switch-over | Page tree, the panel, Production on Docker | Page tree and Editor mode both change `models/article/pages.py`, `seed_dev_data`, the translation snapshot and stored English: one after the other. The panel is the first island in production, and Docker builds it without Node on the server. |
| Banners | Page tree, Editor mode switch-over | Banners sit on the index pages the page tree replaces, and reuse the new panel. Until then banner editing keeps `article_unsaved_changes.js`, `article_editor_mode.js`, the switch and four editor CSS files. |
| Folders | Page tree; best after the Editor mode clean-up | Folders follow the new tree, and deleted files don't need moving. |
| Leftovers | the part that rewrites the same code (see below) | So nobody fixes code that is about to be rewritten. |

## Timeline

```
Before semester   Safety net → Page tree 1 → Page tree 2 → React setup → Editor mode storage
Jan – Feb         Editor mode panel (issues) · Production on Docker · report on a prod copy
Feb – Mar         Editor mode switch-over → clean-up
After that        Banners → Folders
```

### Before semester start (30 December – 10 January)

The project lead and Claude, in this order. Tight: about seven working days.

1. **Safety net** (by 2 January).
2. **Page tree step 1:** root page, unions moved (by 5 January). Rehearse,
   deploy, run `move_unions_to_root`, check the redirects.
3. **Page tree step 2:** info and news index pages, `section` removed (by
   7 January).
4. **React setup** (by 8 January): Vite, CI, the Docker dev service, the
   example island. The production build comes with part 5.
5. **Editor mode storage** (by 10 January): step 3 of its plan. Nothing
   visible changes.
6. **Write the issues** for the semester (10 January): panel pieces and free
   leftovers.

If time runs out, cut from the end: Editor mode storage can move to the
first semester week, before panel issues are handed out. The page tree
shouldn't slip: union, category and index pages are where many issues land.

### January – February

- **Contributors:** Editor mode panel pieces (each control, the selection
  layer, the bottom sheet, Vitest tests) and the free leftovers.
- **Project lead and Claude:**
  - Production on Docker, with limited server access for the devops person
    (must be done before they get any login).
  - The Editor mode report on a production copy (sets the "nearest choice"
    thresholds).
  - When the panel is ready: the switch-over (content and style migrations,
    rehearsed on a production copy), then the clean-up.

### After that

- **Banners:** decide the open banner choices first (the prototype has a
  sample category page), then build them on the new panel and delete the last
  old editor code.
- **Folders:** in a quiet week, announced in advance, with no big pull
  requests open, since moving files breaks open pull requests.
- **Maybe:** squash `ifi_home_app`'s 170 migrations. That would also let
  `models/article_models.py` go (kept only because old migrations import it).
  Only if test setup gets slow; decide then.

## Every part

- One part at a time in production. Every risky migration is rehearsed on a
  production copy first, with the safety net's page check.
- Updates its human docs, the `docs/claude/context` notes it touches, and
  `to_fix.md`, in the same pull request.
- Where it adds a pattern, it ends with a short how-to for contributors:
  adding a block type and its style choices (Editor mode), adding an island
  (React), adding a page type (Page tree). Check "Planned docs" in
  `docs/README.md` first.

## Leftovers in `to_fix.md`

Wait with these; a part fixes them or rewrites the code they're in:

| Entry | Waits for |
| --- | --- |
| Two reset buttons disagree; endpoints accept any number; article style rows never cleaned up; `ArticleStyle` help texts | Editor mode (code deleted) |
| Headings with the same text get the same id | Editor mode (`_iter_toc_entries` is rewritten for the grid; fix it there) |
| Images with text can't get an English version | Editor mode (the image block changes) |
| Editor mode On/Off label always English | Editor mode on articles, Banners on index pages |
| `save_banner_style` says "auto"; banner style rows never cleaned up | Banners |
| The page tree entry; `section` help text; union groups show retired unions; two union headings in Norwegian; template comments about union and tool cards | Page tree |
| Tool card markup is copied | Page tree step 2 (those templates change) |
| Move the real site to Docker; limited server access; uploads over 1 MB fail; Gunicorn's 30-minute timeout | Production on Docker |

Free from semester start: the "Sync Peoply now" button, `--after` read as
UTC, the menu link fields, ifiavis Sanity access, deleted Instagram posts,
menu caching, more thorough logs (needs
decisions first), out-of-date comments (timer, Peoply docstrings and
proxies), the ifi commands entry, an EU email service, a DeepL key for
development. Also a good first issue: the Gunicorn entry is out of date
(`gunicorn` has been in `requirements.txt` since 2026-10-14); update it and
`docs/operations/server_setup.md`.

The "For future features" entries wait for the resource library and the
wiki, as that section says. `docs/wishlist.md` is for later and not part of
this roadmap.

## Decisions, part by part

Asked when the part starts. My recommendation first.

- **Page tree:** a `ToolIndexPage` too? No for now; tools stay under
  categories.
- **React setup:**
  - TypeScript or JavaScript? TypeScript: the panel passes a lot of
    structured data (schema, styles), and types show contributors what each
    value holds.
  - Translations through props or a catalogue? Props: each island gets its
    strings from the template's `{% trans %}`, with no extra view.
  - Build where? In CI and the dev container now, inside the Docker image in
    production (part 5), so the server never needs Node.
  - The example island? The Editor mode On/Off switch: tiny, fixes the
    "always English" label on every page, and the panel builds on it.
    (`react_islands.md` suggests opening hours, which is bigger and changes
    how the box behaves.)
- **Editor mode:** the "nearest choice" thresholds, after the report.
- **Production on Docker:** when, between semester start and the Editor mode
  switch-over.
- **Banners:** default colour, dots, and which choices.
- **Folders:** folders inside `ifi_home_app` or separate Django apps? Folders
  inside the app. Moving models to another app changes their content types
  and table names, which stored English, revisions and log entries point at:
  the same risk as the page tree, for little gain.
