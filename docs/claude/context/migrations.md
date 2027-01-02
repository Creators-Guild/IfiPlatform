# ifi_home_app migrations — gotchas

Last updated: 2027-01-02
Covers: ifiplatform/apps/ifi_home_app/migrations/0089_merge_paragraph_styled_text.py, ifiplatform/apps/ifi_home_app/migrations/0090_fix_revision_content_type_and_body_shape.py, ifiplatform/apps/ifi_home_app/migrations/0093_articleblockstyle_finalize_translation_key.py, ifiplatform/apps/ifi_home_app/migrations/_page_type_swap.py, ifiplatform/apps/ifi_home_app/migrations/0171_site_root_page.py, ifiplatform/apps/ifi_home_app/migrations/0175_news_index_page.py, ifiplatform/apps/ifi_home_app/migrations/0177_remove_infoindexpage_section.py, ifiplatform/apps/ifi_home_app/migrations/0028_studentunioncategorypage_unionpage.py, ifiplatform/apps/ifi_home_app/migrations/0029_toolpage.py, ifiplatform/apps/ifi_home_app/migrations/0117_eventindexpage_eventpage.py, ifiplatform/apps/ifi_home_app/migrations/0149_resync_union_translation_segments.py, ifiplatform/apps/ifi_home_app/migrations/0173_tool_index_page.py, ifiplatform/apps/ifi_home_app/models/page_mixins.py, ifiplatform/apps/ifi_home_app/tests/test_migration_paths.py

Lessons from real data-loss bugs in this app's migrations. The migrations
listed above carry the full per-migration story in their own docstrings;
this note is the general rules to apply to *future* migrations.

## Renaming or removing a StreamField block type: use raw SQL

Wagtail's `StreamBlock.to_python()` silently drops any **top-level** stream
child whose `"type"` isn't in the *current* schema's `child_blocks`, the
moment the field is loaded. A data migration that reads `page.body` (or
`page.body.raw_data`) through the ORM — even a historical
`apps.get_model()` instance — has already lost the renamed/removed blocks
before its own code runs. Nested content (e.g. inside a `multi_column`
column) is resolved lazily and is not affected.

Pattern (see 0089): read and write `ArticlePage.body` with raw SQL via
`schema_editor.connection.cursor()`, and transform the raw JSON with
`wagtail.blocks.migrations.operations` /
`utils.apply_changes_to_raw_data`.

Treat any StreamField-shape-changing migration as high risk: dry-run the
transform against a DB copy, check that `ArticleBlockStyle` overrides still
match by block id afterwards, and render every changed page (not just
`manage.py check`).

## Touching `Revision.content`

Found the day after 0089 shipped, via a live report of text disappearing on
save in the Wagtail admin (fixed by 0090):

1. Filter revisions by `content_type`, **never** `base_content_type`.
   `base_content_type` is always `wagtailcore.page`, so filtering on the
   subclass's content type matches zero rows, silently.
2. `revision.content["body"]` is a JSON-encoded **string**, not a parsed
   list. It needs an explicit `json.loads()` / `json.dumps()` round trip.
   The live `ArticlePage.body` column doesn't have this quirk.

Why it matters: the Wagtail admin editor loads the *latest revision*, not
the live row. A revision left in an old block shape renders as an empty
widget, and saving writes that emptiness back. This project's own
`publish_page` view (publishes `get_latest_revision()`) can also push a
stale revision onto the live row.

Write revision fixers to be **idempotent**: check each block's current
shape before changing it. `wagtail.blocks.migrations` operations match on
type alone and would double-wrap already-fixed blocks. 0090 is the example.

Known leftover, not fixed: about 180 revisions still hold a `"box"` block
type removed by `0077_unwrap_box_blocks`. It's the same latent bug shape.
Fix it with the same pattern if it ever surfaces.

## Changing a page's type: `_page_type_swap.py`

