# Architecture roadmap (Claude plan)

Last updated: 2027-01-02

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
stale. Later that day the user moved all of Editor mode, the panel included,
before semester start (see Timeline). The to-do leftovers and the parts after
semester start become contributor issues.

## The parts

| Part | What changes | Plan |
| --- | --- | --- |
| 1. Safety net | `check_pages`: opens every page in Norwegian and English, compares before and after, and checks that the Wagtail editor loads the same text visitors see. `deploy/rehearse.sh`: a rehearsal on a copy of production, on the server. Tests for what the page tree changes. Releases deployed by hand. Every deploy ends with `check_pages`. | done 2027-01-01; how-to in `docs/operations/releases.md` |
| 2. Page tree | One page type per job: `SiteRootPage`, `InfoIndexPage`, `NewsIndexPage`, `UnionIndexPage`, `ToolIndexPage`; `section` and the category colour removed; news one list; old home tables deleted. Two releases. | done 2027-01-02; the tree is in `docs/architecture/overview.md` |
| 3. React setup | Vite + django-vite, Node in CI, the dev container and (until Docker) the current server, one small example island to copy (the Editor mode switch). | `react_islands.md` |
| 4. Editor mode | Named choices in one `styles` field, React panel, grid, hero image as a block. Replaces about 7,400 lines. All of it before semester start (user, 2026-12-30). | `editor_mode_redesign.md` |
| 5. Production on Docker | The real site moves to the Docker setup the Halloween site used. React gets built inside the image, and Node leaves the server. | `docker_servers.md` (phase 2) |
| 6. Banners | Every index and category page can have a banner: simple pictures for the three main categories, abstract shapes for the rest, or an uploaded image. Styled on the new panel and saved in `styles`. The last old editor code goes. | decided 2026-12-30 (see Decisions); a plan when it starts |
| 7. Folders | `models/`: a `pages/` folder with one file per page type (`info.py`, `news.py`, `unions.py`, …), file names that say what they hold, and one import path per model; old migrations no longer tie files to their paths. Later the same for the templates: `templates/info_articles/pages/` holds the union and tool pages too. Decided 2027-01-02 (see Decisions). | models done 2027-01-02; templates: a plan when it starts |
| 8. Home page menus | The menus on the home page repeat each other and follow no system. Give them one. | not written (later) |
| 9. Union pages | A redesign of the union pages. | not written (later) |
| 10. Cards | A redesign of all cards (article, category, union, tool): one look, no category colours, and the rendering problems fixed. Decided 2026-12-30: no colours on cards. | not written (later) |
| 11. Tool pages | A redesign of the tool page. | not written (later) |
| 12. Colours | One simple colour system with a palette (and themes). Today `tokens.css` has 57 colour variables, with several names for the same colour (`--color-bright`, `--color-bg`, `--color-bg-light` and `--color-on-accent` are all `#fffff9`), and 35 colours are written straight into 7 other CSS files. The names Editor mode saves were decided 2026-12-30 (by colour, full words, `offwhite`; see `editor_mode_redesign.md`), and so were the rules that keep the jobs few (see Decisions). | not written (later) |
| 13. Location pages | A new page type, one page per place, in its own section ("Steder"). Opening hours move into the place page; events get a "Place" field. Decided 2026-12-30. | `location_pages.md` |
| 14. Leftovers | `to_fix.md` entries that no part fixes become issues. | `docs/to_fix.md` |

## What each part needs first

