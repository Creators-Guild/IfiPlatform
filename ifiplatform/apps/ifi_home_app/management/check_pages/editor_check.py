"""check_pages --editor-check: opens every page in the Wagtail editor and
runs, without a browser, what happens on the server when an editor clicks
Save. Made for rehearsals on a copy of the production database (after a
migration that rewrites content) and for the tests. It creates and deletes
a temporary superuser, so it refuses to run on any other database.

Per page:
- the edit view must answer 200 without an exception
- the latest revision must hold the same text as the live page, unless the
  page has unpublished changes (those are listed separately). Wagtail's
  editor loads the live page when there are no unpublished changes, but
  revisions are what drafts, "Revert" and history build on. Migration
  0089 left the live pages right and the revisions wrong.
- the save test, on what the editor loads: each StreamField's own
  validation, the page's full_clean(), and every rich text through the
  editor's converter and back (the converter drops formatting the editor
  doesn't support).

Not covered: the editor's JavaScript, which builds the StreamField forms in
the browser."""

import json
import re
import traceback
from collections import Counter
from html.parser import HTMLParser
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.core.management.base import CommandError
from django.db import connection
from django.urls import reverse
from django.utils import translation
from wagtail.admin.rich_text import get_rich_text_editor_widget
from wagtail.blocks import ListBlock, RichTextBlock
from wagtail.blocks.stream_block import BaseStreamBlock
from wagtail.blocks.struct_block import BaseStructBlock
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Page

from .fetch import Fetcher
from .page_html import collapse

REHEARSAL_SUFFIX = "_rehearsal"
PROBLEM_KINDS = (
    "edit_view_errors",
    "check_errors",
    "revision_differs",
    "save_would_fail",
    "save_would_change",
)
INLINE_TAGS = {
    "a",
    "b",
    "strong",
    "i",
    "em",
    "u",
    "s",
    "code",
    "sup",
    "sub",
    "span",
    "mark",
}
SAME_TAG = {"strong": "b", "em": "i"}


def refuse_unless_allowed():
    """Stops the command unless this is a rehearsal database or the tests."""
    name = str(connection.settings_dict.get("NAME") or "")
    if name.endswith(REHEARSAL_SUFFIX) or getattr(settings, "RUNNING_TESTS", False):
        return
    raise CommandError(
        f"--editor-check only runs on a rehearsal database (a name ending in "
        f"{REHEARSAL_SUFFIX}) or in the tests. This one is {name!r}."
    )


def _error_text(error):
    if hasattr(error, "as_json_data"):  # Wagtail's block errors
        text = json.dumps(error.as_json_data(), ensure_ascii=False)
    elif hasattr(error, "message_dict"):
        text = "; ".join(f"{k}: {' '.join(v)}" for k, v in error.message_dict.items())
    else:
        text = "; ".join(error.messages)
    return text if len(text) <= 300 else text[:300] + "..."


def _value_text(field, value):
    """A field's value as comparable text: StreamField and rich text as
    the plain text Wagtail's search index gets."""
    if isinstance(field, (StreamField, RichTextField)):
        return tuple(field.get_searchable_content(value))
    if isinstance(value, (list, tuple)):  # many-to-many
        return tuple(sorted(str(getattr(item, "pk", item)) for item in value))
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _form_fields(obj, names):
    for name in names:
        try:
            field = obj._meta.get_field(name)
        except FieldDoesNotExist:
            continue
        if field.concrete:
            yield name, field


def field_texts(obj, form_class):
    """{field or child relation: its text} for everything the page's edit
    form shows."""
    texts = {
        name: _value_text(field, field.value_from_object(obj))
        for name, field in _form_fields(obj, form_class.base_fields)
    }
    for relation, formset in getattr(form_class, "formsets", {}).items():
        if not hasattr(obj, relation):  # Wagtail's comments, not content
            continue
        texts[relation] = [
            tuple(
                _value_text(field, field.value_from_object(child))
                for _name, field in _form_fields(child, formset.form.base_fields)
            )
            for child in getattr(obj, relation).all()
        ]
    return texts


