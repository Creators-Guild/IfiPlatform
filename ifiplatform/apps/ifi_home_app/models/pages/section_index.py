"""SectionIndexPage, the base of InfoIndexPage (info.py) and NewsIndexPage
(news.py).

Design rationale/history: docs/claude/context/article_pages.md"""

from wagtail.admin.panels import FieldPanel
from wagtail.fields import RichTextField
from wagtail.models import Page

from ..old_editor_style.banner_style import BannerStyleMixin
from ..page_mixins import EditorModeMixin, TranslationWarningMixin
from ...translation.english_overlay import EnglishPreviewMixin


class SectionIndexPage(
    EnglishPreviewMixin,
    EditorModeMixin,
    BannerStyleMixin,
    TranslationWarningMixin,
    Page,
):  # pylint: disable=too-many-ancestors
    """What the info and news indexes share: an intro, general info and the
    title banner, once each under the site root."""

    intro = RichTextField(blank=True)
    general_info = RichTextField(
        blank=True,
        help_text="Optional -- a short paragraph of general information about this section, shown below the intro.",
    )

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        FieldPanel("general_info"),
    ]

    parent_page_types = ["ifi_home_app.SiteRootPage"]
    max_count_per_parent = 1

    class Meta:
        abstract = True

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["can_edit_style"] = self.can_edit_in_editor_mode(request.user)
        context["english_editor_url"] = self.english_editor_url(request.user)
        context["translation_nudge"] = self.translation_nudge(request.user)
        return context
