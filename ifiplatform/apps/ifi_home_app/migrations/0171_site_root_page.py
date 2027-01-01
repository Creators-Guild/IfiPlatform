"""SiteRootPage: the hub (the ArticleIndexPage with section "hub", the
site's root page) becomes one, keeping its id. Forward-only.

Part of the page tree redesign, release 1."""

import django.db.models.deletion
from django.db import migrations, models

from ._page_type_swap import swap_page_type


def swap_hubs(apps, schema_editor):
    article_index = apps.get_model("ifi_home_app", "ArticleIndexPage")
    site_root = apps.get_model("ifi_home_app", "SiteRootPage")
    hubs = article_index.objects.filter(section="hub")
    for page_id in list(hubs.values_list("pk", flat=True)):
        swap_page_type(apps, schema_editor, page_id, article_index, site_root)
        print(f"\n  Page {page_id} is now a SiteRootPage.", end="")


class Migration(migrations.Migration):

    dependencies = [
        ("ifi_home_app", "0170_fix_event_intro_br"),
        ("wagtailcore", "0097_baselogentry_uuid_action_timestamp_indexes"),
    ]

    operations = [
        migrations.CreateModel(
            name="SiteRootPage",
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
            ],
            options={
                "abstract": False,
            },
            bases=("wagtailcore.page",),
        ),
        migrations.RunPython(swap_hubs),
        migrations.AlterField(
            model_name="articleindexpage",
            name="section",
            field=models.CharField(
                choices=[("info_articles", "Info articles"), ("news", "News")],
                default="info_articles",
                help_text="Which part of the site this index (and the categories under it) belongs to - used to keep e.g. news categories out of the info-articles sidemenu, and vice versa.",
                max_length=20,
            ),
        ),
    ]
