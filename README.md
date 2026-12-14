# Philosophy Club website

Source of <https://bastlan3.github.io/philo_club/>.

A plain [Jekyll](https://jekyllrb.com/) site on GitHub Pages: no JavaScript,
no web fonts, a single stylesheet. Each meeting is one Markdown file in
`_sessions/`. The home page, session list, reading list and calendar feed
(`/calendar.ics`) are all generated from those files.

**To add or edit content, see [EDITING.md](EDITING.md).**

## Layout

```
_config.yml           site name, usual meeting time/place, contact
_sessions/            one file per meeting  ← most edits happen here
_data/organisers.yml  people on the About page
about.md              About page text
index.html            home page (next session + upcoming)
sessions.html         all sessions, upcoming and past
readings.html         every reading, newest first
calendar.ics          iCalendar feed of all sessions
_layouts/, _includes/ HTML templates
assets/css/site.css   all styling (light + dark)
.github/workflows/    build & deploy to GitHub Pages
```

## Deployment

Pushing to `main` runs `.github/workflows/pages.yml`, which builds with the
same Jekyll version GitHub Pages uses and deploys. Pull requests are
built (not deployed) so a broken edit shows up before merging. A daily
scheduled build moves past sessions out of "Upcoming".

One-time setup: **Settings → Pages → Build and deployment → Source: GitHub
Actions**.

## Accessibility

Semantic landmarks, skip link, `aria-current` navigation, visible focus rings,
WCAG AA contrast in both light and dark schemes, responsive down to 320 px,
honours `prefers-reduced-motion`, works without JavaScript. Pages were checked
with axe-core (WCAG 2.1 A/AA rules) with no violations.
