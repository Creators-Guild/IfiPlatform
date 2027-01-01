"""One-off for page tree release 1: moves the union index and every tool to
their sections under the site root. Run it once on production right after
the deploy (docs/operations/releases.md), then delete this file and its
test.

- The union index moves under the site root. Wagtail adds redirects from
  the old Norwegian addresses, translation/english_urls.py the English.
- The tool index is made under the site root if it's missing, and every
  tool moves into it, with the articles that sit in the same category as a
  tool (on production: the printer and email articles in "UIO Verktøy").
  Each page's old category is printed, so the old split is in the release
  log.
- Categories that held tools and are now empty are deleted. First their
  menu links and the redirects to them go to
  the tool index (a link is removed instead if its menu group already
  links the tool index), their old addresses redirect to it, and pages
  that still link to them are printed, for an editor to fix.

All in one transaction: an error changes nothing. Running it again finds
nothing to do."""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import translation
from wagtail.contrib.redirects.models import Redirect
from wagtail.models import Page, ReferenceIndex

from ifi_home_app.models.article.pages import ArticlePage, CategoryPage
from ifi_home_app.models.article.tools import ToolIndexPage, ToolPage
from ifi_home_app.models.article.unions import UnionIndexPage
from ifi_home_app.models.menus import MenuGroup, MenuGroupLink
from ifi_home_app.models.site_root import SiteRootPage
from ifi_home_app.translation import english_urls

TOOL_INDEX_TITLE = "Verktøy"
TOOL_INDEX_SLUG = "verktoy"
TOOL_INDEX_ENGLISH_SLUG = "tools"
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
        "One-off (page tree release 1): moves the union index and every tool "
        "(with the articles next to them) under the site root, and deletes "
        "the emptied tool categories."
    )

    def handle(self, *args, **options):
        site_root = SiteRootPage.objects.first()
        if site_root is None:
            raise CommandError("There is no SiteRootPage. Run migrate first.")
        with transaction.atomic():
            self._move_union_index(site_root)
            tool_index = self._tool_index(site_root)
            categories = self._tool_categories()
            self._move_tools(tool_index)
            emptied = [c for c in categories if _is_empty(c)]
            self._delete_categories(emptied, tool_index)
        self.stdout.write(self.style.SUCCESS("Done."))

    def _move_union_index(self, site_root):
        union_index = UnionIndexPage.objects.first()
        if union_index is None:
            self.stdout.write("There is no union index page.")
            return
        if union_index.get_parent().pk == site_root.pk:
            self.stdout.write("The union index is already under the site root.")
            return
        before = addresses(union_index)
        union_index.move(site_root, pos="last-child")
        after = addresses(union_index)
        self.stdout.write(f"Moved the union index: {before['nb']} -> {after['nb']}")

    def _tool_index(self, site_root):
        tool_index = ToolIndexPage.objects.child_of(site_root).first()
        if tool_index is not None:
            self.stdout.write("The tool index exists already.")
            return tool_index
        tool_index = ToolIndexPage(
            title=TOOL_INDEX_TITLE, slug=TOOL_INDEX_SLUG, locale=site_root.locale
        )
        site_root.add_child(instance=tool_index)
        tool_index.save_revision().publish()
        english_urls.set_english_slug(
            tool_index, TOOL_INDEX_ENGLISH_SLUG, "human", redirect=False
        )
        new = addresses(tool_index)
        self.stdout.write(f"Made the tool index: {new['nb']} and {new['en']}")
        return tool_index

    def _tool_categories(self):
        """Categories with a tool below them, before the tools move. The
        ones left empty afterwards are deleted."""
        return [
            category
            for category in CategoryPage.objects.order_by("path")
            if category.get_descendants().type(ToolPage).exists()
        ]

    def _move_tools(self, tool_index):
        tools = list(ToolPage.objects.not_child_of(tool_index))
        parents = CategoryPage.objects.filter(
            pk__in={tool.get_parent().pk for tool in tools}
        )
        articles = [
            article
            for parent in parents
            for article in ArticlePage.objects.child_of(parent)
        ]
        pages = sorted(tools + articles, key=lambda page: page.path)
        slugs = [page.slug for page in pages]
        slugs += tool_index.get_children().values_list("slug", flat=True)
        clashes = sorted({slug for slug in slugs if slugs.count(slug) > 1})
        if clashes:
            raise CommandError(
                "Pages with the same slug can't share the tool index: "
                + ", ".join(clashes)
                + ". Change one of each in Wagtail, then run this again."
            )
        for page in pages:
            kind = "tool" if isinstance(page, ToolPage) else "article"
            category = page.get_parent().title
            page.move(tool_index, pos="last-child")
            self.stdout.write(f"Moved the {kind} {page.title!r} (was in {category!r})")

    def _delete_categories(self, categories, tool_index):
        if not categories:
            return
        ids = [category.pk for category in categories]
        old = {c.pk: addresses(c) for c in categories if c.live}
        new = addresses(tool_index)
        self._point_menus_at(ids, tool_index)
        moved = Redirect.objects.filter(redirect_page_id__in=ids).update(
            redirect_page=tool_index
        )
        if moved:
            self.stdout.write(f"{moved} redirect(s) now go to the tool index.")
        for category in categories:
            for source, references in ReferenceIndex.get_grouped_references_to(
                category
            ):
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

    def _point_menus_at(self, ids, tool_index):
        changed = {}
        for group in MenuGroup.objects.filter(link_page_id__in=ids):
            group.link_page = tool_index
            group.save()
            changed[group.pk] = group
            self.stdout.write(f"Menu group {group.title!r} now links the tool index.")
        for link in MenuGroupLink.objects.filter(page_id__in=ids).order_by("pk"):
            group = changed.setdefault(link.group_id, link.group)
            label = link.label or link.page.title
            others = group.links.filter(page=tool_index).exclude(pk=link.pk)
            if group.link_page_id == tool_index.pk or others.exists():
                link.delete()
                self.stdout.write(
                    f"Removed the link {label!r} from menu group {group.title!r}: "
                    "the group already links the tool index."
                )
            else:
                link.page = tool_index
                link.save()
                self.stdout.write(
                    f"The link {label!r} in menu group {group.title!r} now goes "
                    "to the tool index."
                )
        # Saving a link alone leaves its group's references stale.
        for group in changed.values():
            ReferenceIndex.create_or_update_for_object(group)
