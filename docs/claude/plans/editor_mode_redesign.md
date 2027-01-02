# Editor mode redesign (Claude plan)

Last updated: 2027-01-02

Working plan for replacing Editor mode (on-page article styling) with a small
set of named choices saved as a Wagtail draft, a React panel, and the article
content changes that go with it (grid, Custom text, hero image as a normal
block). Decided with the project lead on 2026-12-29/30 in an interactive
prototype (https://claude.ai/artifact/BnyVBCyrWpQ7ghvk443PYi, private).
Banners on index/category pages come after semester start (see the end).
Delete this file when the last step is deployed.

Paths are relative to `ifiplatform/apps/ifi_home_app/` unless they start
with `ifiplatform/` or `docs/`.

## Why

- Editor mode is about 7,400 lines. `ArticleBlockStyle` has 30 fields per
  block, plus `ArticleStyle` and `PageBannerStyle`; 6 save endpoints; 5
  scripts with 3,896 lines; 1,349 lines of panel templates; 779 lines of
  editor CSS.
- Styles are inline `style=` attributes, saved instantly (no draft, no
  publish), and free sliders let editors make unreadable or inconsistent pages.
- Fixes these `docs/to_fix.md` entries: two reset buttons disagree; Editor
  mode defaults hard-coded in two places; some style save endpoints accept any
  number; style rows never cleaned up; outdated `ArticleStyle` help texts.
  (The always-English On/Off label is fixed earlier, by the React setup's
  first island.)

## Decisions (approved by the user)

### Editing
- Styling happens on the article page, not in Wagtail's editor. Content
  (text, images, which blocks, what goes in a grid) is still written in
  Wagtail.
- Changes are a draft until Publish. Top bar: Editor mode switch, Whole
  article, status, Undo, Save draft, Publish. Editor mode off shows what
  visitors see.
- The panel is built in React from the start.

### Panel
- Look "Calm Grey": compact, hairlines, grey button strips with a raised white
  chip for the chosen option, Inconsolata, colour dots of 22px with a fine grey
  edge and a tick inside when chosen. 44px targets on touch screens.
- Hover: thin outline + small name tag ("Paragraph", "Heading · Level 2").
  Selected: pink outline + pink tag. A grid's tag sits on the right. Only the
  innermost hovered block shows its tag.
- Click a block to select it; click it again, click outside, Esc or × to
  deselect.
- Folding sections with a summary when closed; one open at a time; all start
  closed whenever a block is selected.
- On phones the panel is a bottom sheet.

### Choices per block

| Block | Sections |
| --- | --- |
| Title area (title + byline + intro) | Text: alignment, colour · Box (spans the full article width) |
| Heading, Paragraph | Text: alignment, colour · Box |
| Custom text | Text: size Small/Normal/Large/Extra large/Huge, Bold, Italic, alignment, colour · Box |
| Image | Image: width Small/Medium/Wide, alignment, corners · Box |
| Grid | Grid: column widths Equal/Wide first/Wide last, vertical alignment Top/Centre/Bottom · Box |
| Card (article, category, union, tool) | Card: width, alignment, Card/List row · Box with Shadow |
| Whole article | Page background |

- **Alignment:** Left / Centre / Right.
- **Colour:** Auto (dark or light, whichever reads better), Turquoise, Pink,
  Purple, Black, White, Custom (picker + hex). Contrast −/+: + moves the
  lightness away from the background and keeps the hue. Readability tag:
  4.5:1 for normal text, 3:1 for large text (≥24px, or bold ≥18.66px), with
  "Make it readable" and "Use Auto".
- **Box:** Look Plain/Boxed; Border On/Off (the shadow follows the border,
  except on cards, which have their own Shadow On/Off); Corners
  Square/Small/Medium/Large (0/6/12/24px); Background White (`#ffffff`),
  Off-white (`#fffff9`, swatch drawn creamier), Transparent (checkerboard; not for
  Whole article), site colours, Custom; Border colour Auto (black on light,
  white on dark), colours, Custom, shown only when the border is on. Border
  thickness, padding and shadow are fixed by the site (home page box style).
- **Defaults:** boxes Transparent, border on, Medium corners. Cards Boxed,
  White, border off, shadow on, Medium. Images square, Medium width, centred.
  Custom text starts like a paragraph.
- **Sizes:** no size choice except in Custom text (Huge may be bigger than
  the title, on purpose). Size comes from the kind of text: title (Level 1) >
  headings Level 2–5 > paragraph. Title area and captions have fixed sizes.
- **Article width:** one fixed width for every article, set by the site.

### Removed
Text size (per block and article-wide), text shadow, side padding (per block
and article), box padding and margin, border thickness, shadow strength and
colour, corner slider, "align everything" and the exclude flags, separate
title/byline/intro alignments, sizes and boxes, caption settings and caption
box, card height and keep-image-ratio, table-of-contents icon size, the hero
image's own settings.

### Content changes (Wagtail)
- Heading labels become "Level 2"–"Level 5" (stored `h2`–`h5` unchanged). The
  article title is the only Level 1.
- New **Custom text** block: rich text + optional source. With a source it
  renders as `<figure><blockquote>…</blockquote><figcaption>`. Not a heading,
  not in the table of contents; the panel hint says to use Heading for
  headings.
- **Grid** replaces Multi-column text: 1–4 columns as today, each column a
  stack of any block except another grid. The column title field goes; it
  becomes a Level 3 heading at the top of its column. Vertical alignment moves
  from Wagtail to Editor mode.
- Outside a grid every block takes a full row: no floating images with text
  around them.
- The **hero image becomes a normal image block** at the top of the body, so
  several are possible. The page's image field becomes an optional **Card
  image** for article cards and menus; if empty, the first image in the
  article; if none, `images/news/IfiBygg.jpg` (as today).
- The image block gets its own **title** field (shown bold under the image).
  Today the body image shows its alt text as the title; the conversion copies
  alt text into title, so nothing visible changes.

## Design

### Where the code goes (decided 2027-01-02)
The old Editor mode's code has "old" in its name, so nobody takes it for
the new one: `models/old_editor_style/` and `views/old_editor_views.py`,
each deleted whole once the banners are redone. The new code goes by kind
of file: `StylesMixin` in `models/page_mixins.py`, `models/style_schema.py`,
`models/colors.py`, the save endpoint in `views/editor_views.py`, the panel
in `frontend/` (`react_islands.md`).

### Where styles live
- `styles = JSONField(default=dict, blank=True)`, no FieldPanel, from a
  `StylesMixin` (abstract model in `models/page_mixins.py`). Built for any
  page (decided 2026-12-30): `ArticlePage` uses it now, the index and
  category pages get it for their banners later (`architecture_roadmap.md`,
  Banners). Keys on articles: block ids (nested blocks too), `"title"`
  (title area), `"page"` (whole article); on banner pages: `"banner"`.
  Values hold only non-default choices, e.g.
  `{"align": "center", "look": "boxed", "bg": "custom", "bg_hex": "#ff8800",
  "text": "turquoise", "contrast": 3, "text_hex": "#0b8f6c"}`.
- Not in `translated_fields`, so Norwegian and English share it. Part of every
  revision, so draft and publish need no extra code. Copying a block in Wagtail
  doesn't copy its style (accepted).
- One schema, `models/style_schema.py` (new): per block type the
  allowed keys, choices and defaults (the banner becomes one more type),
  and per page type which keys it has. Used to validate saves, to render, and
  sent to the panel as JSON (`json_script`) so the panel builds its controls
  from it. It's the single source of defaults; a later admin-editable defaults
  setting would read from here.
- Saving drops keys whose block id is no longer in the body. Fixed keys
  (`title`, `page`, `banner`) stay.

### Colour names (decided 2026-12-30)
- **Saved by colour, not by role.** A name means that colour in every
  theme. Themes change the site around the article (header, links,
  buttons, page background), never what an editor picked, so what the
  editor sees and checks for readability is what visitors get. Auto and
  Transparent are the choices that adapt (banners add Site colour later).
- **The names:** English, lower case, full words, never shown to editors
  (the panel shows translated labels): `turquoise` (Turkis), `pink` (Rosa),
  `purple` (Lilla), `black` (Svart), `white` (Hvit), `offwhite` (`#fffff9`,
  "Off-white", Kremhvit); plus `auto`, `transparent` (Gjennomsiktig) and
  `custom` (Egendefinert, with the hex in the matching `*_hex` key).
- The same names are the CSS class suffixes (`bg-turquoise`,
  `text-offwhite`).
- Adding a colour later: add it to `style_schema.py` and
  `article_styles.css`. Renaming one means migrating `styles` on every page
  and revision: avoid it.
- If dark mode comes (a wish, `docs/wishlist.md`): black or white text with
  no box would be shown as Auto. A display rule, no change to saved data.
- The event calendar colours (`EventPage.calendar_color`) keep their own
  names: a separate pastel set in its own field.

### Rendering
- A template tag (e.g. `{% block_style block_id block_type %}`) outputs
  classes (`align-center look-boxed corners-small bg-turquoise …`) plus CSS custom
  properties only for custom or contrast-shifted colours (`--bg`, `--text`,
  `--border`). No inline declarations: same pattern as `--content-bg` in
  `docs/claude/context/article_style_and_page_mixins.md`.
- CSS: new `static/css/06_components/article/article_styles.css`, one rule per
  choice, colours from `ifiplatform/static/css/01_settings/tokens.css`.
  `article_multicolumn.css` becomes the grid's CSS.
- Auto colours in Python (`models/colors.py`, which already holds
  `HEX_COLOR_VALIDATOR`: luminance, contrast ratio, `auto_text`). Custom and
  contrast-shifted text colours are computed by the panel and saved as
  `text_hex`, so Python needs no HSL maths. Python and the panel test the
  same colour fixtures.
- `static/css/05_objects/article_layout.css`: one fixed article width
  replaces `--content-side-padding`. Image floats in
  `static/css/06_components/article/article_image.css` go.

### Saving and publishing
- One endpoint, `POST api/pages/<id>/styles/` in `views/editor_views.py`
  (any page with `StylesMixin`; banners use it later), replaces
  `save_quick_style`, `save_block_style`, `save_header_style`,
  `save_hero_image_style` and `save_toc_icon_style`
  (`views/old_editor_views.py`). Body: the whole styles
  object. Permission: `can_edit_in_editor_mode`. Anything not in the schema →
  400. Load `page.get_latest_revision_as_object()`, set `styles`, prune,
  `save_revision(user=request.user)`.
- Keep `publish_page` and `unpublish_page` (`views/editor_views.py`).
  Publish publishes the latest
  revision, so it also publishes unpublished Wagtail edits (as today).
- Editor mode stays a switch in the browser: the React island the React
  setup builds first (decided 2026-12-30), on every page that has the
  switch. It keeps the `localStorage` key `ifiEditorMode` and the
  `editor-mode-on` class on `<body>`, which the banner editing CSS reads.
  On articles the panel's top bar uses the same switch component. The page
  always renders the live styles; for
  editors the template also includes the latest revision's styles as JSON.
  With Editor mode on, the panel applies the draft styles; off restores the
  live look. Blocks that exist only in an unpublished draft aren't on the
  page, so they can be styled once published.
- Wagtail's edit view loads the latest revision on every request, so an
  admin save keeps styles saved on the page in between. Pin this with a test.
- **Style-only saves and publishes are marked** (decided 2026-12-30), so
  the research totals can tell them apart. Both Wagtail calls take a log
  action name:
  - Saving: `save_revision(user=..., log_action="ifi.styles_save")`, a log
    entry linked to the new revision.
  - Publishing: if every revision since the live one was a style save,
    `revision.publish(user=..., log_action="ifi.styles_publish")`;
    otherwise the normal `wagtail.publish`.
  - Register both with the `register_log_actions` hook, with translated
    labels ("Styles saved", "Styles published"), so the page history shows
    them.
  - `research_app/totals.py`, in the same pull request: leave revisions
    with an `ifi.styles_save` entry out of `people_saved_draft`.
    `people_published` already counts only `wagtail.publish`. So the
    numbers keep meaning what they meant before, when styling wasn't
    recorded. Counting styling as its own kind would be new data: check
    the Sikt notice first.
  - Side effect: Wagtail's "Aging pages" report takes the last publisher
    from `wagtail.publish`, so it ignores style-only publishes.

### The panel (React island)
- One island, `editor-panel`, set up as in `docs/claude/plans/react_islands.md`
  (Vite + django-vite). Props: schema, live and draft styles, the blocks (id,
  type, card kind, heading level), URLs, permissions, translated strings.
- Previews by setting classes and custom properties on the server-rendered
  blocks (`data-block-id`, `data-block-type`), the same mapping as the template
  tag (shared JSON fixtures in Python and JS tests).
- Parts: top bar, selection layer (outlines, name tags), panel (sections,
  button strips, colour dots with custom picker, contrast stepper, readability
  tag), unsaved-changes warning (`beforeunload`), bottom sheet on phones.
- Vitest for colour maths, class mapping and undo history.

## Converting existing articles

Forward-only migrations, tried on a production copy first. Follow
`docs/claude/context/migrations.md`: raw SQL for the body (a top-level block
type is renamed), update `Revision.content` filtered by `content_type` (the
body is a JSON string there), idempotent revision fixers. Check how a
JSONField is stored inside `Revision.content` before writing `styles` there.

1. **Read-only report** (management command, prod copy): how many articles use
   each old setting and value (radii, widths, column weights, colours). Sets
   the "nearest" thresholds below.
2. **Content migration:**
   - `multi_column` → `grid`; each column title → a Level 3 heading block at
     the top of its column; `column_alignment` → the grid's vertical alignment
     style. Update `_iter_toc_entries` (`models/article_blocks.py`).
   - Hero image → a new image block at the top of the body (title, alt,
     caption); `hero_image` renamed `card_image` (keeps the image);
     `hero_image_title/_alt/_caption` removed after copying.
   - Body images: alt text copied into the new title field.
   - English: move stored English with
     `stored_translations.rename_segment_path()` where a whole path moves, and
     per-page code where a value gets a new block id (hero fields →
     `body.<new id>.title/alt_text/caption`; column titles →
     `body.<grid>.columns.<item>.content.<new id>.text`; alt text duplicated
     to `.title`). Refresh `translation/translated_fields.json` with
     `manage.py update_translation_snapshot`. `golden_segments.json` must not
     change for content that didn't move.
   - Card image fallback: an `ArticlePage` property used by
     `article_card.html` and `THUMBNAIL_FIELDS` in `models/menus.py`; update
     `seed_dev_data`.
3. **Style migration:** `ArticleStyle` + `ArticleBlockStyle` rows → `styles`
   on the live row and the latest revision.

   | Old | New |
   | --- | --- |
   | alignment | same; the title area takes `title_alignment` |
   | box enabled, border visible | Boxed, Border On/Off |
   | card box shadow enabled | card Shadow On/Off (other blocks: dropped) |
   | radius (rem) | nearest Square/Small/Medium/Large |
   | box, background, border, text colour | `turq` → `turquoise`, `bg-light` → `offwhite`, the others the same; hex → Custom |
   | header box | title area box (title/byline/intro boxes dropped) |
   | hero position, width, box | the new top image's alignment, nearest width (16rem/24rem/Wide), box |
   | article card width, list style | nearest width, List row |
   | column gap, weights | Equal / Wide first / Wide last (nearest) |
   | content background | Whole article background |
   | images | square corners (all, the user's choice) |
   | font sizes (paragraphs too, the user's choice), paddings, margins, text shadow, shadow strength/colour, border width, content alignment, exclude flags, TOC icon size, caption styles | dropped |

4. **Later, separately:** drop `ArticleStyle`, `ArticleBlockStyle` and
   their files in `models/old_editor_style/` (the folder goes with the
   banners).

## Steps

**Timing (user, 2026-12-30): all steps before semester start (by Sunday 10
January 2027), done by the project lead and Claude, right after the page
tree releases.** Reasons: before many contributors arrive, and the user
wants to write a lot of articles soon, on the new content model. The panel
is no longer split into contributor issues. If the switch-over isn't
safely rehearsed by 10 January, it moves into the first days of semester
instead of being rushed; the clean-up (step 8) may slip too. The dates
are in `architecture_roadmap.md`.

Each step is one pull request.

1. **Rendering tests first:** every body block type renders, the title area,
   table-of-contents entries (including column titles), the English overlay of
   the body, editor-only context for editors vs visitors.
2. **React setup** (`react_islands.md`), all decided 2026-12-30:
   TypeScript, translations through props. Tooling, plus the Editor mode
   switch as the first island, which goes live with it: Node on the current
   server, and `deploy/deploy.sh` builds the React code before the backup
   and `migrate`, so a failed build stops the deploy before anything
   changes. Both go when production moves to Docker.
3. **Style foundations** (nothing visible): `style_schema.py`, `colors.py`,
   the `styles` field, the template tag, `article_styles.css`, the save
   endpoint, the style-only marks and the research totals change (see
   "Saving and publishing"). Tests: permissions, validation, pruning, draft
   vs live, admin save keeps styles, the marks, the totals leaving
   style-only saves out.
4. **Report** on a production copy; set the thresholds.
5. **Content changes and migrations:** grid, Custom text, the hero image as
   a block, the card image; the content and style migrations; templates
   render from `styles`. Built and rehearsed here, released with step 7.
6. **The panel** in React, behind a setting so it only runs where switched on:
   each control, the selection layer, the bottom sheet, Vitest tests.
7. **Switch-over** (one release): steps 5 and 6 together, new panel on, old
   panel off. Dry-run on a prod copy first.
8. **Clean-up of the article-only parts:** delete `article_block_style.js`
   and `article_quick_style.js`; the partials
   `article_block_style_mini_panel.html`, `article_quick_style_panel.html`,
   `article_save_bar.html`, `_block_box_style.html`,
   `_block_box_data_attrs.html` and `_text_color_style.html`;
   `article_block_trigger.css` (and its line in
   `templates/css_links/article_editor.html`); the five article style
   endpoints in `views/old_editor_views.py` and their URLs; the two style
   models and their files in `models/old_editor_style/` (migration). Remove the old includes from
   `article_page.html`. Update the context notes (`article_block_style.md`,
   `article_style_and_page_mixins.md` and the others that mention them),
   `docs/architecture/ifi_home_app/articles.md`, and tick the `to_fix.md`
   entries.

   **Kept until banners are redone,** because the category, index and
   union-category pages use them for banner editing: `banner_style.js`,
   `title_banner.js`, `article_unsaved_changes.js` (`banner_style.js` calls
   `window.ifiUnsavedChanges`), `article_unsaved_changes_modal.html`,
   `banner_style_panel.html`, `save_banner_style` (the last view in
   `old_editor_views.py`), `PageBannerStyle` and `BannerStyleMixin` (the
   last file in `models/old_editor_style/`), and the
   CSS the banner panel reuses (`article_quick_style.css`,
   `article_block_panel.css`, `article_color_picker.css`,
   `article_unsaved_changes.css`, all in
   `static/css/06_components/article_editor/`). The banner redo removes them
   or moves banners onto the new panel. The switch's own CSS
   (`.editor-mode-toggle`) moves out of `article_quick_style.css` into the
   switch island's CSS at the React setup, so that file can go.

## Verification

- `manage.py test ifi_home_app` after steps 3, 7 and 8 (article rendering,
  permissions, translation guards, golden segments, English crawl).
- Migration dry-run on a production copy with `deploy/rehearse.sh`
  (`docs/operations/releases.md`): `check_pages` finds no errors in Norwegian and
  English, and its editor check finds no converted article whose editor
  text differs from the live page (the bug 0090 fixed); before/after
  screenshots of a sample (how, decided when this step starts); the
  editor check's save test clean. Optional: with `--keep`, open a few
  converted articles in the browser (the editor's JavaScript isn't
  checked otherwise).
- By hand in dev: style blocks, Save draft (a private window still shows the
  old look), Publish, Undo, unsaved-changes warning, keyboard (Tab to the name
  tags, Esc), phone width, readability tag.

## Banners

Decided 2026-12-30, built after semester start: see
`architecture_roadmap.md` (Banners). What it needs from this plan, built
now: the `styles` field from `StylesMixin`, the `api/pages/<id>/styles/`
endpoint, and a schema that knows page types. Until then
`PageBannerStyle` and `banner_style.js` on category, index and
union-category pages stay as they are.
