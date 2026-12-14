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
const MAX_BODY_BYTES = 16 * 1024;
const STALE_JOB_MS = 12 * 3600 * 1000; // a job still unfinished after this is reported as failed
const AUDIO_NAME = /^[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}$/;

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

/** The request body as a JSON object; refuses bodies that are huge or not JSON. */
async function readJson(req: Request, max = MAX_BODY_BYTES): Promise<Record<string, unknown>> {
  if (Number(req.headers.get('content-length') ?? 0) > max) throw new HttpError(413, 'The request is too large.');
  const parts: Uint8Array[] = [];
  let size = 0;
  const reader = req.body?.getReader();
  while (reader) {
    const { done, value } = await reader.read();
    if (done || !value) break;
    size += value.byteLength;
    if (size > max) { await reader.cancel().catch(() => {}); throw new HttpError(413, 'The request is too large.'); }
    parts.push(value);
  }
  const bytes = new Uint8Array(size);
  let at = 0;
  for (const p of parts) { bytes.set(p, at); at += p.byteLength; }
  let body: unknown;
  try { body = JSON.parse(new TextDecoder().decode(bytes)); } catch { throw new HttpError(400, 'The request was not valid JSON.'); }
  if (!body || typeof body !== 'object' || Array.isArray(body)) throw new HttpError(400, 'The request was not a JSON object.');
  return body as Record<string, unknown>;
}

/** Log the real error server-side; give the caller a message without internals. */
function dbError(what: string, err: unknown): HttpError {
  console.error(what, err);
  return new HttpError(500, `${what} Try again in a moment.`);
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
  const { data, error, status } = await sb.rpc('is_member');
  if (error) {
    // 401/403 = the token is expired or invalid; anything else = the database is unreachable.
    if (status === 401 || status === 403 || /jwt/i.test(error.message ?? '')) {
      throw new HttpError(401, 'Your sign-in has expired. Sign out and in again.');
    }
    console.error('is_member failed', status, error);
    throw new HttpError(503, 'The database is not responding. Try again in a moment.');
  }
  if (data !== true) throw new HttpError(403, 'Only club members can do this.');
  return sb;
}

// ------------------------------------------------------------ transcript text

const pad = (n: number) => String(n).padStart(2, '0');
export function clock(ms: number): string {
  const t = Math.max(0, Math.floor(ms / 1000));
  return `${pad(Math.floor(t / 3600))}:${pad(Math.floor((t % 3600) / 60))}:${pad(t % 60)}`;
}

/** AssemblyAI result → "[00:01:05] Speaker A: …" lines ('' if nothing was said). */
export function formatTranscript(result: any): string {
  const utterances = Array.isArray(result?.utterances) ? result.utterances : [];
  const oneLine = (v: unknown) => (typeof v === 'string' ? v.replace(/\s+/g, ' ').trim() : '');
  if (utterances.length) {
    return utterances
      .filter((u: any) => u && oneLine(u.text))
      .map((u: any) => {
        const who = String(u.speaker ?? '').replace(/[^A-Za-z0-9]/g, '').slice(0, 8) || 'X';
        return `[${clock(Number(u.start) || 0)}] Speaker ${who}: ${oneLine(u.text)}`;
      })
      .join('\n');
  }
  return typeof result?.text === 'string' ? result.text.trim() : '';
}

/** Never echo anything that looks like an API key back to the browser. */
const redact = (t: string) => t.replace(/\b[0-9a-f]{32}\b/gi, '[redacted]');

async function assembly(deps: Deps, key: string, path: string, init: RequestInit = {}): Promise<any> {
  const res = await deps.fetch(`${API}${path}`, {
    ...init,
    headers: { authorization: key, 'content-type': 'application/json', ...(init.headers ?? {}) },
    signal: AbortSignal.timeout(30_000),
  }).catch((e) => {
    throw new HttpError(504, e?.name === 'TimeoutError' ? 'The transcription service took too long to answer. Try again.' : 'Could not reach the transcription service. Try again.');
  });
  const body = await res.json().catch(() => null);
  if (res.status === 401 || res.status === 403) throw new HttpError(502, 'AssemblyAI rejected the API key (ASSEMBLYAI_API_KEY).');
  if (res.status === 429) throw new HttpError(503, 'The transcription service is busy. Try again in a minute.');
  if (res.status >= 500) throw new HttpError(502, `The transcription service is having trouble (error ${res.status}). Try again later.`);
  if (!res.ok) throw new HttpError(502, `Transcription service error ${res.status}${body?.error ? `: ${redact(String(body.error).slice(0, 300))}` : ''}`);
  if (!body || typeof body !== 'object') throw new HttpError(502, 'The transcription service sent an unreadable answer. Try again.');
  return body;
}

// ------------------------------------------------------------ actions

