# docs/

Last updated: 2027-01-01

Project documentation beyond the main [README.md](../README.md). Each
folder holds one kind of document. When you add a new doc, put it in the
folder whose description fits, follow the [rules](#rules) below, and add a
line for it to the list.

Bugs and work that has to be done, waiting to become GitHub issues, are
listed in [to_fix.md](to_fix.md). Features we'd like some day, with no plan
yet, are in [wishlist.md](wishlist.md).

## architecture/ — how the system is built

Start with the overview. Guides to how the project uses a framework (such
as `frontend.md`) sit directly in `architecture/`. Feature docs are sorted
into one folder per app, and features that span several apps go in
`shared/`.

- [overview.md](architecture/overview.md): the map of the whole system:
  apps, the Wagtail page tree, and the path from request to page
- [tech_stack.md](architecture/tech_stack.md): languages, frameworks,
  database, external services and GitHub workflows
- [frontend.md](architecture/frontend.md): how HTML templates and CSS are
  organized, loaded and written
- [docker_setup.md](architecture/docker_setup.md): how the local Docker
  setup is built and why (the server setup is in
  [operations/docker_server.md](operations/docker_server.md))
- [eraser_links.md](architecture/eraser_links.md): feature concept map
- `shared/`: cross-app features and `core_app`
  - [translations.md](architecture/shared/translations.md): Norwegian
    pages with English on top, DeepL, English addresses, and fixed texts
    in templates and code
- `ifi_home_app/`: feature docs for the main site
  - [articles.md](architecture/ifi_home_app/articles.md): article,
    category and index pages, StreamField blocks, and article and block
    styles
  - [unions_and_tools.md](architecture/ifi_home_app/unions_and_tools.md):
    student union and tool pages
  - [events.md](architecture/ifi_home_app/events.md): event pages, the
    calendar and the Peoply sync
  - [menus.md](architecture/ifi_home_app/menus.md): how menus are
    modelled and rendered
  - [magazine.md](architecture/ifi_home_app/magazine.md): the >OUTPUT
    magazine box on the home page and its daily sync from ifiavis.no
  - [opening_hours.md](architecture/ifi_home_app/opening_hours.md): the
    opening hours box on the home page
  - [instagram.md](architecture/ifi_home_app/instagram.md): the Ifi
    Instagram feed on the home page and its hourly sync
- `account_app/`, `study_app/`: feature docs per app (no docs yet, see
  [Planned docs](#planned-docs))

## operations/ — how it runs in production

- [prod_server.md](operations/prod_server.md): the NREC server, deploy
  flow, security and routine checks
- [releases.md](operations/releases.md): releasing a change that can't
  simply be undone: rehearsing it on a copy of the live site, release day,
  and rolling back
- [server_toolbox.md](operations/server_toolbox.md): how to use journalctl,
  systemctl, Nginx logs and friends to track down problems on the server
- [management_commands.md](operations/management_commands.md): this
  project's custom `manage.py` commands
- [backups_and_recovery.md](operations/backups_and_recovery.md): what is
  backed up, how to check it, and how to restore
- [server_setup.md](operations/server_setup.md): how to rebuild the
  production server from zero
- [docker_server.md](operations/docker_server.md): setting up and running
  a server with Docker (the mock site now, the real site later)
- [instagram_setup.md](operations/instagram_setup.md): setting up the
  Meta app and token for the Instagram feed, and keeping it working
- [access_and_handover.md](operations/access_and_handover.md): accounts
  and keys, and checklists for adding, removing and handing over people

## setup/ — get the site running on your computer

In the order you need them.

- [get_the_code.md](setup/get_the_code.md): the first step: install
  Git, then contributors fork and collaborators clone the main repo
- [setup_with_docker.md](setup/setup_with_docker.md): first-time
  setup with Docker (recommended)
- [setup_without_docker.md](setup/setup_without_docker.md): the
  Python + SQLite setup, for when Docker won't work
- [docker_guide.md](setup/docker_guide.md): everything after the
  first start: how Docker works here, restart or rebuild, everyday tasks,
  and fixing problems

## guides/ — working on the site

For everyone who works on the site, beyond the basics in
[CONTRIBUTING.md](../CONTRIBUTING.md). More are planned (reviewing,
writing content, writing docs, testing), see [Planned docs](#planned-docs)
below.

- [how_this_project_works.md](guides/how_this_project_works.md):
  for beginners: Django in plain words, the folders, and where to change
  what
- [everyday_commands.md](guides/everyday_commands.md): migrations,
  tests, translations and the admin pages
- [collaborators.md](guides/collaborators.md): for people with
  write access: cloning the main repo and using `origin` instead of
  `upstream`

## research/ — the master's thesis research

- [data_handling.md](research/data_handling.md): where the research data
  is, who can reach it, risks, open questions and checklists

## design/ — UI and visual design

- [figma_links.md](design/figma_links.md): Figma files

## claude/ — for AI agents

`claude/` holds notes, plans and drafts written by and for AI agents:
`context/` (why the code looks the way it does), `plans/` (work in
progress) and `drafts/` (first drafts of docs that still
need to be finished by hand). None of it is documentation for people,
so the docs here don't link to it.

## Rules

1. **Placement:** one file per feature, in the `architecture/` folder of
   the app it belongs to (for example `architecture/ifi_home_app/events.md`).
   A feature gets its own folder only when it grows past one file. Create
   an app folder when you write its first doc, not before.
2. **Cross-app features and `core_app`** go in `architecture/shared/`.
   Guides to how the project uses a framework or tool across the whole
   site (templates and CSS, Wagtail) go directly in `architecture/`.
3. **README next to the code, or here?** A `README.md` inside a code
   folder (such as `ifiplatform/templates/`) covers only that folder and
   links here for the bigger picture. How things work together belongs in
   `docs/`.
4. **Developers or editors?** `architecture/` is for developers. How-tos
   for editors, such as setting up a menu in the Wagtail admin, go in
   `guides/content_guide.md`.
5. **These docs are the source of truth.** Never link to
   `claude/` from a doc for people. Only the main README may link
   to its drafts. You may use the claude notes as source
   material, but rewrite what you take for people.
6. **Keep the overview current:** a PR that adds an app, a page type or an
   external service also updates
   [architecture/overview.md](architecture/overview.md).
7. **Dates:** every doc in `docs/` starts with `Last updated: YYYY-MM-DD`
   under its title. Change the date whenever you change the content.

## Planned docs

Docs the project is missing, most important first. When you write one,
tick it off here and add it to its folder's list above in the same PR.

### Operations: do these first

These are the risky gaps. If the server is lost or the maintainer leaves,
nobody can recover without them.

- [x] `operations/backups_and_recovery.md`: what is backed up (PostgreSQL
  and `media/`), how often, where the copies are stored *outside* the VM,
  and step-by-step restore. Test a restore at least once.
- [x] `operations/server_setup.md`: how to rebuild the server from zero:
  packages, PostgreSQL user and database, venv, `.env`, `gunicorn.service`,
  the Nginx site config, Certbot, fail2ban jails, sudo scope and NREC
  security groups. Consider also checking these config files into `deploy/`.
- [ ] `operations/access_and_handover.md`: who has access to what (NREC
  project, SSH keys, GitHub admin and secrets, domain/DNS, DeepL, Umami,
  Peoply, email) and how to add or remove a person.
- [ ] `operations/incidents.md`: what to do when production breaks:
  rolling back a bad deploy (for planned releases this is in
  `operations/releases.md`), pausing the nightly deploy, who to tell.
- [ ] `SECURITY.md` (repo root): how to report a security problem
  privately. GitHub shows it on the repo's Security tab.

### Community and governance

- [ ] `CODE_OF_CONDUCT.md` (repo root): expected behaviour, and who
  handles reports.
- [ ] `GOVERNANCE.md` (repo root): the roles (moved from CONTRIBUTING.md),
  how someone becomes Collaborator or Committer, how decisions are made,
  and what happens when the current maintainers leave.
- [ ] `guides/code_review.md`: checklist and tone for reviewers, and
  what a PR needs before it can be approved.
- [ ] `guides/content_guide.md`: for non-developers: writing and
  translating articles in the Wagtail admin, setting up menus, editor
  terms, images.
- [ ] `guides/writing_docs.md`: finished version of the AI draft
  `claude/drafts/writing_guidelines.md`.
- [ ] Finished version of the AI draft `claude/drafts/community_goals.md`,
  either in the main README's "About" section or as its own doc.
- [x] `.github/pull_request_template.md`: what changed, why, linked
  issue, how it was tested. There are issue templates but no PR template.

### Developer guides

- [x] `architecture/overview.md`: how the apps and the Wagtail page tree
  fit together, the main models, and the path from request to view to
  template.
- [ ] `architecture/wagtail.md`: how this project uses Wagtail:
  pages vs snippets vs plain Django models, the page tree and
  `subpage_types`, StreamField blocks, `translated_fields`, `wagtail_hooks.py`, and how
  to add a new page type from start to finish. Also why an app prefix
  hides a page with the same slug, and why the site root page is never shown
  on its own.
- [x] `architecture/shared/translations.md`: the Norwegian/English workflow
  end to end: English on top of the Norwegian pages, DeepL and its
  glossary, `makemessages`/`compilemessages`.
- [ ] `architecture/shared/background_jobs.md`: the jobs that run outside
  a web request: the Peoply event sync (a systemd timer), the DeepL
  translation timers, the DeepL glossary sync (run on deploy), and cleanup of unverified accounts (meant to
  run on a schedule, but nothing schedules it yet). Cover how each one runs,
  how often, where it logs, and what to do when one fails.
- [x] `architecture/ifi_home_app/articles.md`: article, category and index
  pages, StreamField blocks, and article and block styles.
- [x] `architecture/ifi_home_app/unions_and_tools.md`: student union and
  tool pages.
- [x] `architecture/ifi_home_app/events.md`: event pages, the calendar and
  the Peoply sync.
- [x] `architecture/ifi_home_app/menus.md`: how menus are modelled and
  rendered.
- [ ] `architecture/account_app/accounts.md`: sign-up, email verification,
  profiles and editor terms, and how `EditorTermsGateMiddleware` enforces
  them.
- [ ] `architecture/study_app/flashcards.md`: decks and cards.
- [ ] `guides/testing.md`: running tests, writing new ones, and
  adding a new app to the test list in `ci.yml`.
- [ ] `operations/privacy_and_data.md`: which personal data is stored,
  where, and for how long (for example, unverified accounts are deleted
  after 7 days), and how to handle a deletion request. Backs up the public
  privacy policy page.

### Small fixes to existing docs

- [x] [CONTRIBUTING.md](../CONTRIBUTING.md): add a contact email.
- [x] [TUTORIALS.md](../TUTORIALS.md): add Wagtail and PostgreSQL
  resources (also added Git/GitHub and Docker).
