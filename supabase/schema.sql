-- Philosophy Club database.
-- Paste this whole file into Supabase → SQL Editor → Run. Safe to re-run.
--
-- Security model:
--   * Anyone (even signed out) can READ sessions.
--   * Only MEMBERS can create, edit or delete sessions.
--   * Only MEMBERS can read or write session notes (the private summaries).
--   * A member is a signed-in user whose email, or whose email's domain,
--     is listed in public.members. Signing in with Google alone is NOT enough.
-- All of this is enforced by Postgres row-level security, not by the website.

-- ---------------------------------------------------------------- members
create table if not exists public.members (
  -- Either a full address ('jane@gmail.com') or a whole domain ('@mylab.edu').
  email     text primary key
            check (email = lower(email) and email ~ '^([^@\s]+)?@[^@\s]+\.[^@\s]+$'),
  note      text,
  added_at  timestamptz not null default now()
);
alter table public.members enable row level security;
-- No policies on purpose: the table is invisible to the website.
-- Manage it from the Supabase dashboard (Table Editor → members).
revoke all on public.members from anon, authenticated;

create or replace function public.is_member()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce((auth.jwt() ->> 'role') = 'authenticated', false)
     -- exactly one "@" with something on both sides, no spaces: an address
     -- like "x@club.org@evil.com" or "@club.org" never counts as a member.
     and coalesce((auth.jwt() ->> 'email') ~ '^[^@\s]+@[^@\s]+$', false)
     and exists (
       select 1
       from public.members m
       where m.email = lower(auth.jwt() ->> 'email')
          or m.email = '@' || split_part(lower(auth.jwt() ->> 'email'), '@', 2)
     );
$$;
-- Callable by signed-in users only (it just answers "am I a member?").
revoke all on function public.is_member() from public, anon;
grant execute on function public.is_member() to authenticated;

-- --------------------------------------------------------------- sessions
create table if not exists public.sessions (
  id                uuid primary key default gen_random_uuid(),
  title             text not null check (length(btrim(title)) between 1 and 200),
  starts_at         timestamptz not null,
  duration_minutes  integer not null default 90 check (duration_minutes between 1 and 1440),
  location          text check (length(location) <= 200),
  lead              text check (length(lead) <= 200),
  description       text check (length(description) <= 10000),
  -- [{author, title, year, url, note, optional}, ...]
  readings          jsonb not null default '[]'::jsonb
                    check (jsonb_typeof(readings) = 'array' and jsonb_array_length(readings) <= 30),
  cancelled         boolean not null default false,
  created_by        uuid default auth.uid() references auth.users (id) on delete set null,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now()
);
create index if not exists sessions_starts_at_idx on public.sessions (starts_at);

-- ---------------------------------------------------------- session notes
create table if not exists public.session_notes (
  session_id  uuid primary key references public.sessions (id) on delete cascade,
  summary     text not null default '' check (length(summary) <= 50000),
  updated_by  uuid default auth.uid() references auth.users (id) on delete set null,
  updated_at  timestamptz not null default now()
);

-- -------------------------------------------------------------- updated_at
create or replace function public.touch_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

drop trigger if exists sessions_touch on public.sessions;
create trigger sessions_touch before update on public.sessions
  for each row execute function public.touch_updated_at();

drop trigger if exists session_notes_touch on public.session_notes;
create trigger session_notes_touch before update on public.session_notes
  for each row execute function public.touch_updated_at();

-- -------------------------------------------------------------- policies
alter table public.sessions      enable row level security;
alter table public.session_notes enable row level security;

grant select                         on public.sessions      to anon, authenticated;
grant insert, update, delete         on public.sessions      to authenticated;
grant select, insert, update, delete on public.session_notes to authenticated;
revoke all on public.session_notes from anon;
-- Supabase grants everything to anon/authenticated by default; RLS would
-- block it anyway, but keep the table privileges minimal too.
revoke insert, update, delete, truncate, references, trigger on public.sessions from anon;
revoke truncate, references, trigger on public.sessions, public.session_notes from authenticated;

drop policy if exists "sessions are public"          on public.sessions;
drop policy if exists "members add sessions"         on public.sessions;
drop policy if exists "members edit sessions"        on public.sessions;
drop policy if exists "members delete sessions"      on public.sessions;
drop policy if exists "members read notes"           on public.session_notes;
drop policy if exists "members add notes"            on public.session_notes;
drop policy if exists "members edit notes"           on public.session_notes;
drop policy if exists "members delete notes"         on public.session_notes;

create policy "sessions are public" on public.sessions
  for select to anon, authenticated using (true);
create policy "members add sessions" on public.sessions
  for insert to authenticated with check ((select public.is_member()));
create policy "members edit sessions" on public.sessions
  for update to authenticated using ((select public.is_member())) with check ((select public.is_member()));
create policy "members delete sessions" on public.sessions
  for delete to authenticated using ((select public.is_member()));

create policy "members read notes" on public.session_notes
  for select to authenticated using ((select public.is_member()));
create policy "members add notes" on public.session_notes
  for insert to authenticated with check ((select public.is_member()));
create policy "members edit notes" on public.session_notes
  for update to authenticated using ((select public.is_member())) with check ((select public.is_member()));
create policy "members delete notes" on public.session_notes
  for delete to authenticated using ((select public.is_member()));
