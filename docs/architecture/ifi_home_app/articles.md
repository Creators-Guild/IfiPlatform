# Articles

Last updated: 2027-01-02

How information articles and news are built: the four page types
(`InfoIndexPage`, `NewsIndexPage`, `CategoryPage` and `ArticlePage`), the StreamField
blocks editors put in an article body, and the on-page style system
(`ArticleStyle` and `ArticleBlockStyle`). Read
[overview.md](../overview.md) first for the page tree, and
[frontend.md](../frontend.md) for how templates and CSS are loaded.
Student union and tool pages are in [unions_and_tools.md](unions_and_tools.md),
events in [events.md](events.md), and the side menu in [menus.md](menus.md).

## What it is

- **Visitors** see an index page: "Informasjonsartikkler" with category
  cards and suggested articles, or "Nyheter" with every news article,
  newest first. A category lists its subcategories and articles. An article has a title, a byline, an
  intro, an optional hero image, a table of contents and a body.
- **Editors** write the content (title, intro, body and so on) in the
  Wagtail admin, like any other Wagtail page.
- **Editors** style an article *on the page itself*, with "Editor mode":
  padding, alignment, font size, colours, boxes and shadows. These
  settings are not part of the Wagtail page. They are saved in their own
  tables and go live at once, with no draft or publish step.

## Where it sits in the page tree

The models are in `apps/ifi_home_app/models/pages/`: `ArticlePage` in
`article.py`, `InfoIndexPage` and `CategoryPage` in `info.py`, and
`NewsIndexPage` in `news.py`.

```
SiteRootPage                                the site root, see overview.md
├── InfoIndexPage
│   └── CategoryPage
│       ├── ArticlePage
│       └── CategoryPage                    categories can be nested
└── NewsIndexPage
    └── ArticlePage                         news has no categories
```

| Page type | May sit under (`parent_page_types`) | May hold (`subpage_types`) |
| --- | --- | --- |
| `InfoIndexPage` | `SiteRootPage` | `CategoryPage`, `ArticlePage` |
| `NewsIndexPage` | `SiteRootPage` | `ArticlePage` |
| `CategoryPage` | `InfoIndexPage`, `CategoryPage` | `ArticlePage`, `CategoryPage` |
| `ArticlePage` | `CategoryPage`, `InfoIndexPage`, `NewsIndexPage`, `ToolIndexPage` | nothing |

- Each index exists once, straight under the root.
- The home page's newsbar takes its articles from the news index, which
  it finds by its type.
- Menus don't follow the tree. Editors pick menu links by hand, see
  [menus.md](menus.md).

## The models and the fields that matter

### InfoIndexPage and NewsIndexPage

| Field | For |
| --- | --- |
| `intro`, `general_info` | Rich text under the title |

Both get these fields and the title banner from an abstract base,
`SectionIndexPage` in `section_index.py`.

- `InfoIndexPage.get_context()` adds `main_categories` and
  `seasonal_categories` (live child categories) and `suggested_articles`:
  the 4 newest articles anywhere below the index.
- `NewsIndexPage.get_context()` adds `articles`: every article in it,
  newest first.

### CategoryPage

| Field | For |
| --- | --- |
| `intro`, `general_info` | Rich text under the title |
| `active_from`, `active_until` | Leave both blank for a normal category. Set them for a *seasonal* one, shown under "Happening now" only between those dates |

`get_context()` adds `main_subcategories`, `seasonal_subcategories` and
`articles` (direct children, newest first).

### ArticlePage

