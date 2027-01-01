# To fix

Last updated: 2027-01-01

Bugs and work that has to be done, waiting to be turned into GitHub issues.
Features we'd like but have no plan for are in [wishlist.md](wishlist.md).
When you create an issue for one, delete it here. Paths are inside
`ifiplatform/apps/ifi_home_app/` unless they start with another folder.

## Bugs

- [ ] **The "Sync Peoply now" button runs the whole sync inside the web
  request.** If Peoply is down or slow, staff get a 500 error page after up
  to 10 seconds per union. Where: `views/event_views.py`. Fix: catch the
  error and show a message, or start the sync in the background.
- [ ] **Two "reset to default" buttons disagree** for an article's title,
  byline and intro. The block panel resets from
  `BLOCK_STYLE_DEFAULTS["article_header"]` (left-aligned, intro size 1). The
  Global editor resets from the `ArticleStyle` field defaults (centred,
  intro size 1.3). Where: `models/article/block_style.py`,
  `models/article/style.py`. Fix: pick one set of defaults.
- [ ] **Headings with the same text get the same `id`**, so the table of
  contents always jumps to the first one. Where: `_iter_toc_entries()` in
  `models/article/blocks.py`. Fix: add `-2`, `-3` to repeated ids.
- [ ] **Hand-picked union groups show retired and unpublished unions.**
  The `union_groups` cards on a `StudentUnionCategoryPage` aren't filtered
  for live or status. Where: `StudentUnionCategoryPage.get_context()`
  in `models/article/unions.py`.
- [ ] **`--after` is read as midnight UTC**, not Oslo midnight. Where:
  `management/commands/sync_peoply_events.py`.
- [ ] **Wagtail's publishing schedule never runs.** The page editor lets you
  set when a page goes live and when it expires, but Wagtail only acts on
  those dates when its `publish_scheduled` command runs, and nothing runs
  it: there's no timer in `deploy/systemd/` and nothing in the Docker setup
  (`compose.prod.yml`). So a scheduled page never goes live or expires by
  itself. Fix: a timer that runs `manage.py publish_scheduled` every few
  minutes, in both setups. Note that Wagtail's expiry unpublishes a page,
  so its address stops working.
- [ ] **Most Peoply events at Escape don't count as events at Escape.**
  The opening hours box finds today's events at a place by comparing the
  event's place with the place's "event location" ("Escape"). But the
  Peoply sync stores the street address when Peoply has one
  (`freeformAddress or locationName`), so the event's place becomes
  "Gaustadalléen 23B, 0373 Oslo". In 2026, 26 of Cybernetisk Selskab's 38
  events at Escape had an address, so the box didn't show them. Fix: also
  keep Peoply's `locationName` and match on it. Where:
  `management/commands/sync_peoply_events.py`, `location_status()` in
  `models/opening_hours.py`.
- [ ] **24 pages have a saved version that is older than the live page.**
  Found in the first rehearsal on a copy of the live site (1 January
  2027): `peoply_organization_id` on 14 union pages, `signup_url` and
  `peoply_url` on 7 events, `published_date` on 3 pages and `union_links`
  on 1. These were written to the live page without saving a version:
  `apply_peoply_match()` in `integrations/peoply_api.py` uses `.update()`
  on purpose, and older code did the same (migration 0139 for
  `union_links`). Editors normally see the live values. But reverting to
  an older version, or publishing a draft made before the value was
  written, brings the old value back. An empty Peoply id stops the sync
  for that union. Rehearsals list these as already there and don't count
  them. Fix: save a version when writing these fields, and copy the live
  values into the latest versions once.

## Features

