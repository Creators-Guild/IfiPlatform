"""What the event pages (pages/events.py) use: constants, blocks, the
calendar layout, dates, the union queries and the Peoply sync models.

Imports nothing, like pages/: importing e.g. event.calendar_layout
shouldn't drag in the page models. models/__init__.py imports the Peoply
models so Django registers them.

Design rationale/history: docs/claude/context/event_models.md"""
