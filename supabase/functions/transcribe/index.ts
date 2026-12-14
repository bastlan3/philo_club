// Edge Function: transcribe a recording with speaker labels (AssemblyAI).
//
// POST { action: "start", session_id, audio_path, max_speakers }
//   audio_path is an object in the private "recordings" bucket, uploaded by the
//   member's browser. A short-lived signed URL is handed to AssemblyAI; the
//   audio never passes through this function. → { job }
// POST { action: "status", job_id }
//   Polls AssemblyAI. When done, appends "[hh:mm:ss] Speaker A: …" lines to
//   session_notes.transcript, deletes the audio from storage and the transcript
//   from AssemblyAI. → { job }
//
// Secrets: ASSEMBLYAI_API_KEY (required); ASSEMBLYAI_LANGUAGE (optional, e.g. "fr";
// default: auto-detect); ASSEMBLYAI_SPEECH_MODELS (optional, comma-separated);
// ALLOWED_ORIGINS (optional). Deployed with verify_jwt = false; see memberClient().

import { createClient, type SupabaseClient } from 'npm:@supabase/supabase-js@2.120.0';

const API = 'https://api.assemblyai.com/v2';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const SIGNED_URL_SECONDS = 6 * 3600;

export type Deps = { env: (k: string) => string | undefined; fetch: typeof fetch };

// ------------------------------------------------------------ shared helpers
// (kept in sync with ../summarize/index.ts; each function is deployed as one file)

export class HttpError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

function corsHeaders(req: Request, deps: Deps): Record<string, string> {
  const allowed = (deps.env('ALLOWED_ORIGINS') ?? 'https://bastlan3.github.io,http://localhost:4000')
    .split(',').map((s) => s.trim()).filter(Boolean);
  const origin = req.headers.get('Origin') ?? '';
  return {
    'Access-Control-Allow-Origin': allowed.includes(origin) ? origin : allowed[0],
    'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    Vary: 'Origin',
  };
}

function json(status: number, body: unknown, headers: Record<string, string>): Response {
  return new Response(JSON.stringify(body), { status, headers: { ...headers, 'Content-Type': 'application/json' } });
}

function publishableKey(deps: Deps): string {
  const keys = deps.env('SUPABASE_PUBLISHABLE_KEYS');
  if (keys) { try { const k = JSON.parse(keys).default; if (k) return k; } catch { /* fall through */ } }
  const legacy = deps.env('SUPABASE_ANON_KEY');
  if (!legacy) throw new HttpError(500, 'Server misconfigured: no Supabase publishable key.');
  return legacy;
}

async function memberClient(req: Request, deps: Deps): Promise<SupabaseClient> {
  const auth = req.headers.get('Authorization') ?? '';
  if (!/^Bearer\s+\S+$/.test(auth)) throw new HttpError(401, 'Sign in first.');
  const sb = createClient(deps.env('SUPABASE_URL')!, publishableKey(deps), {
    global: { headers: { Authorization: auth }, fetch: deps.fetch },
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
  });
  const { data, error } = await sb.rpc('is_member');
  if (error) throw new HttpError(401, 'Your sign-in could not be verified. Sign out and in again.');
  if (data !== true) throw new HttpError(403, 'Only club members can do this.');
  return sb;
}

// ------------------------------------------------------------ transcript text

const pad = (n: number) => String(n).padStart(2, '0');
export function clock(ms: number): string {
  const t = Math.max(0, Math.floor(ms / 1000));
  return `${pad(Math.floor(t / 3600))}:${pad(Math.floor((t % 3600) / 60))}:${pad(t % 60)}`;
}

/** AssemblyAI result → "[00:01:05] Speaker A: …" lines. */
export function formatTranscript(result: any): string {
  const utterances = Array.isArray(result?.utterances) ? result.utterances : [];
  if (utterances.length) {
    return utterances
      .map((u: any) => `[${clock(Number(u.start) || 0)}] Speaker ${String(u.speaker ?? '?').replace(/[^A-Za-z0-9]/g, '')}: ${String(u.text ?? '').trim()}`)
      .filter((line: string) => !/:\s*$/.test(line))
      .join('\n');
  }
  return String(result?.text ?? '').trim();
}

async function assembly(deps: Deps, key: string, path: string, init: RequestInit = {}): Promise<any> {
  const res = await deps.fetch(`${API}${path}`, {
    ...init,
    headers: { authorization: key, 'content-type': 'application/json', ...(init.headers ?? {}) },
    signal: AbortSignal.timeout(30_000),
  }).catch(() => { throw new HttpError(504, 'Could not reach the transcription service.'); });
  const body = await res.json().catch(() => ({}));
  if (res.status === 401) throw new HttpError(502, 'AssemblyAI rejected the API key (ASSEMBLYAI_API_KEY).');
  if (!res.ok) throw new HttpError(502, `Transcription service error ${res.status}${body?.error ? `: ${String(body.error).slice(0, 300)}` : ''}`);
  return body;
}

// ------------------------------------------------------------ actions

