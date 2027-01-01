# pylint: disable=C0114,C0115,C0116
"""The one-off move_sections_to_root (page tree release 1). Delete this file
together with the command once it has run on production."""

from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone
from wagtail.contrib.redirects.models import Redirect
from wagtail.models import Locale, Page, Site

from ifi_home_app.models import (
    ArticleIndexPage,
    ArticlePage,
    MenuGroup,
    MenuGroupLink,
    SiteRootPage,
)
from ifi_home_app.models.article.pages import CategoryPage
from ifi_home_app.models.article.tools import ToolIndexPage, ToolPage
from ifi_home_app.models.article.unions import UnionIndexPage, UnionPage
from ifi_home_app.translation import english_urls


class MoveSectionsToRootTests(TestCase):
    """Builds the production tree before release 1 by hand: the union index
    inside a category, tools spread over a tool category and its two
    subcategories, and in one of them an article next to a tool (the
    printer article in "UIO Verktøy")."""

    def setUp(self):
        self.nb, _ = Locale.objects.get_or_create(language_code="nb")
        Page.objects.filter(depth=2).delete()  # Wagtail's welcome page
        self.site_root = SiteRootPage(
            locale=self.nb, title="Artikkler", slug="artikkler"
        )
        Page.get_first_root_node().add_child(instance=self.site_root)
        Site.objects.update_or_create(
            is_default_site=True,
            defaults={"hostname": "localhost", "root_page": self.site_root},
        )
        info = self._add(
            self.site_root,
            ArticleIndexPage(
                title="Infoartikkler", slug="infoartikkler", section="info_articles"
            ),
        )
        practical = self._add(info, CategoryPage(title="Praktisk", slug="praktisk"))
        self.tools = self._add(
            practical, CategoryPage(title="Verktøy", slug="ifi-verktoy")
        )
        self._tool(self.tools, "a")
        self.ifi = self._add(
            self.tools, CategoryPage(title="Ifi Verktøy", slug="ifi-verktoy")
        )
        self._tool(self.ifi, "b")
        self._tool(self.ifi, "c")
        self.uio = self._add(
            self.tools, CategoryPage(title="UIO Verktøy", slug="uio-verktoy")
        )
        self._tool(self.uio, "d")
        self.printer = self._article(self.uio, "Skriver", "skriver")
        self.article = self._article(
            practical,
            "Om verktøy",
            "om-verktoy",
            intro=f'<p>Se <a linktype="page" id="{self.tools.pk}">verktøy</a>.</p>',
        )
        social = self._add(info, CategoryPage(title="Sosialt", slug="sosialt"))
        self.unions = self._add(
            social, UnionIndexPage(title="Studentforeninger", slug="foreninger")
        )
        self._add(self.unions, UnionPage(title="Forening", slug="forening"))
        for page, english in [
            (info, "Info articles"),
            (practical, "Practical"),
            (self.tools, "Tools"),
            (self.ifi, "Ifi tools"),
            (self.unions, "Student unions"),
        ]:
            english_urls.set_english_slug(page, english, "human")

        self.heading = MenuGroup(locale=self.nb, title="Verktøy", link_page=self.tools)
        for order, page in enumerate([self._page("a"), self.ifi, self.uio]):
            self.heading.links.add(MenuGroupLink(sort_order=order, page=page))
        self.heading.save()
        self.useful = MenuGroup(locale=self.nb, title="Nyttig")
        for order, page in enumerate([self.uio, self.ifi]):
            self.useful.links.add(
                MenuGroupLink(sort_order=order, page=page, label=page.title)
            )
        self.useful.save()
        self.old_redirect = Redirect.objects.create(
            old_path="/gamle-verktoy", redirect_page=self.ifi
        )

    def _add(self, parent, page):
        page.locale = self.nb
        parent.add_child(instance=page)
        page.save_revision().publish()
        return page.specific_class.objects.get(pk=page.pk)

    def _tool(self, parent, slug):
        return self._add(
            parent,
            ToolPage(title=f"Verktøy {slug}", slug=slug, description="<p>Nyttig</p>"),
        )

    def _article(self, parent, title, slug, **fields):
        return self._add(
            parent,
            ArticlePage(
                title=title,
                slug=slug,
                published_date=timezone.now().date(),
                body=[],
                **fields,
            ),
        )

    def _page(self, slug):
        return Page.objects.get(slug=slug).specific

    def run_command(self):
        out = StringIO()
        with self.captureOnCommitCallbacks(execute=True):
            call_command("move_sections_to_root", stdout=out)
        return out.getvalue()

    def redirects(self):
        return {
            redirect.old_path: redirect.link
            for redirect in Redirect.objects.select_related("redirect_page")
        }

    def test_union_index_moves_under_the_root_with_redirects(self):
        self.run_command()

        unions = UnionIndexPage.objects.get()
        self.assertEqual(unions.get_parent().pk, self.site_root.pk)
        self.assertEqual(unions.get_children().count(), 1)
        redirects = self.redirects()
        self.assertEqual(
            redirects.get("/nb/infoartikkler/sosialt/foreninger"), "/nb/foreninger/"
        )
        self.assertEqual(
            redirects.get("/en/info-articles/sosialt/student-unions"),
            "/en/student-unions/",
        )

    def test_every_tool_moves_to_the_new_tool_index(self):
        out = self.run_command()

        tool_index = ToolIndexPage.objects.get()
        self.assertEqual(tool_index.get_parent().pk, self.site_root.pk)
        self.assertTrue(tool_index.live)
        self.assertEqual(english_urls.english_slug(tool_index), "tools")
        self.assertEqual(
            sorted(tool_index.get_children().values_list("slug", flat=True)),
            ["a", "b", "c", "d", "skriver"],
        )
        self.assertIn("Moved the tool 'Verktøy b' (was in 'Ifi Verktøy')", out)
        self.assertIn("Moved the article 'Skriver' (was in 'UIO Verktøy')", out)
        self.assertEqual(
            self.redirects().get("/nb/infoartikkler/praktisk/ifi-verktoy/a"),
            "/nb/verktoy/a/",
        )

    def test_only_categories_left_empty_are_deleted(self):
        self.run_command()

        self.assertEqual(
            sorted(CategoryPage.objects.values_list("title", flat=True)),
            ["Praktisk", "Sosialt"],
        )
        self.assertEqual(
            ArticlePage.objects.get(pk=self.article.pk).get_parent().title, "Praktisk"
        )

    def test_old_category_addresses_go_to_the_tool_index(self):
        self.run_command()

        redirects = self.redirects()
        for old, new in [
            ("/nb/infoartikkler/praktisk/ifi-verktoy", "/nb/verktoy/"),
            ("/nb/infoartikkler/praktisk/ifi-verktoy/ifi-verktoy", "/nb/verktoy/"),
            ("/nb/infoartikkler/praktisk/ifi-verktoy/uio-verktoy", "/nb/verktoy/"),
            ("/en/info-articles/practical/tools", "/en/tools/"),
            ("/en/info-articles/practical/tools/ifi-tools", "/en/tools/"),
            ("/en/info-articles/practical/tools/uio-verktoy", "/en/tools/"),
            (
                "/nb/infoartikkler/praktisk/ifi-verktoy/uio-verktoy/skriver",
                "/nb/verktoy/skriver/",
            ),
        ]:
            self.assertEqual(redirects.get(old), new, old)
        self.assertEqual(
            Redirect.objects.get(pk=self.old_redirect.pk).link, "/nb/verktoy/"
        )
        response = self.client.get(
            "/nb/infoartikkler/praktisk/ifi-verktoy/uio-verktoy/"
        )
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/nb/verktoy/")

    def test_menu_links_go_to_the_tool_index_once_per_group(self):
        self.run_command()

        tool_index = ToolIndexPage.objects.get()
        self.assertEqual(
            MenuGroup.objects.get(pk=self.heading.pk).link_page_id, tool_index.pk
        )
        self.assertEqual(
            list(
                MenuGroupLink.objects.filter(group=self.heading).values_list(
                    "page", flat=True
                )
            ),
            [self._page("a").pk],
        )
        self.assertEqual(
            list(
                MenuGroupLink.objects.filter(group=self.useful).values_list(
                    "page", flat=True
                )
            ),
            [tool_index.pk],
        )

    def test_pages_that_still_link_a_deleted_category_are_printed(self):
        out = self.run_command()

        self.assertIn("Om verktøy still links to 'Verktøy'", out)
        self.assertEqual(out.count("still links to"), 1)

    def test_a_second_run_changes_nothing(self):
        self.run_command()
        before = (
            list(Page.objects.order_by("path").values_list("pk", "path")),
            self.redirects(),
            list(MenuGroupLink.objects.order_by("pk").values_list("pk", "page")),
        )

        out = self.run_command()

        after = (
            list(Page.objects.order_by("path").values_list("pk", "path")),
            self.redirects(),
            list(MenuGroupLink.objects.order_by("pk").values_list("pk", "page")),
        )
        self.assertEqual(before, after)
        self.assertIn("The union index is already under the site root.", out)
        self.assertIn("The tool index exists already.", out)

    def test_clashing_slugs_change_nothing(self):
        self._article(self.uio, "B", "b")

        with self.assertRaisesMessage(CommandError, "the tool index: b."):
            self.run_command()

        self.assertFalse(ToolIndexPage.objects.exists())
        self.assertEqual(UnionIndexPage.objects.get().get_parent().slug, "sosialt")
