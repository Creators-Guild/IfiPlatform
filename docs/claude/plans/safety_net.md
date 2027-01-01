# Safety net (Claude plan)

Last updated: 2027-01-01

Part 1 of `architecture_roadmap.md`: the checks and the release routine
that every risky change before semester start relies on (page tree
releases 1 and 2, the Editor mode switch-over). Decided with the project
lead on 2026-12-30. Delete this file when the pieces below are merged and
the release how-to is in `docs/operations/`.

Status (2027-01-01): pull request 1 (pieces 1–3, with the `fetch.py`
https fix) is merged (#98) and deployed. Pull request 2 (pieces 4–6) is
pushed, in review. The code is in `management/check_pages/`.

The dry run (`bash ~/rehearse.sh main`, 4 minutes) worked end to end,
restore included. Visitors: no errors, no changes. Editor check, all
already on the live site:
- 50 EventPages: the edit view crashed on `<br>` in `intro` (synced from
  Peoply before d380cdc, 2026-10-01). Decided: fix, in every revision too
  ("it's nice to have history"): migration `0170_fix_event_intro_br`,
  with `tests/test_event_intro_br_migration.py`. Stored English is
  unaffected: segments write both spellings as `<br/>`, same hash.
- 2 ArticlePages with empty required fields: the lead fixed them by hand.
- 24 pages with a revision older than the live page (Peoply fields and a
  few others written live-only). Decided (option a): rehearsals count only
  new editor problems. `rehearse.sh` runs `--editor-check` before too, and
  `editor_check.split_new` matches by kind and page id, with no new field
  or problem. The data itself is in `docs/to_fix.md`.
Both fixes are committed (60b2e27). The rehearsal of the branch with 0170
was clean: the 50 are gone; left are the 24, one draft, and FUI Genfors
(page 546, an empty union in `related_unions`, to fix by hand after the
deploy). Its compare showed 8 false text changes: lists with ties in their
sort (same date, same start time) came back in another order. Fixed with
`ARTICLE_ORDER` and `EVENT_ORDER` (newest created first; then by title),
tested in `tests/test_page_types.py`. Not committed yet. Next: merge pull
request 2.

Paths are relative to `ifiplatform/apps/ifi_home_app/` unless they start
with `ifiplatform/`, `deploy/` or `docs/`.

## Why

- The page tree and Editor mode use forward-only migrations that change
  page types, move pages and rewrite stored content and stored English.
  Their only way back is a backup.
- Nothing today opens every page of the real site. The tests use
  `seed_dev_data`, which doesn't have the real site's odd cases (old
  revisions, hand-made menus, English stored years apart).
- Migration 0089 is the warning: it updated the revisions with the wrong
  filter (`base_content_type`), the live pages looked fine, and the Wagtail
  editor showed empty text. Saving lost it. 0090 repaired it. A visitor
  check alone wouldn't have caught it.

## Decisions (the user, 2026-12-30)

- **Rehearse on the server.** The copy of production is restored into a
  scratch database on the server itself, so production data (students'
  personal data) never leaves it.
- **Releases are deployed by hand,** on release day, while someone watches.
  The nightly deploy (01:00 UTC) deploys whatever is on main, so a release
  pull request is merged only right before its deploy.
- **Compare text only.** Screenshots are decided when Editor mode starts
  (they matter for the switch-over, not the page tree).
- **Include the editor check:** open every page in the Wagtail editor and
  compare what the editor would load with what visitors see.

## The pieces

### 1. `check_pages` (new management command)

Opens every page of the site and saves what it found, or compares with an
earlier run.

- **Which pages:** every live Wagtail page under the default site, in
  Norwegian and English. The English address is found the same way the
  language switch finds it (`translated_page_url` in
  `templatetags/site_tags.py`: `page.get_url()` under
  `translation.override("en")`). Plus a short list in the command of
  addresses that aren't Wagtail pages, easy to add to: `/`, the home page
  (`/nb/`, `/en/`, a Django view), `/sitemap.xml`, and the start pages of
  `study/`, `account/` and `yourpage/`.
- **How:** in the same process, with Django's test `Client`. No web traffic
  and no Gunicorn. `HTTP_HOST` is the default Site's hostname (so
  `ALLOWED_HOSTS` passes) and requests are `secure=True` (production
  redirects plain http). Redirects are followed and the final address is
  kept.