async function start(sb: SupabaseClient, deps: Deps, key: string, body: any) {
  const sessionId = String(body?.session_id ?? '');
  const audioPath = String(body?.audio_path ?? '');
  const maxSpeakers = Math.trunc(Number(body?.max_speakers ?? 6));
  if (!UUID.test(sessionId)) throw new HttpError(400, 'Missing or invalid session_id.');
  if (!audioPath.startsWith(`${sessionId}/`) || !/^[A-Za-z0-9._-]+$/.test(audioPath.slice(sessionId.length + 1))) {
    throw new HttpError(400, 'Invalid audio_path.');
  }
  if (!(maxSpeakers >= 1 && maxSpeakers <= 6)) throw new HttpError(400, 'max_speakers must be between 1 and 6.');

  const { data: signed, error: sErr } = await sb.storage.from('recordings').createSignedUrl(audioPath, SIGNED_URL_SECONDS);
  if (sErr || !signed?.signedUrl) throw new HttpError(404, 'Recording not found in storage.');

  const language = deps.env('ASSEMBLYAI_LANGUAGE');
  const models = (deps.env('ASSEMBLYAI_SPEECH_MODELS') ?? '').split(',').map((s) => s.trim()).filter(Boolean);
  const request: Record<string, unknown> = {
    audio_url: signed.signedUrl,
    speaker_labels: true,
    speaker_options: { min_speakers_expected: 1, max_speakers_expected: maxSpeakers },
    punctuate: true,
    format_text: true,
    ...(language ? { language_code: language } : { language_detection: true }),
    ...(models.length ? { speech_models: models } : {}),
  };
  const submitted = await assembly(deps, key, '/transcript', { method: 'POST', body: JSON.stringify(request) });
  if (!submitted?.id) throw new HttpError(502, 'The transcription service returned no job id.');

  const { data: job, error } = await sb.from('transcription_jobs').insert({
    session_id: sessionId, audio_path: audioPath, max_speakers: maxSpeakers, provider_id: String(submitted.id), status: 'processing',
  }).select().single();
  if (error) throw new HttpError(500, error.message);
  return job;
}

async function status(sb: SupabaseClient, deps: Deps, key: string, body: any) {
  const jobId = String(body?.job_id ?? '');
  if (!UUID.test(jobId)) throw new HttpError(400, 'Missing or invalid job_id.');
  const { data: job, error } = await sb.from('transcription_jobs').select().eq('id', jobId).maybeSingle();
  if (error) throw new HttpError(500, error.message);
  if (!job) throw new HttpError(404, 'Job not found.');
  if (job.status === 'completed' || job.status === 'error' || !job.provider_id) return job;

  const result = await assembly(deps, key, `/transcript/${encodeURIComponent(job.provider_id)}`);
  if (result.status === 'error') {
    const { data } = await sb.from('transcription_jobs')
      .update({ status: 'error', error: String(result.error ?? 'Transcription failed.').slice(0, 500) })
      .eq('id', jobId).select().single();
    return data ?? job;
  }
  if (result.status !== 'completed') return job;

  // Claim the job so that two pollers can't both append the text.
  const { data: claimed } = await sb.from('transcription_jobs')
    .update({ status: 'completed', error: null }).eq('id', jobId).neq('status', 'completed').select();
  if (!claimed?.length) return { ...job, status: 'completed' };

  const text = formatTranscript(result);
  const { data: note, error: nErr } = await sb.from('session_notes')
    .select('transcript').eq('session_id', job.session_id).maybeSingle();
  const existing = (note?.transcript ?? '').trim();
  const stamp = new Date(job.created_at).toISOString().slice(0, 16).replace('T', ' ');
  const merged = existing ? `${existing}\n\n--- Recording of ${stamp} UTC ---\n\n${text}` : text;
  const { error: wErr } = nErr ? { error: nErr } : await sb.from('session_notes')
    .upsert({ session_id: job.session_id, transcript: merged }, { onConflict: 'session_id' });
  if (wErr) {
    const { data } = await sb.from('transcription_jobs')
      .update({ status: 'error', error: `Transcribed, but saving failed: ${wErr.message}`.slice(0, 500) })
      .eq('id', jobId).select().single();
    return data ?? job;
  }

  // Best-effort clean-up: the audio and the provider's copy are no longer needed.
  await sb.storage.from('recordings').remove([job.audio_path]).catch(() => {});
  await assembly(deps, key, `/transcript/${encodeURIComponent(job.provider_id)}`, { method: 'DELETE' }).catch(() => {});
  return { ...claimed[0], status: 'completed' };
}

export async function handler(req: Request, deps: Deps): Promise<Response> {
  const cors = corsHeaders(req, deps);
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  try {
    if (req.method !== 'POST') throw new HttpError(405, 'Use POST.');
    const sb = await memberClient(req, deps);
    const key = deps.env('ASSEMBLYAI_API_KEY');
    if (!key) throw new HttpError(503, 'Transcription is not set up yet: add the ASSEMBLYAI_API_KEY secret in Supabase.');
    const body = await req.json().catch(() => ({}));
    if (body?.action === 'start') return json(200, { job: await start(sb, deps, key, body) }, cors);
    if (body?.action === 'status') return json(200, { job: await status(sb, deps, key, body) }, cors);
    throw new HttpError(400, 'Unknown action.');
  } catch (e) {
    const err = e instanceof HttpError ? e : new HttpError(500, 'Unexpected error.');
    if (!(e instanceof HttpError)) console.error(e);
    return json(err.status, { error: err.message }, cors);
  }
}

// Tests import this module with __CLUB_TEST__ set and call handler() directly.
if (!(globalThis as any).__CLUB_TEST__) {
  Deno.serve((req) => handler(req, { env: (k) => Deno.env.get(k), fetch }));
}
