# React islands (Claude plan)

Last updated: 2026-12-30

**Status: decided, built before semester start** for the Editor mode
panel (see `architecture_roadmap.md`). The user wants to add React and
rebuild some parts with it (2026-11-17). The main choices were made on
2026-12-30 (see "Decisions"). Delete this file when the setup and the
first island are merged.

## Decisions (user, 2026-12-30)

- **TypeScript.** Types catch mistakes in VS Code before the page loads,
  show contributors what each island receives, and help most in the
  Editor mode panel (schema, styles). Switching later would mean
  rewriting every file.
- **Translations through props.** The template translates with
  `{% trans %}` and passes the strings in the island's props, so
  translators keep the same `.po` files and `makemessages`. Django's
  string collector can't read TypeScript (gettext 0.23 here), which rules
  out a catalogue without extra tools. The panel's choice labels come
  from `style_schema.py`.
- **Build:** in CI and the dev container; on the current server with Node
  until production moves to Docker, then inside the Docker image.
- **First island: the Editor mode On/Off switch.** Small, only editors see
  it, fixes the always-English label (`docs/to_fix.md`), and the panel's
  top bar reuses it. Opening hours waits: the location pages move it in
  January.

---

## Goal

Use React for the parts of the site that are really interactive, without
turning the site into a single-page app. Django and Wagtail keep rendering
every page, so the editors, URLs, translations, SEO and the Wagtail admin
stay as they are. React only takes over marked boxes on a page
("islands").

## Today (2026-11-17)

- No Node tooling at all: no `package.json`, no build step in CI or
  `deploy/deploy.sh`.
- 23 plain scripts in `static/js/`, loaded per template with
  `<script src defer>`. The biggest is `home_instagram.js`: the viewer,
  seen posts, layouts, video controls and lazy loading.
- Everything is rendered on the server once; nothing refreshes after page
  load except the Instagram viewer's batch and the sync buttons.
- Translations come from Django's `.po` files; strings that scripts need
  are passed in `data-*` attributes (e.g. the viewer's `data-new`).

## Setup

1. **Bundler: Vite**, with `django-vite` to load its output from
   templates (`{% vite_asset 'islands/main.tsx' %}`). In development, the
   Vite dev server hot-reloads; in production, the build writes hashed
   files and a manifest that `collectstatic` picks up.
2. **Where the code lives:** one `frontend/` folder at the repo root
   (`package.json`, `vite.config`, `src/islands/<name>/`), building into
   a static folder Django already collects.
3. **Mounting pattern:** a template leaves a placeholder and keeps the
   server-rendered version inside it as the no-JS fallback:

   ```django
   <div data-island="opening-hours" data-props="{{ props_json }}">
       {% include "home/partials/openinghours/openinghours.html" %}
   </div>
   ```

   One small entry script finds every `[data-island]`, loads that island
   (code-split, so a page only downloads what it uses) and calls
   `createRoot(el).render(<Island {...props} />)`. Props come from
   `json_script` or a `data-props` attribute.
4. **Data:** small JSON endpoints next to the existing API routes
   (`api/...` in `ifi_home_app/urls.py`), like `api/instagram/posts/`, but
   returning JSON. Islands fetch them on load or poll them when live data
   matters.
5. **Translations:** keep Django as the source. Each island gets its
   strings in its props, translated by the template.
6. **Styles:** keep the existing CSS files and class names, so islands
   look like the rest of the site and the CSS rules in `CLAUDE.md` still
   apply. No CSS-in-JS.

## CI and deploy

- **CI** (`.github/workflows/ci.yml`): add Node, `npm ci`, a lint step
  (ESLint/Prettier, like Black for Python), the build, and a test runner
  (Vitest + Testing Library) for the islands.
- **Deploy** (`deploy/deploy.sh`): `npm ci && npm run build` before the
  backup and `migrate` (collectstatic picks up the output later), so a
  failed build stops the deploy before anything changes. Decided (user,
  2026-12-30): build on the current server, with Node installed there,
  until production moves to Docker; then the Docker image builds it. The
  switch island goes live with the setup, so Node must be on the server
  before that deploy.
- **Docker dev setup:** a Node service running the Vite dev server next to
  Django, started with the rest.
- **Setup without Docker:** needs Node installed and `npm run dev` in a
  second terminal. Say so in the root `README.md` and the setup docs.

## What to convert, in order

1. **The Editor mode switch** (with the setup): replaces
   `article_editor_mode.js` and `article_editor_mode_toggle.html` on every
   page that has the switch. Keeps the `localStorage` key `ifiEditorMode`,
   the `editor-mode-on` class on `<body>` (the editor CSS reads it) and
   the existing CSS classes. Move the switch's own CSS
   (`.editor-mode-toggle`) out of `article_quick_style.css` into the
   island's CSS file: that file goes with the banner clean-up. Its
   "On"/"Off" come through props, which
   fixes the always-English label: tick that `to_fix.md` entry and update
   the context notes that mention the old script.
2. **The Editor mode panel** (`editor_mode_redesign.md`): its top bar
   reuses the switch.
3. **Later:**
   - Opening hours, after the location pages (January) have moved it:
     badges that update by the minute ("Open" → "Card needed" →
     "Closed") without a reload.
   - The Instagram viewer: the most state (seen posts, layouts, video
     controls, the sheet, lazy loading). Rebuild behind the same markup
     and endpoints; keep every behaviour the user chose (see
     `docs/claude/context/home_instagram.md`).
   - If they get more interactive: the message board slideshow, the event
     and union calendars (`event_calendar.js`, `union_calendar.js`).

Plain scripts that just toggle something (menus, the beta notice) stay as
they are: rebuilding them gains nothing.

## Downsides

- A build step and Node in CI, deploy and the dev container.
- Two languages and two ways of doing things during the switch.
- Bigger first download for pages with islands, unless code-splitting is
  kept tight.

## Details for when the part starts

The folder (`frontend/` at the repo root, or inside `ifiplatform/`), the
lint setup, and how strict TypeScript is.
