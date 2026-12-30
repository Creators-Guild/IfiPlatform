# Architecture roadmap (Claude plan)

Last updated: 2026-12-30

The big architecture changes planned in December 2026: what each part is,
what it needs first, and when it happens, before and after semester start
(Monday 11 January 2027, when contributors start picking issues). Each part
has its own plan, or gets one before it starts. Delete this file when the
last part is done. A visual version for the user (private artifact, update
it when this file changes): https://claude.ai/artifact/Rsf9YaZhDMrKkJdrYSyeqp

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
| 1. Safety net | `check_pages`: opens every page in Norwegian and English, compares before and after, and checks that the Wagtail editor loads the same text visitors see. `deploy/rehearse.sh`: a rehearsal on a copy of production, on the server. Tests for what the page tree changes. Releases deployed by hand. Every deploy ends with `check_pages`. | `safety_net.md` |
| 2. Page tree | One page type per job: `SiteRootPage`, `InfoIndexPage`, `NewsIndexPage`, `UnionIndexPage`, `ToolIndexPage`; `section` and the category colour removed; news one list; old home tables deleted. Two releases. | `page_tree_redesign.md` |
| 3. React setup | Vite + django-vite, Node in CI, the dev container and (until Docker) the current server, one small example island to copy. | `react_islands.md` |
| 4. Editor mode | Named choices in one `styles` field, React panel, grid, hero image as a block. Replaces about 7,400 lines. All of it before semester start (user, 2026-12-30). | `editor_mode_redesign.md` |
| 5. Production on Docker | The real site moves to the Docker setup the Halloween site used. React gets built inside the image, and Node leaves the server. | `docker_servers.md` (phase 2) |
| 6. Banners | Banner styling for the new index pages, on the new panel. The last old editor code goes. | not written (parked) |
| 7. Folders | Files sorted by feature (articles, unions, tools, events, home) inside `ifi_home_app`. | not written |
| 8. Home page menus | The menus on the home page repeat each other and follow no system. Give them one. | not written (later) |
| 9. Union pages | A redesign of the union pages. | not written (later) |
| 10. Cards | A redesign of all cards (article, category, union, tool): one look, no category colours, and the rendering problems fixed. Decided 2026-12-30: no colours on cards. | not written (later) |
| 11. Tool pages | A redesign of the tool page. | not written (later) |
| 12. Colours | One simple colour system with a palette (and themes). Today `tokens.css` has 57 colour variables, with several names for the same colour (`--color-bright`, `--color-bg`, `--color-bg-light` and `--color-on-accent` are all `#fffff9`), and 35 colours are written straight into 7 other CSS files. The names Editor mode saves were decided 2026-12-30 (by colour, full words, `offwhite`; see `editor_mode_redesign.md`), and so were the rules that keep the jobs few (see Decisions). | not written (later) |
| 13. Location pages | A new page type, one page per place, in its own section ("Steder"). Opening hours move into the place page; events get a "Place" field. Decided 2026-12-30, see `page_tree_redesign.md`. | `page_tree_redesign.md` for now |
| 14. Leftovers | `to_fix.md` entries that no part fixes become issues. | `docs/to_fix.md` |

## What each part needs first

| Part | Needs first | Why |
| --- | --- | --- |
| Page tree | Safety net | Forward-only migrations change page types; rehearse on a production copy. |
| React setup | nothing | Tooling only. |
| Editor mode storage | Safety net | Adds the `styles` field and the save endpoint. |
| Editor mode panel | React setup, Editor mode storage | The panel is an island that saves through the new endpoint. |
| Editor mode switch-over | Page tree, the panel, a React build on the server | Page tree and Editor mode both change `models/article/pages.py`, `seed_dev_data`, the translation snapshot and stored English: one after the other. The panel is the first React code on the live site; until production moves to Docker, the current server gets Node and `deploy/deploy.sh` builds it (user, 2026-12-30). |
| Banners | Page tree, Editor mode switch-over | Banners sit on the index pages the page tree replaces, and reuse the new panel. Until then banner editing keeps `article_unsaved_changes.js`, `article_editor_mode.js`, the switch and four editor CSS files. |
| Folders | Page tree; best after the Editor mode clean-up | Folders follow the new tree, and deleted files don't need moving. |
| Home page menus | Page tree | Menus link to the index pages that the page tree changes. |
| Union pages | Page tree | The union pages move and their index is rebuilt in page tree release 1; redesign them after that, not twice. |
| Cards | Page tree; match Editor mode | The index and category page templates that draw cards change in both page tree releases. Editor mode already decided how cards inside articles look (`editor_mode_redesign.md`), so the redesign starts from that. |
| Tool pages | Page tree | Tools get their own section (`ToolIndexPage`) in the page tree. |
| Location pages | Page tree | The "Steder" section sits under `SiteRootPage`. Built on the shared article base so Editor mode covers it; if it lands before the Editor mode switch-over, the switch-over converts place pages too. Moving the opening hours is a forward-only migration: rehearse on a production copy. |
| Colours | nothing (the names Editor mode saves were decided first, 2026-12-30) | Editor mode saves colour names (like `turquoise`) in the `styles` field; the palette must keep those names. Cards and Banners use the new palette. |
| Leftovers | the part that rewrites the same code (see below) | So nobody fixes code that is about to be rewritten. |

