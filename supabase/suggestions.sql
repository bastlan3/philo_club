-- "Of interest": texts, videos, blog posts… that members found and want to share.
-- Paste into Supabase → SQL Editor → Run. Safe to re-run.
--
--   * Everyone (even signed out) can see the list.
--   * Members can add to it.
--   * Whoever added an item, or an admin, can remove it.

create table if not exists public.suggestions (
  id          uuid primary key default gen_random_uuid(),
  title       text not null check (length(btrim(title)) between 1 and 300),
  url         text check (url is null or (url ~ '^https?://[^\s]+$' and length(url) <= 2000)),
  kind        text not null default 'other'
              check (kind in ('text', 'article', 'video', 'podcast', 'book', 'paper', 'other')),
  note        text check (length(note) <= 1000),
  added_by    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  created_at  timestamptz not null default now()
);
create index if not exists suggestions_created_at_idx on public.suggestions (created_at desc);

alter table public.suggestions enable row level security;
revoke all on public.suggestions from anon, authenticated;
grant select on public.suggestions to anon, authenticated;
grant insert (title, url, kind, note), delete on public.suggestions to authenticated;

drop policy if exists "suggestions are public" on public.suggestions;
drop policy if exists "members add suggestions" on public.suggestions;
drop policy if exists "own or admin delete suggestions" on public.suggestions;
create policy "suggestions are public" on public.suggestions
  for select to anon, authenticated using (true);
create policy "members add suggestions" on public.suggestions
  for insert to authenticated
  with check ((select public.is_member()) and added_by = (select auth.uid()));
create policy "own or admin delete suggestions" on public.suggestions
  for delete to authenticated
  using (added_by = (select auth.uid()) or (select public.is_admin()));
