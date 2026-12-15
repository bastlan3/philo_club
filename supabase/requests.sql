-- Membership requests: a signed-in person asks to join from the website, and
-- an admin accepts (their address is added to public.members) or declines.
-- Paste into Supabase → SQL Editor → Run. Safe to re-run.
--
--   * An admin is a row of public.members with is_admin = true. It must be a
--     full address, never a whole domain. Set it in Table Editor → members.
--   * Everyone signed in can ask once; a declined request stays declined
--     (delete its row in Table Editor → membership_requests to let them ask again).
--   * People only see their own request; admins see all of them.

-- ---------------------------------------------------------------- admins
alter table public.members add column if not exists is_admin boolean not null default false;
alter table public.members drop constraint if exists members_admin_is_address;
alter table public.members add constraint members_admin_is_address check (not is_admin or email !~ '^@');

create or replace function public.is_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce((auth.jwt() ->> 'role') = 'authenticated', false)
     and coalesce((auth.jwt() ->> 'email') ~ '^[^@\s]+@[^@\s]+$', false)
     and exists (
       select 1 from public.members m
       where m.is_admin and m.email = lower(auth.jwt() ->> 'email')
     );
$$;
revoke all on function public.is_admin() from public, anon;
grant execute on function public.is_admin() to authenticated;

-- ---------------------------------------------------------------- requests
create table if not exists public.membership_requests (
  user_id       uuid primary key default auth.uid() references auth.users (id) on delete cascade,
  email         text not null,
  name          text check (length(name) <= 200),
  message       text check (length(message) <= 1000),
  status        text not null default 'pending' check (status in ('pending', 'accepted', 'declined')),
  requested_at  timestamptz not null default now(),
  decided_at    timestamptz,
  decided_by    text
);
create index if not exists membership_requests_pending_idx
  on public.membership_requests (requested_at) where status = 'pending';

alter table public.membership_requests enable row level security;
-- Reads only; every change goes through the two functions below.
revoke all on public.membership_requests from anon, authenticated;
grant select on public.membership_requests to authenticated;
drop policy if exists "own request, or all for admins" on public.membership_requests;
create policy "own request, or all for admins" on public.membership_requests
  for select to authenticated
  using (user_id = (select auth.uid()) or (select public.is_admin()));

-- Ask to join (or update the message of a pending request).
-- Returns 'member', 'pending' or 'declined'.
create or replace function public.request_membership(p_message text default null)
returns text
language plpgsql
volatile
security definer
set search_path = ''
as $$
declare
  v_email  text := lower(auth.jwt() ->> 'email');
  v_status text;
  v_name   text := nullif(btrim(coalesce(auth.jwt() -> 'user_metadata' ->> 'full_name',
                                         auth.jwt() -> 'user_metadata' ->> 'name', '')), '');
begin
  if auth.uid() is null or coalesce((auth.jwt() ->> 'role') <> 'authenticated', true)
     or coalesce(v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$', true) then
    raise exception 'Sign in first.' using errcode = '42501';
  end if;
  if public.is_member() then return 'member'; end if;

  select status into v_status from public.membership_requests where user_id = auth.uid();
  if v_status = 'declined' then return 'declined'; end if;

  -- New request, a pending one updated, or an accepted person who was later
  -- removed from the member list asking again.
  insert into public.membership_requests (user_id, email, name, message)
  values (auth.uid(), v_email, left(v_name, 200), left(nullif(btrim(p_message), ''), 1000))
  on conflict (user_id) do update
    set email = excluded.email, name = excluded.name, message = excluded.message,
        status = 'pending', requested_at = now(), decided_at = null, decided_by = null;
  return 'pending';
end;
$$;
revoke all on function public.request_membership(text) from public, anon;
grant execute on function public.request_membership(text) to authenticated;

-- Admins only: accept (adds the address to members) or decline.
-- Returns 'accepted', 'declined' or 'missing' (the request no longer exists).
create or replace function public.decide_membership(p_user uuid, p_accept boolean)
returns text
language plpgsql
volatile
security definer
set search_path = ''
as $$
declare
  r public.membership_requests;
begin
  if not public.is_admin() then
    raise exception 'Only club admins can do this.' using errcode = '42501';
  end if;
  select * into r from public.membership_requests where user_id = p_user for update;
  if not found then return 'missing'; end if;

  if p_accept then
    insert into public.members (email, note)
    values (r.email, left('Accepted request' || coalesce(' from ' || r.name, ''), 200))
    on conflict (email) do nothing;
  end if;
  update public.membership_requests
     set status = case when p_accept then 'accepted' else 'declined' end,
         decided_at = now(),
         decided_by = lower(auth.jwt() ->> 'email')
   where user_id = p_user;
  return case when p_accept then 'accepted' else 'declined' end;
end;
$$;
revoke all on function public.decide_membership(uuid, boolean) from public, anon;
grant execute on function public.decide_membership(uuid, boolean) to authenticated;