## Timeline

```
Before semester   Safety net → Page tree release 1 → Page tree release 2 → React setup
                  → Editor mode (storage → report → content and migrations → panel → switch-over → clean-up)
Jan – Feb         Location pages (right after semester start) · Production on Docker
                  Contributors: news behaviour, leftovers, location page parts
After that        Banners → Folders; Home page menus, Union pages, Cards, Tool pages, Colours (plan them first)
```

### Before semester start (30 December – 10 January)

The project lead and Claude, in this order, weekends included. Decided by
the user on 2026-12-30: **all of Editor mode before semester start**, before
many contributors arrive and because the user wants to write a lot of
articles soon, on the new content model. Target dates:

1. **Safety net** (by 31 December): `check_pages` with the editor check,
   the tests, `deploy/rehearse.sh` and one dry run on the server, the
   release how-to.
2. **Page tree release 1:** root page, unions and tools moved, category
   colour removed (by 3 January). Rehearse, deploy, run
   `move_sections_to_root`, check the redirects and menus.
3. **Page tree release 2:** info and news index pages, `section` removed,
   "Siste nytt" flattened, old home tables deleted (by 5 January).
   Rehearse, deploy, run `flatten_news`, check the redirects and menus.
4. **React setup** (by 6 January): Vite, CI, the dev container, Node and a
   build step on the current server (`deploy/deploy.sh`,
   `docs/operations/server_setup.md`), the example island.
5. **Editor mode storage** (by 6 January): step 3 of its plan. The colour
   names it saves were decided on 2026-12-30.
6. **Editor mode report** on a production copy (6 January); the user sets
   the "nearest choice" thresholds.
7. **Editor mode content changes and migrations** (by 8 January): grid,
   Custom text, the hero image as a block, the card image; the content and
   style migrations; templates render from `styles`.
8. **The panel** (by 9 January).
9. **Rehearse and switch over** (10 January).
10. **Clean-up and write the issues** (10 January).

If time runs out: the clean-up can slip into the first semester week (the
old code is switched off by then), and the switch-over moves into the
first days of semester rather than being rushed. The page tree shouldn't
slip: union, category and index pages are where many issues land.

### January – February

- **Contributors:** the news behaviour (30-day rule, "Show until",
  "Earlier news"; see `page_tree_redesign.md`), the location page parts
  once the models are in, and the free leftovers. Later: "Also show in".
- **Project lead and Claude:**
  - Location pages, right after semester start: the models and moving the
    opening hours (rehearsed on a production copy). The page parts become
    contributor issues after that.
  - Production on Docker, with limited server access for the devops person
    (must be done before they get any login). Node then leaves the server.

### After that

- **Banners:** decide the open banner choices first (the prototype has a
  sample category page), then build them on the new panel and delete the last
  old editor code. With Editor mode done before semester, this can start any
  time after semester start; when is open.
- **Folders:** in a quiet week, announced in advance, with no big pull
  requests open, since moving files breaks open pull requests.
- **Home page menus, Union pages, Cards, Tool pages** and **Colours:** not
  planned yet. Each gets its own plan, discussed with the user, when its turn
  comes. When they happen is open.
- **Maybe:** squash `ifi_home_app`'s 170 migrations. That would also let
  `models/article_models.py` go (kept only because old migrations import it).
  Only if test setup gets slow; decide then.

## Every part

