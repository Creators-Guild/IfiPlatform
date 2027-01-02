"""Views for IFI home page."""

from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone
from ifi_home_app.models.article.news import NewsIndexPage
from ifi_home_app.models.article.pages import ARTICLE_ORDER
from ifi_home_app.models.article_models import ArticlePage
from ifi_home_app.models.event.constants import EVENT_ORDER
from ifi_home_app.models.event.dates import group_events_by_day
from ifi_home_app.models.event.pages import EventIndexPage, EventPage

from ..dummydata import (
    dummy_news_objects,
    dummy_studentunions_objects,
    dummy_tools_objects,
)
from ..models.home_models import HomeBoardMessage, IfiTool, NewsItem, StudentUnion
from ..models.magazine import MagazineIssue
from ..models.instagram import (
    shown_posts,
    visible_posts,
    with_union_links,
)
from ..models.opening_hours import opening_hours_now


def main_view(request):
    """Display the main IFI home page with news, unions and tools."""
    # (development) if no news in database, use dummydata
    if not NewsItem.objects.exists():
        dummy_news_objects.create(fresh_on_page_load=True)
    if not StudentUnion.objects.exists():
        dummy_studentunions_objects.create(fresh_on_page_load=True)
    if not IfiTool.objects.exists():
        dummy_tools_objects.create(fresh_on_page_load=True)

    # create context
    news_items = NewsItem.objects.order_by("-created_at")[:4]
    news_index_page = NewsIndexPage.objects.live().first()
    news_articles = (
        ArticlePage.objects.descendant_of(news_index_page)
        .live()
        .filter(show_on_homepage=True)
        .order_by(*ARTICLE_ORDER)[:12]
        if news_index_page
        else ArticlePage.objects.none()
    )

    unions = StudentUnion.objects.all()
    tools = IfiTool.objects.all()
    board_messages = HomeBoardMessage.objects.filter(is_active=True)

    today = timezone.localdate()
    event_index = EventIndexPage.objects.live().first()
    upcoming_events = (
        EventPage.objects.child_of(event_index)
        .live()
        .filter(show_on_homepage=True, is_archived=False)
        .filter(
            Q(end_date__gte=today) | Q(end_date__isnull=True, event_date__gte=today)
        )
        .order_by(*EVENT_ORDER)[:6]
        if event_index
        else EventPage.objects.none()
    )

    context = {
        "news_items": news_items,
        "news_articles": news_articles,
        "unions": unions,
        "tools": tools,
        "board_messages": board_messages,
        "show_board_controls": len(board_messages) > 1,
        "upcoming_events": upcoming_events,
        "upcoming_event_days": group_events_by_day(upcoming_events),
        "magazine_issues": list(MagazineIssue.objects.filter(hidden=False)),
        "opening_hours": opening_hours_now(),
        "instagram_posts": with_union_links(shown_posts()),
        "instagram_total": visible_posts().count(),
    }

    return render(
        request=request,
        template_name="home/home_index.html",
        context=context,
    )


def instagram_more_posts(request):
    """Every visible post as Instagram viewer cards, an HTML fragment the
    viewer appends the first time it opens."""
    # All of them, not just after the first SHOWN_POSTS: a sync since the
    # homepage loaded can shift the list, and the script drops the cards it
    # already has, so nothing is skipped or shown twice.
    posts = with_union_links(visible_posts())
    numbered = list(enumerate(posts, start=1))
    return render(
        request,
        "home/partials/instagram/viewer_posts.html",
        {"numbered": numbered, "total": len(posts)},
    )