async function start(sb: SupabaseClient, deps: Deps, key: string, body: any) {
  const sessionId = String(body?.session_id ?? '').toLowerCase();
  const audioPath = String(body?.audio_path ?? '');
  const maxSpeakers = Number(body?.max_speakers ?? 6);
  if (!UUID.test(sessionId)) throw new HttpError(400, 'Missing or invalid session_id.');
  // "<session id>/<file name>": no sub-folders, no "..", no leading dot.
  if (!audioPath.startsWith(`${sessionId}/`) || !AUDIO_NAME.test(audioPath.slice(sessionId.length + 1)) || audioPath.includes('..')) {
    throw new HttpError(400, 'Invalid audio_path.');
  }
  if (!(Number.isInteger(maxSpeakers) && maxSpeakers >= 1 && maxSpeakers <= 6)) throw new HttpError(400, 'max_speakers must be between 1 and 6.');

  // One transcription per recording at a time (a unique index also enforces this).
  const { data: dup, error: dErr } = await sb.from('transcription_jobs').select('id')
    .eq('audio_path', audioPath).neq('status', 'error').limit(1);
  if (dErr) throw dbError('Could not check the transcription list.', dErr);
  if (dup?.length) throw new HttpError(409, 'This recording is already being transcribed.');

  const { data: signed, error: sErr } = await sb.storage.from('recordings').createSignedUrl(audioPath, SIGNED_URL_SECONDS);
  if (sErr || !signed?.signedUrl) throw new HttpError(404, 'The recording was not found in storage. Upload it again.');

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
  if (error) {
    // Lost a race with another start for the same file, or the insert failed: drop the provider's job.
    await assembly(deps, key, `/transcript/${encodeURIComponent(String(submitted.id))}`, { method: 'DELETE' }).catch(() => {});
    if (error.code === '23505') throw new HttpError(409, 'This recording is already being transcribed.');
    throw dbError('Could not record the transcription job.', error);
  }
  return job;
}

async function status(sb: SupabaseClient, deps: Deps, key: string, body: any) {
  const jobId = String(body?.job_id ?? '');
  if (!UUID.test(jobId)) throw new HttpError(400, 'Missing or invalid job_id.');
  const { data: job, error } = await sb.from('transcription_jobs').select().eq('id', jobId).maybeSingle();
  if (error) throw dbError('Could not read the transcription job.', error);
  if (!job) throw new HttpError(404, 'This transcription no longer exists.');
  if (job.status === 'completed' || job.status === 'error' || !job.provider_id) return job;

  const fail = async (message: string) => {
    const { data } = await sb.from('transcription_jobs')
      .update({ status: 'error', error: message.slice(0, 500) })
      .eq('id', jobId).neq('status', 'completed').select().maybeSingle();
    return data ?? { ...job, status: 'error', error: message };
  };

  const result = await assembly(deps, key, `/transcript/${encodeURIComponent(job.provider_id)}`);
  if (result.status === 'error') return fail(redact(String(result.error ?? 'Transcription failed.')));
  if (result.status !== 'completed') {
    if (Date.now() - new Date(job.created_at).getTime() > STALE_JOB_MS) return fail('The transcription never finished. Try again.');
    return job;
  }
  const text = formatTranscript(result);
  if (!text) return fail('No speech was found in this recording.');

  // Claim the job so that two pollers can't both append the text.
  const { data: claimed } = await sb.from('transcription_jobs')
    .update({ status: 'completed', error: null }).eq('id', jobId).neq('status', 'completed').select();
  if (!claimed?.length) return { ...job, status: 'completed' };

  // Append in one statement on the server, so a concurrent save or a second
  // finished job can't overwrite it (see append_transcript in discussion.sql).
  const stamp = new Date(job.created_at).toISOString().slice(0, 16).replace('T', ' ');
  const { error: wErr } = await sb.rpc('append_transcript', {
    p_session_id: job.session_id, p_text: text, p_header: `--- Recording of ${stamp} UTC ---`,
  });
  if (wErr) {
    console.error('append_transcript failed', wErr);
    const full = wErr.code === '23514' || /check constraint|too long/i.test(wErr.message ?? '');
    // Undo the claim so the job can be retried; the audio is kept for that.
    const { data } = await sb.from('transcription_jobs')
      .update({ status: 'error', error: full
        ? 'Transcribed, but the transcript is full (1,000,000 characters). Move older text out of it, then try again.'
        : 'Transcribed, but saving the text failed. Try again.' })
      .eq('id', jobId).select().maybeSingle();
    await assembly(deps, key, `/transcript/${encodeURIComponent(job.provider_id)}`, { method: 'DELETE' }).catch(() => {});
    return data ?? { ...job, status: 'error' };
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
    const body = await readJson(req);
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