- [ ] **Redesign the page tree: one page type per job.** Today
  `ArticleIndexPage` is the site root ("hub"), the info index and the news
  index, told apart by its `section` field, and student unions and tools
  sit inside the info articles although they are lists of their own. The
  goal (decided December 2026):
  ```
  SiteRootPage           the site root; never shown
  ├── InfoIndexPage      once
  │   ├── CategoryPage   folders, can nest
  │   └── ArticlePage
  ├── NewsIndexPage      once; news is one list of articles
  ├── EventIndexPage     once (as today)
  ├── UnionIndexPage     once; replaces StudentUnionCategoryPage
  ├── ToolIndexPage      once; replaces the "Verktøy" categories
  └── LocationIndexPage  once; places, added later (see below)
  ```
  What it involves:
  - **Wagtail can't change a page's type**, and recreating the index
    pages would give them new ids. Stored English (`SegmentTranslation`,
    keyed by content type + id), `EnglishSlug`, `Site.root_page`, menu
    links and page choosers all point at those ids. So the types are
    swapped in place by forward-only data migrations, rehearsed on a copy
    of the production database with a backup taken first.
  - **Pages move** (unions, tools, the articles in "Siste nytt") with
    one-off commands after the deploy, so Wagtail creates redirects in
    both languages. Menu links are deleted together with the page they
    point at, so the commands point them at the new index pages before
    removing an emptied category.
  - **Removed:** `section` and everything that reads it; the purple union
    card on category pages; `CategoryPage.color` (pages use the site's
    accent colour); `show_nested_tools`; the old home tables `NewsItem`,
    `StudentUnion` and `IfiTool` with the dummy data the home page creates.
  - **Two releases:** first the root, unions, tools and the colour; then
    the info and news indexes, `section`, "Siste nytt" and the old home
    tables.
  - **After them, as issues:** news is current for 30 days (or until an
    optional "Show until" date) and then moves to an "Earlier news" list;
    an "Also show in" field so an article can show in more categories.
  - **Location pages** (one page per place, with opening hours and
    upcoming events) come after semester start, as their own piece of
    work.
  - Update `seed_dev_data`, the menus, the dashboard guide
    (`templates/wagtailadmin/home/guide.html` describes the tree), and
    `overview.md`, `articles.md`, `unions_and_tools.md`, `menus.md`,
    `events.md`, `opening_hours.md`.

- [ ] **Tidy the link fields in the menu group editor.** (The broken
  "Links" panel was fixed by renaming `prefix` to `label_prefix`.) Each
  link shows five full-width fields: label, page, URL, description,
  label prefix. Possible improvements:
  - put page and URL side by side (`FieldRowPanel`), since only one of
    them may be filled
  - move `label_prefix` before `label`, the order they appear on the site
  - add help texts saying `label_prefix` and `description` only show on
    the home page shortcuts

  Where: `panels` on `MenuGroupLink` and `MenuGroup` in `models/menus.py`.
- [ ] **Ask ifiavis for read access to their Sanity content.** The
  homepage's >OUTPUT magazine box gets its issues by reading the
  ifiavis.no/utgaver page. That breaks if they redesign the site. Their
  site runs on Sanity (project `z7zut3cm`, dataset `production`), and a
  read-only API token or a public dataset would give us the same data in
  a stable form. Fix: contact the ifiavis team, then replace the page
  reader with a Sanity query.

- [ ] **Ifi Instagram: posts deleted on Instagram stay on our site.** The
  sync only reads each account's 12 newest posts, so a stored post that is
  deleted on Instagram stays in the feed until newer posts push it out,
  which can take weeks for a quiet account. Fix: when a stored synced post
  is missing from the account's newest posts, check whether it still
  exists and hide it if it's gone. Where:
  `management/commands/sync_instagram_posts.py`.

## For future features

Problems that don't hurt today, but will once the student resource library
(documents, flashcards, images) and the wiki arrive. Plan for them before
those features launch.

- [ ] **Uploads will fill the server's disk.** The server has one 20 GB disk
  for Ubuntu, Docker images, the database and every uploaded file. A
  resource library can fill that within a few semesters. Fix: keep the
  database and `media` on a separate NREC volume mounted at a fixed folder
  (for example `/srv/ifiplatform-data`). An NREC volume can be made bigger
  later without rebuilding the server. If even that isn't enough, store
  uploads in object storage (NREC has S3-style storage) with the
  `django-storages` package.
- [ ] **Private documents can be downloaded without logging in.** Wagtail
  checks a document's privacy settings only when it's downloaded through
  Wagtail (`/documents/<id>/<name>`). The files themselves sit in
  `media/documents/`, and the web server hands out everything under
  `/media/` directly, so anyone with that direct link skips the check. This
  is already true today with Nginx, but it only matters once something is
  uploaded as login-only. Fix: make the web server refuse `/media/documents/`
  (one line in the Nginx or Caddy config), as Wagtail's docs recommend.
- [ ] **Upload size limits must be chosen on purpose.** Lecture slides and
  scanned notes can be large, and there are several limits in different
  places: the web server (Nginx today allows only 1 MB, see Server below),
  and Wagtail's image limit (`WAGTAILIMAGES_MAX_UPLOAD_SIZE`, 10 MB by
  default, not set in `ifiplatform/ifiplatform_project/settings.py`).
  Wagtail has no limit of its own for documents. Fix: decide the largest
  file we accept, set every limit to match, and write down where they are.
