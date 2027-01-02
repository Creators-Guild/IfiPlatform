"""NewsIndexPage: the news index (the ArticleIndexPage with section "news")
becomes one, keeping its id, intro and general info. Forward-only. Its
categories stay until the one-off command flatten_news moves their
articles up after the deploy.

Part of the page tree redesign, release 2."""

import django.db.models.deletion
import ifi_home_app.models.page_mixins
import ifi_home_app.translation.english_overlay
import wagtail.fields
from django.db import migrations, models

from ._page_type_swap import swap_page_type


def swap_news_indexes(apps, schema_editor):
    article_index = apps.get_model("ifi_home_app", "ArticleIndexPage")
    news_index = apps.get_model("ifi_home_app", "NewsIndexPage")
    news = article_index.objects.filter(section="news")
    for page_id in list(news.values_list("pk", flat=True)):
        swap_page_type(
            apps,
            schema_editor,
            page_id,
            article_index,
            news_index,
            fields=("intro", "general_info"),
        )
        print(f"\n  Page {page_id} is now a NewsIndexPage.", end="")


class Migration(migrations.Migration):

    dependencies = [
        ("ifi_home_app", "0174_remove_category_color"),
        ("wagtailcore", "0097_baselogentry_uuid_action_timestamp_indexes"),
    ]

    operations = [
        migrations.CreateModel(
            name="NewsIndexPage",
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
                        help_text="Optional -- a short paragraph of general information about this section, shown below the intro.",
                    ),
                ),
            ],
            options={
                "abstract": False,
            },
            bases=(
                ifi_home_app.translation.english_overlay.EnglishPreviewMixin,
                ifi_home_app.models.page_mixins.EditorModeMixin,
                ifi_home_app.models.page_mixins.BannerStyleMixin,
                ifi_home_app.models.page_mixins.TranslationWarningMixin,
                "wagtailcore.page",
            ),
        ),
        migrations.RunPython(swap_news_indexes),
    ]
