# Editing the site

You don't need to install anything. Everything below can be done in the
browser on GitHub. Every change you commit to `main` is live on the site
about a minute later. Watch progress under the repository's **Actions** tab.
A red ✗ there means the build failed and the previous version stays online.

Site: <https://bastlan3.github.io/philo_club/>

## Add a session

1. Open the [`_sessions` folder](https://github.com/bastlan3/philo_club/tree/main/_sessions)
   and click **Add file → Create new file**.
2. Name it `YYYY-MM-DD-short-title.md`, e.g. `2027-02-11-chinese-room.md`.
   The short title becomes the page address, so use lowercase and dashes.
3. Paste this, fill it in, and click **Commit changes**:

```markdown
---
title: The Chinese room
date: 2027-02-11 17:00
lead: Jane Doe
# location: Room 2.14      # optional; defaults to the usual room
# length_minutes: 120      # optional; defaults to 90
readings:
  - author: John Searle
    title: Minds, Brains, and Programs
    year: 1980
    url: https://doi.org/10.1017/S0140525X00005756
  - author: Someone Else          # add as many readings as you like
    title: A Reply
    optional: true                # shows an "Optional" tag
    note: sections 1–3 only       # optional short note
---

Anything written here (Markdown) appears on the session page:
discussion questions, notes after the meeting, links, etc.
```

The session then shows up on the home page, in the session list, on the
readings page and in the calendar feed. You don't need to edit any other
file.

**Formatting rules that trip people up:**

- Keep the two `---` lines; they wrap the settings block.
- Indentation matters in the `readings:` list: two spaces, then `- `.
- If a title contains a colon, wrap it in quotes:
  `title: "Mind: a reply"`.
- Dates are `YYYY-MM-DD HH:MM` in 24-hour time.

## Change or cancel a session

Open the session's file in `_sessions/` and click the pencil icon, or use the
**Edit this page** link at the bottom of any page on the site.
To cancel a session without deleting it, add `cancelled: true` to its
settings block. It stays listed, struck through, and calendar apps mark it as
cancelled.

## Other things you might change

| What | Where |
| --- | --- |
| Club name, description, usual time and room, contact email | `_config.yml` (top block) |
| Organisers listed on the About page | `_data/organisers.yml` |
| Text of the About page | `about.md` |
| Colours and typography | `assets/css/site.css` |

## Previewing locally (optional)

If you'd rather work with git and see changes before pushing:

```bash
bundle install
bundle exec jekyll serve --livereload
```

Then open <http://localhost:4000/philo_club/>. Ruby 3.x is required.

## Accessibility checklist for content

The templates handle structure, contrast, keyboard navigation and dark mode.
What's left is up to the writer:

- Give links meaningful text ("the Searle paper", not "here").
- Use `##` / `###` headings in order inside a session page; don't skip levels.
- If you add an image, describe it: `![Diagram of the Chinese room setup](...)`.
