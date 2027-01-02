# Location pages (Claude plan)

Last updated: 2027-01-02

Roadmap part 13 (`architecture_roadmap.md`): a new section under the site
root with one page per place, its opening hours and its upcoming events.
Decided with the project lead on 2026-12-30, while planning the page tree
redesign (done 2027-01-02). Built right after semester start by the
project lead and Claude (the models, moving the opening hours); the page
parts then become contributor issues. Write the steps here when the work
starts. Delete this file when location pages are deployed.

Paths are relative to `ifiplatform/apps/ifi_home_app/` unless they start
with `docs/` or `ifiplatform/`.

```
SiteRootPage
└── LocationIndexPage  "Steder", once
    └── LocationPage → LocationPage (places inside places)
```

How to move pages and keep their ids and English: the section "Moving or
deleting pages" and the type swap in `docs/claude/context/migrations.md`.

## Decisions

- A `LocationPage` is an article (same body and Editor mode, on a base
  shared with `ArticlePage`) with three extra parts: **Where** (always:
  address, where in the building, map link), **Opening hours** (only if it
  has any), **Upcoming events here** (only if there are any: the next 5
  and a link to all events). Events at a place inside it don't show on
  the outer place's page.
- **Own section:** `LocationIndexPage` ("Steder") under `SiteRootPage`,
  once. Categories can show a place through "Also show in".
- **Places inside places:** a place page can sit inside another (Escape,
  the library and an auditorium inside Ole-Johan Dahls hus); the outer
  page lists them.
- **Opening hours move into the place page** (user: "this is
  architecture, best do it proper now"). `OpeningPeriod` and
  `LocationClosure` get a `ParentalKey` to the place page; the `Location`
  snippet goes. Changing hours then means publishing the page, and old
  versions are kept. The home page box reads the place pages that have
  hours; its behaviour stays as the user chose it
  (`docs/claude/context/home_openinghours.md`), and each place name links
  to its page. To move: the four places' rows, their stored English
  (`SegmentTranslation` is keyed by content type + id), `note`,
  `hours_unconfirmed`, `warning`, `show_parts`, `half_price_minutes`, the
  box order, migration 0162's data, the seed, the translation snapshot,
  the context note and `docs/architecture/ifi_home_app/opening_hours.md`.
  Forward-only; rehearse on a production copy.
- **Events get a "Place" field** (a link to a place page). The Peoply sync
  fills it from Peoply's `locationName`; editors can change it. Peoply's
  names don't always match the page title ("Ole Johan Dahls-hus"), so a
  place has a list of other names to match. The event page shows
  "Where: <place> →"; the opening hours box uses the field instead of
  `event_location` text matching, which fixes the to_fix bug about Escape
  events. Each event's `location_articles` can go once places have pages
  (editors move the links by hand); map links on events stay for places
  without a page.
- **Room for a map:** positions (latitude, longitude) go into the "Where"
  part later: a map on each place page and on "Steder", maybe matching
  Peoply events by position (Peoply sends it).
