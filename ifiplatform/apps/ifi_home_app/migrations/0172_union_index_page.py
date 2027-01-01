"""StudentUnionCategoryPage is renamed UnionIndexPage. Django renames the
content type in place (same id), so pages, revisions and stored English
keep pointing at it. Its permissions are renamed too, as Django doesn't.

Part of the page tree redesign, release 1."""

from django.db import migrations

ACTIONS = ("add", "change", "delete", "view")


def rename_permissions(old, new, verbose_name):
    def rename(apps, schema_editor):
        permission = apps.get_model("auth", "Permission")
        for action in ACTIONS:
            permission.objects.filter(codename=f"{action}_{old}").update(
                codename=f"{action}_{new}", name=f"Can {action} {verbose_name}"
            )

    return rename


class Migration(migrations.Migration):

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("ifi_home_app", "0171_site_root_page"),
    ]

    operations = [
        migrations.RenameModel(
            old_name="StudentUnionCategoryPage", new_name="UnionIndexPage"
        ),
        migrations.RunPython(
            rename_permissions(
                "studentunioncategorypage", "unionindexpage", "union index page"
            ),
            rename_permissions(
                "unionindexpage",
                "studentunioncategorypage",
                "student union category page",
            ),
        ),
    ]