- [ ] **Media backups will become huge.** `deploy/backup/backup_db.sh` makes
  a full `.tar.gz` of all of `media` every day, plus one before every
  deploy, and keeps 14 days of them. That's 14 or more complete copies of
  every uploaded file on the backup volume. Fix: copy media with `rsync`,
  which only copies new and changed files, and keep the 14-day history for
  the database dumps.
- [ ] **Wiki history will fill the database.** Wagtail saves a full copy of
  a page every time someone saves it, and keeps them forever. A busy wiki
  makes many copies. Fix: decide how long history is kept, and run
  Wagtail's `purge_revisions --days=<N>` as a scheduled job.
- [ ] **Content must never be committed into a `static/` folder.** Uploaded
  material (PDFs, images, flashcard pictures) belongs in Wagtail, where it
  ends up in `media`. `static/` is only for the CSS, JS and icons that
  developers write. Files committed there are copied into every build and
  every deploy. Fix: write this rule in the contributing docs when the
  library is built.

## Safety and cleanup

- [ ] **More thorough logs across the site.** There is little record of
  who did what. Wagtail logs page actions and the Django admin logs its
  own changes, but nothing logs logins, failed logins, group and
  permission changes, account deletions or data exports. Idea: an audit
  log for these. Logs are personal data too (usernames, IP addresses), so
  decide how long they're kept, and never log research data (see
  [research/data_handling.md](research/data_handling.md)).
- [ ] **Some style save endpoints accept any number.** `save_quick_style`
  (`content_side_padding`), `save_header_style` (font sizes, padding) and
  `save_toc_icon_style` have no range check, unlike `save_block_style` and
  `save_hero_image_style`. Only editors can call them. Where:
  `views/article_views.py`.
- [ ] **Style rows are never cleaned up.** `ArticleStyle`,
  `ArticleBlockStyle` and `PageBannerStyle` rows stay behind when a page or
  block is deleted, and `get_or_create` writes to the database during a
  normal page view. Where: `models/article/style.py`,
  `models/article/block_style.py`, `models/page_mixins.py`.
- [ ] **Menus aren't cached.** `get_menu()` makes several queries per group
  and per link, on every page, three times on the home page. Only worth
  doing if pages feel slow. Where: `models/menus.py`.
- [ ] **Tool card markup is copied.** `article_index_page.html` and
  `article_category_page.html` write the tool card inline instead of
  including `info_articles/partials/tool_card.html` (the category version
  adds an "In <subcategory>" label). Fix: give the partial an optional
  label and include it.

## Translations

- [ ] **Every page says it's in English.**
  `ifiplatform/templates/global_base.html` has `<html lang="en">` typed in,
  so Norwegian pages tell screen readers and search engines they're English.
  A screen reader then reads the Norwegian text with an English voice. Fix:
  `{% get_current_language as LANGUAGE_CODE %}` and
  `<html lang="{{ LANGUAGE_CODE }}">`.
- [ ] **The Editor mode "On/Off" label is always English.**
  `static/js/article_editor_mode.js` replaces the translated text with
  hard-coded English.
- [ ] **Images with text in them can't get an English version.** Every
  image is shared between Norwegian and English, so a poster or diagram
  with Norwegian writing on it stays Norwegian on the English site.
  Possible fix: an optional "English version" image field next to images,
  used on `/en/` when set.
- [ ] **Search needs an English index.** The site has no public search
  today. If it gets one later, Wagtail's search index will only hold the
  Norwegian text, since English isn't stored as pages, so English search
  needs its own index of the translated text.
- [ ] **Two union headings are Norwegian in the code.** "Programspesifikke
  foreninger" and "Andre foreninger" are Norwegian `{% trans %}` strings in
  `studentunion_category_page.html`, while every other heading is English.

## Out-of-date comments and help texts

- [ ] `ArticleIndexPage.section` help text (`models/article/pages.py`) says
  it keeps news out of the side menu. Menus don't use `section` any more.
- [ ] `deploy/systemd/sync-peoply-events.timer`: `Description=` says
  "plus 14:00", but it also runs at 16:00.
- [ ] `sync_peoply_events` and `check_peoply_union_matches` docstrings say
  the timer runs "every 6 hours", without the weekday runs.
- [ ] `ArticleStyle` help texts name `article_page.css` and
  `category_page.css`, which don't exist (the real files are
  `article_layout.css`, `article_header.css` and `page_title.css`).
- [ ] `save_banner_style` says blank or 0 means "auto". There is no auto;
  blank falls back to a fixed default.
