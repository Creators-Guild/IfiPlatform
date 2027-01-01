# pylint: disable=C0114,C0115,C0116,R0903,W0212
import tempfile
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings, tag
from django.utils import translation
from wagtail.models import Page

from ifi_home_app.management.check_pages import compare, editor_check
from ifi_home_app.management.check_pages.fetch import Fetcher, Result, pick_host
from ifi_home_app.management.check_pages.page_html import PageHTML
from ifi_home_app.models import ArticlePage


def _report(pages=(), menus=None, link_status=None, errors=()):
    return {
        "version": 1,
        "created": "2026-12-31T00:00:00+00:00",
        "host": "testserver",
        "pages": list(pages),
        "addresses": [],
        "menus": menus or {"nb": {}},
        "link_status": link_status or {},
        "errors": list(errors),
    }


def _page(page_id, url, text=("Text",), crumbs=(), images=0):
    return {
        "key": f"page:{page_id}:nb",
        "page_id": page_id,
        "lang": "nb",
        "name": f"Page {page_id}",
        "type": "ArticlePage",
        "restricted": False,
        "url": url,
        "final_url": url,
        "status": 200,
        "title": f"Page {page_id}",
        "breadcrumbs": [list(crumb) for crumb in crumbs],
        "text": list(text),
        "images": images,
        "links": [],
    }


class _Fetcher:
    """Answers 404 unless told otherwise."""

    hosts = {"testserver"}

    def __init__(self, **redirects):
        self.redirects = redirects  # old path -> new path

    def get(self, url):
        target = self.redirects.get(url)
        if target:
            return Result(url=url, final_url=target, status=200, redirects=[(url, 301)])
        return Result(url=url, final_url=url, status=404)


class PageHTMLTests(SimpleTestCase):
    HTML = """<html><head><title> Side &amp; mer </title></head><body>
        <header><a href="/nb/meny/">Meny</a></header>
        <main class="page-content">
          <nav class="breadcrumbs"><a href="/nb/">←</a><span>/</span>
            <a href="/nb/info/">Info</a><span class="current" aria-current="page">Side</span></nav>
          <h1>Tittel</h1><p>Hei <b>verden</b>!<br>Linje to <img src="a.png"></p>
          <div data-pagecheck-skip><div><p>Åpent nå <a href="/nb/skip/">x</a></p></div><img></div>
          <p><a href="https://testserver/nb/a/?q=1#del">A</a> <a href="/media/fil.pdf">fil</a>
             <a href="https://example.com/">ute</a> <a href="mailto:a@b.no">e-post</a></p>
          <script>ikke tekst</script>
        </main>
        <footer><a href="/nb/bunn/">Bunn</a></footer></body></html>"""

    def test_reads_title_breadcrumbs_text_images_and_links(self):
        html = PageHTML.read(self.HTML, {"testserver"})
        self.assertEqual(html.title, "Side & mer")
        self.assertEqual(
            html.breadcrumbs, [["←", "/nb/"], ["Info", "/nb/info/"], ["Side", None]]
        )
        self.assertEqual(
            html.lines, ["Tittel", "Hei verden!", "Linje to", "A fil ute e-post"]
        )
        self.assertEqual(html.images, 1)
        self.assertEqual(html.links, ["/nb/a/?q=1"])


