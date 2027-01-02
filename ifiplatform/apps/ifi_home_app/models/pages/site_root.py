"""SiteRootPage, the top of the page tree."""

from django.http import Http404
from wagtail.models import Page


class SiteRootPage(Page):  # pylint: disable=too-many-ancestors
    """The site's root page (Site.root_page), holding one index page per
    section. Never shown: its address is the home page, a Django view
    (views/home_views.py)."""

    parent_page_types = ["wagtailcore.Page"]
    subpage_types = [
        "ifi_home_app.InfoIndexPage",
        "ifi_home_app.NewsIndexPage",
        "ifi_home_app.EventIndexPage",
        "ifi_home_app.UnionIndexPage",
        "ifi_home_app.ToolIndexPage",
    ]
    max_count = 1
    translated_fields = []  # never shown

    hidden_in_breadcrumbs = True  # read by article_breadcrumbs.html

    def serve(self, request, *args, **kwargs):
        raise Http404