- One part at a time in production. Every risky migration is rehearsed on a
  production copy first (`deploy/rehearse.sh`) and released by hand, as in
  `safety_net.md`.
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
| Tool card markup is copied | Page tree release 1 (the tool cards leave category pages) |
| Most Peoply events at Escape don't count as events at Escape | Location pages (the "Place" field replaces matching by name) |
| Move the real site to Docker; limited server access; uploads over 1 MB fail; Gunicorn's 30-minute timeout | Production on Docker |
| Tidy the link fields in the menu group editor; menus aren't cached | Home page menus |

Free from semester start: the "Sync Peoply now" button, `--after` read as
UTC, the timer for Wagtail's publishing schedule, ifiavis Sanity access, deleted Instagram posts, more thorough logs
(needs decisions first), out-of-date comments (timer, Peoply docstrings and
proxies), the ifi commands entry, an EU email service, a DeepL key for
development. Also a good first issue: the Gunicorn entry is out of date
(`gunicorn` has been in `requirements.txt` since 2026-10-14); update it and
`docs/operations/server_setup.md`.

The "For future features" entries wait for the resource library and the
wiki, as that section says. `docs/wishlist.md` is for later and not part of
this roadmap.

## Decisions, part by part

Asked when the part starts. My recommendation first.

- **Safety net:** all decided 2026-12-30 (rehearsals on the server, releases
  deployed by hand, text only, the editor check with a save test,
  `check_pages` after every deploy), see `safety_net.md`.
- **Page tree:** all decided 2026-12-30, see `page_tree_redesign.md`.
- **React setup:**
  - TypeScript or JavaScript? TypeScript: the panel passes a lot of
    structured data (schema, styles), and types show contributors what each
    value holds.
  - Translations through props or a catalogue? Props: each island gets its
    strings from the template's `{% trans %}`, with no extra view.
  - Build where? Decided 2026-12-30: in CI and the dev container; on the
    current server with Node until production moves to Docker, then inside
    the Docker image.
  - The example island? The Editor mode On/Off switch: tiny, fixes the
    "always English" label on every page, and the panel builds on it.
    (`react_islands.md` suggests opening hours, which is bigger and changes
    how the box behaves.)
- **Editor mode:** the "nearest choice" thresholds, after the report (6 January).
- **Colours:** visual: https://claude.ai/artifact/BxV2aR4QjR69XypnoRvQnt
  - Decided 2026-12-30: the names Editor mode saves. Saved by colour, not by
    role (themes change the site around articles); full words
    (`turquoise`, `pink`, `purple`, `black`, `white`, `offwhite`); see
    `editor_mode_redesign.md`.
  - Suggested layers, so that the themes in `docs/wishlist.md` (dark mode,
    seasonal themes) fit later: `--palette-*` names what a colour looks
    like, `--color-*` names its job, and a theme changes some jobs. A
    theme's own colours stay in its theme file, named like the palette
    (`--palette-easter-yellow`, decided 2026-12-30). Colour codes only in
    `--palette-` lines; every job points at a palette name.
  - Rules that keep the jobs few (decided 2026-12-30). Today about 30
    job-like names drift: one job with two names (`--color-error` and
    `--color-danger`), hover shades as names, jobs for one component
    (`--color-card-bg`, `--color-event-text`), a colour used as a job
    (`--color-black`).
    1. A fixed, short list of jobs, written down with when to use each.
    2. Jobs say what something does, never which component it's in. A new
       component picks from the list.
    3. Hover shades aren't jobs: they're worked out from the job with
       `color-mix()`.
    4. Two jobs only if they could ever differ, in dark mode or a theme.
    5. Tests: a component using a job that isn't in `roles.css` fails
       (this also catches typos); a palette colour nobody uses is flagged.
    A theme can only change jobs from the list, never add one.
  - Draft list of jobs (14), finished when the part starts:
    - backgrounds: `page`, `surface` (cards and boxes)
    - text: `text`, `text-muted`, `link`
    - lines: `border`
    - brand: `accent` and `on-accent` (text on the accent), `button` and
      `on-button`, `highlight`
    - messages: `error`, `warning`, `success`
- **Production on Docker:** when, after semester start.
- **Banners:** default colour, dots, and which choices.
- **Folders:** folders inside `ifi_home_app` or separate Django apps? Folders
  inside the app. Moving models to another app changes their content types
  and table names, which stored English, revisions and log entries point at:
  the same risk as the page tree, for little gain.
