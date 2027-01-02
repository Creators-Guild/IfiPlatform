# pylint: disable=C0114,C0115,C0116
"""What the page tree changes, tested by meaning rather than exact HTML:
breadcrumbs, the lists of child pages on index, category, news and union
index pages, and the news on the home page. Pages are found by what they are (a
union's parent, a category's articles), not by model names the page tree
renames. Menus are tested in test_menus.py; that every page opens, in
test_check_pages.py."""

from contextlib import nullcontext
from datetime import date, time, timedelta
from io import StringIO

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, tag
from django.utils import translation
from wagtail.models import Page, Site

from ifi_home_app.management.check_pages.page_html import PageHTML
from ifi_home_app.models import ArticlePage, InfoIndexPage, NewsIndexPage
from ifi_home_app.models.article.pages import ARTICLE_ORDER
from ifi_home_app.models.article.tools import ToolIndexPage, ToolPage
from ifi_home_app.models.article.unions import UnionIndexPage, UnionPage
from ifi_home_app.models.article_models import CategoryPage
from ifi_home_app.models.event.pages import EventIndexPage, EventPage
from ifi_home_app.models.site_root import SiteRootPage
from ifi_home_app.translation.english_overlay import english

HOSTS = {"testserver"}


@tag("slow")
class PageTypeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_dev_data", "--force", stdout=StringIO())

    def tearDown(self):
        translation.activate(settings.LANGUAGE_CODE)  # /en/ requests leave "en" on

    def _read(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return PageHTML.read(response.content.decode(), HOSTS)

    def _url(self, page, lang="nb"):
        with translation.override(lang):
            return page.get_url_parts()[2]

    def _expected_breadcrumbs(self, page, lang):
        """The back arrow to the parent, each live ancestor below the site
        root, then the page itself (not a link)."""
        site_root = Site.objects.get(is_default_site=True).root_page
        english_on = english() if lang == "en" else nullcontext()
        with english_on:
            page = Page.objects.get(pk=page.pk)  # fresh, for its English title
            ancestors = page.get_ancestors().live().filter(depth__gt=site_root.depth)
            crumbs = [["←", self._url(page.get_parent(), lang)]]
            crumbs += [[a.title, self._url(a, lang)] for a in ancestors]
            return crumbs + [[page.title, None]]

    def test_breadcrumbs_follow_the_tree(self):
        examples = [
            ArticlePage.objects.live().filter(depth__gte=5).first(),  # in a category
            CategoryPage.objects.live().filter(depth__gte=5).first(),  # a subcategory
            UnionPage.objects.live().first().get_parent().specific,  # the union index
            UnionPage.objects.live().first(),
            EventPage.objects.live().first(),
            EventPage.objects.live().first().get_parent().specific,  # the event index
        ]
        for page in examples:
            for lang in ("nb", "en"):
                with self.subTest(page=page.title, type=type(page).__name__, lang=lang):
                    html = self._read(self._url(page, lang))
                    self.assertEqual(
                        html.breadcrumbs, self._expected_breadcrumbs(page, lang)
                    )

    def test_each_page_type_only_goes_where_it_belongs(self):
        site_root = SiteRootPage.objects.get()
        info = InfoIndexPage.objects.get()
        news = NewsIndexPage.objects.get()
        category = CategoryPage.objects.child_of(info).first()
        union_index = UnionIndexPage.objects.get()
        tool_index = ToolIndexPage.objects.get()
        sections = (info, news, union_index, tool_index, EventIndexPage.objects.get())
        for section in sections:
            self.assertEqual(section.get_parent().pk, site_root.pk)
        allowed = {
            Page.get_first_root_node(): [],  # the site root exists already
            site_root: [],  # every section exists already, and only once
            info: [CategoryPage, ArticlePage],
            news: [ArticlePage],
            category: [CategoryPage, ArticlePage],
            union_index: [UnionPage],
            tool_index: [ToolPage, ArticlePage],
        }
        page_types = [
            SiteRootPage,
            InfoIndexPage,
            NewsIndexPage,
            EventIndexPage,
            UnionIndexPage,
            ToolIndexPage,
            CategoryPage,
            ArticlePage,
            UnionPage,
            ToolPage,
        ]
        for parent, expected in allowed.items():
            for page_type in page_types:
                with self.subTest(parent=parent.title, page_type=page_type.__name__):
                    self.assertEqual(
                        page_type.can_create_at(parent.specific),
                        page_type in expected,
                    )

    def test_category_pages_list_their_articles_and_subcategories(self):
        for category in CategoryPage.objects.live():
            children = [
                *ArticlePage.objects.child_of(category).live(),
                *[
                    c
                    for c in CategoryPage.objects.child_of(category).live()
                    if c.is_visible
                ],
            ]
            links = self._read(self._url(category)).links
            for child in children:
                with self.subTest(category=category.title, child=child.title):
                    self.assertIn(self._url(child), links)

    def test_info_index_lists_its_categories(self):
        index = InfoIndexPage.objects.get()
        categories = [
            c for c in CategoryPage.objects.child_of(index).live() if c.is_visible
        ]
        self.assertTrue(categories)
        links = self._read(self._url(index)).links
        for category in categories:
            with self.subTest(category=category.title):
                self.assertIn(self._url(category), links)

    def test_news_index_lists_every_live_article_newest_first(self):
        index = NewsIndexPage.objects.get()
        hidden = ArticlePage.objects.child_of(index).live().first()
        hidden.unpublish()
        articles = list(
            ArticlePage.objects.child_of(index).live().order_by(*ARTICLE_ORDER)
        )
        self.assertGreater(len(articles), 1)
        links = self._read(self._url(index)).links
        self.assertNotIn(self._url(hidden), links)
        shown = [self._url(article) for article in articles]
        self.assertEqual([link for link in links if link in shown], shown)

    def test_tool_index_lists_every_live_tool_and_article(self):
        index = ToolIndexPage.objects.get()
        hidden = ToolPage.objects.child_of(index).live().first()
        hidden.unpublish()
        children = [
            *ToolPage.objects.child_of(index).live(),
            *ArticlePage.objects.child_of(index).live(),
        ]
        self.assertEqual({type(child) for child in children}, {ToolPage, ArticlePage})
        links = self._read(self._url(index)).links
        self.assertNotIn(self._url(hidden), links)
        for child in children:
            with self.subTest(child=child.title):
                self.assertIn(self._url(child), links)

    def test_union_index_lists_every_active_union(self):
        index = UnionPage.objects.live().first().get_parent()
        unions = UnionPage.objects.child_of(index).live().filter(status="active")
        self.assertTrue(unions)
        links = self._read(self._url(index)).links
        for union in unions:
            with self.subTest(union=union.title):
                self.assertIn(self._url(union), links)

    def _positions(self, url, pages):
        links = self._read(url).links
        return [links.index(self._url(page)) for page in pages]

    def test_ties_are_listed_in_a_fixed_order(self):
        # The database returns ties in any order, so lists reordered
        # themselves between page loads (found by a rehearsal's compare).
        # Same date: the newest created article first.
        category = next(
            c
            for c in CategoryPage.objects.live()
            if ArticlePage.objects.child_of(c).live().count() >= 2
        )
        older, newer = ArticlePage.objects.child_of(category).live().order_by("pk")[:2]
        ArticlePage.objects.filter(pk__in=[older.pk, newer.pk]).update(
            published_date=date(2026, 8, 26)
        )
        positions = self._positions(self._url(category), [newer, older])
        self.assertLess(*positions)
        # Same start: by title. The titles go against creation order on purpose.
        index = EventPage.objects.live().first().get_parent()
        first, second = EventPage.objects.child_of(index).live().order_by("pk")[:2]
        EventPage.objects.filter(pk=first.pk).update(title="B-arrangement")
        EventPage.objects.filter(pk=second.pk).update(title="A-arrangement")
        EventPage.objects.filter(pk__in=[first.pk, second.pk]).update(
            event_date=date.today() + timedelta(days=30), event_time=time(17, 30)
        )
        positions = self._positions(self._url(index), [second, first])
        self.assertLess(*positions)

    def test_home_page_shows_the_news_newest_first_and_only_live(self):
        news = ArticlePage.objects.child_of(NewsIndexPage.objects.get()).live()
        news = list(news.filter(show_on_homepage=True).order_by(*ARTICLE_ORDER))
        self.assertGreater(len(news), 1)
        news[0].unpublish()
        links = self._read("/nb/").links
        self.assertNotIn(self._url(news[0]), links)
        shown = [self._url(article) for article in news[1:]]
        self.assertEqual([link for link in links if link in shown], shown)

    def test_home_page_opens_without_the_info_and_news_indexes(self):
        InfoIndexPage.objects.get().delete()
        NewsIndexPage.objects.get().delete()
        for url in ("/nb/", "/en/"):
            with self.subTest(url=url):
                self._read(url)
