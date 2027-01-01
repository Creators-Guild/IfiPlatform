"""manage.py check_pages: opens every live page of the site in Norwegian
and English, as an anonymous visitor, and lists the errors. Exits non-zero
if there are any.

  check_pages                          errors only (the check after a deploy)
  check_pages --save before.json       also saves what every page showed
  check_pages --compare before.json    also lists what changed since then
  check_pages --editor-check           also opens every page in the editor
                                       (rehearsal databases and tests only)

With --compare and --editor-check, editor problems the saved run already
had (it needs --editor-check too) are counted, not listed, and don't make
it fail: a rehearsal shows what the release breaks, not old problems.

Requests are made in this process with Django's test Client and no cache,
so it can run on the live server without web traffic and without touching
the visitors' cache. The saved report holds page text, addresses and
errors, no user data."""

import json
import time
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from . import compare, crawl, editor_check
from .fetch import Fetcher, pick_host, quiet_run

TRACEBACK_LINES = 25


class Command(BaseCommand):
    """See the module docstring."""

    help = (
        "Opens every page in Norwegian and English and lists errors. "
        "--save keeps what every page showed; --compare lists what changed "
        "since a saved run."
    )

    def add_arguments(self, parser):
        parser.add_argument("--save", metavar="FILE", help="Save the report as JSON.")
        parser.add_argument(
            "--compare", metavar="FILE", help="Compare with a report saved earlier."
        )
        parser.add_argument(
            "--editor-check",
            action="store_true",
            help="Also check every page in the Wagtail editor (rehearsals and tests only).",
        )

    def handle(self, *args, **options):
        before = self._load(options["compare"]) if options["compare"] else None
        if options["editor_check"]:
            editor_check.refuse_unless_allowed()
        started = time.monotonic()
        with quiet_run():
            site, host = pick_host()
            fetcher = Fetcher(host)
            report = crawl.crawl(fetcher, site, progress=self._progress)
            sections = compare.compare(before, report, fetcher) if before else []
            if options["editor_check"]:
                report["editor_check"] = editor_check.run(host)
        seconds = round(time.monotonic() - started)

        self._summary(report, seconds)
        self._errors(report["errors"])
        if before:
            self._sections(sections, before)
        else:
            self._broken_links(report)
        editor_findings, already = report.get("editor_check"), None
        if editor_findings and before and "editor_check" in before:
            editor_findings, already = editor_check.split_new(
                before["editor_check"], editor_findings
            )
        if editor_findings:
            self._editor_check(editor_findings, already)
        if options["save"]:
            Path(options["save"]).write_text(
                json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            self.stdout.write(f"\nSaved to {options['save']}.")

        problems = report["errors"] or any(section.problem for section in sections)
        if editor_findings:
            problems = problems or editor_check.problem_count(editor_findings)
        if problems:
            raise CommandError("check_pages found problems (listed above).")

    def _load(self, path):
        try:
            report = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise CommandError(f"Can't read {path}: {error}") from error
        if report.get("version") != crawl.REPORT_VERSION:
            raise CommandError(f"{path} was saved by another version of check_pages.")
        return report

    def _progress(self, count):
        self.stderr.write(f"  {count} requests...")

    def _heading(self, text, count=None):
        suffix = f" ({count})" if count is not None else ""
        self.stdout.write(f"\n{text}{suffix}:")

    def _summary(self, report, seconds):
        page_ids = {entry["page_id"] for entry in report["pages"]}
        menus = ", ".join(
            f"{key} {len(groups)} groups"
            for key, groups in report["menus"]["nb"].items()
        )
        self.stdout.write(
            f"Opened {len(page_ids)} pages and {len(report['addresses'])} other "
            f"addresses in {' and '.join(crawl.LANGUAGES)}: {report['requests']} "
            f"requests in {seconds} s, on {report['host']}.\nMenus: {menus}."
        )

    def _errors(self, errors):
        if not errors:
            self.stdout.write(self.style.SUCCESS("No errors."))
            return
        self._heading(self.style.ERROR("Errors"), len(errors))
        for error in errors:
            name = f'  ("{error["name"]}")' if error["name"] else ""
            self.stdout.write(f'  {error["kind"]}  {error["url"]}{name}')
            lines = error["detail"].rstrip().splitlines()[-TRACEBACK_LINES:]
            for line in lines:
                self.stdout.write(f"      {line}")

    def _broken_links(self, report):
        broken = crawl.broken_links(report)
        if not broken:
            return
        self._heading("Broken internal links (not counted as errors)", len(broken))
        for link, where in sorted(broken.items()):
            shown = ", ".join(where[:3]) + (
                f" and {len(where) - 3} more" if len(where) > 3 else ""
            )
            self.stdout.write(
                f'  {report["link_status"][link]}  {link}  found on {shown}'
            )

    def _sections(self, sections, before):
        self.stdout.write(f"\nCompared with the run from {before['created']}.")
        if not sections:
            self.stdout.write(self.style.SUCCESS("No changes."))
        for section in sections:
            title = (
                self.style.ERROR(section.title) if section.problem else section.title
            )
            self._heading(
                title, len([l for l in section.lines if not l.startswith(" ")])
            )
            for line in section.lines:
                self.stdout.write(f"  {line}")

    def _editor_check(self, findings, already=None):
        """`already`: per kind, how many findings the saved run had too
        (see editor_check.split_new). None when not comparing."""
        self.stdout.write(f"\nEditor check: {findings['pages']} pages.")
        titles = {
            "edit_view_errors": "The edit view fails",
            "check_errors": "The check itself crashed",
            "revision_differs": "Latest revision differs from the live page",
            "save_would_fail": "Save would fail",
            "save_would_change": "Save would change the content",
            "unpublished_changes": "Unpublished changes (expected to differ; read anyway)",
        }
        new = "new " if already is not None else ""
        if already and any(already.values()):
            counts = "; ".join(
                f"{titles[kind].split(' (')[0]}: {count}"
                for kind, count in already.items()
                if count
            )
            self.stdout.write(
                f"Already in the saved run, so not counted (listed there): {counts}."
            )
        if not editor_check.problem_count(findings):
            self.stdout.write(self.style.SUCCESS(f"No {new}problems in the editor."))
        for kind, title in titles.items():
            if not findings[kind]:
                continue
            self._heading(title, len(findings[kind]))
            for item in findings[kind]:
                details = item.get("fields") or item.get("problems") or []
                status = f'  {item["status"]}' if "status" in item else ""
                self.stdout.write(f'  {item["page"]}{status}')
                for detail in details:
                    self.stdout.write(f"      {detail}")
                for line in (
                    (item.get("detail") or "").rstrip().splitlines()[-TRACEBACK_LINES:]
                ):
                    self.stdout.write(f"      {line}")
