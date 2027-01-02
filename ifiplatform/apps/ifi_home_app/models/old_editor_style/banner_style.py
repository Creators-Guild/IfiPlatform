"""PageBannerStyle and BannerStyleMixin: the old banner styling on category
and index pages, edited on-page with banner_style.js. Goes with the
Banners part, which moves banners onto the new Editor mode.

Design rationale/history: docs/claude/context/article_style_and_page_mixins.md"""

from django.db import models
from django.utils.functional import cached_property

from ..colors import HEX_COLOR_VALIDATOR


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
