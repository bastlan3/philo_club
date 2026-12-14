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

Descriptions and notes are plain text: leave a blank line between paragraphs.
Changes are live immediately; there's no build step.

To get on the member list, ask whoever manages the Supabase project
(see [supabase/README.md](supabase/README.md#adding-and-removing-members)).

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
