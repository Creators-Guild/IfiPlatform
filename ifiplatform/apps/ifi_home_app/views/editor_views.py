"""Editor mode endpoints that stay when the old Editor mode goes: Publish
and Unpublish on the article page. The new Editor mode's save endpoint
goes here too.

Design rationale/history: docs/claude/context/editor_views.md"""

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from ifi_home_app.models import ArticlePage


@require_POST
def publish_page(request, page_id):
    """Publish the latest draft revision of one ArticlePage from its
    front-end URL, bypassing wagtail-admin. See
    docs/claude/context/editor_views.md."""
    page = get_object_or_404(ArticlePage, pk=page_id)

    if not page.can_publish_in_editor_mode(request.user):
        return JsonResponse(
            {"error": "You don't have permission to publish this page."}, status=403
        )

    revision = page.get_latest_revision()
    if revision is None:
        return JsonResponse({"error": "This page has no draft to publish."}, status=400)

    revision.publish(user=request.user)

    return JsonResponse({"ok": True})


@require_POST
def unpublish_page(request, page_id):
    """Unpublish one ArticlePage from its front-end URL."""
    page = get_object_or_404(ArticlePage, pk=page_id)

    if not page.can_unpublish_in_editor_mode(request.user):
        return JsonResponse(
            {"error": "You don't have permission to unpublish this page."}, status=403
        )

    page.unpublish(user=request.user)

    return JsonResponse({"ok": True})
