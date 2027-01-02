"""Every model of ifi_home_app. Import models from here
(`from ifi_home_app.models import ArticlePage`), helpers and constants from
the file they are in. translation/ is the exception: the models import it
while this file is still loading, so it imports from the model's file.

Importing them here is also what makes Django register them: a model no
file here imports would lose its table at the next makemigrations."""

__all__ = [
    # Pages
    "SiteRootPage",
    "ArticlePage",
    "InfoIndexPage",
    "CategoryPage",
    "NewsIndexPage",
    "ToolIndexPage",
    "ToolPage",
    "UnionIndexPage",
    "UnionPage",
    "EventIndexPage",
    "EventPage",
    "EventPageTag",
    # Old Editor mode styles
    "ArticleStyle",
    "ArticleBlockStyle",
    "PageBannerStyle",
    # Peoply sync
    "PeoplySyncState",
    "PeoplySyncLog",
    "PeoplyRemovedEvent",
    "PeoplyUnionMismatch",
    "PeoplyOrgsWithoutUnion",
    "UnionsPendingPeoplyLink",
    "UnionsWithStalePeoplyLink",
    "UnionsWithoutPeoplyOrg",
    # Home page and site
    "HeaderMessage",
    "HomeBoardMessage",
    "MagazineIssue",
    "Location",
    "OpeningPeriod",
    "LocationClosure",
    "InstagramAccount",
    "InstagramPost",
    "InstagramPostImage",
    "InstagramSyncState",
    "InstagramSyncLog",
    "InstagramAccountRequest",
    "Menu",
    "MenuGroup",
    "MenuGroupLink",
    "MenuSlot",
    # Translation
    "EnglishSlug",
    "SegmentTranslation",
    "TranslationSettings",
    "WaitingForEnglish",
    "GlossarySyncState",
]

from .pages.site_root import SiteRootPage
from .pages.article import ArticlePage
from .pages.info import CategoryPage, InfoIndexPage
from .pages.news import NewsIndexPage
from .pages.tools import ToolIndexPage, ToolPage
from .pages.unions import UnionIndexPage, UnionPage
from .pages.events import EventIndexPage, EventPage, EventPageTag
from .old_editor_style.article_style import ArticleStyle
from .old_editor_style.banner_style import PageBannerStyle
from .old_editor_style.block_style import ArticleBlockStyle
from .event.peoply import (
    PeoplyOrgsWithoutUnion,
    PeoplyRemovedEvent,
    PeoplySyncLog,
    PeoplySyncState,
    PeoplyUnionMismatch,
    UnionsPendingPeoplyLink,
    UnionsWithStalePeoplyLink,
    UnionsWithoutPeoplyOrg,
)
from .header_message import HeaderMessage
from .home_board import HomeBoardMessage
from .magazine import MagazineIssue
from .opening_hours import Location, LocationClosure, OpeningPeriod
from .instagram import (
    InstagramAccount,
    InstagramPost,
    InstagramPostImage,
    InstagramSyncLog,
    InstagramSyncState,
)
from .instagram_request import InstagramAccountRequest
from .menus import Menu, MenuGroup, MenuGroupLink, MenuSlot
from .translation import (
    EnglishSlug,
    SegmentTranslation,
    TranslationSettings,
    WaitingForEnglish,
)
from .glossary import GlossarySyncState
