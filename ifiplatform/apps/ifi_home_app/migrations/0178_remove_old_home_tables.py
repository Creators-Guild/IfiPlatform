"""The old home tables go: StudentUnion, IfiTool and NewsItem. The home view
filled them with dummy entries on every load and never showed them; the
union, tool and news pages took their place. On production they held only
those dummy entries (checked 2027-01-02).

Their content types go too, and with them their permissions, which would
otherwise stay in the Django admin's group form. Reversing brings back
empty tables; Django recreates the content types after migrating.

Part of the page tree redesign, release 2."""

from django.db import migrations

OLD_MODELS = ("studentunion", "ifitool", "newsitem")


def delete_content_types(apps, schema_editor):
    content_type = apps.get_model("contenttypes", "ContentType")
    content_type.objects.filter(app_label="ifi_home_app", model__in=OLD_MODELS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("contenttypes", "0002_remove_content_type_name"),
        ("ifi_home_app", "0177_remove_infoindexpage_section"),
    ]

    operations = [
        migrations.DeleteModel(
            name="IfiTool",
        ),
        migrations.DeleteModel(
            name="NewsItem",
        ),
        migrations.DeleteModel(
            name="StudentUnion",
        ),
        migrations.RunPython(delete_content_types, migrations.RunPython.noop),
    ]
