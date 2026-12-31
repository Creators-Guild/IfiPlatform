# Safety net (Claude plan)

Last updated: 2026-12-31

Part 1 of `architecture_roadmap.md`: the checks and the release routine
that every risky change before semester start relies on (page tree
releases 1 and 2, the Editor mode switch-over). Decided with the project
lead on 2026-12-30. Delete this file when the pieces below are merged and
the release how-to is in `docs/operations/`.

Status (2026-12-31): pieces 1–3 are written on the branch
`task/safetynet-before-big-changes` (pull request 1), not merged yet. The
code is in `management/check_pages/`.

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
bash deploy/rehearse.sh <branch> [one-off command and its options] [--keep]
```

Run from the live folder (`/home/ubuntu/IfiPlatform`), but it never
changes the live folder, database, media or cache:

1. Refuse if the scratch database name equals `DB_NAME` in the live
   `.env`. The scratch name is fixed: `ifiplatform_rehearsal`.
2. Check the free disk space (`df -h /`) against the newest backup's size.
3. Take a fresh backup with `deploy/backup/backup_db.sh` (or `--use-latest`
   to reuse the newest dump and media archive with the same timestamp).
4. Restore it into the scratch database (`createdb -O <db_user>`,
   `pg_restore --no-owner --role=<db_user>`, as in "Testing a restore" in
   `docs/operations/backups_and_recovery.md`). Unpack the media archive
   into a scratch folder.
5. Its own checkout and virtualenv under `/home/ubuntu/rehearsal/`, first
   at the deployed commit (the live folder's `HEAD`), with `collectstatic`
   into the checkout's own `staticfiles/`.
6. Its own environment, which wins over `.env` (`load_dotenv()` doesn't
   override variables that are already set): `DB_NAME` and `MEDIA_ROOT`
   point at the copies; `DEEPL_API_KEY`, `INSTAGRAM_ACCESS_TOKEN` and
   `EMAIL_HOST` are empty, so nothing is sent anywhere. Peoply and the
   other timers only run against the live database.
7. `check_pages --save before.json` on the deployed commit.
8. Check out the branch, `pip install -r requirements.txt` (the npm build
   too, once React is set up), `collectstatic`, `migrate`, then the one-off
   command if one was given.
9. `check_pages --compare before.json --editor-check`.
10. Save the reports and the command's output under
    `/home/ubuntu/rehearsals/<date>_<branch>/`. The reports hold page text,
    addresses and errors; no user data.
11. Drop the scratch database and media, unless `--keep`.

Optional: with `--keep`, the copy can be opened in your own browser
through an SSH tunnel (`runserver` on `127.0.0.1` in the rehearsal
checkout, with `DEBUG=True` and `USE_POSTGRES=True`). This is for what
the checks can't see: the look, and the editor's JavaScript at the Editor
mode switch-over. The data is only shown to you, as on the live site, and
never copied off the server. Check that the address bar says `localhost`
before saving anything.

Rehearse the branch as it will be merged: up to date with main.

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

One pull request for 1–3, one for 4–6.
