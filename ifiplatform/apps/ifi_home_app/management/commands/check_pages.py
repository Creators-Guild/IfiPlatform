"""Thin entrypoint: Django's command discovery skips packages in
management/commands/, so the command lives in
ifi_home_app/management/check_pages/ and is re-exported here."""

from ifi_home_app.management.check_pages.command import Command

__all__ = ["Command"]
