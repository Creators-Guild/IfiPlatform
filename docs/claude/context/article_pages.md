# models/pages/article.py, section_index.py and info.py — design notes

Last updated: 2027-01-02
Covers: ifiplatform/apps/ifi_home_app/models/pages/article.py, ifiplatform/apps/ifi_home_app/models/pages/section_index.py, ifiplatform/apps/ifi_home_app/models/pages/info.py

Context for future Claude sessions. Not a human-facing doc.

## What goes where

`models/pages/` has one file per page type: `site_root.py`, `info.py`
(`InfoIndexPage`, `CategoryPage`), `news.py`, `tools.py`, `unions.py`,
`events.py`. Two files hold what several of them use: `article.py`
(`ArticlePage`, under a category and the info, news and tool indexes,
plus `ARTICLE_ORDER` and `_articles_including_drafts_for_editor`) and
`section_index.py` (`SectionIndexPage`, the abstract base of the info and
news indexes: intro, general info, banner, once under the site root).

The section files import from `article.py` and `section_index.py`, never
the other way round: `ArticlePage` names its parents as strings. Keep it
so, or the imports go in a circle. `pages/__init__.py` imports nothing,
for the same reason; `models/__init__.py` imports every model.

History: one `models/article_models.py`, then the `models/article/`
package, split further on 2027-01-02 (page tree release 2) and moved into
`models/pages/` the same day. Until release 1,
`ArticlePage.can_create_at()` and `ArticlePage.category` queried the
category and index models, which kept all three in one file.

## _articles_including_drafts_for_editor

Permission is checked once against the *listing* page, not per-article:
`GroupPagePermission` grants are inherited down the tree
(`PagePermissionTester.__init__`'s path-prefix matching), so anyone who can
edit the listing page can edit every article under it too — a safe lower
bound. Without this, editors would have no way to even discover/navigate to
a draft article's URL (see `ArticlePage.route()`, which already lets an
editor view one directly once they have the URL).

## display_author_name

While `author` is still set: nickname (if `author_attribution` asks for it
and one exists) or real name/username. Once `author` is gone (account
deleted), falls back to the frozen `author_display_name` snapshot written
by `account_app`'s `delete_account_view`: literal sentinel `"unknown"`
renders as translated "Unknown", a real string renders as-is, blank means
this article never had a credited author (renders nothing).

## route()

A draft article stays reachable at its normal front-end URL for anyone with
edit rights on it, instead of the plain 404 `Page.route()` raises for
everyone. `subpage_types` is empty (articles have no children), so
`path_components` is only ever non-empty while routing *through* this page
toward another page — meaning the not-live branch here is the only case
that needs overriding.

## style

`style`: this article's `ArticleStyle` row (keyed by `translation_key`).
Created with defaults on first access. Cached per-instance since templates
read it repeatedly. The two-tree `publish_target` / `SOURCE_LANGUAGE_CODE`
(acting on the nb copy from an en page) went in step 4 of the translation
redesign: there is only one page now.

## ARTICLE_ORDER

Every article list sorts with it (the category list and suggested
articles in `info.py`, the news and tool indexes, the home page news in
`views/home_views.py`).
`published_date` is a date, so many articles tie, and Postgres returns
ties in any order: lists changed between loads and `check_pages
--compare` reported false text changes. `-pk` puts the newest created
first. Don't sort an article list by `published_date` alone.

## get_context (ArticlePage)

- `page_has_pending_publish` is computed here rather than inline in the
  template because Django's `{% if %}` can't parse parenthesized
  expressions.
- `can_publish_page`/`can_unpublish_page` check Wagtail's publish/
  unpublish permission, stricter than the edit permission behind
  `can_edit_style`.
- `title`/`meta`/`intro` aren't part of the `body` StreamField (their
  alignment/font-size are `ArticleStyle` fields), so `_effective_block_styles`
  never sees them — their box/text-color styling is added here via fixed
  pseudo ids (`"article-title"`/`"article-meta"`/`"article-intro"`) in the
  same `ArticleBlockStyle` override table, with fallbacks written directly
  (no `BLOCK_STYLE_DEFAULTS` entry exists for these three).
- The title/meta/intro group as a whole (`"article-header"` pseudo id) is
  also independently boxable, same as `multi_column`'s grid wrapper sits on
  top of each column. Side padding isn't part of this one — see
  `header_side_padding`, a plain `ArticlePage` field driving a CSS custom
  property instead, since the header's accent underline needs its margin
  to move together with the indent.

## CategoryPage / SectionIndexPage get_context

Both add `can_edit_style` (same permission check `save_banner_style`
enforces), `english_editor_url` and `translation_nudge`.