class CompareTests(SimpleTestCase):
    def _sections(self, before, after, fetcher=None):
        found = compare.compare(before, after, fetcher or _Fetcher())
        return {section.title: section for section in found}

    def test_the_same_report_has_no_changes(self):
        report = _report([_page(1, "/nb/a/")])
        self.assertEqual(compare.compare(report, report, _Fetcher()), [])

    def test_a_moved_page_must_redirect_from_its_old_address(self):
        before, after = _report([_page(1, "/nb/a/")]), _report([_page(1, "/nb/b/")])
        title = "Pages with a new address (the old one must redirect to it)"

        moved = self._sections(before, after, _Fetcher(**{"/nb/a/": "/nb/b/"}))[title]
        self.assertFalse(moved.problem)
        self.assertIn("works", moved.lines[0])

        broken = self._sections(before, after)[title]
        self.assertTrue(broken.problem)
        self.assertIn("PROBLEM", broken.lines[0])

    def test_a_gone_page_must_still_lead_somewhere(self):
        sections = self._sections(_report([_page(1, "/nb/a/")]), _report())
        gone = sections["Pages that are gone (their old address must still work)"]
        self.assertTrue(gone.problem)

    def test_lists_text_breadcrumb_image_menu_and_new_page_changes(self):
        menu = {
            "title": "Info",
            "url": "/nb/info/",
            "links": [{"label": "A", "url": "/nb/a/"}],
        }
        renamed = {**menu, "links": [{"label": "A2", "url": "/nb/a/"}]}
        before = _report(
            [_page(1, "/nb/a/", ["Gammel tekst"], [["Info", "/nb/info/"]], images=2)],
            menus={"nb": {"sidemenu": [menu]}},
        )
        after = _report(
            [
                _page(1, "/nb/a/", ["Ny tekst"], [["Om oss", "/nb/om/"]], images=1),
                _page(2, "/nb/ny/"),
            ],
            menus={"nb": {"sidemenu": [renamed]}},
        )
        sections = self._sections(before, after)
        self.assertIn("    -Gammel tekst", sections["Pages whose text changed"].lines)
        self.assertIn("    +Ny tekst", sections["Pages whose text changed"].lines)
        self.assertIn("Info  ->  Om oss", sections["Breadcrumb changes"].lines[0])
        self.assertIn("2 -> 1", sections["Pages with fewer images"].lines[0])
        self.assertIn("    +    A2  [/nb/a/]", sections["Menu changes"].lines)
        self.assertIn("/nb/ny/", sections["New pages"].lines[0])
        self.assertFalse(any(section.problem for section in sections.values()))

    def test_lists_new_broken_links_only(self):
        page = {**_page(1, "/nb/a/"), "links": ["/nb/old-broken/", "/nb/new-broken/"]}
        before = _report(
            [page], link_status={"/nb/old-broken/": 404, "/nb/new-broken/": 200}
        )
        after = _report(
            [page], link_status={"/nb/old-broken/": 404, "/nb/new-broken/": 404}
        )
        links = self._sections(before, after)["Broken internal links (menus included)"]
        self.assertTrue(links.problem)
        self.assertIn("/nb/new-broken/", links.lines[0])
        self.assertEqual(links.lines[1], "(1 more were already broken before)")


class RichTextRoundTripTests(SimpleTestCase):
    def test_supported_formatting_survives(self):
        html = '<p>Hei <strong>du</strong>, se <a href="https://uio.no">UiO</a>.</p>'
        self.assertIsNone(editor_check._round_trip(html, "default", ["bold", "link"]))

    def test_formatting_the_editor_doesnt_support_is_reported(self):
        change = editor_check._round_trip(
            "<h4>Tittel</h4><p>Tekst</p>", "default", ["h2"]
        )
        self.assertIn("<h4> 1 -> 0", change)


class FetcherTests(TestCase):
    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_asks_for_https_since_production_redirects_plain_http(self):
        result = Fetcher("testserver").get("/sitemap.xml")
        self.assertEqual((result.status, result.redirects), (200, []))


def _findings(**kinds):
    findings = {"pages": 3, "unpublished_changes": []}
    findings.update({kind: [] for kind in editor_check.PROBLEM_KINDS})
    findings.update(kinds)
    return findings


