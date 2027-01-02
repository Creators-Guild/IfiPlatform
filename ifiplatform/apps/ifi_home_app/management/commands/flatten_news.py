"""One-off for page tree release 2: every news article moves up to the news
index, and the emptied news categories are deleted. Run it once on
production right after the deploy (docs/operations/releases.md), then
delete this file and its test.

- Every article in a category under the news index moves up to the news
  index, published or not (on production: five articles, in "Semesterstart
  2026", "Fadderuke 2026" inside it, and "IfiPlattform Oppdateringer").
  Wagtail adds redirects from the old Norwegian addresses,
  translation/english_urls.py the English. Each article's old category is
  printed, so the old split is in the release log.
- Categories under the news index with nothing but categories left below
  them are deleted. First their menu links and the redirects to them go to
  the news index (a link is removed instead if its menu group already
  links the news index), and their old addresses redirect to it.
- Pages that still link to a deleted category are printed, for an editor
  to fix. The menu groups' references are refreshed first: on production
  the reference index listed the "Nyheter" group as linking to two news
  categories, though no menu row did.

All in one transaction: an error changes nothing. Running it again finds
nothing to do."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import translation
from wagtail.contrib.redirects.models import Redirect
from wagtail.models import Page, ReferenceIndex

from ifi_home_app.models.article.info import CategoryPage
from ifi_home_app.models.article.news import NewsIndexPage
from ifi_home_app.models.article.pages import ArticlePage
from ifi_home_app.models.menus import MenuGroup, MenuGroupLink
from ifi_home_app.translation import english_urls

LANGUAGES = ("nb", "en")


def addresses(page):
    """{language: address} of `page`, read fresh from the database."""
    page = Page.objects.get(pk=page.pk)
    result = {}
    with english_urls.request_scope():
        for language in LANGUAGES:
            with translation.override(language):
                result[language] = page.get_url()
    return result


def _is_empty(category):
    """Nothing but categories below `category`, read fresh."""
    return not category.get_descendants().not_type(CategoryPage).exists()


class Command(BaseCommand):
    help = (
        "One-off (page tree release 2): moves every news article up to the "
        "news index and deletes the emptied news categories."
    )

    def handle(self, *args, **options):
        news_index = NewsIndexPage.objects.first()
        if news_index is None:
            raise CommandError("There is no NewsIndexPage. Run migrate first.")
        with transaction.atomic():
            self._move_articles(news_index)
            categories = list(
                CategoryPage.objects.descendant_of(news_index).order_by("path")
            )
            if not categories:
                self.stdout.write("There are no news categories left.")
            emptied = [c for c in categories if _is_empty(c)]
            for category in categories:
                if category not in emptied:
                    self.stdout.write(
                        self.style.WARNING(
                            f"Kept the category {category.title!r}: it still "
                            "holds pages that aren't articles."
                        )
                    )
            self._delete_categories(emptied, news_index)
        self.stdout.write(self.style.SUCCESS("Done."))

    def _move_articles(self, news_index):
        articles = list(
            ArticlePage.objects.descendant_of(news_index)
            .exclude(depth=news_index.depth + 1)
            .order_by("path")
        )
        if not articles:
            self.stdout.write("Every news article is directly under the news index.")
            return
        slugs = [article.slug for article in articles]
        slugs += news_index.get_children().values_list("slug", flat=True)
        clashes = sorted({slug for slug in slugs if slugs.count(slug) > 1})
        if clashes:
            raise CommandError(
                "Articles with the same slug can't share the news index: "
                + ", ".join(clashes)
                + ". Change one of each in Wagtail, then run this again."
            )
        for article in articles:
            category = article.get_parent().title
            article.move(news_index, pos="last-child")
            self.stdout.write(f"Moved {article.title!r} (was in {category!r})")

    def _delete_categories(self, categories, news_index):
        if not categories:
            return
        ids = [category.pk for category in categories]
        old = {c.pk: addresses(c) for c in categories if c.live}
        new = addresses(news_index)
        self._point_menus_at(ids, news_index)
        moved = Redirect.objects.filter(redirect_page_id__in=ids).update(
            redirect_page=news_index
        )
        if moved:
            self.stdout.write(f"{moved} redirect(s) now go to the news index.")
        # The reference index can be stale for menu groups (it was on
        # production), and menus were handled above from their rows.
        for group in MenuGroup.objects.all():
            ReferenceIndex.create_or_update_for_object(group)
        for category in categories:
            for source, references in ReferenceIndex.get_grouped_references_to(
                category
            ):
                if isinstance(source, Page) and source.pk in ids:
                    continue  # deleted too
                fields = ", ".join(r.describe_source_field() for r in references)
                self.stdout.write(
                    self.style.WARNING(
                        f"{source} still links to {category.title!r} ({fields}). "
                        "Fix it in Wagtail."
                    )
                )
        # A subcategory is deleted with its parent.
        tops = [c for c in categories if c.get_parent().pk not in ids]
        for category in tops:
            category.delete()
        for category in categories:
            self.stdout.write(f"Deleted the emptied category {category.title!r}")
            for language, address in old.get(category.pk, {}).items():
                Redirect.objects.update_or_create(
                    old_path=Redirect.normalise_path(address),
                    site=None,
                    defaults={
                        "redirect_link": new[language],
                        "redirect_page": None,
                        "is_permanent": True,
                        "automatically_created": True,
                    },
                )
                self.stdout.write(f"  {address} -> {new[language]}")

    def _point_menus_at(self, ids, news_index):
        changed = {}
        for group in MenuGroup.objects.filter(link_page_id__in=ids):
            group.link_page = news_index
            group.save()
            changed[group.pk] = group
            self.stdout.write(f"Menu group {group.title!r} now links the news index.")
        for link in MenuGroupLink.objects.filter(page_id__in=ids).order_by("pk"):
            group = changed.setdefault(link.group_id, link.group)
            label = link.label or link.page.title
            others = group.links.filter(page=news_index).exclude(pk=link.pk)
            if group.link_page_id == news_index.pk or others.exists():
                link.delete()
                self.stdout.write(
                    f"Removed the link {label!r} from menu group {group.title!r}: "
                    "the group already links the news index."
                )
            else:
                link.page = news_index
                link.save()
                self.stdout.write(
                    f"The link {label!r} in menu group {group.title!r} now goes "
                    "to the news index."
                )
