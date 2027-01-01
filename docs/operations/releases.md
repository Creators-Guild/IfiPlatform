# Releases

Last updated: 2027-01-01

How to release a change that can't simply be undone: a migration that only
goes forward (it moves pages, changes page types or rewrites stored
content), or a one-off command that changes content right after the
deploy. You rehearse it on a copy of the live site first, release it by
hand while you watch, and roll back if you must. For the server itself,
see [prod_server.md](prod_server.md). For backups, see
[backups_and_recovery.md](backups_and_recovery.md).

Ordinary changes don't need this. They go out with the nightly deploy, and
the [check after every deploy](#the-check-after-every-deploy) lists any
page that breaks.

## The two tools

- **`check_pages`** opens every page in Norwegian and English and lists
  errors. It can save what every page showed and compare with that later.
  See [management_commands.md](management_commands.md#check_pages).
- **`deploy/rehearse.sh`** runs the release on a copy of the live site, on
  the server, with `check_pages` before and after.

## 1. Rehearse

First merge `main` into the release branch and push it, so you rehearse
what will be merged. Then, on the server, with the branch's name in place
of `<branch>`:

```bash
bash /home/ubuntu/IfiPlatform/deploy/rehearse.sh <branch>
```

For example, for the branch `task/page-tree`:

```bash
bash /home/ubuntu/IfiPlatform/deploy/rehearse.sh task/page-tree
```

Some releases also need a command that you run by hand once, right after
the deploy, for example one that moves pages to a new place in the tree.
Rehearse that too: write it after the branch, the way you would write it
after `python manage.py`. Most releases have no such command, and then you
leave it out.

What it does:

1. Checks the code: the deployed commit (what the live folder runs) has
   `check_pages`, and the branch has everything that is on `main`.
2. Checks that the disk has room for the copy.
3. Takes a fresh backup with `deploy/backup/backup_db.sh`.
4. Restores it into the database `ifiplatform_rehearsal` and the folder
   `~/rehearsal/media/`.
5. Installs the deployed commit in its own folder and virtualenv
   (`~/rehearsal/IfiPlatform/` and `~/rehearsal/venv/`). Its own `.env`
   points at the copy and holds only the database login, so it has no keys
   for DeepL, Instagram, email or anything else, and nothing is sent
   anywhere.
6. Runs `check_pages --save --editor-check`: the site as it is today.
7. Checks out the branch, installs it, runs `migrate` and the one-off
   command, if you gave one.
8. Runs `check_pages --compare --editor-check`: what changed.
9. Deletes the copy.

It never changes the live folder, database, media or cache. It takes a few
minutes, more the first time, when it creates the virtualenv. The server
has one CPU, so the live site is a little slower meanwhile. Don't run it
around 01:00 (the nightly deploy) or 05:00 (the daily backup).

### Reading the result

The output ends with "Rehearsal clean" or "check_pages found problems".
These are problems, and must be fixed before the release:

| In the output                         | What it means                                                  |
| ------------------------------------- | -------------------------------------------------------------- |
| Errors, New errors                    | A page crashes, or is missing                                  |
| Pages that are gone, or moved, marked PROBLEM | The old address no longer leads anywhere. Add a redirect |
| New broken links                      | A link in a page or a menu leads nowhere                       |
| New editor check problems             | A page can't be opened in the editor, its saved version differs from the live page, or saving it would fail or change it |

Read the rest too, and check that every change is one you planned: menu
changes, pages with fewer images, text changes, breadcrumb changes and
new pages.

Problems that are already on the live site show up in step 6, before the
branch is installed. In step 8, editor problems that step 6 already had
are only counted ("Already in the saved run"), so the ones the release
causes stand out. Errors for visitors count again in step 8, so fix them
first. Note the rest in [to_fix.md](../to_fix.md).

Fix, push, and rehearse again until it is clean. The reports and the
whole log are kept in `~/rehearsal/reports/<date>_<branch>/`. They hold
page text and addresses, no user data.

### Options

Options go before the branch, for example
`bash deploy/rehearse.sh --keep --use-latest <branch>`.

| Option         | What it does                                                    |
| -------------- | --------------------------------------------------------------- |
| `--keep`       | Keeps the copy afterwards, to look at it in a browser            |
| `--use-latest` | Uses the newest backup instead of taking a new one. Quicker when you rehearse several times in a row |
| `--serve`      | Serves a kept copy on the server's port 8001 (on its own)        |
| `--drop`       | Deletes a kept copy (on its own)                                 |

### Looking at the copy in a browser

The checks don't see how pages look or how their JavaScript behaves. For
that, look at the copy:

1. On the server: `bash /home/ubuntu/IfiPlatform/deploy/rehearse.sh --keep <branch>`
2. On the server: `bash /home/ubuntu/IfiPlatform/deploy/rehearse.sh --serve`
3. On your own computer, in another terminal:
   `ssh -N -L 8001:127.0.0.1:8001 <you>@<server>`, then open
   <http://localhost:8001/>. Log in with your usual account, since the
   copy has the live site's accounts.
4. Before you save anything, check that the address bar says
   `localhost`. Some links lead to the live site.
5. Stop the server with Ctrl+C, then delete the copy:
   `bash /home/ubuntu/IfiPlatform/deploy/rehearse.sh --drop`

The copy holds personal data (accounts and email addresses). The tunnel
only shows it to you, as the live site would. Never copy the database or
the media folder off the server, and delete the copy when you're done. A
new rehearsal deletes it too.

## 2. Release day

Pick a quiet time, not around 01:00.

1. The rehearsal is clean, and the editors know not to edit for the next
   hour.
2. On the server, save what the live site shows now:

   ```bash
   cd /home/ubuntu/IfiPlatform/ifiplatform
   ../venv/bin/python manage.py check_pages --save ~/release_before.json
   ```

3. Merge the release pull request.
4. Deploy by hand: on GitHub, Actions → Deploy → Run workflow. Use
   Actions, not `bash deploy/deploy.sh` on the server: the nightly run
   only skips when `main` matches the last deploy *from Actions*, so a
   deploy from the server would run again at 01:00. The deploy takes a
   backup right before `migrate`. Its name is in the run's log
   ("Backup completed: …").
5. If the release has a one-off command, run it right away:

   ```bash
   ../venv/bin/python manage.py <one-off command>
   ```

6. Compare with what you saved. It should show the same changes as the
   rehearsal:

   ```bash
   ../venv/bin/python manage.py check_pages --compare ~/release_before.json
   ```

7. In the compare, check that the menu changes are only the planned ones.
   In the Wagtail admin, look at Settings → Redirects, in Norwegian and
   English.

## 3. Rolling back

If the check finds something you can't fix quickly:

1. Revert the release pull request on GitHub (the Revert button on the
   pull request) and merge the revert, so no later deploy brings the
   release back.
2. Restore the backup the deploy took before `migrate` (its name is in the
   deploy log), with steps 1–5 of
   [Restoring production](backups_and_recovery.md#restoring-production).
   The site is stopped from here on. Anything saved since the deploy is
   lost, which is why the editors pause.
3. Deploy by hand with `skip_countdown` ticked. The old code goes back,
   `migrate` has nothing to do, and the deploy starts the site again.
   The site is down until the deploy is done. To shorten that, you may
   also tick `skip_ci`: the old code passed the tests before.
4. `check_pages --compare ~/release_before.json` should find no changes.

## The check after every deploy

`deploy/deploy.sh` ends with `check_pages`, as a visitor, errors only,
nothing saved. It takes about a minute. It can't undo the deploy, but if
a page has an error, the GitHub Actions run fails and its log lists the
errors.

GitHub emails a failed run to the person who started it. For the nightly
run, it emails the person who last changed the workflow's schedule (the
`cron` line in `.github/workflows/deploy.yml`). Make sure the maintainer
gets these emails (on GitHub: Settings → Notifications → Actions).

When it fails, read the errors in the run's log. Fix them with a normal
pull request, or [roll back](#3-rolling-back) if visitors can't use the
site.
