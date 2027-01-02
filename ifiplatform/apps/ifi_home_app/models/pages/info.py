"""InfoIndexPage and CategoryPage, the info articles: the index and the
categories (folders, which can nest) the articles sit in. ArticlePage is in
article.py, the base InfoIndexPage shares with NewsIndexPage in
section_index.py.

Design rationale/history: docs/claude/context/article_pages.md"""

from django.db import models
from django.utils import timezone
from wagtail.admin.panels import FieldPanel
from wagtail.fields import RichTextField
from wagtail.models import Page

from .article import ARTICLE_ORDER, ArticlePage, _articles_including_drafts_for_editor
from .section_index import SectionIndexPage
from ..old_editor_style.banner_style import BannerStyleMixin
from ..page_mixins import EditorModeMixin, TranslationWarningMixin
from ...translation.english_overlay import EnglishPreviewMixin


def _split_categories_by_season(categories):
    """Split live categories into (main, seasonal) lists, seasonal filtered to currently-active ones."""
    main = [c for c in categories if not c.is_seasonal]
    seasonal = [c for c in categories if c.is_seasonal and c.is_currently_active]
    return main, seasonal


class CategoryPage(
    EnglishPreviewMixin,
    EditorModeMixin,
    BannerStyleMixin,
    TranslationWarningMixin,
    Page,
):  # pylint: disable=too-many-ancestors
    """A category of articles, optionally shown only during a specific date range."""

    template = "info_articles/pages/article_category_page.html"
    translated_fields = ["intro", "general_info"]

    intro = RichTextField(blank=True)
    general_info = RichTextField(
        blank=True,
        help_text="Optional -- a short paragraph of general information about this category, shown below the intro.",
    )

    # blank = always shown ("main" category); set = shown only while today
    # falls within the range.
    active_from = models.DateField(
        null=True,
        blank=True,
        help_text="Leave blank for a category that should always be visible.",
    )
    active_until = models.DateField(null=True, blank=True)

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        FieldPanel("general_info"),
        FieldPanel("active_from"),
        FieldPanel("active_until"),
    ]

    parent_page_types = ["ifi_home_app.InfoIndexPage", "ifi_home_app.CategoryPage"]
    subpage_types = [
        "ifi_home_app.ArticlePage",
        "ifi_home_app.CategoryPage",
    ]

    @property
    def is_seasonal(self):
        return bool(self.active_from or self.active_until)

    @property
    def is_currently_active(self):
        today = timezone.now().date()
        if self.active_from and today < self.active_from:
            return False
        if self.active_until and today > self.active_until:
            return False
        return True

    @property
    def is_visible(self):
        return not self.is_seasonal or self.is_currently_active

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["can_edit_style"] = self.can_edit_in_editor_mode(request.user)
        context["english_editor_url"] = self.english_editor_url(request.user)
        context["translation_nudge"] = self.translation_nudge(request.user)
        subcategories = CategoryPage.objects.child_of(self).live()
        context["main_subcategories"], context["seasonal_subcategories"] = (
            _split_categories_by_season(subcategories)
        )
        articles = ArticlePage.objects.child_of(self)
        context["articles"] = _articles_including_drafts_for_editor(
            articles, self, request.user
        ).order_by(*ARTICLE_ORDER)
        return context


class InfoIndexPage(SectionIndexPage):  # pylint: disable=too-many-ancestors
    """The info articles: their categories and the newest articles."""

    template = "info_articles/pages/info_index_page.html"
    translated_fields = ["intro", "general_info"]

    subpage_types = [
        "ifi_home_app.CategoryPage",
        "ifi_home_app.ArticlePage",
    ]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        categories = CategoryPage.objects.child_of(self).live()
        context["main_categories"], context["seasonal_categories"] = (
            _split_categories_by_season(categories)
        )
        suggested_articles = ArticlePage.objects.descendant_of(self)
        context["suggested_articles"] = _articles_including_drafts_for_editor(
            suggested_articles, self, request.user
        ).order_by(*ARTICLE_ORDER)[:4]
        return context
