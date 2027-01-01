"""CategoryPage.color removed: pages and cards use the site's accent colour.
Forward-only: the colours aren't kept. Old revisions keep the key, which
Wagtail ignores.

Part of the page tree redesign, release 1."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("ifi_home_app", "0173_tool_index_page"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="categorypage",
            name="color",
        ),
    ]
