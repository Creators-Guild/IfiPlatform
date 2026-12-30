# Wishlist

Last updated: 2026-12-30

Features we'd like to add some day. None of them has a plan yet. Bugs and
work that has to be done are in [to_fix.md](to_fix.md). When a wish gets a
plan or an issue, take it off this list. Paths are inside
`ifiplatform/apps/ifi_home_app/`.

## Articles

- **Articles as a wiki.** Anyone can add and change articles. Some articles
  are locked: a change to them only goes live after a moderator approves
  it. The problems under "For future features" in
  [to_fix.md](to_fix.md#for-future-features) must be fixed first.
- **Admins set the Editor mode defaults.** Today the defaults are in the
  code, so changing one needs a developer and a deploy. Idea: a settings
  page under Settings in the Wagtail admin. Decide first whether changing a
  default should also change articles that already use it.

## Student unions

- **A union's Instagram posts on its union page.** The link already
  exists: `InstagramAccount.union_page` in `models/instagram.py`, which the
  sync fills in from the union page's social links.

## Opening hours

- **Changed hours on a date.** The opening hours box only knows the normal
  week and whole closed days (`LocationClosure`). Shorter hours in the exam
  period or on a single day can't be entered. Idea: a date range with its
  own time slots that replaces the week. Where: `models/opening_hours.py`.
- **Live hours for Escape.** Escape's hours are typed in by hand and marked
  as not guaranteed. When Escape's planned API exists, use it in
  `opening_hours_now()` in `models/opening_hours.py`.
