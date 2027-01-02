"""Resynced wagtail_localize's stored segments for the union pages 0148
rewrote, so their admin edit view stopped crashing. The full code and story
are in this file's git history (before 2027-01-02).

Now does nothing: it has run on production, and a new database has no
union pages to fix. It imported the live UnionPage, which tied that model's
file path to this migration (docs/claude/context/migrations.md)."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("ifi_home_app", "0148_migrate_union_position_description_to_responsibilities"),
    ]

    operations = [
        migrations.RunPython(migrations.RunPython.noop, migrations.RunPython.noop),
    ]