| Part | Needs first | Why |
| --- | --- | --- |
| Page tree | Safety net | Forward-only migrations change page types; rehearse on a production copy. |
| React setup | nothing | Tooling, plus the Editor mode switch island: the first React code on the live site. So the current server gets Node, and `deploy/deploy.sh` builds the React code before the backup and `migrate`, so a failed build stops the deploy before anything changes (user, 2026-12-30). Both go when production moves to Docker. |
| Editor mode storage | Safety net | Adds the `styles` field and the save endpoint. |
| Editor mode panel | React setup, Editor mode storage | The panel is an island that saves through the new endpoint. |
| Editor mode switch-over | Page tree, the panel, React setup | Page tree and Editor mode both change `models/pages/article.py`, `seed_dev_data`, the translation snapshot and stored English: one after the other. The React build on the server is in place from the React setup. |
| Banners | Page tree, Editor mode switch-over | Banners sit on the index pages the page tree replaces, and reuse the new panel, its `styles` field and save address (built for any page, decided 2026-12-30). Until then banner editing keeps `article_unsaved_changes.js` and four editor CSS files. |
| Folders (models) | Page tree release 2 | Moves the files release 2 changes. Before Editor mode storage, so its new files (`style_schema.py`, `colors.py`, `StylesMixin`) land in the new layout; `editor_mode_redesign.md` says where. Before semester start, while no contributor has a pull request open and before issues name file paths. |
| Folders (templates) | Editor mode clean-up | The clean-up deletes many article templates, which then don't need moving. |
| Home page menus | Page tree | Menus link to the index pages that the page tree changes. |
| Union pages | Page tree | The union pages move and their index is rebuilt in page tree release 1; redesign them after that, not twice. |
| Cards | Page tree; match Editor mode | The index and category page templates that draw cards change in both page tree releases. Editor mode already decided how cards inside articles look (`editor_mode_redesign.md`), so the redesign starts from that. |
| Tool pages | Page tree | Tools get their own section (`ToolIndexPage`) in the page tree. |
| Location pages | Page tree, Editor mode switch-over | The "Steder" section sits under `SiteRootPage`. Built on the shared article base after the Editor mode switch-over, so place pages start on the new content model and styles. Moving the opening hours is a forward-only migration: rehearse on a production copy. |
| Colours | nothing (the names Editor mode saves were decided first, 2026-12-30) | Editor mode saves colour names (like `turquoise`) in the `styles` field; the palette must keep those names. Cards and Banners use the new palette. |
| Leftovers | the part that rewrites the same code (see below) | So nobody fixes code that is about to be rewritten. |

## Timeline

```
Before semester   Safety net → Page tree release 1 → Page tree release 2 → Folders (models) → React setup
                  → Editor mode (tests → storage → report → content and migrations → panel → switch-over → clean-up)
Jan – Feb         Location pages (right after semester start) · Production on Docker
                  Contributors: news behaviour, leftovers, location page parts
After that        Banners → Folders (templates); Home page menus, Union pages, Cards, Tool pages, Colours (plan them first)
```

### Before semester start (30 December – 10 January)

The project lead and Claude, in this order, weekends included. Decided by
the user on 2026-12-30: **all of Editor mode before semester start**, before
many contributors arrive and because the user wants to write a lot of
articles soon, on the new content model. Target dates:

1. **Safety net** (by 31 December): `check_pages` with the editor check,
   the tests, `deploy/rehearse.sh` and one dry run on the server, the
   release how-to. Done 2027-01-01.
2. **Page tree release 1:** root page, unions and tools moved, category
   colour removed (by 3 January). Rehearse, deploy, run
   `move_sections_to_root`, check the redirects and menus. Done
   2027-01-01.
3. **Page tree release 2:** info and news index pages, `section` removed,
   "Siste nytt" flattened, old home tables deleted (by 5 January).
   Rehearse, deploy, run `flatten_news`, check the redirects and menus.
   Done 2027-01-02.
4. **Folders, models** (5 January, about half a day): the `pages/`
   folder, clearer file names, one import path. No migration: Django
   finds a model by app and class name. Old migrations no longer name
   app code, so `article_models.py` is gone and every file can move. Done
   2027-01-02, in one pull request with the page tree clean-up.
5. **React setup** (by 6 January): Vite, CI, the dev container, Node and a
   build step on the current server (`deploy/deploy.sh`, before the backup
   and `migrate`; `docs/operations/server_setup.md`), the example island
   (the Editor mode switch). Node must be on the server before this is
   deployed: the switch goes live with it.
