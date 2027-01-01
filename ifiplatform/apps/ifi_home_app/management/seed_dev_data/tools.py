"""Tool seeding: the tool index under the site root with two demo tools
and an article (like the printer article on production), and the "Ny Ifi
Student?" demo articles under Praktisk."""

from django.utils import timezone

from ifi_home_app.models import ArticlePage
from ifi_home_app.models.article_models import CategoryPage, ToolIndexPage, ToolPage

from .constants import NEW_STUDENT_ARTICLE_SPECS


class ToolSeedMixin:
    def _seed_tools(self, site_root, nb_locale, seed_image):
        tool_index = self._get_or_create_page(
            site_root, ToolIndexPage, "Verktøy", nb_locale, slug="verktoy"
        )
        self._translate_page(tool_index)

        tool = self._get_or_create_page(
            tool_index,
            ToolPage,
            "Test-verktøy",
            nb_locale,
            description="Et test-verktøy generert av seed-scriptet.",
            image=seed_image,
            image_overlay=True,
            link="https://example.com",
            made_by="Ifi Platform",
            preview_images=[("image", seed_image)],
        )
        self._translate_page(tool)

        plain_tool = self._get_or_create_page(
            tool_index,
            ToolPage,
            "Annet test-verktøy",
            nb_locale,
            description="Et annet test-verktøy, med bildet uten mørk overtoning.",
            image=seed_image,
            image_overlay=False,
            link="https://example.com",
            made_by="Ifi Platform",
        )
        self._translate_page(plain_tool)

        printing = self._get_or_create_page(
            tool_index,
            ArticlePage,
            "Skrive ut på UiO",
            nb_locale,
            intro="Slik skriver du ut på skriverne på UiO.",
            published_date=timezone.now().date(),
            body=self._build_article_body(
                "Slik skriver du ut",
                "Send utskriften til køen og hent den på en hvilken som helst "
                "skriver med adgangskortet ditt.",
            ),
        )
        self._translate_page(printing)

    def _seed_new_student_articles(self, praktisk_category, nb_locale, seed_image):
        # Slug pinned explicitly -- menus.py looks this category up by it
        # for the "New Student?" menu group.
        new_student_category = self._get_or_create_page(
            praktisk_category,
            CategoryPage,
            "Ny Ifi Student?",
            nb_locale,
            slug="ny-ifi-student",
            intro="Her er alt du skulle trenge som en ny Ifi Student!",
        )
        self._translate_page(new_student_category)

        today = timezone.now().date()
        for title, intro, heading, text in NEW_STUDENT_ARTICLE_SPECS:
            article = self._get_or_create_page(
                new_student_category,
                ArticlePage,
                title,
                nb_locale,
                intro=intro,
                published_date=today,
                hero_image=seed_image,
                body=self._build_article_body(heading, text),
            )
            self._translate_page(article)
