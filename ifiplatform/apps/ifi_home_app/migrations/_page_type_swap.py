"""Change one page's type in place, keeping its id. Forward-only.

Shared by the page tree migrations. Stored English, English slugs,
Site.root_page, menu links, revisions and log entries all point at the
page's id, so the page keeps it. Raw SQL, because the ORM can't change a
model instance's class. The name starts with "_", so Django doesn't load it
as a migration.

Design rationale: docs/claude/context/migrations.md"""

# Every table that stores a page's specific type next to its id:
# (table, type column, id column). Each row is updated only where the type
# is the old one, so rows that store the base type (wagtailcore.page) are
# left alone.
TYPE_COLUMNS = [
    ("wagtailcore_revision", "content_type_id", "object_id"),
    ("wagtailcore_pagelogentry", "content_type_id", "page_id"),
    ("wagtailcore_workflowstate", "content_type_id", "object_id"),
    ("wagtailcore_referenceindex", "content_type_id", "object_id"),
    ("wagtailsearch_indexentry", "content_type_id", "object_id"),
    ("wagtailadmin_editingsession", "content_type_id", "object_id"),
    ("wagtailadmin_formstate", "content_type_id", "object_id"),
    ("ifi_home_app_segmenttranslation", "content_type_id", "object_id"),
    ("ifi_home_app_waitingforenglish", "content_type_id", "object_id"),
]


def _content_type_id(apps, model):
    content_type = apps.get_model("contenttypes", "ContentType")
    return content_type.objects.get_or_create(
        app_label=model._meta.app_label, model=model._meta.model_name
    )[0].id


def swap_page_type(apps, schema_editor, page_id, old_model, new_model, fields=()):
    """Turn page `page_id` from `old_model` into `new_model`. `fields` are
    the new model's own fields, copied from the old model's columns of the
    same name. Old fields not in `fields` are dropped; old revisions keep
    them in their JSON, which Wagtail ignores when loading them."""
    old_type = _content_type_id(apps, old_model)
    new_type = _content_type_id(apps, new_model)
    old_table = old_model._meta.db_table
    new_table = new_model._meta.db_table
    columns = ", ".join(["page_ptr_id", *fields])
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        tables = set(connection.introspection.table_names(cursor))
        cursor.execute(
            f"INSERT INTO {new_table} ({columns}) "
            f"SELECT {columns} FROM {old_table} WHERE page_ptr_id = %s",
            [page_id],
        )
        cursor.execute(f"DELETE FROM {old_table} WHERE page_ptr_id = %s", [page_id])
        cursor.execute(
            "UPDATE wagtailcore_page SET content_type_id = %s "
            "WHERE id = %s AND content_type_id = %s",
            [new_type, page_id, old_type],
        )
        for table, type_column, id_column in TYPE_COLUMNS:
            if table not in tables:  # a fresh database creates it later, empty
                continue
            # object_id is text in Wagtail's tables and a number in ours;
            # comparing as text works for both.
            cursor.execute(
                f"UPDATE {table} SET {type_column} = %s "
                f"WHERE {type_column} = %s AND CAST({id_column} AS TEXT) = %s",
                [new_type, old_type, str(page_id)],
            )
        # wagtail_localize keys its sources by the page's translation_key.
        if "wagtail_localize_translationsource" in tables:
            cursor.execute(
                "UPDATE wagtail_localize_translationsource "
                "SET specific_content_type_id = %s "
                "WHERE specific_content_type_id = %s AND object_id = "
                "(SELECT translation_key FROM wagtailcore_page WHERE id = %s)",
                [new_type, old_type, page_id],
            )