- [ ] Template comments say `.union-group-row` is in `category_card.css`
  (it's in `05_objects/category_layout.css`), and the union and tool card
  partials point to `article_models.py` (the blocks are in
  `models/article/blocks.py`).
- [ ] Some admin and model docstrings say "three" Peoply mismatch proxies;
  there are four.

## ifi commands

Decisions to come back to once the planned ifi changes are built.

- [ ] **Pull requests without an issue: check the consequences.** The plan
  lets `ifi pull-request` go on without an issue number (press Enter).
  Then:
  - the pull request closes no issue, so nothing on GitHub links the work
    to a task
  - no issue means no Trello card (cards are made from issues by
    `.github/workflows/trello_sync.yml`), so the work doesn't show on the
    board
  - students may skip step 1 in CONTRIBUTING.md (pick an issue and say
    you're taking it), so two people can end up doing the same work

  Ways to soften it: only allow "no issue" for some branch types (task,
  docs, ci), or ask "Most changes should have an issue. Sure? (y/n)".

## Server

- [ ] **Move the real site to the Docker setup.** The Halloween mock site
  already runs on it ([operations/docker_server.md](operations/docker_server.md)).
  `ifiplattform.no` still runs the old setup in
  [operations/prod_server.md](operations/prod_server.md). The research
  databases will need an init script in `compose.prod.yml`.
- [ ] **Limited server access for the devops person.** Today the only
  login is `ubuntu`, which has full root, so it can read `.env` and every
  database, including the research data. The devops person only needs to
  restart services, read logs and check the server. Idea: their own Linux
  user and SSH key, with:
  - a short sudo list (restart services, `systemctl status`). Never
    commands that can open an editor, a pager or a shell, such as
    `sudo journalctl`, `sudo nano`, `sudo systemctl edit`,
    `sudo -u postgres psql` or `sudo apt`.
  - logs through the `systemd-journal` and `adm` groups instead of sudo
  - no access to `/home/ubuntu` (code and `.env`), `/mnt/backups` or the
    database
  - not a member of the NREC project, since the console, snapshots and
    volumes get around Linux users

  Also: with Docker, anyone in the `docker` group is root. A restart then
  needs an exact sudo rule for the one `docker compose` command. (The
  deploy key and code getting into `main` are already handled, see
  [operations/access_and_handover.md](operations/access_and_handover.md#protecting-main-and-the-deploy-key).)

  Do this together with the Docker move, since the details differ, but
  it must be done before the devops person gets any access, even if the
  Docker move is late. Until then they get no server login: the Sikt
  application says only the student can reach the research data, and
  root can read it (see
  [research/data_handling.md](research/data_handling.md), question 1).
- [ ] **Maybe switch to an email service in the EU/EEA.** Account emails
  (verification, password reset) go through Resend (`smtp.resend.com`),
  an American company, so email addresses are sent to the USA. That's
  allowed for now: Resend is certified under the EU-U.S. Data Privacy
  Framework, its data processing agreement applies to every account, and
  the privacy policy names it. The "Services that handle your data" page
  (`/account/data_processors`) says Resend is certified, so
  check once a year that it's still on the
  [Data Privacy Framework list](https://www.dataprivacyframework.gov/list).
  Don't add a tracking subdomain in Resend: it turns on click (and maybe
  open) tracking, which the policy doesn't mention. An EU provider would
  keep the addresses in the EU and not depend on the framework lasting.
  To switch: pick a provider in the EU/EEA, change
  `EMAIL_HOST`, `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD` in `.env`, add
  the provider's SPF and DKIM DNS records, and send a test email. Then
  update the privacy policy and the "Services that handle your data" page
  (and their Norwegian text in `django.po`) and the Email row in
  [operations/access_and_handover.md](operations/access_and_handover.md).

From [operations/server_setup.md](operations/server_setup.md#notes-and-known-issues):

- [ ] **Gunicorn isn't in `requirements.txt`.** It was installed on the
  server by hand. Pin the server's version (`venv/bin/pip show gunicorn`).
- [ ] **Uploads over 1 MB probably fail** with "413", because Nginx has no
  `client_max_body_size`. Test with a large image in the Wagtail admin.
- [ ] **Gunicorn's timeout is 30 minutes** (`--timeout 1800`). The usual
  value is 30–120 seconds. It was raised for machine-translating a whole
  subtree inside the web request; that now runs from the
  `ifiplatform-translate` timer, so the long timeout can probably go.
  Check that nothing else needs it (the "Sync Peoply now" button runs in
  the request too, see Bugs).
- [ ] **Local dev and production share one DeepL account.**
  `sync_deepl_glossary` replaces the glossary by name, so running it
  locally gives prod's `DEEPL_GLOSSARY_ID` a deleted glossary, and DeepL
  then fails with 404 until prod's `.env` is updated. Fix: a separate
  DeepL key for development (or none: without a key nothing is sent).
