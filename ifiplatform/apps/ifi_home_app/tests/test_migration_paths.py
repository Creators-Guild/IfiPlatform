# pylint: disable=C0114,C0115,C0116
"""Migrations must not name this app's code by its file path, or that file
can never move again. See docs/claude/context/migrations.md."""

import re
from pathlib import Path

from django.test import SimpleTestCase

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"

# Written for migrations to use, so it keeps its name and place.
ALLOWED = {"ifi_home_app.translation.stored_translations"}

# A model label ("ifi_home_app.articlepage") has one dot; a code path
# ("ifi_home_app.models.page_mixins.EditorModeMixin") has more.
CODE_PATH = re.compile(r"\bifi_home_app\.[a-z_]+\.[A-Za-z_.]*[A-Za-z_]")


class MigrationPathTests(SimpleTestCase):
    def test_migrations_name_no_app_code(self):
        found = []
        for path in sorted(MIGRATIONS.glob("0*.py")):
            for code_path in CODE_PATH.findall(path.read_text()):
                if not any(
                    code_path == allowed or code_path.startswith(allowed + ".")
                    for allowed in ALLOWED
                ):
                    found.append(f"{path.name}: {code_path}")
        self.assertEqual(
            found,
            [],
            "A migration names app code by its file path. A page mixin must be "
            "an abstract model (see models/page_mixins.py), and a data "
            "migration uses apps.get_model(), not the live model.",
        )