class _RichTextSummary(HTMLParser):
    """What must survive the editor's converter: the text, the links and
    embeds, and how many of each kind of formatting."""

    def __init__(self):
        super().__init__()
        self.parts, self.links, self.formatting = [], [], Counter()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag not in INLINE_TAGS:
            self.parts.append(" ")
        if tag == "a":
            self.links.append(
                f'{attrs.get("linktype", "")}:{attrs.get("id") or attrs.get("href") or ""}'
            )
        elif tag == "embed":
            embed = attrs.get("embedtype", "")
            self.links.append(f'{embed}:{attrs.get("id") or attrs.get("url") or ""}')
            self.formatting[f'embed {embed} {attrs.get("format", "")}'.strip()] += 1
        elif tag != "p":
            self.formatting[SAME_TAG.get(tag, tag)] += 1

    def handle_endtag(self, tag):
        if tag not in INLINE_TAGS:
            self.parts.append(" ")

    def handle_data(self, data):
        self.parts.append(data)

    @classmethod
    def of(cls, html):
        """(text, links, formatting counts) of `html`."""
        summary = cls()
        summary.feed(html)
        summary.close()
        return collapse("".join(summary.parts)), summary.links, summary.formatting


_converters = {}


def _converter(editor, features):
    key = (editor, tuple(features) if features else None)
    if key not in _converters:
        widget = get_rich_text_editor_widget(editor or "default", features=features)
        _converters[key] = getattr(widget, "converter", None)  # None: not Draftail
    return _converters[key]


def _round_trip(html, editor, features):
    """What the editor's converter would change in `html`, or None."""
    converter = _converter(editor, features)
    if converter is None or not html:
        return None
    saved = converter.to_database_format(converter.from_database_format(html))
    (text_a, links_a, format_a), (text_b, links_b, format_b) = (
        _RichTextSummary.of(html),
        _RichTextSummary.of(saved),
    )
    changes = []
    if text_a != text_b:
        changes.append("the text changes")
    if links_a != links_b:
        changes.append(f"links {links_a} become {links_b}")
    for kind in sorted(set(format_a) | set(format_b)):
        if format_a[kind] != format_b[kind]:
            changes.append(f"<{kind}> {format_a[kind]} -> {format_b[kind]}")
    return ", ".join(changes) or None


def _rich_texts(block, value, path):
    """(path, block, html) for every rich text inside a StreamField value."""
    if value is None:
        return
    if isinstance(block, RichTextBlock):
        yield path, block, getattr(value, "source", value) or ""
    elif isinstance(block, BaseStreamBlock):
        for i, child in enumerate(value):
            yield from _rich_texts(
                child.block, child.value, f"{path}[{i}].{child.block_type}"
            )
    elif isinstance(block, BaseStructBlock):
        for name, child_block in block.child_blocks.items():
            yield from _rich_texts(child_block, value.get(name), f"{path}.{name}")
    elif isinstance(block, ListBlock):
        for i, item in enumerate(value):
            yield from _rich_texts(block.child_block, item, f"{path}[{i}]")


def save_test(obj, form_class):
    """(fails, changes): why Save would fail, and what it would change."""
    fails, changes = [], []
    form_fields = dict(_form_fields(obj, form_class.base_fields))
    for name, field in form_fields.items():
        value = field.value_from_object(obj)
        if isinstance(field, StreamField):
            try:
                field.stream_block.clean(value)
            except ValidationError as error:
                fails.append(f"{name}: {_error_text(error)}")
            texts = _rich_texts(field.stream_block, value, name)
        elif isinstance(field, RichTextField):
            texts = [(name, field, value or "")]
        else:
            continue
        for path, owner, html in texts:
            try:
                change = _round_trip(
                    html, getattr(owner, "editor", "default"), owner.features
                )
            except Exception as error:  # pylint: disable=broad-exception-caught
                fails.append(
                    f"{path}: the editor can't read this rich text ({error!r})"
                )
                continue
            if change:
                changes.append(f"{path}: {change}")
    exclude = [f.name for f in obj._meta.concrete_fields if f.name not in form_fields]
    try:
        obj.full_clean(
            exclude=exclude, validate_unique=False, validate_constraints=False
        )
    except ValidationError as error:
        fails.append(_error_text(error))
    return fails, changes