For when one model's rows split into several page types (the hub became
`SiteRootPage` in 0171; the news index became `NewsIndexPage` in 0175,
copying `intro` and `general_info`). When a whole model becomes another,
use `RenameModel` instead: the content type is renamed in place and
nothing else changes (`StudentUnionCategoryPage` → `UnionIndexPage` in
0172, `ArticleIndexPage` → `InfoIndexPage` in 0176, each renaming its
permissions by hand, as Django doesn't).

- Never recreate the page as a new type: stored English
  (`SegmentTranslation`, content type + id), `EnglishSlug`,
  `Site.root_page`, menu links, revisions and log entries point at its id.
- The helper changes the type in every table that stores a page's
  specific type next to its id (`TYPE_COLUMNS`), plus wagtail-localize's
  `translationsource`, keyed by `translation_key`. These were found by
  listing every table with a `content_type` column (2027-01-01). A new
  Wagtail or app table that does the same must be added there.
- Only rows with the old type change, so rows that store the base type
  (`base_content_type`, `to_content_type` in the reference index) stay.
- Revision JSON isn't touched: Wagtail takes the type from
  `Revision.content_type` and ignores keys the new model lacks
  (`with_content_json`), so old revisions still load and can be published.
  The same goes for a removed field: revisions saved before 0177 still
  hold `section`.
- Tables missing from the database are skipped: on a fresh test database
  some Wagtail tables are created after this app's migrations, and they're
  empty anyway.
- The file name starts with `_`, so Django's migration loader skips it.
- `tests/test_page_type_swap.py` checks copied fields, revisions, log
  entries, stored English, the English address of a child, the editor
  (also on a revision that still holds `section`) and a second run. It
  calls the helper with today's models: a migration's own function looks
  up old model names (`ArticleIndexPage`) that no longer exist once a later
  migration renames them, so it can't run in the tests. The rehearsal runs
  the migrations themselves.

## Moving or deleting pages: a one-off command, not a migration

Migrations don't fire Wagtail's page-move signals, so a page moved in a
migration gets no redirects. Move pages in a one-off management command
run right after the deploy (`docs/operations/releases.md`), then delete
the command and its test. Two are in git history: `move_sections_to_root`
(c9a04e3) and `flatten_news` (535b985).

- `page.move()` makes the Norwegian redirects (Wagtail) and the English
  ones (`translation/english_urls.py`). Move drafts too: a draft left
  under a page the command deletes goes with it.
- A deleted page gets no redirect. Before deleting, point the `Redirect`
  rows that lead to it at the new page (they're deleted with it), then
  add Norwegian and English redirects from its old addresses.
- Menu links are deleted with their page (`MenuGroupLink.page` is
  `CASCADE`, `MenuGroup.link_page` is `SET_NULL`): point them at the new
  page first, or remove a link whose group already links it.
- Find menu links from the menu rows, not the reference index: on
  production it listed a menu group as linking two news categories no row
  linked. Refresh the menu groups' references
  (`ReferenceIndex.create_or_update_for_object`) before listing the pages
  that still link a deleted page.
- All in one transaction, and a second run finds nothing to do.

## Migrations must not name this app's code

A migration records a page's plain mixin classes in `bases=` by their file
path, and a data migration that imports live code names it too. Every
fresh database (each test run, each new contributor) runs every
migration, so such a file could never move or be renamed. Until
2027-01-02 that kept `models/article_models.py` (a shim for 0028, 0029,
0117 and 0149) and `models/page_mixins.py` (0173, 0175) in place.

Cut on 2027-01-02:
- The mixins were taken out of `bases=` in 0028, 0029, 0117, 0173 and
  0175. Django doesn't track bases, so `makemigrations` stays quiet and
  the tables are the same. The historical models lose only mixin
  methods, and no migration calls one.
- 0149 imported the live `UnionPage` and became a no-op: it had run on
  production, and a fresh database has no union pages to fix.
- The page mixins (`page_mixins.py`, and `EnglishPreviewMixin` in
  `translation/english_overlay.py`) are abstract models. Django replaces
  an abstract parent with its own parents, so a migration writes
  `models.Model`, not our path. A plain class is written by its path.
- `tests/test_migration_paths.py` fails if a migration names app code.
  One exception: `rename_segment_path` in
  `translation/stored_translations.py` is written for migrations (0159
  uses it). Keep its name, place and arguments.

Rules:
- A new page mixin subclasses `models.Model` with `abstract = True`.
- A data migration uses `apps.get_model()`, never the live model. If it
  really needs live code, make it a one-off command (above) or copy the
  code into the migration.
- An old migration may be edited as long as it still builds the same
  database: production only remembers which migrations ran. The full
  suite checks it, since the test database is built from every migration.

## Data-consolidating migrations are forward-only

On SQLite, `RemoveField`/`AlterField` are done by rebuilding the table.
Reversing a `RemoveField` of a FK (0093 dropped `ArticleBlockStyle.article`
after 0092 backfilled `translation_key` and deduplicated rows) re-adds the
column **empty**, because nothing captured the old values. Reversing
further then fails on `NOT NULL`, but each migration is its own transaction
on SQLite, so the emptied column is already committed. Data is gone.

Rules:
- Don't test-reverse a migration chain that removes a field made redundant
  by an earlier data migration, especially one with a non-reversible step
  like a dedup that deletes rows.
- Say "forward-only" in such a migration's docstring instead of relying on
  Django's auto-generated reverse.
- If it happens anyway: restore from a pre-migration backup and migrate
  forward again. Don't try to patch the reverse path in place.