6. **Editor mode rendering tests, then storage** (by 6 January): steps 1
   and 3 of its plan. The colour
   names it saves were decided on 2026-12-30. Built for any page
   (`StylesMixin`, `api/pages/<id>/styles/`), so banners plug in later.
7. **Editor mode report** on a production copy (6 January); the user sets
   the "nearest choice" thresholds.
8. **Editor mode content changes and migrations** (by 8 January): grid,
   Custom text, the hero image as a block, the card image; the content and
   style migrations; templates render from `styles`.
9. **The panel** (by 9 January).
10. **Rehearse and switch over** (10 January).
11. **Clean-up** (10 January).

The free leftover issues don't depend on anything: write them earlier, in
the waits during rehearsals, so they're ready on 11 January.

If time runs out: the clean-up can slip into the first semester week (the
old code is switched off by then), and the switch-over moves into the
first days of semester rather than being rushed. The page tree shouldn't
slip: union, category and index pages are where many issues land.

### January – February

- **Contributors:** the news behaviour (30-day rule, "Show until",
  "Earlier news"; in `docs/to_fix.md`), the location page parts
  once the models are in, and the free leftovers. Later: "Also show in".
- **Project lead and Claude:**
  - Location pages, right after semester start: the models and moving the
    opening hours (rehearsed on a production copy). The page parts become
    contributor issues after that.
  - Production on Docker, with limited server access for the devops person
    (must be done before they get any login). Node then leaves the server.

### After that

- **Banners** (decided 2026-12-30, after semester start):
  - Issues: the banner in `style_schema.py`, its template and the shapes;
    the banner's section in the panel; drawing the three pictures as SVG.
  - The project lead and Claude: the banner image field, moving today's
    banners (a report on the production copy first, then rehearsed), and
    deleting the last old editor code.
- **Folders, templates:** the same pattern as the models, in a quiet
  week, announced in advance, with no big pull requests open, since
  moving files breaks open pull requests.
- **Home page menus, Union pages, Cards, Tool pages** and **Colours:** not
  planned yet. Each gets its own plan, discussed with the user, when its turn
  comes. When they happen is open.
- **Maybe:** squash `ifi_home_app`'s 178 migrations, so test setup gets
  faster. Only if it gets slow; decide then.

## Every part

- One part at a time in production. Every risky migration is rehearsed on a
  production copy first (`deploy/rehearse.sh`) and released by hand, as in
  `docs/operations/releases.md`.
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
| Editor mode On/Off label always English | React setup (the first island is the switch) |
| `save_banner_style` says "auto"; banner style rows never cleaned up | Banners |
| Most Peoply events at Escape don't count as events at Escape | Location pages (the "Place" field replaces matching by name) |
| Move the real site to Docker; limited server access; uploads over 1 MB fail; Gunicorn's 30-minute timeout | Production on Docker |
| Tidy the link fields in the menu group editor; menus aren't cached | Home page menus |

Free from semester start: the "Sync Peoply now" button, `--after` read as
UTC, the timer for Wagtail's publishing schedule, ifiavis Sanity access, deleted Instagram posts, more thorough logs
(needs decisions first), out-of-date comments (timer, Peoply docstrings and
proxies), the ifi commands entry, an EU email service, a DeepL key for
development, union groups showing retired unions, the two union headings
in Norwegian. Also a good first issue: the Gunicorn entry is out of date
(`gunicorn` has been in `requirements.txt` since 2026-10-14); update it and
`docs/operations/server_setup.md`.

The "For future features" entries wait for the resource library and the
wiki, as that section says. `docs/wishlist.md` is for later and not part of
this roadmap.

## Decisions, part by part

Asked when the part starts. My recommendation first.

- **Safety net:** all decided 2026-12-30 (rehearsals on the server, releases
  deployed by hand, text only, the editor check with a save test,
  `check_pages` after every deploy). Done; see `docs/operations/releases.md`.
- **Page tree:** all decided 2026-12-30; done 2027-01-02. Location pages: see
  `location_pages.md`.