| Field | For |
| --- | --- |
| `intro` | Rich text shown under the title, and cut short on article cards |
| `hero_image`, `hero_image_title`, `hero_image_alt`, `hero_image_caption` | The big image at the top. How it is placed is styling, see [ArticleStyle](#articlestyle-whole-article-style) |
| `author`, `author_attribution` | Who wrote it, and whether to show their real name or nickname |
| `author_display_name` | A saved name, written by `account_app` when the author deletes their account |
| `published_date` | Required. Lists are sorted by this, newest first |
| `show_on_homepage` | Whether the home page may show this article |
| `body` | The StreamField, see [the blocks](#the-streamfield-blocks) |

Useful properties:

- `display_author_name`: the name to show in the byline. Once the author
  is deleted it falls back to `author_display_name` (the value `"unknown"`
  shows as "Unknown").
- `toc_entries` and `has_headings`: the table of contents, built from the
  body.
- `style`: the article's `ArticleStyle` row.

### Drafts

- `ArticlePage.route()` lets anyone who can edit a draft article open it
  at its normal URL. Everyone else gets a 404. The template then shows a
  big "DRAFT" banner.
- Category and index listings include draft articles for users who can
  edit the listing page, so editors can find them. Article cards show a
  "Draft" badge for them.

## The StreamField blocks

The block definitions are functions in
`apps/ifi_home_app/models/article_blocks.py`. They are functions, not
shared objects, because Wagtail can't reuse one block object in several
places. `_body_content_blocks()` lists the blocks allowed at the top level
of `ArticlePage.body`.

| Block | Editors use it for | Rendered in |
| --- | --- | --- |
| `heading` | A section heading. "Level 1" to "Level 4" become `h2` to `h5` | `article_body_blocks.html` |
| `paragraph` | Rich text | `article_body_blocks.html`, `article_column_content.html` |
| `multi_column` | 1 to 4 columns side by side, each with an optional title and its own content. `column_alignment` decides where a shorter column's space goes | `article_body_blocks.html` |
| `image` | An image with optional alt text and caption | `article_image_block.html` |
| `article_card` | A card linking to another `ArticlePage` | `article_card.html` |
| `category_card` | A tile linking to a `CategoryPage` | `category_card.html` |
| `union_card` | A card linking to a `UnionPage` | `union_card.html` |
| `tool_card` | A card linking to a `ToolPage` | `tool_card.html` |

All templates are in `templates/info_articles/partials/`. Inside a column,
editors can use `paragraph`, `image` and the four card blocks, but not
`heading` or another `multi_column`.

- `paragraph` is a `StructBlock` with one `text` field, not a bare
  `RichTextBlock`, so it can carry block styles like the others.
- **Table of contents:** `_iter_toc_entries()` collects every top-level
  `heading`, plus every column title (as an `h3`). Each heading gets an
  `id` made with `slugify` from its text, and the contents list links to
  those ids.
- `union_group_block()` is in the same file but is not an article block.
  It is used by `UnionIndexPage`, see
  [unions_and_tools.md](unions_and_tools.md).

## Article and block styles

Styling lives outside the Wagtail page on purpose, in two plain Django
models, keyed by the page's `translation_key`. English is shown on the
same page, so an article looks the same in both languages, and a style
change needs no translation or publish.

| Model | File | One row per | Saved by |
| --- | --- | --- | --- |
| `ArticleStyle` | `models/old_editor_style/article_style.py` | article | the "Global editor" panel, and the title/intro/meta, hero image and contents icon panels |
| `ArticleBlockStyle` | `models/old_editor_style/block_style.py` | block in an article (`translation_key` + `block_id`) | the per-block style panel |
| `PageBannerStyle` | `models/old_editor_style/banner_style.py` | index or category page | the banner panel |

Nobody edits these in the Wagtail or Django admin. They are only edited on
the page, in Editor mode.

### ArticleStyle: whole-article style

`ArticlePage.style` gets or creates the row the first time it is read,
with default values. It holds:

- **Body:** `content_side_padding`, `content_alignment`,
  `content_font_size_multiplier`, and a background colour
  (`content_bg_enabled`, `content_bg_color`, `content_bg_custom_color`).
- **Header** (title, byline and intro): alignment and font size for each,
  and `header_side_padding`.
- **Hero image:** position, width, padding, and an optional box with
  colour, rounded corners and shadow.
- **Contents icon:** `toc_icon_size`.

Two things are different from the other fields:

- **Saving a new alignment overwrites blocks.** When `content_alignment`
  changes, `save_quick_style` writes that alignment into the
  `ArticleBlockStyle` row of every block that has an alignment, and into
  the title, meta and intro alignment. A block can opt out with
  `exclude_from_global_alignment`. The save button then reads "Save and
  Apply".
- **The font size multiplier never changes stored values.** It is applied
  when the page is shown, on top of each block's own size.

### ArticleBlockStyle: one block's style

One row per block that an editor has styled. Every field can be empty,
and an empty field means "use the default". The defaults are in
`BLOCK_STYLE_DEFAULTS` in `block_style.py`, one entry per block type. The
fields cover side padding, alignment, font size, width and height, column
gap and weights, text colour and shadow, and a "box" (border, background,
rounded corners, padding, margin and shadow).

`block_id` is usually the StreamField block's own id. Some ids are made up
for parts that are not blocks of their own:

| `block_id` | Styles |
| --- | --- |
| `<block id>` | a body block, or a column (a column has its own id) |
| `<column id>-title` | a column's title |
| `<image id>-caption`, `-cap-title`, `-cap-body` | an image's caption box, caption title and caption text |
| `article-title`, `article-meta`, `article-intro`, `article-header` | the title, byline, intro and the box around all three |

### How a style reaches the HTML

1. `ArticlePage.get_context()` loads every `ArticleBlockStyle` row for the
   article.
2. `_effective_block_styles()` walks the body, columns included, and
   builds a `block_styles` dictionary: `{block_id: {...}}`, with the
   saved value where there is one and the default otherwise.
3. The templates look each block up with the `lookup` filter
   (`templatetags/article_extras.py`) and write the values as inline
   `style="..."` and CSS custom properties. `_block_box_style.html` and
   `_text_color_style.html` hold the shared inline CSS for boxes and text
   colour.
4. `ArticleStyle` values are read straight from `page.style` and set as
   custom properties on `.article-page`, for example
   `--content-side-padding` and `--content-font-size-multiplier`. The CSS
   in `05_objects/article_layout.css` and
   `06_components/article/article_header.css` uses them.

On screens narrower than 45rem the CSS resets padding and header font
sizes, so a style made on a big screen can't break the phone layout.

### The save endpoints

The panels send JSON to small views in `views/old_editor_views.py`, and
Publish and Unpublish are in `views/editor_views.py`. The URLs are in
`urls.py` under `api/articles/<page_id>/` and `api/pages/<page_id>/`.

| View | Saves |
| --- | --- |
| `save_quick_style` | The Global editor: body padding, alignment, font size multiplier, background, and "Reset all to default" |
| `save_block_style` | One `ArticleBlockStyle` row. `BLOCK_STYLE_FIELDS` lists which fields each block type may set |
| `save_header_style` | Title, intro and meta alignment and font size, and header padding |
| `save_hero_image_style` | The hero image fields on `ArticleStyle` |
| `save_toc_icon_style` | `toc_icon_size` |
| `save_banner_style` | `PageBannerStyle`, for index and category pages |
| `publish_page`, `unpublish_page` | Publish or unpublish the article from the page (both languages at once) |

Every view checks permission again with `can_edit_in_editor_mode()` (or
the publish versions), so the Editor mode switch is not a security
boundary. It only hides and shows the panels, and remembers its state in
`localStorage`.

The browser side is in `static/js/`: `article_editor_mode.js` (the
switch), `article_quick_style.js` (Global editor), `article_block_style.js`
(the block panel), `article_unsaved_changes.js` (the save bar and the
"unsaved changes" dialog) and `banner_style.js`. Changes show as a preview
at once, but are only sent when the editor presses Save in the save bar.

## How a page is rendered

There is no `urls.py` entry for these pages. Wagtail finds the page in the
tree and calls its `get_context()` and `template`:

| Page | Template | Section CSS (`section_css`) |
| --- | --- | --- |
| `InfoIndexPage` | `info_articles/pages/info_index_page.html` | `css_links/category.html` |
| `NewsIndexPage` | `info_articles/pages/news_index_page.html` | `css_links/category.html` |
| `CategoryPage` | `info_articles/pages/article_category_page.html` | `css_links/category.html` |
| `ArticlePage` | `info_articles/pages/article_page.html` | `css_links/article.html` |

- All four extend `home_base.html` and use the side menu from
  `templates/partials/sidemenu/sidemenu.html`.
- For editors (`can_edit_style` in the context), `page_css` also loads
  `css_links/article_editor.html`, and the template includes the panels
  and scripts.
- `article_page.html` includes `article_body_blocks.html` for the body.
  For a `multi_column`, that includes `article_column_content.html` for
  each column. Both hand images to `article_image_block.html` and cards to
  the card partials.
- `article_card.html` is also used by the home page newsbar and by event
  pages.
- Index and category pages show the title through `page_title_banner.html`,
  with an optional coloured banner from `PageBannerStyle`
  (`BannerStyleMixin` in `models/old_editor_style/banner_style.py`).

## Translations

There is one Norwegian page tree; English is shown on the same pages. How
that works is in [translations.md](../shared/translations.md). What is
special here:

- **Styles, publish and unpublish** apply to both languages at once,
  since there is only one page.
- `TranslationWarningMixin` sets `needs_translation`, which shows a
  "This page hasn't been translated yet" note to visitors when some of the
  English is missing. `EditorModeMixin.translation_nudge()` shows editors
  a "missing" or "out of date" banner, and `english_editor_url()` links
  Editor mode to the English editor.

## Where to change things

| If you want to… | Look at |
| --- | --- |
| Add a field to an article, category or index | `models/pages/article.py` (articles), `section_index.py` (both indexes), `info.py` (the info index, categories) or `news.py`, then `makemigrations` |
| Add or change a body block | `_body_content_blocks()` in `models/article_blocks.py`, and `article_body_blocks.html` (and `article_column_content.html` if it can go in a column) |
| Make a new block styleable | `_effective_block_styles()` and `BLOCK_STYLE_DEFAULTS` in `block_style.py`, `BLOCK_STYLE_FIELDS` in `views/old_editor_views.py`, and `article_block_style.js` |
| Change a style default | `BLOCK_STYLE_DEFAULTS` (blocks) or the field's `default=` in `models/old_editor_style/article_style.py` (whole article) |
| Change what the index or category page lists | `get_context()` of that model in `info.py` or `news.py` |
| Change how an article looks | `article_page.html`, and the CSS in `static/css/05_objects/article_layout.css` and `06_components/article/` |
| Change the article card | `info_articles/partials/article_card.html`, `06_components/cards/article_card.css` |
| Change the table of contents | `_iter_toc_entries()` in `article_blocks.py`, `article_page.html`, `06_components/article_toc/`, `static/js/table_of_content.js` |
| Change who may use Editor mode | `EditorModeMixin` and `editor_mode_allowed()` in `models/page_mixins.py` |

All paths are inside `apps/ifi_home_app/`.

## Gotchas

- **Removing or renaming a block type** in `_body_content_blocks()` needs
  a migration that reads and writes the body with raw SQL. Wagtail stores
  old bodies in revisions too.
- **A page mixin is an abstract model** (it subclasses `models.Model` and
  has `abstract = True` in its `Meta`), like those in
  `models/page_mixins.py`. A migration records a plain class by its file
  path, and then that file could never move. `tests/test_migration_paths.py`
  fails if a migration names the app's code. For the same reason a data
  migration uses `apps.get_model()` instead of importing a model.
- **Style rows are never cleaned up.** Deleting a block or a page leaves
  its `ArticleStyle` and `ArticleBlockStyle` rows behind. Copying a page
  in Wagtail gives it a new `translation_key`, so the copy starts with
  default styles.
- **Changing the number of columns** in Wagtail makes a saved
  `column_weights` override stop matching, and the columns go back to
  equal widths.
- **Headings with the same text** get the same `id`, so the contents
  list jumps to the first one.
- **Seasonal categories** are hidden from listings outside their dates,
  but their URL still works.
