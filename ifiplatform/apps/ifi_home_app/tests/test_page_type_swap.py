# pylint: disable=C0114,C0115,C0116
"""The page tree's type swap (migrations/_page_type_swap.py) and the
SiteRootPage it makes of the hub (0171): the page keeps its id, revisions,
log entries and stored English, and the editor still opens it."""

import importlib
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import translation
from wagtail.models import Locale, Page, PageLogEntry, Site

from ifi_home_app.models import ArticleIndexPage, SegmentTranslation, SiteRootPage
from ifi_home_app.models.event.pages import EventIndexPage
from ifi_home_app.models.article.pages import ArticlePage
from ifi_home_app.translation import page_segments, stored_translations
from ifi_home_app.translation.english_overlay import english
from ifi_home_app.translation.english_urls import set_english_slug

MIGRATION = importlib.import_module("ifi_home_app.migrations.0171_site_root_page")


def run_migration():
    with redirect_stdout(StringIO()):
        MIGRATION.swap_hubs(apps, SimpleNamespace(connection=connection))


class SiteRootSwapTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser("admin", "a@t.no", "pw")
        nb, _ = Locale.objects.get_or_create(language_code="nb")
        root = Page.get_first_root_node()
        Page.objects.filter(depth=2).delete()  # Wagtail's welcome page
        hub = ArticleIndexPage(title="Artikkler", slug="artikkler", locale=nb)
        root.add_child(instance=hub)
        self.first = hub.save_revision(user=self.user)
        self.first.publish()
        hub.title = "Artikler"
        self.second = hub.save_revision(user=self.user)
        self.second.publish()
        ArticleIndexPage.objects.filter(pk=hub.pk).update(section="hub")
        Site.objects.update_or_create(
            is_default_site=True,
            defaults={"hostname": "localhost", "root_page": hub},
        )
        self.hub_id = hub.pk
        hub = Page.objects.get(pk=hub.pk).specific
        stored_translations.save_machine(
            hub,
            {s: f"EN {s.norwegian_text}" for s in page_segments.extract_segments(hub)},
        )
        self.info = ArticleIndexPage(title="Informasjon", slug="informasjon", locale=nb)
        hub.add_child(instance=self.info)
        self.info.save_revision().publish()
        set_english_slug(self.info, "information", "human", self.user)

    def _english_url(self, page):
        with translation.override("en"):
            return Page.objects.get(pk=page.pk).get_url_parts()[2]

    def test_the_hub_becomes_a_site_root_page_with_the_same_id(self):
        english_url_before = self._english_url(self.info)
        run_migration()
        page = Page.objects.get(pk=self.hub_id)
        self.assertIs(page.specific_class, SiteRootPage)
        self.assertIsInstance(page.specific, SiteRootPage)
        self.assertFalse(ArticleIndexPage.objects.filter(pk=self.hub_id).exists())
        self.assertEqual(Site.objects.get(is_default_site=True).root_page_id, page.pk)
        self.assertEqual(self.info.get_parent().pk, page.pk)
        self.assertEqual(self._english_url(self.info), english_url_before)

    def test_revisions_log_entries_and_stored_english_follow(self):
        run_migration()
        site_root = ContentType.objects.get_for_model(SiteRootPage)
        page = Page.objects.get(pk=self.hub_id).specific
        self.assertEqual(
            {r.content_type_id for r in page.revisions.all()}, {site_root.id}
        )
        self.assertEqual(
            self.first.__class__.objects.get(pk=self.first.pk).as_object().title,
            "Artikkler",
        )
        self.assertEqual(
            {e.content_type_id for e in PageLogEntry.objects.filter(page_id=page.pk)},
            {site_root.id},
        )
        stored = SegmentTranslation.objects.filter(object_id=page.pk)
        self.assertTrue(stored)
        self.assertEqual({s.content_type_id for s in stored}, {site_root.id})
        with english():
            self.assertEqual(Page.objects.get(pk=page.pk).specific.title, "EN Artikler")

    def test_an_old_revision_can_still_be_published(self):
        run_migration()
        old = self.first.__class__.objects.get(pk=self.first.pk).as_object()
        old.save_revision(user=self.user, previous_revision=self.first).publish()
        page = Page.objects.get(pk=self.hub_id).specific
        self.assertIsInstance(page, SiteRootPage)
        self.assertEqual(page.title, "Artikkler")

    def test_the_editor_opens_it(self):
        run_migration()
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("wagtailadmin_pages:edit", args=[self.hub_id])
        )
        self.assertEqual(response.status_code, 200)

    def test_running_it_again_changes_nothing(self):
        run_migration()
        revisions = list(Page.objects.get(pk=self.hub_id).revisions.values())
        run_migration()
        self.assertEqual(
            list(Page.objects.get(pk=self.hub_id).revisions.values()), revisions
        )
        self.assertIs(Page.objects.get(pk=self.hub_id).specific_class, SiteRootPage)

    def test_tree_rules(self):
        run_migration()
        site_root = Page.objects.get(pk=self.hub_id).specific
        root = Page.get_first_root_node()
        self.assertFalse(SiteRootPage.can_create_at(root))  # only one
        self.assertFalse(SiteRootPage.can_create_at(self.info))
        self.assertTrue(EventIndexPage.can_create_at(site_root))
        self.assertFalse(EventIndexPage.can_create_at(self.info))
        self.assertTrue(ArticleIndexPage.can_create_at(site_root))
        self.assertFalse(ArticleIndexPage.can_create_at(self.info))
        self.assertFalse(ArticlePage.can_create_at(site_root))
        self.assertTrue(ArticlePage.can_create_at(self.info))
