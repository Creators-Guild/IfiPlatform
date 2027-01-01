# pylint: disable=C0114,C0115,C0116
import importlib
from datetime import date

from django.apps import apps
from django.test import TestCase
from wagtail.models import Locale, Page, Revision

from ifi_home_app.models.event.pages import EventIndexPage, EventPage

migration = importlib.import_module("ifi_home_app.migrations.0170_fix_event_intro_br")

OLD = "<p>Velkommen!</p><p>Mat: Pizza<br>Språk: Norsk<BR >Sted: OJD</p>"
NEW = "<p>Velkommen!</p><p>Mat: Pizza<br/>Språk: Norsk<br/>Sted: OJD</p>"


class EventIntroBrMigrationTests(TestCase):
    def setUp(self):
        nb_locale, _ = Locale.objects.get_or_create(language_code="nb")
        index = EventIndexPage(title="Events", slug="events", locale=nb_locale)
        Page.get_first_root_node().add_child(instance=index)
        self.event = EventPage(
            title="Bedpres", slug="bedpres", event_date=date(2026, 9, 1), intro=OLD
        )
        index.add_child(instance=self.event)
        self.event.save_revision().publish()
        self.event.title = "Bedpres (draft)"
        self.event.save_revision()

    def _intros(self):
        self.event.refresh_from_db()
        revisions = Revision.objects.filter(object_id=str(self.event.pk))
        return self.event.intro, [r.content["intro"] for r in revisions]

    def test_fixes_the_live_page_and_every_revision(self):
        migration.fix_forward(apps, None)
        live, revisions = self._intros()
        self.assertEqual(live, NEW)
        self.assertEqual(revisions, [NEW, NEW])

    def test_running_twice_changes_nothing_more(self):
        migration.fix_forward(apps, None)
        migration.fix_forward(apps, None)
        self.assertEqual(self._intros(), (NEW, [NEW, NEW]))
