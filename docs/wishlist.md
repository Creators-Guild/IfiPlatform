# Wishlist

Last updated: 2027-01-02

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

## Events

- **Highlight big events.** Big events like Karrieredagen and Hack for
  drinks should stand out before they happen, with almost no work for
  editors. What we've decided so far:
  - **Which events are big:** an event counts as big if an editor ticks
    "Big event" on it, or if enough people have signed up on Peoply.
    Popular Peoply events then need no work. Events with sign-up
    somewhere else, or none, need the tick (once a year for a yearly
    event). The "enough people" number is a setting on the events page.
    Pick it after looking at a semester of sign-up counts. For scale: in
    2026 Cybernetisk Selskab's "Will Hack For Dr\*nks" had 118 going and
    "Will Code For Dr\*nks" 172. Their other events had 48 or fewer.
  - **Where and when:** from 14 days before until the event ends, at the
    top of the news (home page and news page) and in the header message.
    The 14 days is also a setting on the events page.
  - **The header message** switches every 2 minutes instead of every 10,
    and it's still the same for everyone. A big event takes turns with the
    other messages, and it gets more turns as it gets closer:

    | When | Big event's turns |
    | --- | --- |
    | 14 to 8 days before | 1 in 3 |
    | 7 to 2 days before | 2 in 3 |
    | The day before, until it ends | every turn |

    Several big events at the same time share the big turns. The text
    counts down ("in 5 days", "tomorrow", "today") and must be short,
    because on phones the header message is cut after two lines.
    Example, 4 days before, between 12:00 and 12:12:

    ```
    12:00  Lost? Need a map? Use IfiRom
    12:02  Karrieredagen · in 4 days · Read more →
    12:04  Karrieredagen · in 4 days · Read more →
    12:06  Join a student union!
    12:08  Karrieredagen · in 4 days · Read more →
    12:10  Karrieredagen · in 4 days · Read more →
    ```

  Good to know:
  - Each Peoply event already comes with how many have signed up
    (`goingCount`), but `management/commands/sync_peoply_events.py`
    doesn't read it yet. Keep the counts in a small table of their own,
    not on the event page: if the sync changed a field on the page, every
    sync would make a new page version.
  - Nothing new runs in the background. Whether an event is highlighted,
    and which header message shows, is worked out from the time when a
    page loads. The counts come with the Peoply sync, which already runs
    several times a day.
  - `is_highlighted` on `EventPage` (`models/pages/events.py`) already
    means something else: for a sub-event, show it in its parent's
    dropdown on the home page. The tick needs its own name, and the old
    field a clearer label.
  - The header message is picked in `get_header_message()` in
    `templatetags/site_tags.py`.

## Look

- **Themes: dark mode, and seasonal themes** such as Easter or
  Christmas. Decided already (2026-12-30): the colours editors pick in
  Editor mode are saved by colour (`pink` means pink), so a theme changes
  the site around the articles (header, links, buttons, page background),
  not the colours in them. A theme's own colours stay in its theme file,
  named like the palette (`--palette-easter-yellow`).

  **How the CSS could work** (a suggestion; the planned colour cleanup
  decides). Three layers in `static/css/01_settings/`, each with one job:
  - `palette.css`: the everyday colours, each once, named by what they
    look like (`--palette-pink`). These are the colours editors pick from.
  - `roles.css`: the jobs, named by what a colour is used for. Every
    component uses these (`--color-text`, `--color-accent`,
    `--color-button`, `--color-link`), each pointing at a palette colour.
    Each job gives its light and its dark colour with `light-dark()`.
    Hover shades are worked out from the job with `color-mix()`, so they
    follow any theme by themselves.
  - `themes/easter.css`: only the jobs the theme changes, under
    `[data-theme="easter"]`, plus maybe a small decoration. A theme's own
    colours are named the same way as the palette, with the theme's name
    in them (`--palette-easter-yellow: #ffd23f;`), but written in the
    theme's file, not in `palette.css`, so removing a theme is deleting one
    file. Its jobs point at those names, and it can borrow everyday colours
    (`var(--palette-white)`).

  Adding a theme is then one CSS file and one line in a Python list of
  themes (name, label, dates). Tests check the rest: colour codes only in
  `--palette-` lines (in `palette.css` and `themes/`), and jobs always
  point at a palette name; components use jobs, never `--palette-*`
  (Editor mode's choices are the one exception); every theme, light and
  dark, keeps text, buttons and links readable; theme dates don't overlap.

  **How a seasonal theme turns on:**
  - By hand: an admin picks it on a settings page in Wagtail and switches
    it off afterwards.
  - Dates entered on that settings page: turns on and off by itself, but
    the dates need entering every year (Easter moves: 28 March 2027,
    16 April 2028).
  - Fully automatic: the code works out the dates (Easter from a formula,
    Christmas fixed).

  Suggested: fully automatic, with a setting "Automatic / Off / one theme"
  for exceptions. The project already has a Wagtail settings page to copy
  (`TranslationSettings` in `models/translation.py`). The base template
  writes `<html data-theme="easter">` and links the theme's CSS file only
  while it's on.

  **What each changes:** a seasonal theme changes only the accent jobs
  (header bar, title lines, buttons, links); dark mode changes the
  background, text and borders. So both can be on at once, with no
  separate "dark Easter". Themes are made by contributors in CSS, not in
  the admin: picking free colours there is how unreadable pages happen.

  **Dark mode:** the site follows the visitor's device setting
  (`prefers-color-scheme`), with no script. A switch on the site is
  optional (a small script that remembers the choice). Text an editor made
  black or white with no box around it would be unreadable on a dark page:
  show it as Auto in dark mode instead; the saved articles don't change.

  **Still open:** the list of jobs; on union pages, whether a seasonal
  theme or the unions' purple accent wins.

## Student unions

- **A union's Instagram posts on its union page.** The link already
  exists: `InstagramAccount.union_page` in `models/instagram.py`, which the
  sync fills in from the union page's social links.
- **Unions edit their own page.** People from a union can change their
  union's page (board, open positions, links), and nothing else. Today
  editor rights are the same for every page. Idea: one Wagtail group per
  union, with edit rights on that union's page only (Wagtail can give
  rights on a single page and the pages below it). Decide first whether
  their changes go live at once or need approval.

## Tools

- **Tool groups.** The tool page lists every tool in one list. Tools used
  to be split into "Ifi Verktøy" and "UIO Verktøy" categories. Idea: a
  group or tags saved on each tool page (not category pages in the tree),
  with the tool page showing one heading per group. The tool page also
  holds a few articles that aren't tools (printers, email); a redesign of
  tools may give them another place.

## Opening hours

- **Changed hours on a date.** The opening hours box only knows the normal
  week and whole closed days (`LocationClosure`). Shorter hours in the exam
  period or on a single day can't be entered. Idea: a date range with its
  own time slots that replaces the week. Where: `models/opening_hours.py`.
- **Live hours for Escape.** Escape's hours are typed in by hand and marked
  as not guaranteed. When Escape's planned API exists, use it in
  `opening_hours_now()` in `models/opening_hours.py`.
