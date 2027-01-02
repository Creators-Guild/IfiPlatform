# pylint: disable=C0114,C0115,C0116
"""The one-off flatten_news (page tree release 2). Delete this file together
with the command once it has run on production."""

from datetime import date
from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase
from wagtail.contrib.redirects.models import Redirect
from wagtail.models import Locale, Page, ReferenceIndex, Site

from ifi_home_app.models import (
    ArticlePage,
    InfoIndexPage,
    MenuGroup,
    MenuGroupLink,
    NewsIndexPage,
    SiteRootPage,
)
from ifi_home_app.models.article.info import CategoryPage
from ifi_home_app.translation import english_urls


class FlattenNewsTests(TestCase):
    """Builds the production news tree before the command by hand: two
    categories under the news index, one with a subcategory, a draft among
    the articles, and menus and pages that link the categories."""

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
        self.news = self._add(
            self.site_root, NewsIndexPage(title="Nyheter", slug="nyheter")
        )
        self.semester = self._add(
            self.news,
            CategoryPage(title="Semesterstart 2026", slug="semesterstart-2026"),
        )
        self.buddy_week = self._add(
            self.semester, CategoryPage(title="Fadderuke 2026", slug="fadderuke-2026")
        )
        self.updates = self._add(
            self.news,
            CategoryPage(title="IfiPlattform Oppdateringer", slug="oppdateringer"),
        )
        # A link inside what is deleted isn't worth a warning.
        self.semester.intro = (
            f'<p>Se <a linktype="page" id="{self.buddy_week.pk}">fadderuka</a>.</p>'
        )
        self.semester.save_revision().publish()
        self._article(self.semester, "Velkommen", "velkommen")
        self._article(self.buddy_week, "Fadderuke", "fadderuke")
        self._article(self.updates, "Versjon 1", "versjon-1")
        self._article(self.updates, "Versjon 2", "versjon-2", live=False)
        for page, english in [
            (self.news, "News"),
            (self.semester, "Start of semester 2026"),
            (self.buddy_week, "Freshers week 2026"),
        ]:
            english_urls.set_english_slug(page, english, "human")

        info = self._add(
            self.site_root, InfoIndexPage(title="Infoartikkler", slug="infoartikkler")
        )
        self.practical = self._add(
            info, CategoryPage(title="Praktisk", slug="praktisk")
        )
        self.guide = self._article(
            self.practical,
            "Guide",
            "guide",
            intro=f'<p>Se <a linktype="page" id="{self.semester.pk}">semesterstart</a>.</p>',
        )

        self.heading = MenuGroup(locale=self.nb, title="Nyheter", link_page=self.news)
        self.heading.links.add(MenuGroupLink(sort_order=0, page=self.updates))
        self.heading.save()
        self.semester_group = MenuGroup(
            locale=self.nb, title="Semesterstart", link_page=self.semester
        )
        self.semester_group.links.add(MenuGroupLink(sort_order=0, page=self.guide))
        self.semester_group.save()
        self.useful = MenuGroup(locale=self.nb, title="Nyttig")
        self.useful.links.add(
            MenuGroupLink(sort_order=0, page=self.buddy_week, label="Fadderuka")
        )
        self.useful.save()
        # Changed without saving the group, so the reference index still
        # has the old link, as on production.
        self.stale = MenuGroup(locale=self.nb, title="Gammelt")
        self.stale.links.add(MenuGroupLink(sort_order=0, page=self.updates))
        self.stale.save()
        MenuGroupLink.objects.filter(group=self.stale).update(page=self.guide)
        self.old_redirect = Redirect.objects.create(
            old_path="/gamle-nyheter", redirect_page=self.updates
        )

    def _add(self, parent, page):
        page.locale = self.nb
        parent.add_child(instance=page)
        page.save_revision().publish()
        return page.specific_class.objects.get(pk=page.pk)

    def _article(self, parent, title, slug, live=True, **fields):
        article = ArticlePage(
            title=title, slug=slug, published_date=date(2026, 8, 1), body=[], **fields
        )
        if live:
            return self._add(parent, article)
        article.locale = self.nb
        article.live = False
        parent.add_child(instance=article)
        article.save_revision()
        return article

    def run_command(self):
        out = StringIO()
        with self.captureOnCommitCallbacks(execute=True):
            call_command("flatten_news", stdout=out)
        return out.getvalue()

    def redirects(self):
        return {
            redirect.old_path: redirect.link
            for redirect in Redirect.objects.select_related("redirect_page")
        }

    def links(self, group):
        return list(
            MenuGroupLink.objects.filter(group=group).values_list("page", flat=True)
        )

    def test_every_news_article_moves_up_to_the_news_index(self):
        out = self.run_command()

        self.assertEqual(
            sorted(self.news.get_children().values_list("slug", flat=True)),
            ["fadderuke", "velkommen", "versjon-1", "versjon-2"],
        )
        self.assertFalse(ArticlePage.objects.get(slug="versjon-2").live)
        self.assertIn("Moved 'Fadderuke' (was in 'Fadderuke 2026')", out)
        self.assertEqual(
            ArticlePage.objects.get(pk=self.guide.pk).get_parent().pk,
            self.practical.pk,
        )

    def test_old_article_addresses_redirect(self):
        self.run_command()

        redirects = self.redirects()
        self.assertEqual(
            redirects.get("/nb/nyheter/semesterstart-2026/fadderuke-2026/fadderuke"),
            "/nb/nyheter/fadderuke/",
        )
        self.assertEqual(
            redirects.get(
                "/en/news/start-of-semester-2026/freshers-week-2026/fadderuke"
            ),
            "/en/news/fadderuke/",
        )

    def test_emptied_categories_are_deleted_and_their_addresses_redirect(self):
        self.run_command()

        self.assertEqual(
            list(CategoryPage.objects.values_list("title", flat=True)), ["Praktisk"]
        )
        redirects = self.redirects()
        for old, new in [
            ("/nb/nyheter/semesterstart-2026", "/nb/nyheter/"),
            ("/nb/nyheter/semesterstart-2026/fadderuke-2026", "/nb/nyheter/"),
            ("/nb/nyheter/oppdateringer", "/nb/nyheter/"),
            ("/en/news/start-of-semester-2026", "/en/news/"),
            ("/en/news/start-of-semester-2026/freshers-week-2026", "/en/news/"),
            ("/en/news/oppdateringer", "/en/news/"),
        ]:
            self.assertEqual(redirects.get(old), new, old)
        self.assertEqual(
            Redirect.objects.get(pk=self.old_redirect.pk).link, "/nb/nyheter/"
        )
        response = self.client.get("/nb/nyheter/oppdateringer/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/nb/nyheter/")

    def test_menu_links_go_to_the_news_index_once_per_group(self):
        self.run_command()

        self.assertEqual(self.links(self.heading), [])
        self.assertEqual(
            MenuGroup.objects.get(pk=self.semester_group.pk).link_page_id,
            self.news.pk,
        )
        self.assertEqual(self.links(self.semester_group), [self.guide.pk])
        self.assertEqual(self.links(self.useful), [self.news.pk])
        self.assertEqual(self.links(self.stale), [self.guide.pk])

    def test_pages_that_still_link_a_deleted_category_are_printed(self):
        stale_sources = [
            source.pk
            for source, _ in ReferenceIndex.get_grouped_references_to(self.updates)
            if isinstance(source, MenuGroup)
        ]
        self.assertIn(self.stale.pk, stale_sources)  # the stale entry is there

        out = self.run_command()

        self.assertIn("Guide still links to 'Semesterstart 2026'", out)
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
        self.assertIn("Every news article is directly under the news index.", out)
        self.assertIn("There are no news categories left.", out)

    def test_clashing_slugs_change_nothing(self):
        self._article(self.news, "Velkommen igjen", "velkommen")

        with self.assertRaisesMessage(CommandError, "the news index: velkommen."):
            self.run_command()

        self.assertEqual(CategoryPage.objects.descendant_of(self.news).count(), 3)
        self.assertEqual(
            ArticlePage.objects.get(title="Fadderuke").get_parent().pk,
            self.buddy_week.pk,
        )
