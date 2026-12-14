-- Recording, transcription and AI summaries. Run after schema.sql. Safe to re-run.
-- Everything here is members-only, like the session notes.

-- -------------------------------------------------- transcript + AI summary
alter table public.session_notes
  add column if not exists transcript        text not null default '' check (length(transcript) <= 1000000),
  add column if not exists ai_summary        jsonb,
  add column if not exists ai_summary_model  text,
  add column if not exists ai_summary_at     timestamptz;

-- ---------------------------------------------------------- transcription jobs
create table if not exists public.transcription_jobs (
  id            uuid primary key default gen_random_uuid(),
  session_id    uuid not null references public.sessions (id) on delete cascade,
  audio_path    text not null check (audio_path ~ '^[0-9a-f-]{36}/[A-Za-z0-9._-]+$'),
  max_speakers  integer not null default 6 check (max_speakers between 1 and 6),
  provider_id   text,
  status        text not null default 'submitted'
                check (status in ('submitted', 'processing', 'completed', 'error')),
  error         text,
  created_by    uuid default auth.uid() references auth.users (id) on delete set null,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);
create index if not exists transcription_jobs_session_idx on public.transcription_jobs (session_id, created_at desc);

drop trigger if exists transcription_jobs_touch on public.transcription_jobs;
create trigger transcription_jobs_touch before update on public.transcription_jobs
  for each row execute function public.touch_updated_at();

alter table public.transcription_jobs enable row level security;
revoke all on public.transcription_jobs from anon;
revoke truncate, references, trigger on public.transcription_jobs from authenticated;
grant select, insert, update, delete on public.transcription_jobs to authenticated;

drop policy if exists "members manage transcription jobs" on public.transcription_jobs;
create policy "members manage transcription jobs" on public.transcription_jobs
  for all to authenticated
  using ((select public.is_member()))
  with check ((select public.is_member()));

-- ------------------------------------------------------- recordings bucket
-- Private bucket; files are named <session id>/<timestamp>.<ext>.
-- 50 MB is the free plan's per-file ceiling: about 3 hours of speech as
-- recorded by the site (32 kbit/s Opus).
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('recordings', 'recordings', false, 52428800,
        array['audio/webm', 'audio/ogg', 'audio/mp4', 'audio/mpeg', 'audio/x-m4a', 'audio/m4a',
              'audio/aac', 'audio/wav', 'audio/x-wav', 'audio/flac'])
on conflict (id) do update
  set public = excluded.public,
      file_size_limit = excluded.file_size_limit,
      allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "members read recordings"   on storage.objects;
drop policy if exists "members upload recordings" on storage.objects;
drop policy if exists "members delete recordings" on storage.objects;

create policy "members read recordings" on storage.objects
  for select to authenticated
  using (bucket_id = 'recordings' and (select public.is_member()));
create policy "members upload recordings" on storage.objects
  for insert to authenticated
  with check (bucket_id = 'recordings' and (select public.is_member()));
create policy "members delete recordings" on storage.objects
  for delete to authenticated
  using (bucket_id = 'recordings' and (select public.is_member()));