- **React setup:** all decided 2026-12-30, see `react_islands.md`:
  TypeScript; translations through props; built in CI and the dev
  container, on the current server with Node until production moves to
  Docker, then inside the Docker image; the first island is the Editor
  mode On/Off switch.
- **Editor mode:** the "nearest choice" thresholds, after the report (6 January).
  Decided 2026-12-30: style-only saves and publishes are marked, so the
  research totals can leave them out (see `editor_mode_redesign.md`,
  "Saving and publishing").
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
- **Banners:** all decided 2026-12-30. Visual:
  https://claude.ai/artifact/WzaaZxJRLSEU6KbPpGnPPc
  - **Saved like article styles:** in the page's `styles` field (key
    `"banner"`), a draft until Publish, the same panel. Editor mode's
    storage is built for any page now (`StylesMixin`,
    `api/pages/<id>/styles/`, a schema that knows page types), so banners
    plug in without renaming. `PageBannerStyle` goes, and with it both
    banner `to_fix.md` entries.
  - **Figures:** a choice: Shapes (default), Social, Practical, Academic,
    None. Sosialt, Praktisk and Akademisk are set to their picture once.
    Adding a picture later is one SVG in `static/images/banners/` and one
    line in the list of pictures. Claude's drafts are placeholders; drawing
    them is an issue.
  - **Shapes:** worked out on the server from the page's id: each page its
    own mix, the same every visit, no script (`title_banner.js` and the
    dots go). Shapes never use the banner's own colour.
  - **Uploaded image:** a banner image field in Wagtail's page editor (it's
    content), for every page with a banner, the main categories too. It
    replaces the colour and the figures; the title sits over it with a dark
    shade.
  - **The other choices:** Banner On/Off (off by default), Colour (Site
    colour by default, so themes change it; the palette; Custom), Height
    Short/Medium/Tall, Title size Small/Normal/Large, Title colour Auto or
    a colour. Width and free numbers go.
  - **Site colour** follows the theme's accent, so unlike the other
    colours it's chosen by role. It's a choice that adapts, like Auto and
    Transparent. As the default nothing is saved; its stored name is
    decided when banners are built.
  - **Which pages:** every index and category page (Info, News, Unions,
    Tools, Categories, later Places), through one shared mixin. The tool
    index, new in page tree release 1, has no banner until then (decided
    2026-12-30), so there's one fewer old banner to move.
  - **Moving today's banners:** colour codes that match a palette colour
    get its name, others become Custom; height and title size to the
    nearest step; width dropped; figures start as Shapes.
- **Folders:** folders inside `ifi_home_app` or separate Django apps? Folders
  inside the app. Moving models to another app changes their content types
  and table names, which stored English, revisions and log entries point at:
  the same risk as the page tree, for little gain.
  - Layout (the user, 2027-01-02): folders by kind of file, with file
    names that say the feature (a `pages/` folder), not a folder per
    feature. It's Django's usual layout, `views/` already works this way,
    and `unions/` and `tools/` would each hold one file. Renaming the files
    in place was the other choice; it leaves union and tool pages in
    `models/article/`.
  - Models (the user, 2027-01-02): code outside `models/` imports a model
    from `ifi_home_app.models` and a helper from its file; `translation/`
    imports from the file, since the models load it. Renamed
    `home_models.py` → `home_board.py`, `site_models.py` →
    `header_message.py`, `glossary_models.py` → `glossary.py`.
  - Editor mode code (the user, 2027-01-02): the old code has "old" in
    its name (`models/old_editor_style/`, banner models included, and
    `views/old_editor_views.py`), deleted whole with the banners; the new
    code goes by kind (`editor_mode_redesign.md`, "Where the code goes").
    The other choices: leave it as it was, or one folder for old and new.
  - Old migrations (the user, 2027-01-02): they no longer name app code,
    so no file is tied to its path. Mixins taken out of their `bases=`,
    0149 a no-op, `article_models.py` deleted, page mixins are abstract
    models, and `test_migration_paths.py` keeps it so
    (`docs/claude/context/migrations.md`). Squashing was the other
    choice: bigger, and it wouldn't stop new ties.
