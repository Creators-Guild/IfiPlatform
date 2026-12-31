"""Opens every live page under the default Site and a short list of other
addresses, in Norwegian and English, reads the menus, checks every
internal link once, and builds the report check_pages saves."""

from contextlib import nullcontext

from django.urls import NoReverseMatch, reverse
from django.utils import timezone, translation
from wagtail.models import PageViewRestriction

from ...models.menus import MENU_KEYS, get_menu
from ...translation.english_overlay import english
from ...translation.english_urls import request_scope
from .page_html import PageHTML, internal_path

REPORT_VERSION = 1
LANGUAGES = ("nb", "en")
# Addresses that aren't Wagtail pages. Add a new app's start page here.
EXTRA_PATHS = ("/", "/sitemap.xml")
EXTRA_URL_NAMES = (
    "ifi_home",
    "study_home",
    "yourpage_main",
    "privacy_policy",
    "content_terms",
    "cookies_and_statistics",
    "data_processors",
    "signin",
)
PROGRESS_EVERY = 200


def is_error(status):
    """An answer that means the page is broken."""
    return status >= 500 or status in (400, 404)


def _page_targets(site):
    """[(key, path, details)] for every live page, in each language. The
    English address is made as the language switch makes it
    (translated_page_url in templatetags/site_tags.py)."""
    restricted = [
        r.page.path for r in PageViewRestriction.objects.select_related("page")
    ]
    pages = list(
        site.root_page.get_descendants(inclusive=True)
        .live()
        .order_by("path")
        .specific()
    )
    targets = []
    for lang in LANGUAGES:
        with translation.override(lang), request_scope():
            for page in pages:
                parts = page.get_url_parts()
                if not parts or not parts[2]:
                    continue
                details = {
                    "page_id": page.id,
                    "lang": lang,
                    "name": page.title,
                    "type": type(page).__name__,
                    "restricted": any(page.path.startswith(p) for p in restricted),
                }
                targets.append((f"page:{page.id}:{lang}", parts[2], details))
    return targets


def _address_targets(errors):
    paths = list(EXTRA_PATHS)
    for lang in LANGUAGES:
        with translation.override(lang):
            for name in EXTRA_URL_NAMES:
                try:
                    paths.append(reverse(name))
                except NoReverseMatch:
                    errors.append(
                        {
                            "where": f"url-name:{name}",
                            "url": "",
                            "kind": "no such address",
                            "name": f"The URL name {name!r} in check_pages' list",
                            "detail": "",
                        }
                    )
    unique = dict.fromkeys(paths)
    return [(f"address:{path}", path, {}) for path in unique]


def _menu_group(group):
    return {
        "title": group["title"],
        "url": group["url"] or "",
        "links": [
            {"label": link["label"], "url": link["url"]} for link in group["links"]
        ],
    }


def menu_snapshot(lang):
    """Every menu as visitors in `lang` see it: the same get_menu() the
    menu templates use, with English shown as on /en/."""
    english_on = english() if lang == "en" else nullcontext()
    with translation.override(lang), english_on, request_scope():
        return {
            key: [_menu_group(group) for group in get_menu(key)] for key, _ in MENU_KEYS
        }


def _entry(key, result, details, hosts):
    entry = {
        "key": key,
        **details,
        "url": result.url,
        "final_url": result.final_url,
        "status": result.status,
    }
    if result.html:
        html = PageHTML.read(result.html, hosts)
        entry.update(
            title=html.title,
            breadcrumbs=html.breadcrumbs,
            text=html.lines,
            images=html.images,
            links=html.links,
        )
    return entry


def _error(key, result, details):
    if result.error:
        kind = "exception"
    elif is_error(result.status):
        kind = str(result.status)
    else:
        return None
    return {
        "where": key,
        "url": result.url,
        "kind": kind,
        "name": details.get("name", ""),
        "detail": result.error,
    }


def menu_links(menus):
    """[(lang, menu key, url)] for every address in the menus."""
    found = []
    for lang, by_key in menus.items():
        for key, groups in by_key.items():
            for group in groups:
                urls = [group["url"]] + [link["url"] for link in group["links"]]
                found += [(lang, key, url) for url in urls if url]
    return found


def _check_links(report, fetcher, opened, progress):
    links = set()
    for entry in report["pages"] + report["addresses"]:
        links.update(entry.get("links", ()))
    for _lang, _key, url in menu_links(report["menus"]):
        path = internal_path(url, fetcher.hosts)
        if path:
            links.add(path)
    status = {}
    for link in sorted(links):
        if link not in opened:
            result = fetcher.get(link)
            opened[link] = 500 if result.error else result.status
            progress()
        status[link] = opened[link]
    return status


def crawl(fetcher, site, progress=None):  # pylint: disable=too-many-locals
    """Opens everything and returns the report (a JSON-ready dict)."""
    count = 0

    def step():
        nonlocal count
        count += 1
        if progress and count % PROGRESS_EVERY == 0:
            progress(count)

    errors = []
    report = {
        "version": REPORT_VERSION,
        "created": timezone.now().isoformat(timespec="seconds"),
        "host": fetcher.host,
        "pages": [],
        "addresses": [],
        "menus": {lang: menu_snapshot(lang) for lang in LANGUAGES},
        "errors": errors,
    }
    opened = {}  # address -> status, so each link is opened once
    for kind, targets in (
        ("pages", _page_targets(site)),
        ("addresses", _address_targets(errors)),
    ):
        for key, path, details in targets:
            result = fetcher.get(path)
            step()
            report[kind].append(_entry(key, result, details, fetcher.hosts))
            error = _error(key, result, details)
            if error:
                errors.append(error)
            status = 500 if result.error else result.status
            opened.setdefault(path, status)
            if not result.external:
                opened.setdefault(result.final_url, status)
    report["link_status"] = _check_links(report, fetcher, opened, step)
    report["requests"] = count
    return report


def broken_links(report):
    """{link: [where it's found]} for every internal link that doesn't work."""
    broken = {
        link: [] for link, status in report["link_status"].items() if status >= 400
    }
    for entry in report["pages"] + report["addresses"]:
        for link in entry.get("links", ()):
            if link in broken:
                broken[link].append(entry["url"])
    for lang, key, url in menu_links(report["menus"]):
        path = internal_path(url, {report["host"]})
        if path in broken:
            broken[path].append(f"the {key} menu ({lang})")
    return broken
