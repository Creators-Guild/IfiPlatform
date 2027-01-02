# pylint: disable=C0114,C0115,C0116
"""0178's clean-up after dropping the old home tables: their content types
and permissions go, everything else stays. The DeleteModels themselves run
in the rehearsal on a copy of production."""

import importlib

from django.apps import apps
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from ifi_home_app.models import HomeBoardMessage

migration = importlib.import_module(
    "ifi_home_app.migrations.0178_remove_old_home_tables"
)


class OldHomeTablesMigrationTests(TestCase):
    def test_removes_the_old_content_types_and_their_permissions(self):
        group = Group.objects.create(name="Redaktører")
        for model in migration.OLD_MODELS:
            old = ContentType.objects.create(app_label="ifi_home_app", model=model)
            group.permissions.add(
                Permission.objects.create(
                    content_type=old, codename=f"view_{model}", name=f"Can view {model}"
                )
            )
        kept = ContentType.objects.get_for_model(HomeBoardMessage)
        group.permissions.add(
            Permission.objects.get(content_type=kept, codename="view_homeboardmessage")
        )

        migration.delete_content_types(apps, None)

        self.assertFalse(
            ContentType.objects.filter(
                app_label="ifi_home_app", model__in=migration.OLD_MODELS
            ).exists()
        )
        self.assertFalse(
            Permission.objects.filter(
                codename__in=[f"view_{m}" for m in migration.OLD_MODELS]
            ).exists()
        )
        self.assertEqual(
            list(group.permissions.values_list("codename", flat=True)),
            ["view_homeboardmessage"],
        )
        self.assertTrue(ContentType.objects.filter(pk=kept.pk).exists())
