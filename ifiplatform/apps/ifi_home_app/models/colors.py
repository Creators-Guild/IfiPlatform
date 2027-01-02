"""Colour helpers shared by the page models: banners, event calendar
colours and the old Editor mode."""

from django.core.validators import RegexValidator

HEX_COLOR_VALIDATOR = RegexValidator(
    r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$",
    "Enter a valid hex color code, e.g. #ff8800 or #f80.",
)
