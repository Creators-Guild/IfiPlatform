"""Requests for check_pages, made in this process with Django's test
Client: no web traffic, no Gunicorn. As an anonymous visitor, or logged in
for the editor check."""

import logging
import traceback
from contextlib import contextmanager
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit, urlunsplit

from django.conf import settings
from django.core.management.base import CommandError
from django.http.request import validate_host
from django.test import Client, override_settings
from django.utils import translation
from wagtail.models import Site

REDIRECT_CODES = {301, 302, 303, 307, 308}
MAX_REDIRECTS = 10
QUIET_LOGGERS = ("django.request", "django.security")


@dataclass
class Result:  # pylint: disable=too-many-instance-attributes
    """What opening one address gave."""

    url: str
    final_url: str = ""
    status: int = 0
    content_type: str = ""
    html: str = ""
    error: str = ""  # an exception's traceback (no local variables)
    redirects: list = field(default_factory=list)
    external: bool = False  # the last redirect left the site

    @property
    def broken(self):
        """True for an exception or a 4xx/5xx answer."""
        return bool(self.error) or self.status >= 400


def _allowed_hosts():
    allowed = list(settings.ALLOWED_HOSTS)
    if settings.DEBUG and not any(allowed):
        allowed = [".localhost", "127.0.0.1", "[::1]"]  # Django's own fallback
    return allowed


def pick_host():
    """The default Site's hostname, or, if ALLOWED_HOSTS doesn't let it in
    (tests use "testserver"), the first host that it does. Wagtail falls
    back to the default Site for an unknown host, so pages are the same."""
    site = Site.objects.filter(is_default_site=True).first()
    if site is None:
        raise CommandError("There is no default Site.")
    allowed = _allowed_hosts()
    candidates = [site.hostname] + [h.lstrip(".") for h in allowed if h and h != "*"]
    for host in candidates:
        if validate_host(host, allowed):
            return site, host
    raise CommandError(
        f"Neither the Site's hostname ({site.hostname}) nor any other host is "
        "in ALLOWED_HOSTS."
    )


@contextmanager
def quiet_run():
    """No cache, so menus and pages are built from the database as it is
    now, and nothing is written into the visitors' cache. Django's own
    request logging is silenced: errors are collected and listed at the
    end instead."""
    loggers = [logging.getLogger(name) for name in QUIET_LOGGERS]
    before = [logger.disabled for logger in loggers]
    dummy = {"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}}
    try:
        for logger in loggers:
            logger.disabled = True
        with override_settings(CACHES=dummy):
            yield
    finally:
        for logger, disabled in zip(loggers, before):
            logger.disabled = disabled


class Fetcher:  # pylint: disable=too-few-public-methods
    """Opens addresses over https on `host`, following redirects inside
    the site by hand, so the address it ends at is known and a redirect to
    another site isn't requested."""

    def __init__(self, host, user=None):
        self.host = host
        self.hosts = {host}
        self.client = Client(raise_request_exception=True, HTTP_HOST=host)
        if user is not None:
            self.client.force_login(user)

    def _internal(self, absolute):
        parts = urlsplit(absolute)
        if parts.netloc and not validate_host(parts.hostname or "", [*self.hosts]):
            return None
        return urlunsplit(("", "", parts.path, parts.query, ""))

    def get(self, url):
        """Opens `url` (a path) and follows its redirects inside the site."""
        result = Result(url=url)
        current = url
        for _ in range(MAX_REDIRECTS + 1):
            try:
                # /en/ requests leave English switched on in this thread.
                # secure=True per request: the Client's own defaults lose to
                # it, and production redirects every plain-http request.
                with translation.override(translation.get_language()):
                    response = self.client.get(current, secure=True)
            except Exception:  # pylint: disable=broad-exception-caught
                result.final_url, result.status = current, 500
                result.error = traceback.format_exc()
                return result
            if response.status_code in REDIRECT_CODES:
                target = urljoin(current, response["Location"])
                result.redirects.append((current, response.status_code))
                internal = self._internal(target)
                if internal is None:
                    result.final_url, result.status = target, response.status_code
                    result.external = True
                    return result
                current = internal
                continue
            result.final_url, result.status = current, response.status_code
            result.content_type = response.get("Content-Type", "")
            if response.streaming:
                response.close()
            elif "text/html" in result.content_type:
                result.html = response.content.decode(response.charset or "utf-8")
            return result
        result.final_url, result.status = current, 500
        result.error = f"More than {MAX_REDIRECTS} redirects."
        return result
