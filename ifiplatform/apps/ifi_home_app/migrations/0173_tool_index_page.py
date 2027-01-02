"""ToolIndexPage, the section for tools, and CategoryPage.show_nested_tools
removed. Tools are moved under the tool index by the one-off command
move_sections_to_root after the deploy. Removing the field is forward-only:
the values aren't kept. Old revisions keep the key, which Wagtail ignores.

Part of the page tree redesign, release 1."""

import django.db.models.deletion
import wagtail.fields
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ifi_home_app", "0172_union_index_page"),
        ("wagtailcore", "0097_baselogentry_uuid_action_timestamp_indexes"),
    ]

    operations = [
        migrations.CreateModel(
            name="ToolIndexPage",
            fields=[
                (
                    "page_ptr",
                    models.OneToOneField(
                        auto_created=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        parent_link=True,
                        primary_key=True,
                        serialize=False,
                        to="wagtailcore.page",
                    ),
                ),
                ("intro", wagtail.fields.RichTextField(blank=True)),
                (
                    "general_info",
                    wagtail.fields.RichTextField(
                        blank=True,
                        help_text="Optional -- a short paragraph of general information about the tools, shown below the intro.",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
            # Page mixins left out on purpose: docs/claude/context/migrations.md
            bases=("wagtailcore.page",),
        ),
        migrations.RemoveField(
            model_name="categorypage",
            name="show_nested_tools",
        ),
    ]
