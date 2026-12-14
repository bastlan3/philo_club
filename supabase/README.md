# Supabase backend

The website is static (GitHub Pages). Sign-in and data live in the Supabase
project **philo-club** (`mtpeqwdtujbypqeixvem`, region eu-west-3).

| File | What it is |
| --- | --- |
| `schema.sql` | Tables, row-level security policies, `is_member()` check. Already applied; safe to re-run. |
| `seed.sql` | Lorem-ipsum placeholder sessions. Already applied. |

## Who can do what

| | Visitor | Signed in, not a member | Member |
| --- | --- | --- | --- |
| See sessions & readings | ✓ | ✓ | ✓ |
| Add / edit / delete sessions | | | ✓ |
| Read & write session notes | | | ✓ |

The database enforces this, not the website: a non-member calling the API
directly gets the same refusals.

## One-time setup: Google sign-in

Only the project owner can do this, in two dashboards.

**1. Google Cloud console** (<https://console.cloud.google.com/>)

1. Create a project, or pick one, then open **APIs & Services → OAuth consent screen**.
   Choose *External* and fill in the app name and support email. Under
   *Data access*, add the scopes `openid`, `.../auth/userinfo.email`,
   `.../auth/userinfo.profile`. Publish the app; with only these scopes no
   Google review is needed.
2. **APIs & Services → Credentials → Create credentials → OAuth client ID**.
   - Application type: **Web application**
   - Authorised JavaScript origins: `https://bastlan3.github.io`
   - Authorised redirect URIs: `https://mtpeqwdtujbypqeixvem.supabase.co/auth/v1/callback`
3. Copy the **Client ID** and **Client secret**.

**2. Supabase dashboard** (project *philo-club*)

1. **Authentication → Sign In / Providers → Google**: enable, paste the
   client ID and secret, save.
2. Same page: turn **off** *Email* sign-ups (and any other provider). Members
   are matched by email address, so only providers that verify email ownership
   should be on.
3. **Authentication → URL Configuration**:
   - Site URL: `https://bastlan3.github.io/philo_club/`
   - Redirect URLs: add `https://bastlan3.github.io/philo_club/**`
     (and `http://localhost:4000/philo_club/**` for local previews).

## Adding and removing members

**Table Editor → members → Insert row.** Put one entry in `email`, in lowercase:

- a person's Google address, e.g. `jane.doe@gmail.com`, or
- a whole domain, e.g. `@mylab.edu`, to admit everyone with an address there
  (only the exact domain, not subdomains).

Delete the row to remove someone. It takes effect on their next page load.
Signing in by itself grants nothing, so anyone can try, but only listed
people can edit.

## Changing the schema

Edit `schema.sql`, then run the change in **SQL Editor**, or ask Claude with the
Supabase connector. Afterwards check **Advisors → Security**. Two findings are
expected and fine:

- *members: RLS enabled, no policy*: on purpose, the list is hidden from the website.
- *is_member() executable by authenticated*: on purpose, it only tells the
  caller whether they themselves are a member.
