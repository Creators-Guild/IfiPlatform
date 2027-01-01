# Migration gotchas for this app: docs/claude/context/migrations.md
"""Rewrites <br> as <br/> in EventPage.intro, on the live row and in every
revision.

Events synced from Peoply before 1 October 2026 (d380cdc) got <br> without
a slash. Wagtail's rich text editor can't read it ("Unmatched tags:
expected br, got p"), so the edit view of those pages crashed with a 500.
The sync only updates upcoming events, so past events kept it. Found by
check_pages --editor-check in the first rehearsal on a production copy
(50 pages).

All revisions, not just the latest, so older versions can be opened and
reverted to as well. Visitors see no change. Stored English isn't
affected: translation segments write both spellings as <br/>, so their
hashes stay the same.

Forward-only: the old spelling was a bug, there's nothing to go back to.
Safe to run twice. Revisions are filtered on content_type, never
base_content_type."""

import re

from django.db import migrations

BR_WITHOUT_SLASH = re.compile(r"<br\s*>", re.IGNORECASE)


def fixed(html):
    return BR_WITHOUT_SLASH.sub("<br/>", html)


def fix_forward(apps, schema_editor):
    EventPage = apps.get_model("ifi_home_app", "EventPage")
    Revision = apps.get_model("wagtailcore", "Revision")
    ContentType = apps.get_model("contenttypes", "ContentType")

    for page in EventPage.objects.filter(intro__icontains="<br").only("intro"):
        if fixed(page.intro) != page.intro:
            EventPage.objects.filter(pk=page.pk).update(intro=fixed(page.intro))

    event_ct = ContentType.objects.filter(
        app_label="ifi_home_app", model="eventpage"
    ).first()
    if event_ct is None:
        return
    for revision in Revision.objects.filter(content_type=event_ct).iterator():
        content = revision.content
        intro = content.get("intro") if isinstance(content, dict) else None
        if not isinstance(intro, str) or fixed(intro) == intro:
            continue
        content["intro"] = fixed(intro)
        revision.content = content
        revision.save(update_fields=["content"])


class Migration(migrations.Migration):

    dependencies = [
        ("ifi_home_app", "0169_instagram_sync_button"),
    ]

    operations = [
        migrations.RunPython(fix_forward, migrations.RunPython.noop),
    ]
