# Supabase backend

The website is static (GitHub Pages). Sign-in and data live in the Supabase
project **philo-club** (`mtpeqwdtujbypqeixvem`, region eu-west-3).

| File | What it is |
| --- | --- |
| `schema.sql` | Tables, row-level security policies, `is_member()` check. Already applied; safe to re-run. |
| `seed.sql` | Lorem-ipsum placeholder sessions. Already applied. |
| `discussion.sql` | Transcript + AI summary columns, `transcription_jobs`, private `recordings` bucket. Already applied; safe to re-run. |
| `requests.sql` | Membership requests: `membership_requests`, `is_admin` column on `members`, `request_membership()` / `decide_membership()`. Already applied; safe to re-run. |
| `suggestions.sql` | The "Of interest" list on the Readings page: public to read, members add, the person who added an item or an admin removes it. Already applied; safe to re-run. |
| `settings.sql` | Key/value `settings` table (members can read, only the dashboard can edit). Holds `summary_model`. Already applied; safe to re-run. |
| `functions/summarize` | Edge Function: transcript → structured summary via OpenRouter. Deployed. |
| `functions/transcribe` | Edge Function: recording → speaker-labelled transcript via AssemblyAI. Deployed. |
| `functions/tests` | Deno tests for both functions with fake Supabase / OpenRouter / AssemblyAI. |

## Who can do what

| | Visitor | Signed in, not a member | Member |
| --- | --- | --- | --- |
| See sessions & readings | ✓ | ✓ | ✓ |
| Add / edit / delete sessions | | | ✓ |
| Read & write session notes | | | ✓ |
| Record, transcribe, summarize | | | ✓ |
| Request membership | | ✓ | |
| Accept / decline requests | | | admins only |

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

## One-time setup: AI summaries and transcription

Both features are deployed but stay switched off (they answer "not set up
yet") until their keys are added. **Edge Functions → Secrets → Add new secret**
(or `supabase secrets set NAME=value` with the CLI):

| Secret | Needed for | Notes |
| --- | --- | --- |
| `OPENROUTER_API_KEY` | summaries | From <https://openrouter.ai/settings/keys>. Set a credit limit on the key. |
| `OPENROUTER_MODEL` | optional | Fallback model, used only when the `summary_model` setting is empty. Built-in default `anthropic/claude-sonnet-5`. |
| `ASSEMBLYAI_API_KEY` | transcription | From the AssemblyAI dashboard. |
| `ASSEMBLYAI_LANGUAGE` | optional | e.g. `fr` or `en`. Default: auto-detect per recording. |
| `ASSEMBLYAI_SPEECH_MODELS` | optional | Comma-separated model names, if you want to pin one. |
| `ALLOWED_ORIGINS` | optional | Comma-separated origins allowed to call the functions. Default `https://bastlan3.github.io,http://localhost:4000`. |

Secrets take effect on the next call; nothing needs redeploying. Never put
these keys in the repository or `_config.yml`.

**Changing the summary model.** Table Editor → `settings` → row `summary_model` →
edit `value` (an OpenRouter id such as `provider/model` or `provider/model:free`).
It applies to the next summary; no redeploy. The model must support structured
outputs (filter on openrouter.ai/models). Leave it empty to fall back to the
`OPENROUTER_MODEL` secret, then the built-in default.

Why two services: OpenRouter routes text models, but it does not do speaker
diarization (who spoke when). AssemblyAI does, with a hard cap on the number
of speakers we pass (1–6).

**How it flows.** The browser uploads the audio to the private `recordings`
bucket (`<session id>/<timestamp>.webm`, ≤ 50 MB, ≈ 3 h at the 32 kbit/s the
site records at). `transcribe` hands AssemblyAI a 6-hour signed URL; the page
polls every few seconds. When it's done, the text is appended to
`session_notes.transcript`, and both the audio file and AssemblyAI's copy are
deleted. The text is appended in one statement by the `append_transcript()`
function (`discussion.sql`), so a member saving at the same moment can't
overwrite it; a partial unique index allows only one active job per audio
file, so a double click can't transcribe it twice. `summarize` reads the saved transcript, asks the model for JSON that
matches a strict schema, and stores it in `session_notes.ai_summary`. The
page renders it and builds the `.md` and `.canvas` files locally.

**Limits.** Edge Functions stop after about 150 s; the summary call times out
at 140 s, which is plenty for a 2-hour transcript on a fast model. Transcripts
over 400,000 characters (roughly 8–10 hours of talk) are refused. Request
bodies over 16 KB are refused. A transcription still unfinished after 12 hours
is marked failed; one that would push the transcript past 1,000,000 characters
fails with a message and keeps its audio, so it can be retried after making
room.

**Errors.** The functions answer with `{ "error": "<plain sentence>" }`:
401 (sign in again), 403 (not a member), 400/413 (bad request), 404, 409
(already being transcribed), 503 (not set up yet, rate-limited, or the
database is not responding), 502/504 (the provider failed or was too slow).
Database messages and anything resembling an API key are never sent to the
browser; look in **Edge Functions → Logs** for details.

**Costs** (check current prices): transcription is billed per audio hour by
AssemblyAI; a summary of a 90-minute discussion is ~20–30k input tokens on
OpenRouter.

Both functions are deployed with *Verify JWT* off, because they check the
caller themselves: they forward the caller's token to the database and ask
`is_member()`, so RLS applies to every query they make. Redeploy after editing
with `supabase functions deploy summarize --no-verify-jwt` (same for
`transcribe`). Run the tests with
`deno test --allow-net=deno.land --allow-env --allow-read supabase/functions/tests/`
(`functions.test.ts` for the normal flow, `stress.test.ts` for failure modes;
both use the fake in `fake.ts`).

## Adding and removing members

**Usual way: requests.** Someone signs in with Google, opens any members-only
page (or follows the "Request membership" hint) and sends a request with an
optional message. Admins see a **Members** link in the menu, with the number
of waiting requests, and accept or decline there. Accepting adds their address
to `members`. A declined person can't ask again unless you delete their row in
**Table Editor → membership_requests**. Nobody is notified by email: admins see
the count next to **Members** when they visit the site.

**Admins** are rows of `members` with `is_admin` ticked. They must be a full
address, not a domain. Make the first one by hand: Table Editor → members →
Insert row, your Google address in `email`, `is_admin` = true.

**By hand: Table Editor → members → Insert row.** Put one entry in `email`, in lowercase:

- a person's Google address, e.g. `jane.doe@gmail.com`, or
- a whole domain, e.g. `@mylab.edu`, to admit everyone with an address there
  (only the exact domain, not subdomains).

Addresses are compared in lowercase. A sign-in whose email isn't a plain
`name@domain` (no second `@`, no spaces) never counts as a member.

Delete the row to remove someone. It takes effect on their next page load.
Signing in by itself grants nothing, so anyone can try, but only listed
people can edit.

## Changing the schema

Edit `schema.sql`, then run the change in **SQL Editor**, or ask Claude with the
Supabase connector. Afterwards check **Advisors → Security**. Two findings are
expected and fine:

- *members: RLS enabled, no policy*: on purpose, the list is hidden from the website.
- *is_member() / is_admin() executable by authenticated*: on purpose, they only
  tell the caller whether they themselves are a member or admin.
- *request_membership() / decide_membership() executable by authenticated*: on
  purpose; they are the only way to write `membership_requests`, and
  `decide_membership()` refuses anyone who isn't an admin.