def _finding(page, **details):
    label = f'"{page.title}" (page {page.id}, {type(page).__name__})'
    return {"page": label, "page_id": page.id, **details}


def _check_page(page, fetcher, findings):
    with translation.override(settings.LANGUAGE_CODE):
        edit_url = reverse("wagtailadmin_pages:edit", args=[page.id])
    result = fetcher.get(edit_url)
    if result.error or result.status != 200 or result.redirects:
        findings["edit_view_errors"].append(
            _finding(page, status=result.status, detail=result.error)
        )
    form_class = type(page).get_edit_handler().get_form_class()
    revision = page.get_latest_revision()
    revision_page = revision.as_object() if revision else None
    if revision_page is not None:
        live, saved = field_texts(page, form_class), field_texts(
            revision_page, form_class
        )
        differ = sorted(name for name in live if live[name] != saved.get(name))
        if differ:
            kind = (
                "unpublished_changes"
                if page.has_unpublished_changes
                else "revision_differs"
            )
            findings[kind].append(_finding(page, fields=differ))
    # what the editor loads (Page.get_latest_revision_as_object)
    loaded = revision_page if page.has_unpublished_changes and revision_page else page
    fails, changes = save_test(loaded, form_class)
    if fails:
        findings["save_would_fail"].append(_finding(page, problems=fails))
    if changes:
        findings["save_would_change"].append(_finding(page, problems=changes))


def run(host, pages=None):
    """Checks every page, live or not (or only `pages`), and returns the
    findings."""
    refuse_unless_allowed()
    findings = {"pages": 0, "unpublished_changes": []}
    findings.update({kind: [] for kind in PROBLEM_KINDS})
    user = get_user_model().objects.create_superuser(
        username=f"check-pages-{uuid4().hex[:12]}", email=""
    )
    try:
        fetcher = Fetcher(host, user=user)
        if pages is None:
            pages = Page.objects.filter(depth__gt=1)
        for page in pages.order_by("path").specific():
            findings["pages"] += 1
            try:
                _check_page(page, fetcher, findings)
            except Exception:  # pylint: disable=broad-exception-caught
                findings["check_errors"].append(
                    _finding(page, detail=traceback.format_exc())
                )
    finally:
        user.delete()
    return findings


def problem_count(findings):
    """How many findings are problems (unpublished changes aren't)."""
    return sum(len(findings[kind]) for kind in PROBLEM_KINDS)


def _page_id(item):
    """Reports saved before page_id was added only have it in the label."""
    if "page_id" in item:
        return item["page_id"]
    found = re.search(r"\(page (\d+), \w+\)$", item["page"])
    return int(found.group(1)) if found else item["page"]


def _details(item):
    return set(item.get("fields") or item.get("problems") or [])


def split_new(before, after):
    """Splits `after`'s findings into new ones and a count per kind of those
    that `before` already had. Already there means: the same kind, the same
    page (by id, since a release can change titles and page types), and no
    field or problem that `before` didn't list. A page that differed in one
    field and now differs in two more is new: that is how a migration that
    breaks revisions (0089) would show up on an already-listed page."""
    new, already = {"pages": after["pages"]}, {}
    for kind in (*PROBLEM_KINDS, "unpublished_changes"):
        known = {}
        for item in before.get(kind, []):
            known.setdefault(_page_id(item), set()).update(_details(item))
        new[kind], already[kind] = [], 0
        for item in after[kind]:
            seen = known.get(_page_id(item))
            if seen is not None and _details(item) <= seen:
                already[kind] += 1
            else:
                new[kind].append(item)
    return new, already