- **No cache:** the command runs with a dummy cache. Otherwise the run
  after a migration could read menus cached before it, and on the live
  site it would write into the visitors' cache.
- **Visitors only by default:** anonymous requests. A page behind a login
  is recorded as such, not as an error.
- **Saved per page and language (`--save FILE`, JSON):** page id, language,
  address, final address, status, `<title>`, breadcrumbs, the visible text
  of `<main class="page-content">` (`templates/global_base.html`, whitespace
  collapsed), the number of images in it, and its internal links. Parts
  that change on their own (opening hours "open now", relative dates,
  upcoming events, Instagram) get a `data-pagecheck-skip` attribute in
  their templates and are left out.
- **Menus, saved once per language** (decided 2026-12-30): the sidemenu,
  the home dropmenus and the homepage shortcuts (the `Menu` keys in
  `models/menus.py`), as visitors see them: each group's title and
  address, and each link's label and address, in order. Read with
  `get_menu()`, the function the menu templates call, under the language
  and, for English, `english()`, so no template markers are needed. The
  home page's menus are left out of its text (`data-pagecheck-skip`), so
  a menu change shows once. Why: deleting a page deletes the menu links
  to it (`MenuGroupLink.page` is `on_delete=CASCADE`), and moving or
  renaming a page changes a link's address or label.
- **Pages are matched by page id and language, not by address,** because
  the page tree keeps page ids while addresses change.
- **Errors:** status 500, exceptions (with the traceback, no local
  variables), 404 or 400 for a live page or a listed address. Listed at
  the end; the command exits non-zero if there are any. Broken internal
  links are listed too, but only count as errors in `--compare` when
  they're new.
- **Internal links** are those inside `<main>`, plus the menus. Links to
  `/static/`, `/media/` and `/documents/` are files and aren't opened.
- **`--compare BEFORE.json`** lists, most serious first:
  1. new errors
  2. pages that are gone, and whether their old address now redirects
     somewhere that works (it must)
  3. pages whose address changed, and whether the old address redirects to
     the new one (it must)
  4. old addresses that now 404 or end somewhere unexpected
  5. broken internal links, menu links included (each unique link checked
     once)
  6. menu changes: groups or links that are gone, new, moved, or have a
     new label or address
  7. pages with fewer images
  8. pages whose main text changed, with a short diff (`difflib`)
  9. breadcrumb changes, in their own short list, so the many expected ones
     in the page tree releases don't hide real text changes
  10. new pages
- **Time:** a few hundred pages in two languages; expect a minute or two.
  The dev database (172 pages, 366 requests) took 27 seconds.

### 2. The editor check (`check_pages --editor-check`)

For rehearsals and tests only. It refuses to run unless the database name
ends in `_rehearsal` or it runs inside the tests.

- Logs in as a temporary superuser it creates and deletes again (the
  editor terms gate lets superusers through).
- For every page: open its Wagtail edit view (`wagtailadmin_pages:edit`).
  It must answer 200 with no exception.
- Compare the latest revision (`get_latest_revision().as_object()`)
  with the live page: everything the page's edit form shows (its fields
  and inline child objects), with StreamField and rich text as plain text
  (Wagtail's `get_searchable_content()`). Any difference is listed.
  Wagtail's editor itself loads the live page when there are no
  unpublished changes, but drafts, "Revert" and history build on the
  revisions.
- Pages with unpublished changes (`has_unpublished_changes`) are listed
  separately: a difference there is expected, but read the list anyway.
- This is the 0089 case: the live page right, the revision wrong.
- **Save test, without a browser** (decided 2026-12-30). Most of what
  happens when an editor clicks Save runs in Python on the server, so the
  check runs it on what the editor loads for every page:
  - the blocks' own validation (`stream_block.clean()` for each
    StreamField) and the page's `full_clean()`: finds required fields left
    empty and choices that no longer exist, which would make Save fail
  - rich text (rich text fields and rich text blocks) converted to the
    editor's format and back with the Draftail converter
    (`from_database_format`, `to_database_format`), the same code Wagtail
    runs when the editor opens and saves a page. The text, links and
    formatting (counted per kind, so harmless differences in how the HTML
    is written don't count) must be the same afterwards. This is where
    formatting the editor doesn't support gets dropped. Rich text the
    converter can't read at all crashes the edit view: listed as "Save
    would fail". (It found `<br>` without a slash in the seeded company
    presentations; fixed in `seed_dev_data/events.py`.)

  Pages that would fail to save, or change when saved, are listed.
