"""The colour and alignment choices of the old Editor mode: ArticleStyle,
ArticleBlockStyle and the save endpoints in views/old_editor_views.py."""

# shared fixed palette + custom-hex-fallback pattern, used anywhere a block
# needs a background/border color (image boxes, the box block).
COLOR_CHOICES = [
    ("bg-light", "Light"),
    ("turq", "Turquoise"),
    ("pink", "Pink"),
    ("purple", "Purple"),
    ("black", "Black"),
    ("custom", "Custom (hex code)"),
]

# module-level (not on ArticlePage) since ArticleStyle/ArticleBlockStyle
# also need these, and neither is a field on ArticlePage itself any more
# (styling moved out to ArticleStyle -- see that model's own docstring).
HERO_POSITION_CHOICES = [
    ("left", "Left"),
    ("center", "Center"),
    ("right", "Right"),
]

BOX_COLOR_CHOICES = [
    ("bg-light", "Light"),
    ("turq", "Turquoise"),
    ("pink", "Pink"),
    ("purple", "Purple"),
    ("black", "Black"),
    ("custom", "Custom (hex code)"),
]

CONTENT_ALIGNMENT_CHOICES = [
    ("left", "Left"),
    ("center", "Center"),
    ("right", "Right"),
]

TITLE_ALIGNMENT_CHOICES = CONTENT_ALIGNMENT_CHOICES
