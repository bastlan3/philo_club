# Editing the site

There are two kinds of editing.

## 1. Sessions and notes: on the website

Sign in with Google (top right). If your address is on the member list you can:

- **Add a session:** Sessions → *Add a session*.
- **Edit, cancel or delete one:** open the session → *Edit session*. Tick
  *This session is cancelled* to keep it listed but struck through. *Delete*
  removes it, with its notes.
- **Write up what was discussed:** Notes → *Write summary* / *Edit summary*.
  Notes are visible to members only.
- **Record and summarize a discussion:** open the session → *Record &
  summarize* (or Notes → *Recording, transcript & AI summary*).
  1. Pick how many people will speak (up to 6), tick the consent box, *Start
     recording*. Keep the tab open; the screen is kept awake. Or upload an
     audio file you recorded elsewhere (WebM, Ogg, M4A, MP3, WAV, FLAC; ≤ 50 MB).
  2. *Stop and save*. The rest runs by itself: the recording is transcribed
     (the audio is then deleted), summarized, and added under whatever is
     already written in the session summary. If you leave the page, it
     continues when you open it again in the same browser.

  The steps can also be done by hand, further down the page:

  1. The transcript is made of `[00:12:03] Speaker A: …` lines.
  2. Put names on *Speaker A*, *Speaker B*… and save. Correct obvious
     mishearings if you like.
  3. *Summarize the transcript* → key points, the questions debated with each
     position and its objections, agreements, open questions, quotes. Download
     it as **Markdown** (`.md`) or as an **argument map** (`.canvas`, opens in
     [Obsidian](https://obsidian.md/) or any JSON Canvas viewer), or *Add to
     the session summary*: your own text stays, an earlier AI summary is replaced.
     If the chosen model is busy, other free ones are tried in turn.

  Everyone in the room must agree to being recorded. The AI summary is a
  draft: check it against the transcript before sharing.

  If something fails (no connection, the upload is refused, transcription is
  not set up yet), the page says so and keeps the recording: *Transcribe* again
  or *Download a copy*. A recording that was never transcribed, for example
  because the tab was closed, is offered again the next time you open the
  page on the same device and browser. The transcript is capped at 1,000,000
  characters.

**If a save fails** (offline, signed out, server down), your text stays in the
form and is also kept in this browser: reload the page later and it is offered
back, with a way to discard it. If you're told your sign-in has expired, sign
in again; nothing you typed is lost.

Descriptions and notes are plain text: leave a blank line between paragraphs.
Changes are live immediately; there's no build step.

To get on the member list, sign in and press **Request membership** (on the
Notes page, or in the hint at the top of any page). An admin accepts it from
the **Members** page (see [supabase/README.md](supabase/README.md#adding-and-removing-members)).

## 2. Fixed text, layout and look: on GitHub

These live in this repository. Every commit to `main` is published about a
minute later; watch the **Actions** tab, where a red ✗ means the build failed
and the old version stays online.

| What | Where |
| --- | --- |
| Club name, description, usual time and room, contact email | `_config.yml` (top block) |
| Organisers listed on the About page | `_data/organisers.yml` |
| Text of the About page | `about.md` (or the *Edit this page* link at its bottom) |
| Home page intro | `index.html` |
| Colours and typography | `assets/css/site.css` |
| Page behaviour (loading/saving sessions) | `assets/js/` |

Editing in the browser: open the file on GitHub, click the pencil icon, then
*Commit changes*. Push access is granted under Settings → Collaborators.

## Previewing locally (optional)

```bash
bundle install
bundle exec jekyll serve --livereload
```

Open <http://localhost:4000/philo_club/>. It talks to the real database, so
anything you change there is real.

## Accessibility checklist for content

The templates handle structure, contrast, keyboard use and dark mode. When
writing:

- Use meaningful titles, and put full reading titles rather than "this paper".
- In links you add to `about.md`, say where they go ("the Searle paper", not "here").