- Not covered: the editor's JavaScript. The edit view sends each
  StreamField as JSON in an empty `<div data-controller="w-block">`, and
  JavaScript in the browser builds the fields from it. That is Wagtail's
  own code. A look at a few converted pages in the browser at the Editor
  mode switch-over is optional (`--keep`, below). A headless browser could
  check it automatically: decide with the screenshots when Editor mode
  starts.

### 3. CI tests (`tests/`)

- **`test_check_pages.py`**, tagged `slow` like `test_english_crawl.py`
  (CI runs slow tests too): `seed_dev_data`, then `check_pages` with the
  editor check finds no errors; two runs on the same data compare as
  "no changes". The second test catches things that change on every
  run and need the skip marker.
- **Page-type tests** (`test_page_types.py`, slow) for what the page tree
  changes, written against meaning rather than exact HTML: breadcrumbs,
  child lists on index, category and union index pages, the news on the
  home page. Menu links pointing at the right page were already covered
  (`test_menus.py`, 14 tests); nothing else covered the rest.
- **Block tests** (every body block type, the title area, the table of
  contents, the English overlay of the body) are not part of this plan.
  They are step 1 of `editor_mode_redesign.md` (about 6 January).

### 4. `deploy/rehearse.sh` (new, run on the server)

```
bash deploy/rehearse.sh [--keep] [--use-latest] <branch> [<one-off command> [its options]]
bash deploy/rehearse.sh --serve | --drop
```

Written (2026-12-31). Options go before the branch, so the one-off
command's own options can't be mistaken for the script's. Fixed paths
(`/home/ubuntu/IfiPlatform`, `/home/ubuntu/rehearsal/`), so it runs from
anywhere and never changes the live folder, database, media or cache.
Steps, in this order (code first, so a wrong branch stops it before any
data is copied):

1. Guards: not root; scratch name `ifiplatform_rehearsal` ≠ live
   `DB_NAME`; a lock (`flock`), so two runs, or a run and `--serve`, can't
   overlap.
