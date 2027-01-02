"""NewsIndexPage, the news section: every news article, newest first."""

from .pages import (
    ARTICLE_ORDER,
    ArticlePage,
    SectionIndexPage,
    _articles_including_drafts_for_editor,
)


class NewsIndexPage(SectionIndexPage):  # pylint: disable=too-many-ancestors
    """The news section under the site root: every news article, newest
    first."""

    template = "info_articles/pages/news_index_page.html"
    translated_fields = ["intro", "general_info"]
    subpage_types = ["ifi_home_app.ArticlePage"]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["articles"] = _articles_including_drafts_for_editor(
            ArticlePage.objects.child_of(self), self, request.user
        ).order_by(*ARTICLE_ORDER)
        return context
