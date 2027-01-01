"""Compares a saved check_pages report (before a change) with a new run
(after it) and lists what changed, most serious first.

Pages are matched by page id and language, not by address: the page tree
changes keep page ids while addresses change. Old addresses are opened
again, because a moved or deleted page's old address must still lead
somewhere that works."""

import difflib
from dataclasses import dataclass, field

from .crawl import broken_links, is_error

MAX_DIFF_LINES = 12


@dataclass
class Section:
    """One kind of change, with a line per page or link."""

    title: str
    lines: list = field(default_factory=list)
    problem: bool = False  # the command exits non-zero


def _label(entry):
    if entry.get("page_id"):
        return f'{entry["url"]} ("{entry["name"]}", page {entry["page_id"]})'
    return entry["url"]


def _outcome(result):
    if result.error:
        return "crashes (exception)"
    if result.redirects:
        return f"redirects to {result.final_url} ({result.status})"
    return f"answers {result.status}"


def _new_errors(before, after):
    old = {(error["where"], error["kind"]) for error in before["errors"]}
    section = Section("New errors", problem=True)
    for error in after["errors"]:
        if (error["where"], error["kind"]) not in old:
            section.lines.append(f'{error["kind"]}  {error["url"] or error["name"]}')
    return section


def _gone(before_pages, after_pages, fetcher):
    section = Section("Pages that are gone (their old address must still work)")
    for key in sorted(before_pages.keys() - after_pages.keys()):
        old = before_pages[key]
        result = fetcher.get(old["url"])
        works = not result.broken
        section.problem |= not works
        verdict = "works" if works else "PROBLEM"
        section.lines.append(f"{_label(old)}: {_outcome(result)}. {verdict}")
    return section


def _moved(before_pages, after_pages, fetcher):
    section = Section("Pages with a new address (the old one must redirect to it)")
    for key in sorted(before_pages.keys() & after_pages.keys()):
        old, new = before_pages[key], after_pages[key]
        if old["url"] == new["url"]:
            continue
        result = fetcher.get(old["url"])
        works = not result.broken and result.final_url in (new["url"], new["final_url"])
        section.problem |= not works
        verdict = "works" if works else f"PROBLEM: it {_outcome(result)}"
        section.lines.append(f'{old["url"]} -> {_label(new)}. {verdict}')
    return section


def _same_address_new_outcome(before, after):
    """Addresses that are the same but now answer differently."""
    section = Section("Addresses that now answer differently")
    old = {e["key"]: e for e in before["pages"] + before["addresses"]}
    for entry in after["pages"] + after["addresses"]:
        was = old.get(entry["key"])
        if not was or was["url"] != entry["url"]:
            continue
        if (was["status"], was["final_url"]) == (entry["status"], entry["final_url"]):
            continue
        bad = is_error(entry["status"])
        section.problem |= bad
        section.lines.append(
            f'{_label(entry)}: {was["status"]} at {was["final_url"]} -> '
            f'{entry["status"]} at {entry["final_url"]}{". PROBLEM" if bad else ""}'
        )
    return section


def _new_broken_links(before, after):
    section = Section("Broken internal links (menus included)", problem=True)
    old_broken = {
        link for link, status in before["link_status"].items() if status >= 400
    }
    already = 0
    for link, where in sorted(broken_links(after).items()):
        if link in old_broken:
            already += 1
            continue
        shown = ", ".join(where[:3]) + (
            f" and {len(where) - 3} more" if len(where) > 3 else ""
        )
        section.lines.append(f'{after["link_status"][link]}  {link}  found on {shown}')
    if already and section.lines:
        section.lines.append(f"({already} more were already broken before)")
    return section


def _menu_lines(groups):
    lines = []
    for group in groups:
        lines.append(f'{group["title"]}  [{group["url"]}]')
        lines += [f'    {link["label"]}  [{link["url"]}]' for link in group["links"]]
    return lines


def _short_diff(old, new, context=0):
    diff = [
        line
        for line in difflib.unified_diff(old, new, n=context, lineterm="")
        if not line.startswith(("---", "+++", "@@"))
    ]
    if len(diff) > MAX_DIFF_LINES:
        diff = diff[:MAX_DIFF_LINES] + [
            f"... and {len(diff) - MAX_DIFF_LINES} more lines"
        ]
    return diff


def _menus(before, after):
    section = Section("Menu changes")
    for lang, menus in after["menus"].items():
        for key, groups in menus.items():
            old = before["menus"].get(lang, {}).get(key, [])
            diff = _short_diff(_menu_lines(old), _menu_lines(groups))
            if diff:
                section.lines.append(f"{key} ({lang}):")
                section.lines += [f"    {line}" for line in diff]
    return section


def _both(before_pages, after_pages):
    """(old, new) for pages in both runs that were read as HTML both times."""
    for key in sorted(before_pages.keys() & after_pages.keys()):
        old, new = before_pages[key], after_pages[key]
        if "text" in old and "text" in new:
            yield old, new


def _fewer_images(pairs):
    section = Section("Pages with fewer images")
    for old, new in pairs:
        if new["images"] < old["images"]:
            section.lines.append(f'{_label(new)}: {old["images"]} -> {new["images"]}')
    return section


def _text(pairs):
    section = Section("Pages whose text changed")
    for old, new in pairs:
        diff = _short_diff(
            [f'<title> {old["title"]}'] + old["text"],
            [f'<title> {new["title"]}'] + new["text"],
            context=1,
        )
        if diff:
            section.lines.append(f"{_label(new)}:")
            section.lines += [f"    {line}" for line in diff]
    return section


def _crumb_text(crumbs):
    return " / ".join(text for text, _href in crumbs)


def _breadcrumbs(pairs):
    section = Section("Breadcrumb changes")
    for old, new in pairs:
        if old["breadcrumbs"] == new["breadcrumbs"]:
            continue
        before_text, after_text = _crumb_text(old["breadcrumbs"]), _crumb_text(
            new["breadcrumbs"]
        )
        if before_text != after_text:
            section.lines.append(f"{_label(new)}: {before_text}  ->  {after_text}")
        else:
            links = [href for _text, href in new["breadcrumbs"]]
            section.lines.append(f"{_label(new)}: same names, new links {links}")
    return section


def _new_pages(before_pages, after_pages):
    section = Section("New pages")
    for key in sorted(after_pages.keys() - before_pages.keys()):
        entry = after_pages[key]
        section.lines.append(f'{_label(entry)}, {entry["type"]}')
    return section


def compare(before, after, fetcher):
    """The non-empty sections, most serious first."""
    before_pages = {entry["key"]: entry for entry in before["pages"]}
    after_pages = {entry["key"]: entry for entry in after["pages"]}
    pairs = list(_both(before_pages, after_pages))
    sections = [
        _new_errors(before, after),
        _gone(before_pages, after_pages, fetcher),
        _moved(before_pages, after_pages, fetcher),
        _same_address_new_outcome(before, after),
        _new_broken_links(before, after),
        _menus(before, after),
        _fewer_images(pairs),
        _text(pairs),
        _breadcrumbs(pairs),
        _new_pages(before_pages, after_pages),
    ]
    return [section for section in sections if section.lines]
