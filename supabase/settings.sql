-- Small key/value settings the Edge Functions read at run time.
-- Edit values in Supabase's Table Editor (public.settings); the change applies on the next call.
-- Members can read them (the summary function runs as the member who clicked); nobody can
-- write them through the website's API, only from the dashboard.
-- Safe to re-run.

create table if not exists public.settings (
  key        text primary key,
  value      text not null default '',
  note       text,
  updated_at timestamptz not null default now()
);

alter table public.settings enable row level security;

drop policy if exists "members read settings" on public.settings;
create policy "members read settings" on public.settings
  for select to authenticated using (public.is_member());

revoke all on public.settings from anon, authenticated;
grant select on public.settings to authenticated;

create or replace function public.settings_touch() returns trigger
language plpgsql set search_path = '' as $$
begin
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists settings_touch on public.settings;
create trigger settings_touch before update on public.settings
  for each row execute function public.settings_touch();

insert into public.settings (key, value, note) values
  ('summary_model', '',
   'OpenRouter model id for AI summaries, e.g. provider/model or provider/model:free. Must support structured outputs. Empty: use the OPENROUTER_MODEL secret, then the built-in default.')
on conflict (key) do nothing;
