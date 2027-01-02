"""Mixins shared across page model types -- named `page_mixins`, not
`article_mixins`: TranslationWarningMixin is used by pages/events.py's
EventPage/EventIndexPage too, not just the article/union/tool page types.

EditorModeMixin is the shared authorization rule for on-page editor-mode
tooling (style panels, Publish/Unpublish), mixed into every page type that
exposes any of it.

The mixins are abstract models, not plain classes, so migrations don't
record this file's path (docs/claude/context/migrations.md).

Design rationale/history: docs/claude/context/article_style_and_page_mixins.md"""

from account_app.permissions import is_pending_editor
from django.utils.functional import cached_property

from django.db import models

from .colors import HEX_COLOR_VALIDATOR
from ..translation.status import page_needs_translation, translation_status


class TranslationWarningMixin(models.Model):
    """Adds `needs_translation` to context: True if this page's English is
    incomplete (see translation/status.page_needs_translation)."""

    class Meta:
        abstract = True

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        context["needs_translation"] = page_needs_translation(self)
        return context


def editor_mode_allowed(target, user, action):
    """Wagtail's own permission for `action` against `target`, AND that
    `user` isn't a pending editor. Exported (not private) so ArticlePage's
    publish/unpublish methods can reuse it instead of duplicating it."""
    permissions = target.permissions_for_user(user)
    wagtail_allowed = getattr(permissions, f"can_{action}")()
    return wagtail_allowed and not is_pending_editor(user)


class EditorModeMixin(models.Model):
    """Mixed into any Page subtype that exposes on-page editor-mode
    tooling. See docs/claude/context/article_style_and_page_mixins.md."""

    class Meta:
        abstract = True

    def can_edit_in_editor_mode(self, user):
        return editor_mode_allowed(self, user, "edit")

    def english_editor_url(self, user):
        """The English editor for this page (editor mode's "English" link),
        or None unless `user` may edit it."""
        from ..translation.english_editor import editor_url

        if not self.can_edit_in_editor_mode(user):
            return None
        return editor_url(self)

    def translation_nudge(self, user):
        """translation_status() of this page, for the editor-mode banner --
        None unless `user` may edit it."""
        if not self.can_edit_in_editor_mode(user):
            return None
        return translation_status(self, user)


class PageBannerStyle(models.Model):
    """Optional decorative banner behind a page's title. Used by
    CategoryPage, InfoIndexPage, NewsIndexPage and UnionIndexPage (see
    BannerStyleMixin), edited
    on-page via editor mode (banner_style.js), outside Wagtail's
    revision/publish system. See
    docs/claude/context/article_style_and_page_mixins.md."""

    translation_key = models.UUIDField(unique=True)

    show_banner = models.BooleanField(default=False)
    banner_color = models.CharField(
        max_length=7, blank=True, validators=[HEX_COLOR_VALIDATOR]
    )
    banner_dot_color = models.CharField(
        max_length=7, blank=True, validators=[HEX_COLOR_VALIDATOR]
    )
    banner_text_color = models.CharField(
        max_length=7, blank=True, validators=[HEX_COLOR_VALIDATOR]
    )

    # blank falls back to a fixed default (60/14rem in the templates) --
    # no meaningful "auto" here, unlike ArticleBlockStyle.width_rem/height_rem.
    banner_width_rem = models.FloatField(null=True, blank=True)
    banner_height_rem = models.FloatField(null=True, blank=True)
    banner_font_size = models.FloatField(null=True, blank=True)


class BannerStyleMixin(models.Model):
    """Adds .banner_style (get-or-create PageBannerStyle row, keyed by this
    page's translation_key) to any Page subclass that mixes this in.
    Currently CategoryPage, InfoIndexPage, NewsIndexPage and UnionIndexPage."""

    class Meta:
        abstract = True

    @cached_property
    def banner_style(self):
        return PageBannerStyle.objects.get_or_create(
            translation_key=self.translation_key
        )[0]
