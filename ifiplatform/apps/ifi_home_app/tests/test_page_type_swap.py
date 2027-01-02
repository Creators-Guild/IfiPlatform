# pylint: disable=C0114,C0115,C0116
"""The page tree's type swap (migrations/_page_type_swap.py), as 0175 uses
it on the news index: the page keeps its id, its copied fields, revisions,
log entries and stored English, and the editor still opens it, also
from a revision that still holds the removed `section` field. The
migrations themselves run on a copy of production in the rehearsal. The
rules for where each page type may go are tested in test_page_types.py."""

from datetime import date
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import translation
from wagtail.models import Locale, Page, PageLogEntry, Site

from ifi_home_app.migrations._page_type_swap import swap_page_type
from ifi_home_app.models import (
    ArticlePage,
    InfoIndexPage,
    NewsIndexPage,
    SegmentTranslation,
    SiteRootPage,
)
from ifi_home_app.translation import page_segments, stored_translations
from ifi_home_app.translation.english_overlay import english
from ifi_home_app.translation.english_urls import set_english_slug


def run_swap(page_id):
    swap_page_type(
        apps,
        SimpleNamespace(connection=connection),
        page_id,
        InfoIndexPage,
        NewsIndexPage,
        fields=("intro", "general_info"),
    )


class NewsIndexSwapTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser("admin", "a@t.no", "pw")
        nb, _ = Locale.objects.get_or_create(language_code="nb")
        root = Page.get_first_root_node()
        Page.objects.filter(depth=2).delete()  # Wagtail's welcome page
        site_root = SiteRootPage(title="Artikler", slug="artikler", locale=nb)
        root.add_child(instance=site_root)
        Site.objects.update_or_create(
            is_default_site=True,
            defaults={"hostname": "localhost", "root_page": site_root},
        )
        news = InfoIndexPage(
            title="Nyhetter",
            slug="nyheter",
            locale=nb,
            intro="<p>Det siste fra Ifi.</p>",
            general_info="<p>Tips oss.</p>",
        )
        site_root.add_child(instance=news)
        self.first = news.save_revision(user=self.user)
        self.first.publish()
        news.title = "Nyheter"
        self.second = news.save_revision(user=self.user)
        self.second.publish()
        self.news_id = news.pk
        news = Page.objects.get(pk=news.pk).specific
        stored_translations.save_machine(
            news,
            {s: f"EN {s.norwegian_text}" for s in page_segments.extract_segments(news)},
        )
        self.article = ArticlePage(
            title="Fadderuke",
            slug="fadderuke",
            locale=nb,
            published_date=date(2026, 8, 1),
        )
        news.add_child(instance=self.article)
        self.article.save_revision().publish()
        set_english_slug(self.article, "freshers-week", "human", self.user)

    def _english_url(self, page):
        with translation.override("en"):
            return Page.objects.get(pk=page.pk).get_url_parts()[2]

    def test_the_page_keeps_its_id_fields_and_place(self):
        english_url_before = self._english_url(self.article)
        run_swap(self.news_id)
        page = Page.objects.get(pk=self.news_id)
        self.assertIs(page.specific_class, NewsIndexPage)
        self.assertFalse(InfoIndexPage.objects.filter(pk=self.news_id).exists())
        self.assertEqual(page.specific.intro, "<p>Det siste fra Ifi.</p>")
        self.assertEqual(page.specific.general_info, "<p>Tips oss.</p>")
        self.assertEqual(self.article.get_parent().pk, page.pk)
        self.assertEqual(self._english_url(self.article), english_url_before)

    def test_revisions_log_entries_and_stored_english_follow(self):
        run_swap(self.news_id)
        news_type = ContentType.objects.get_for_model(NewsIndexPage)
        page = Page.objects.get(pk=self.news_id).specific
        self.assertEqual(
            {r.content_type_id for r in page.revisions.all()}, {news_type.id}
        )
        self.assertEqual(
            self.first.__class__.objects.get(pk=self.first.pk).as_object().title,
            "Nyhetter",
        )
        self.assertEqual(
            {e.content_type_id for e in PageLogEntry.objects.filter(page_id=page.pk)},
            {news_type.id},
        )
        stored = SegmentTranslation.objects.filter(object_id=page.pk)
        self.assertTrue(stored)
        self.assertEqual({s.content_type_id for s in stored}, {news_type.id})
        with english():
            page = Page.objects.get(pk=page.pk).specific
            self.assertEqual(page.title, "EN Nyheter")
            self.assertEqual(page.intro, "<p>EN Det siste fra Ifi.</p>")

    def test_an_old_revision_can_still_be_published(self):
        run_swap(self.news_id)
        old = self.first.__class__.objects.get(pk=self.first.pk).as_object()
        old.save_revision(user=self.user, previous_revision=self.first).publish()
        page = Page.objects.get(pk=self.news_id).specific
        self.assertIsInstance(page, NewsIndexPage)
        self.assertEqual(page.title, "Nyhetter")

    def test_a_revision_that_still_holds_section_opens_and_publishes(self):
        # Revisions saved before 0177 hold the removed "section" field.
        self.second.content["section"] = "news"
        self.second.save(update_fields=["content"])
        run_swap(self.news_id)
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("wagtailadmin_pages:edit", args=[self.news_id])
        )
        self.assertEqual(response.status_code, 200)
        self.second.__class__.objects.get(pk=self.second.pk).publish()
        self.assertEqual(Page.objects.get(pk=self.news_id).specific.title, "Nyheter")

    def test_the_editor_opens_it(self):
        run_swap(self.news_id)
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("wagtailadmin_pages:edit", args=[self.news_id])
        )
        self.assertEqual(response.status_code, 200)

    def test_running_it_again_changes_nothing(self):
        run_swap(self.news_id)
        revisions = list(Page.objects.get(pk=self.news_id).revisions.values())
        run_swap(self.news_id)
        self.assertEqual(
            list(Page.objects.get(pk=self.news_id).revisions.values()), revisions
        )
        self.assertIs(Page.objects.get(pk=self.news_id).specific_class, NewsIndexPage)
