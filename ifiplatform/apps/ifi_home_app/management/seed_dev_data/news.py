"""News articles, directly under the Nyheter index."""

from datetime import timedelta

from django.utils import timezone

from ifi_home_app.models import ArticlePage

from .constants import NEWS_ARTICLE_TITLES


class NewsSeedMixin:
    def _seed_news_articles(self, nyheter, nb_locale):
        today = timezone.now().date()
        for i, title in enumerate(NEWS_ARTICLE_TITLES, start=1):
            article = self._get_or_create_page(
                nyheter,
                ArticlePage,
                title,
                nb_locale,
                intro="En test-nyhetsartikkel generert av seed-scriptet.",
                published_date=today - timedelta(days=i),
                body=self._build_article_body(),
            )
            self._translate_page(article)
