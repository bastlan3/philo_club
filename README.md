# Philosophy Club website

Source of <https://bastlan3.github.io/philo_club/>.

- **Pages:** plain [Jekyll](https://jekyllrb.com/) on GitHub Pages. One
  stylesheet, no web fonts, no build tools beyond Jekyll.
- **Data and sign-in:** [Supabase](https://supabase.com/) (Postgres + Google
  OAuth), called from the browser with the vendored `supabase-js` client.
  Sessions are public; editing them and reading the session notes is limited
  to an allowlist of members, enforced by row-level security in the database.
- **Recording and summaries (members):** the browser records audio and
  uploads it to a private Supabase Storage bucket. The `transcribe` Edge Function
  sends it to [AssemblyAI](https://www.assemblyai.com/) for speaker-labelled
  transcription (up to 6 voices). The `summarize` Edge Function sends the
  transcript to [OpenRouter](https://openrouter.ai/) and gets back structured
  JSON, which the page turns into Markdown or a [JSON Canvas](https://jsoncanvas.org/)
  argument map. The API keys exist only as Supabase secrets.

**To add sessions or notes, or change text, see [EDITING.md](EDITING.md).**
**For the database, sign-in setup and the member list, see [supabase/README.md](supabase/README.md).**

## Layout

```
_config.yml            site name, usual meeting time/place, Supabase URL + publishable key
_data/organisers.yml   people on the About page
about.md               About page (static text)
index.html             home: next session + upcoming
sessions.html          all sessions          ┐
session.html           one session (?id=…)   │ filled in by
edit.html              add/edit form         │ assets/js/pages.js
notes.html             members-only notes    │
members.html           admins: membership requests │
readings.html          every reading         │
discussion.html        record / transcript / AI summary (assets/js/discussion.js) ┘
assets/js/core.js      Supabase client (with request time limits), auth, errors, drafts, rendering helpers
assets/js/pages.js     per-page logic
assets/js/summary-format.js  summary JSON → Markdown / .canvas (no DOM, unit-testable)
assets/js/fallback.js  message shown if the page's scripts never start
assets/vendor/         supabase-js 2.120.0 (MIT)
assets/css/site.css    all styling (light + dark)
supabase/              schema, policies, seed data, setup guide
supabase/functions/    Edge Functions: summarize (OpenRouter), transcribe (AssemblyAI), tests
.github/workflows/     build & deploy to GitHub Pages
```

## Security notes

- The Supabase key in `_config.yml` is the *publishable* key, meant to be
  public. Never commit the secret/service-role key.
- All user-entered text is inserted with `textContent`; reading links are
  limited to `http(s)`. A Content-Security-Policy allows scripts from this site
  only and network calls to this site and the Supabase project only.
- OpenRouter and AssemblyAI are only called from the Edge Functions, which
  check membership first. The browser never sees their keys.

## When things go wrong

Every failure is meant to end in a plain message, with *Try again* where it
helps, never an endless "Loading…" or lost work:

- Requests to Supabase give up after 20 s (uploads 20 min, the summary 170 s)
  and say why: offline, too slow, unreachable, sign-in expired, not allowed,
  too long, server problem. A banner appears while the browser is offline, and
  requests made while offline fail at once. Reads that hit a network error are
  retried by `supabase-js` a few times first, so "Could not reach the server"
  can take about 10 s to appear.
- A sign-in the server refuses (expired, revoked) is dropped in this browser
  with a "sign in again" notice, so public pages keep working.
- If the `supabase-js` script can't be downloaded, the static text still shows
  and the dynamic parts say so; if the page's own scripts don't load,
  `fallback.js` replaces "Loading…" with a reload link after 20 s.
- Unsaved text in the session form, the notes and the transcript is kept in
  the browser's localStorage until it is saved, and offered back after a
  failed save, a reload or a crash.
- Recordings are written to the browser's IndexedDB in 10-second chunks while
  recording, and are offered back if the tab closes, the page reloads or the
  upload fails, until they are transcribed or discarded.
- The Edge Functions never pass database errors or anything key-like back to
  the browser; they log the details instead (Supabase → Edge Functions → Logs).
  In the browser, a database error is shown by its code only ("code 42P01"),
  and the full error goes to the console.

Stress tests: `supabase/functions/tests/stress.test.ts` (bodies, provider
failures, concurrency, paths, size caps), run with the other function tests.

## Accessibility

Semantic landmarks, skip link, `aria-current` navigation, visible focus rings,
labelled form fields with hints, focus management when adding/removing
readings and saving notes, polite live region for saves, WCAG AA contrast in
light and dark schemes, responsive to 320 px. All pages pass axe-core
(WCAG 2.2 A/AA and best-practice rules) when signed out, signed in, and in
dark mode on mobile.
