# Page tree redesign (Claude plan)

Last updated: 2027-01-02

Working plan for the to_fix.md entry "Redesign the page tree: one page
type per job". Every choice below was made by the user on 2026-12-30
(explorers: https://claude.ai/artifact/PHqPUAmrrXvgK9jGAp9Wi5,
https://claude.ai/artifact/XRb8AsVavbUUPbHrpYzKK3,
https://claude.ai/artifact/WkAPumcDRfo2wfv39PXj6D). Two releases, then a
contributor issue for the news behaviour; Location pages are a part of
their own in January (`architecture_roadmap.md`). Delete this file when
release 2 is deployed and the Location pages section has moved into a plan
of its own.

Status (2027-01-01): release 1 is deployed (pull request #100), and
`move_sections_to_root` ran on production the same day; the command and
its test are deleted. Decided along the way: tools are one flat list
(groups are a wish in `docs/wishlist.md`), and the tool index may hold
articles too (UiO Printer, Outlook), so all three tool categories were
emptied and deleted. Left for an editor: the link in "Semesterstart 2026
nærmer seg..." that pointed at the old "Verktøy" category.

Release 2, on the same branch `task/page_tree_redesign`, in steps:
1. `NewsIndexPage` (0175, the news index swapped with the helper) and
   `ArticleIndexPage` renamed `InfoIndexPage` (0176), both once under the
   site root, sharing the abstract `SectionIndexPage`: done. The home
   view already finds the news index by type, since `get_section_index`
   can't find a `NewsIndexPage`. The news index lists every article,
   newest first, in its own template (the user's choice, 2027-01-02:
   reusing the info index's template would show an empty "Categories"
   heading and only the 4 newest). The seed puts news articles directly
   under it.
2. `section` and `get_section_index` removed (0177): done. Old
   revisions still hold `section`; a test checks that they open and
   publish.
   Then `pages.py` split (the user's choice, 2027-01-02): `info.py` holds
   `InfoIndexPage` and `CategoryPage`, like the other section files;
   `pages.py` keeps `ArticlePage` and what the sections share. Done.
3. the old home tables removed (0178, which also deletes their content
   types and permissions): done. The home view no longer fills them on
   every load. `IfiPitbullsLogo.jpg` stays: the seed uses it.
4. the one-off `flatten_news` and its test: done. Like
   `move_sections_to_root`, plus: it moves draft articles too (a draft
   left behind would go with its category), it refreshes the menu groups'
   references before listing pages that still link a deleted category, and
   it doesn't list links from pages it deletes itself.
5. seed, docs and notes: done (the seed already changed in step 1).
   `overview.md`, `articles.md`, `to_fix.md` (the page tree entry replaced
   by entries for the news behaviour, "Also show in" and Location pages;
   the `section` help text entry removed), the dashboard guide, the CSS
   README. A new test opens the home page with both indexes deleted: it
   works, so the CLAUDE.md rule about the crash was deleted (the user,
   2027-01-02).

Next: rehearse with `flatten_news`, the pull request, release day, then
delete `flatten_news` and its test.

Production on 2027-01-02 (read-only query): `NewsItem`, `StudentUnion` and
`IfiTool` hold only the dummy entries (4, 4, 3), so they can go. One info
index (26) and one news index (25). Under the news index: no articles
directly; "Semesterstart 2026" (30) with 1 article and the sub-category
"Fadderuke 2026" (61) with 1 article; "IfiPlattform Oppdateringer" (103)
with 3 articles. The "Nyheter" menu heading already links the news index;
no menu link points at a news category, though the reference index still
lists the "Nyheter" group as linking to 30 and 103 (stale), so the command
must look at the menu rows, not the reference index. No page links to the
news categories.

The helper updates more tables than listed below: see
`docs/claude/context/migrations.md`.

Paths are relative to `ifiplatform/apps/ifi_home_app/` unless they start
with `docs/` or `ifiplatform/`.

## Goal

```
SiteRootPage           the site root, never shown           release 1 (the hub's type swapped)
├── InfoIndexPage      once                                 release 2 (ArticleIndexPage renamed)
│   ├── CategoryPage   folders; nest → CategoryPage, ArticlePage
│   └── ArticlePage
├── NewsIndexPage      once                                 release 2 (the news index's type swapped)
│   └── ArticlePage    one list, newest first
├── EventIndexPage     once                                 as today
│   └── EventPage → EventPage (sub-events)
├── UnionIndexPage     once                                 release 1 (StudentUnionCategoryPage renamed)
│   └── UnionPage
├── ToolIndexPage      once                                 release 1 (new)
│   └── ToolPage
└── LocationIndexPage  once                                 January, own part (new)
    └── LocationPage → LocationPage (places inside places)
```

Why: `ArticleIndexPage` is the root ("hub"), the info index and the news
index, told apart by `section`, which drives special cases (breadcrumbs
skip the hub, `ArticlePage.can_create_at()`, `get_section_index()`,
`category_section`). Unions and tools sit inside the info articles though
they are lists of one kind of thing. One page type per job removes the
special cases, and a new section copies the existing pattern.

## Decisions

- **Sections:** unions, tools and (in January) locations get their own
  section under `SiteRootPage`, like events.
- **Categories stay folders.** Each article has one main category, its
  parent, which sets its address and breadcrumb. Articles can link to each
  other in their text.
- **"Also show in", later:** an optional `ParentalManyToManyField` to
  `CategoryPage` (saved with drafts and versions) lets an article, a tool,
  a news item, or later a union or tool index, also show in other
  categories. Category pages list those next to their own, sorted by date;
  the card links to the one address. Links to deleted or unpublished
  categories disappear quietly. A contributor issue after release 2.
- **News is one list of articles.** No news page type and no news
  categories: news is an `ArticlePage` straight under the news index.
  "Siste nytt" goes in release 2.
- **News behaviour** (30-day rule, "Show until", "Earlier news", the home
  page fallback) is a contributor issue after release 2; see below.
- **No colours on cards, and the category colour goes completely:**
  `CategoryPage.color` is removed; pages use the site's accent colour.
  This also settles the parked banner question "category colour or no
  colour". All cards get a redesign later (roadmap part "Cards").
- **The purple union card goes** with its special case. People reach the
  unions through the menus. If editors miss it, "Also show in" can go on
  the union and tool index pages.
- **The old home tables go** in release 2.
- **Two releases:** release 1 = root, unions, tools, colour; release 2 =
  info and news indexes, `section`, "Siste nytt", old home tables.
- **Big events** (Karrieredagen, Hack for drinks): a wish in
  `docs/wishlist.md` (Events), not part of this plan.

## Key technique: keep page ids

Stored English (`SegmentTranslation`: specific content type + id),
`EnglishSlug`, `Site.root_page`, menu links, page choosers, revisions and
log entries all point at page ids (and some at content types). So never
recreate a page as a new type. Two tools:

- **Rename a model** (`migrations.RenameModel`) when the whole model
  becomes the new one: Django renames the content type in place (same id),
  so nothing else changes. Used for `StudentUnionCategoryPage` →
  `UnionIndexPage` (release 1) and `ArticleIndexPage` → `InfoIndexPage`
  (release 2).
- **Swap a single page's type** when one model's rows split into several
  types (the hub, the news index). Raw SQL in a forward-only migration,
  one shared helper (`migrations/_page_type_swap.py`, imported by both
  releases' migrations):
  1. insert the new type's row (`page_ptr_id` = the page id, copied
     fields)
  2. delete the old type's row
  3. `wagtailcore_page.content_type_id` → new type
  4. `wagtailcore_revision.content_type_id` → new type, filtered on
     `content_type` + `object_id` (never `base_content_type`, see
     `docs/claude/context/migrations.md`). Revision JSON can stay: Wagtail
     takes the type from the live page (`with_content_json`), and revisions
     find their page through these columns
  5. `wagtailcore_pagelogentry`, `wagtailcore_workflowstate` (if any),
     `ifi_home_app_segmenttranslation`: same content type update

  Before writing: read `docs/claude/context/migrations.md`.

**Moving pages** happens in one-off management commands run after the
deploy, never in migrations: migrations don't fire Wagtail's move signals,
so no redirects would be made. The commands use `MovePageAction` (Wagtail's
Norwegian redirects) plus `english_urls` (English redirects), and are
deleted after use.

**Menu links are deleted with their page:** `MenuGroupLink.page` is
`on_delete=CASCADE` and `MenuGroup.link_page` is `SET_NULL`
(`models/menus.py`). Before a command deletes an emptied category, it
points every menu link and menu group heading at the new index page and
prints what it changed. A link is removed instead if its group already
links the new index. A deleted page gets no Wagtail redirect, so the
command adds Norwegian and English redirects from its old addresses to the
new index.

## Release 1: root, unions, tools, colour

Deployed 2027-01-01. Kept for reference while release 2 follows the same
pattern.

Models (`models/article/`, or wherever the folders part puts them later):
- `SiteRootPage(Page)`: `parent_page_types = ["wagtailcore.Page"]`,
  `max_count = 1`, `subpage_types` = ArticleIndexPage (until release 2),
  EventIndexPage, UnionIndexPage, ToolIndexPage. `serve()` → 404 (home is
  a Django view). `translated_fields = []` (the root is never shown).
  Swap the hub (`ArticleIndexPage` with `section="hub"`) to it with the
  helper.
- `RenameModel` StudentUnionCategoryPage → UnionIndexPage; template
  `studentunion_category_page.html` → `union_index_page.html`;
  `parent_page_types = ["ifi_home_app.SiteRootPage"]`,
  `max_count_per_parent = 1`. Same fields (intro, general_info,
  union_groups). Stored English rows don't move (same content type id),
  but `translation/translated_fields.json` keys by model name →
  `manage.py update_translation_snapshot`.
- `ToolIndexPage` (new): intro, general_info, no banner until the Banners
  part (decided 2026-12-30); under `SiteRootPage`, once;
  `subpage_types = ["ifi_home_app.ToolPage"]`. Shows every tool in one
  list, by title. No groups (decided 2027-01-01): production has 5 tools
  in "Ifi Verktøy", 1 in "UIO Verktøy" and 2 directly in "Verktøy".
  `ToolPage.parent_page_types = ["ifi_home_app.ToolIndexPage"]`.
- `EventIndexPage.parent_page_types = ["ifi_home_app.SiteRootPage"]`,
  `max_count_per_parent = 1`.
- Remove UnionIndexPage, EventIndexPage and ToolPage from
  `ArticleIndexPage.subpage_types` and `CategoryPage.subpage_types`; drop
  the `"hub"` section choice.
- Remove `CategoryPage.show_nested_tools` and the tools query in
  `CategoryPage.get_context()` and `ArticleIndexPage.get_context()`, with
  the tool card blocks in `article_category_page.html` and
  `article_index_page.html` (this also ends the to_fix entry "Tool card
  markup is copied").
- Remove `CategoryPage.color` (`RemoveField`). Old revisions keep an unused
  `color` key, which Wagtail ignores when loading them.

The command `move_sections_to_root` (one-off), run after the deploy:
1. move the union index under the root
2. create the tool index under the root (Norwegian title "Verktøy"; the
   English title comes from the nightly translation or is set by hand)
3. move every tool page under it, printing each tool's old category (so
   the old split is in the release log if groups come later)
4. point menu links at the tool index, delete the emptied tool categories,
   and add redirects for their old addresses (see above)

Deploy order: backup → deploy (migrations) → run the command → check
Settings → Redirects in both languages and the menus.

Code that changes:
- breadcrumbs (`article_breadcrumbs.html`): skip `SiteRootPage` by type,
  not `section != "hub"`
- `ArticlePage.can_create_at()`: drop the hub check (`SiteRootPage`'s
  `subpage_types` already says no)
- union card: drop `union_categories` from `CategoryPage.get_context()`
  and `ArticleIndexPage.get_context()` and the purple cards in
  `article_category_page.html` and `article_index_page.html`
- category colour: the `--accent-color` lines in
  `article_category_page.html`, `article_index_page.html`,
  `partials/article_card.html`, `partials/category_card.html` and
  `pages/article_page.html` (`page.category.color`); the CSS that reads
  `var(--accent-color, …)` (`page_title.css`, `article_header.css`,
  `article_toc/*.css`, `category_card.css`) must fall back to the site's
  accent, not the border colour. Union pages keep their own purple accent
  (`union_page.html`) until the union pages redesign.
- `admin.py` and `check_peoply_union_matches.py` look up the union
  category to create stubs under: `UnionIndexPage.objects.live().first()`;
  `--parent-slug` goes (only one exists)
- seed (`seed_dev_data/command.py`, `unions.py`, `tools.py`, `menus.py`,
  the `color=` arguments, `CATEGORY_SPECS`): build the new tree;
  `test_seed_dev_data` and `test_english_crawl` cover it
- dashboard guide `templates/wagtailadmin/home/guide.html`: tree text

Tests:
- type-swap helper: an ArticleIndexPage with stored English, an English
  slug, two revisions and a log entry → swap → same id, `.specific` is
  SiteRootPage, English still shown under `english()`, revisions'
  `as_object()` works, reverting to the older revision works
- tree rules: SiteRootPage, UnionIndexPage, ToolIndexPage and
  EventIndexPage only where allowed, only once
- the command: redirects for old `/nb/` and `/en/` union, tool and tool
  category addresses; menu links point at the tool index; every tool moved
- existing suites (union page, peoply, menus, crawl, seed) pass

## Release 2: info and news indexes, `section`, "Siste nytt", old home tables

- Swap the news index (`section="news"`) to `NewsIndexPage` (helper).
  `subpage_types = ["ifi_home_app.ArticlePage"]`.
- `RenameModel` ArticleIndexPage → InfoIndexPage (only the info index is
  left of that model). `subpage_types` = CategoryPage, ArticlePage.
- Both under SiteRootPage, once. `CategoryPage` parents = InfoIndexPage,
  CategoryPage. `ArticlePage` parents = InfoIndexPage, NewsIndexPage,
  CategoryPage.
- Replace the `section` readers: `get_section_index("news")` (home view) →
  `NewsIndexPage.objects.live().first()` (`category_section` went in
  release 1); then `RemoveField section` and `get_section_index`.
- Shared fields and template: a small abstract base for the two indexes
  (intro, general_info, banner style mixins). NewsIndexPage has its own
  template listing every article (see the status above).
- New model names → `update_translation_snapshot`; stored English follows
  through the helper and the rename.
- The home templates crash if an index is missing (CLAUDE.md rule; guards
  deliberately deferred): keep the seed and production tree complete.
- **Old home tables:** delete `NewsItem`, `StudentUnion` and `IfiTool`
  (one migration; check their row counts on the production copy first, in
  case someone typed real entries in the Django admin), the `dummydata/`
  folder, the code in `views/home_views.py` that fills and reads them on
  every home page load (up to 6 queries for nothing), `StudentUnion` in
  `admin.py`, the six images only the dummy data uses
  (`ifiplatform/static/images/ifi_tools/` CliffiLogo, IfiRomLogo,
  PeoplyLogo; `ifiplatform/static/images/studentunions/` IFIRastløsLogo,
  PitchLogo, ProgSysLogo), and the pointer comment in
  `translation/glossary_terms.py` (the glossary entries stay).
  `HomeBoardMessage` in `models/home_models.py` stays; fix that file's
  docstring.

The command `flatten_news` (one-off), run after the deploy: move every
article in the news categories (on production: "Semesterstart 2026",
"Fadderuke 2026" inside it, "IfiPlattform Oppdateringer"; in the seed:
"Siste nytt") up to the news index, point
menu links at the news index, delete the emptied categories and add
redirects (see "Key technique"). Deploy order as in release 1.

Tests: tree rules for the two indexes; `section` gone; the home page with
and without news; the command's redirects and menu links; existing suites
pass.

## After release 2: news behaviour (contributor issue)

- `NewsIndexPage` holds the rule: news is current for 30 days after its
  `published_date` (a number field, default 30).
- `ArticlePage` gets an optional "Show until" date that overrides the rule
  (info articles may use it too); the editor sees the date that applies.
- After that date the item leaves the home page, the top of the news
  index and category pages. It stays published, at the same address, in
  an "Earlier news" list on the news index. Nothing is deleted. (Not
  Wagtail's own expiry: that unpublishes the page.)
- When no news is current, the home page shows the 3 newest anyway,
  marked as earlier news.
- Worked out from the date when a page loads: no timer.

## Location pages (January, own part)

Built right after semester start by the project lead and Claude (models,
moving the opening hours); the page parts then become contributor issues.
Gets a plan of its own when it starts; the decisions:

- A `LocationPage` is an article (same body and Editor mode, on a base
  shared with `ArticlePage`) with three extra parts: **Where** (always:
  address, where in the building, map link), **Opening hours** (only if it
  has any), **Upcoming events here** (only if there are any: the next 5
  and a link to all events). Events at a place inside it don't show on
  the outer place's page.
- **Own section:** `LocationIndexPage` ("Steder") under `SiteRootPage`,
  once. Categories can show a place through "Also show in".
- **Places inside places:** a place page can sit inside another (Escape,
  the library and an auditorium inside Ole-Johan Dahls hus); the outer
  page lists them.
- **Opening hours move into the place page** (user: "this is
  architecture, best do it proper now"). `OpeningPeriod` and
  `LocationClosure` get a `ParentalKey` to the place page; the `Location`
  snippet goes. Changing hours then means publishing the page, and old
  versions are kept. The home page box reads the place pages that have
  hours; its behaviour stays as the user chose it
  (`docs/claude/context/home_openinghours.md`), and each place name links
  to its page. To move: the four places' rows, their stored English
  (`SegmentTranslation` is keyed by content type + id), `note`,
  `hours_unconfirmed`, `warning`, `show_parts`, `half_price_minutes`, the
  box order, migration 0162's data, the seed, the translation snapshot,
  the context note and `docs/architecture/ifi_home_app/opening_hours.md`.
  Forward-only; rehearse on a production copy.
- **Events get a "Place" field** (a link to a place page). The Peoply sync
  fills it from Peoply's `locationName`; editors can change it. Peoply's
  names don't always match the page title ("Ole Johan Dahls-hus"), so a
  place has a list of other names to match. The event page shows
  "Where: <place> →"; the opening hours box uses the field instead of
  `event_location` text matching, which fixes the to_fix bug about Escape
  events. Each event's `location_articles` can go once places have pages
  (editors move the links by hand); map links on events stay for places
  without a page.
- **Room for a map:** positions (latitude, longitude) go into the "Where"
  part later: a map on each place page and on "Steder", maybe matching
  Peoply events by position (Peoply sends it).

## Both releases

- Forward-only migrations. Rehearse and release as in `docs/operations/releases.md`:
  `deploy/rehearse.sh <branch> <command>` until `check_pages` finds no
  errors (all old addresses work or redirect, English still shown, the
  editor check and its save test clean). Then release day: deploy by hand,
  run the command, compare (the menu changes must be the planned ones).
  Going back means restoring the backup `deploy.sh` took.
- Docs per release: `docs/architecture/overview.md` (tree), `articles.md`,
  `unions_and_tools.md`, `menus.md`, `events.md` (EventIndexPage parent),
  `translations.md` if needed; `docs/claude/context` notes (article pages,
  unions, event models, translation overlay); the to_fix entries (remove
  when done).
- Found while checking the code (2026-12-30):
  - Instagram accounts link to union pages by id
    (`InstagramAccount.union_page`), so moving the unions doesn't affect
    them.
  - Redirects on page moves were fixed on 2026-10-13 (68f9099); the
    commands rely on that.
  - The CLAUDE.md rule that the home templates crash when an index page is
    missing is probably out of date: the code that crashed (the old
    article side menu) was removed on 2026-09-29 (c8d6387). Confirmed in
    release 2 step 5 by
    `test_home_page_opens_without_the_info_and_news_indexes`.
