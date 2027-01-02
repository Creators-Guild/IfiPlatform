from django.apps import apps
from django.conf import settings
from django.core.cache import cache
from django.test.runner import DiscoverRunner
from django.test.utils import iter_test_cases


def _clear_cache():
    cache.clear()


class ProjectAppsTestRunner(DiscoverRunner):
    """With no labels, test every installed app inside the project, including those under apps/.

    The cache is cleared after every test. The database rolls back after a
    test, the cache doesn't: a test that points the default site at its own
    root page would leave Wagtail's cached site root paths behind, and the
    next test's page links would come out as None."""

    def build_suite(self, test_labels=None, **kwargs):
        if not test_labels:
            base = str(settings.BASE_DIR)
            test_labels = list(
                dict.fromkeys(
                    config.name
                    for config in apps.get_app_configs()
                    if config.path.startswith(base)
                    and "site-packages" not in config.path
                )
            )
        suite = super().build_suite(test_labels, **kwargs)
        for test in iter_test_cases(suite):
            test.addCleanup(_clear_cache)
        return suite