2. The code: its own clone and virtualenv in `~/rehearsal/` (kept between
   runs). The deployed commit (the live folder's `HEAD`) must have
   `check_pages`; the branch must contain `origin/main`.
3. Disk: deletes a copy kept from an earlier run, then needs the live
   database's size + `media/` + 1 GiB free on `/`.
4. Backup with `deploy/backup/backup_db.sh`, or `--use-latest`: the newest
   dump and the media archive with the same timestamp.
5. Restore (`createdb -O`, `pg_restore --no-owner --role`, as postgres) and
   unpack media into `~/rehearsal/media/`.
6. Deployed commit: checkout, its own `.env` (allowlist: `DEBUG=False`, a
   random secret key, the live hosts + localhost, the scratch `DB_NAME`,
   the live `DB_USER`/`DB_PASSWORD`/`DB_HOST`/`DB_PORT`, `MEDIA_ROOT`; no
   other keys, so nothing is sent anywhere), `pip install`, a check that
   Django sees the scratch database and media, `collectstatic`. Every
   `manage.py` runs under `env -i`, so variables exported in the caller's
   shell can't win over that `.env` (the dev container exports `DB_NAME`).
7. `check_pages --save before.json` (problems here don't stop it).
8. Branch: the same install steps (the npm build too, once React is set
   up), `migrate`, the one-off command.
9. `check_pages --compare before.json --save after.json --editor-check`.
10. Reports and the whole log in `~/rehearsal/reports/<date>_<branch>/`.
11. Deletes the scratch database, media copy and the checkout's cache on
    any exit, unless `--keep`.

`--serve` runs `runserver 127.0.0.1:8001` with `DEBUG=True` on a kept
copy, for an SSH tunnel; `--drop` deletes a kept copy. For what the checks
can't see: the look, and the editor's JavaScript at the Editor mode
switch-over.

Tested on a stand-in server (stubbed `sudo`/Postgres tools, a seeded
database as "live"): a clean run, a run with problems, a run that stops
early, the guards, `--keep`/`--serve`/`--drop`. Not tested: the real
`pg_dump`/`pg_restore` (the dry run is also the first real restore test).

**The dry run** (step 4 below): pull request 1, with the `fetch.py` fix,
merged and deployed. Then on the server, the script from the pushed
branch: `git -C ~/IfiPlatform fetch origin <branch>`,
`git -C ~/IfiPlatform show FETCH_HEAD:deploy/rehearse.sh > ~/rehearse.sh`,
`bash ~/rehearse.sh main`.

### 5. A check after every deploy (decided 2026-12-30)

- `deploy/deploy.sh` runs `python manage.py check_pages` as its last step,
  after the visitor banner is removed and after `check_server_config.sh`.
  Visitors only, errors only, nothing saved.
- About 1–2 minutes. It can't undo anything: the deploy is already out.
  If a page errors, the script exits non-zero, so the GitHub Actions run
  fails and its log lists the errors. The lead knows the same night
  instead of when someone complains.
- Who gets the email: for a scheduled run, GitHub emails the person who
  created the workflow or last changed its schedule; for a run started by
  hand, the person who started it. Check that it reaches the lead.
- The deploy step's time limit (`command_timeout: 20m` in
  `.github/workflows/deploy.yml`) covers the 10-minute countdown and the
  rest. Time a real deploy and raise it if the check makes it tight.
- Switch it on only after the dry run (step 4 below) shows no errors on
  today's site, or the first deploy fails on old problems.

## Release day

For a release with forward-only migrations or a one-off command:

1. The rehearsal is clean (repeat until it is), and editors know not to
   edit for the next hour.
2. On the live site: `check_pages --save before.json`.
3. Merge the release pull request.
4. Deploy by hand from GitHub Actions: Deploy → Run workflow. Use Actions,
   not `bash deploy/deploy.sh` on the server: the nightly run skips when
   main matches the last successful Actions deploy, so a deploy from the
   server would be deployed again at 01:00. `deploy.sh` takes the backup
   right before `migrate`.
5. Run the one-off command right away.
6. `check_pages --compare before.json` on the live site.
7. Read the menu changes in the compare: only the planned ones. Look at
   Settings → Redirects (Norwegian and English).

**Rolling back**, if the check finds something that can't be fixed
quickly:

1. Merge a revert of the release on main, so no later deploy brings it
   back.
2. Stop the site and restore the backup `deploy.sh` took before `migrate`
   (its name is in the deploy log), with steps 1–5 of "Restoring
   production" in `docs/operations/backups_and_recovery.md`. Anything saved
   since the deploy is lost, which is why editors pause.
3. Deploy by hand with "Skip the countdown". The old code goes back,
   `migrate` has nothing to do, and the deploy starts the site again.
4. `check_pages --compare before.json` should find nothing.

`check_pages` has to be on main before the first release, so step 2 can
use it.

## Docs

- `docs/operations/management_commands.md`: a `check_pages` entry.
- `docs/operations/prod_server.md`, "Deploy flow": the check as the last
  step, and that a deploy started with `bash deploy/deploy.sh` on the
  server is deployed again at 01:00 (Run workflow in Actions avoids it).
- New `docs/operations/releases.md`: rehearsing, release day and rolling
  back, as above, for whoever releases after the lead. Add it to the
  operations list in `docs/README.md`. The planned `incidents.md` (rolling
  back a bad deploy) can link to it later.
- `docs/claude/context/`: no note needed unless the command grows tricky
  parts that its docstring can't hold.

## Not covered

- The look (CSS) and JavaScript behaviour. Look at the kept copy in the
  browser for those, and at the live site after a release.
- Screenshots: decided when Editor mode starts.
- Wagtail admin pages other than the page edit view.

## Steps (by 31 December)

1. `check_pages` with `--save` and `--compare`, and the skip markers.
2. The editor check, with the save test.
3. `test_check_pages.py` and the page-type tests.
4. `deploy/rehearse.sh`, then one dry run on the server with no branch
   change (the compare must be empty, the editor check clean). Anything it
   finds on today's real data goes to `docs/to_fix.md` or is fixed first if
   it would hide page-tree problems.
5. The check after every deploy, in `deploy/deploy.sh`.
6. The docs.

One pull request for 1–3, one for 4–6. Done so far: 1–3 committed; the
`fetch.py` https fix belongs with them. 4 (the script), 5 and 6 written,
not committed; the docs also got a line in `backups_and_recovery.md` (a
rehearsal is a restore test) and the `incidents.md` item points at
`releases.md`. Pull request 2 is merged only after a clean dry run, since
it switches on the check in `deploy.sh`.
