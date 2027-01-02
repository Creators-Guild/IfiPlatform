"""InfoIndexPage.section goes: it told the info and news indexes apart,
and since 0175 each has its own page type. Old revisions still hold a
"section" key; Wagtail ignores keys a model no longer has, so they still
open and publish.

Part of the page tree redesign, release 2."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("ifi_home_app", "0176_info_index_page"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="infoindexpage",
            name="section",
        ),
    ]
