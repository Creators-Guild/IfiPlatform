"""HomeBoardMessage, the rotating messages in the home page's message board."""

from django.db import models
from wagtail.admin.panels import FieldPanel
from wagtail.fields import RichTextField
from wagtail.models import TranslatableMixin


class HomeBoardMessage(TranslatableMixin, models.Model):
    """A rotating message shown in the homepage message board (greetings, promotions, etc.)."""

    translated_fields = ["title", "body", "sender_role"]

    title = models.CharField(max_length=200)
    date = models.DateField(
        help_text="Date shown on the message, e.g. when it was posted or the event date."
    )
    body = RichTextField(features=["bold", "italic", "link"])
    sender_name = models.CharField(max_length=200, blank=True)
    sender_role = models.CharField(
        max_length=200,
        blank=True,
        help_text="e.g. 'Styreleder av IFI-Creators' Guild'.",
    )
    order = models.PositiveIntegerField(
        default=0, help_text="Messages are shown in ascending order."
    )
    display_seconds = models.PositiveIntegerField(
        default=8,
        help_text="How long this message is shown before auto-advancing to the next one, in seconds.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this message without deleting it.",
    )

    panels = [
        FieldPanel("title"),
        FieldPanel("date"),
        FieldPanel("body"),
        FieldPanel("sender_name"),
        FieldPanel("sender_role"),
        FieldPanel("order"),
        FieldPanel("display_seconds"),
        FieldPanel("is_active"),
    ]

    class Meta:
        ordering = ["order", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=("translation_key", "locale"),
                name="unique_translation_key_locale_ifi_home_app_homeboardmessage",
            )
        ]

    def __str__(self):
        return self.title
