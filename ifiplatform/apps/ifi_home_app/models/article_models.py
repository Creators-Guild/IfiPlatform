"""Kept only for old migrations, which import these names from this path:
TranslationWarningMixin (in the bases of 0028, 0029 and 0117) and UnionPage
(0149). New code imports models from ifi_home_app.models and the mixin from
page_mixins.py."""

from .page_mixins import TranslationWarningMixin
from .pages.unions import UnionPage

__all__ = ["TranslationWarningMixin", "UnionPage"]