class EditorCheckSplitNewTests(SimpleTestCase):
    def test_problems_the_saved_run_had_dont_count(self):
        # Matched by page id: a release can change the title and page type.
        # The saved run is from before page_id was stored, so only the label has it.
        before = _findings(
            revision_differs=[
                {"page": '"A" (page 7, UnionPage)', "fields": ["peoply_url"]}
            ]
        )
        after = _findings(
            revision_differs=[
                {
                    "page": '"B" (page 7, InfoIndexPage)',
                    "page_id": 7,
                    "fields": ["peoply_url"],
                }
            ]
        )
        new, already = editor_check.split_new(before, after)
        self.assertEqual(editor_check.problem_count(new), 0)
        self.assertEqual(already["revision_differs"], 1)

    def test_a_new_page_or_a_new_field_on_a_listed_page_counts(self):
        before = _findings(
            revision_differs=[{"page": "A", "page_id": 7, "fields": ["signup_url"]}]
        )
        after = _findings(
            revision_differs=[
                {"page": "A", "page_id": 7, "fields": ["body", "signup_url"]}
            ],
            edit_view_errors=[{"page": "C", "page_id": 8, "status": 500}],
        )
        new, already = editor_check.split_new(before, after)
        self.assertEqual(editor_check.problem_count(new), 2)
        self.assertEqual(already["revision_differs"], 0)


class EditorCheckGuardTests(TestCase):
    @override_settings(RUNNING_TESTS=False)
    def test_refuses_on_a_database_that_isnt_a_rehearsal(self):
        with self.assertRaises(CommandError):
            call_command("check_pages", "--editor-check", stdout=StringIO())


@tag("slow")
class CheckPagesOnSeededSiteTests(TestCase):
    """The whole command on the seeded site. A failure here prints the
    command's own report."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_dev_data", "--force", stdout=StringIO())

    def tearDown(self):
        translation.activate(settings.LANGUAGE_CODE)  # /en/ requests leave "en" on

    def _run(self, *args):
        out = StringIO()
        try:
            call_command("check_pages", *args, stdout=out, stderr=StringIO())
        except CommandError as error:
            self.fail(f"{error}\n{out.getvalue()}")
        return out.getvalue()

    def test_no_errors_and_a_clean_editor_check(self):
        out = self._run("--editor-check")
        self.assertIn("No errors.", out)
        self.assertIn("No problems in the editor.", out)

    def test_two_runs_compare_as_no_changes(self):
        # Fails when a part of a page changes on its own (a time, "today"):
        # give it a data-pagecheck-skip attribute in its template.
        with tempfile.TemporaryDirectory() as folder:
            saved = Path(folder) / "before.json"
            self._run("--save", str(saved))
            out = self._run("--compare", str(saved))
        self.assertIn("No changes.", out)

    def test_compare_counts_only_new_editor_problems(self):
        old, new = ArticlePage.objects.live().filter(has_unpublished_changes=False)[:2]
        Page.objects.filter(pk=old.pk).update(title="Endret bare live")
        with tempfile.TemporaryDirectory() as folder:
            saved = Path(folder) / "before.json"
            with self.assertRaises(CommandError):
                call_command(
                    "check_pages",
                    "--save",
                    str(saved),
                    "--editor-check",
                    stdout=StringIO(),
                    stderr=StringIO(),
                )
            Page.objects.filter(pk=new.pk).update(title="Også endret bare live")
            out = StringIO()
            with self.assertRaises(CommandError):
                call_command(
                    "check_pages",
                    "--compare",
                    str(saved),
                    "--editor-check",
                    stdout=out,
                    stderr=StringIO(),
                )
        out = out.getvalue()
        self.assertIn("Already in the saved run, so not counted", out)
        self.assertIn(f"(page {new.pk}, ArticlePage)", out)
        self.assertNotIn(f"(page {old.pk}, ArticlePage)", out)

    def test_editor_check_finds_a_live_page_that_differs_from_its_revision(self):
        # What migration 0089 did: the live row changed, the revisions not.
        page = ArticlePage.objects.live().filter(has_unpublished_changes=False).first()
        Page.objects.filter(pk=page.pk).update(title="Endret bare live")
        _site, host = pick_host()
        findings = editor_check.run(host, pages=Page.objects.filter(pk=page.pk))
        self.assertEqual(len(findings["revision_differs"]), 1)
        self.assertIn("title", findings["revision_differs"][0]["fields"])
