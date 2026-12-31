"""Reads what check_pages keeps from a page's HTML: the <title>, the
breadcrumbs, and the text, images and internal links of
<main class="page-content"> (templates/global_base.html).

Left out of the text: the breadcrumbs (kept on their own), <script>,
<style> and <template>, and every element with a data-pagecheck-skip
attribute. That attribute marks parts that change on their own, like
"open now", this week's calendar or the Instagram posts, and the home
page's menus, which check_pages reads from the menus themselves."""

from html.parser import HTMLParser
from urllib.parse import urlsplit, urlunsplit

SKIP_ATTR = "data-pagecheck-skip"
HIDDEN_TAGS = {"script", "style", "template", "noscript"}
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "source", "track", "wbr",
}  # fmt: skip
# A new line of text starts at these, so a text diff reads line by line.
BLOCK_TAGS = {
    "address", "article", "aside", "blockquote", "br", "dd", "details",
    "div", "dl", "dt", "figcaption", "figure", "footer", "form", "h1", "h2",
    "h3", "h4", "h5", "h6", "header", "hr", "li", "main", "nav", "ol", "p",
    "section", "summary", "table", "td", "th", "tr", "ul",
}  # fmt: skip
# Links to files, not pages.
NOT_PAGE_PREFIXES = ("/static/", "/media/", "/documents/")


def collapse(text):
    """`text` with runs of whitespace made one space."""
    return " ".join(text.split())


def internal_path(href, hosts):
    """`href` as a path with its query and without the #fragment, if it
    points into this site; else None."""
    parts = urlsplit(href.strip())
    if parts.scheme and parts.scheme not in ("http", "https"):
        return None
    if parts.netloc and parts.hostname not in hosts:
        return None
    if not parts.path.startswith("/") or parts.path.startswith(NOT_PAGE_PREFIXES):
        return None
    return urlunsplit(("", "", parts.path, parts.query, ""))


class _Region:
    """An element we're inside of, closed when its own end tag comes."""

    def __init__(self, tag):
        self.tag, self.depth = tag, 1

    def starttag(self, tag):
        """A start tag inside the region."""
        self.depth += tag == self.tag

    def endtag(self, tag):
        """True when this ends the region."""
        self.depth -= tag == self.tag
        return self.depth == 0


class PageHTML(HTMLParser):  # pylint: disable=too-many-instance-attributes
    """The parts of one page check_pages keeps. Use PageHTML.read()."""

    def __init__(self, hosts):
        super().__init__()
        self.hosts = hosts
        self.title, self.lines, self.images, self.links = "", [], 0, []
        self.breadcrumbs = []  # [text, href or None]
        self._title_parts, self._in_title = [], False
        self._line = []
        self._main = self._skip = self._crumbs = None
        self._hidden = 0
        self._crumb = None  # the breadcrumb being read: [text parts, href]
        self._crumb_end = None  # its tag

    @classmethod
    def read(cls, html, hosts):
        """Reads `html`; links to `hosts` count as internal."""
        parser = cls(hosts)
        parser.feed(html)
        parser.close()
        parser._flush()
        return parser

    def _flush(self):
        line = collapse("".join(self._line))
        if line:
            self.lines.append(line)
        self._line = []

    def _open_crumb(self, tag, href):
        self._close_crumb()
        self._crumb, self._crumb_end = [[], href], tag

    def _close_crumb(self):
        if self._crumb is not None:
            text = collapse("".join(self._crumb[0]))
            self.breadcrumbs.append([text, self._crumb[1]])
        self._crumb = self._crumb_end = None

    def handle_starttag(self, tag, attrs):  # pylint: disable=too-many-branches
        attrs = dict(attrs)
        if tag == "title":
            self._in_title = True
        if tag in HIDDEN_TAGS:
            self._hidden += 1
        void = tag in VOID_TAGS
        if self._skip:
            self._skip.starttag(tag)
            return
        if not self._main:
            classes = (attrs.get("class") or "").split()
            if self._main is None and tag == "main" and "page-content" in classes:
                self._main = _Region("main")
            return
        self._main.starttag(tag)
        if SKIP_ATTR in attrs and not void:
            self._skip = _Region(tag)
            return
        if self._crumbs:
            self._crumbs.starttag(tag)
        elif "breadcrumbs" in (attrs.get("class") or "").split() and not void:
            self._crumbs = _Region(tag)
        if self._crumbs:
            if tag == "a":
                self._open_crumb("a", attrs.get("href"))
            elif "aria-current" in attrs and not void:
                self._open_crumb(tag, None)
            return
        if tag in BLOCK_TAGS:
            self._flush()
        if tag == "img" and not self._hidden:
            self.images += 1
        if tag == "a" and attrs.get("href") and not self._hidden:
            path = internal_path(attrs["href"], self.hosts)
            if path and path not in self.links:
                self.links.append(path)

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in HIDDEN_TAGS and self._hidden:
            self._hidden -= 1
        if not self._main:
            return
        if self._skip:
            if self._skip.endtag(tag):
                self._skip = None
            return
        if self._crumbs:
            if tag == self._crumb_end:
                self._close_crumb()
            if self._crumbs.endtag(tag):
                self._close_crumb()
                self._crumbs = None
            return
        if tag in BLOCK_TAGS:
            self._flush()
        if self._main.endtag(tag):
            self._flush()
            self._main = False  # done: nothing after </main> counts

    def handle_data(self, data):
        if self._in_title:
            self._title_parts.append(data)
            self.title = collapse("".join(self._title_parts))
        if not self._main or self._skip or self._hidden:
            return
        if self._crumbs:
            if self._crumb is not None:
                self._crumb[0].append(data)
            return
        self._line.append(data)
