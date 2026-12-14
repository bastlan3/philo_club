// Run: deno test --allow-net=deno.land --allow-env --allow-read supabase/functions/tests/
// Exercises both Edge Functions against an in-memory fake of Supabase
// (PostgREST + Storage, with the members-only rule), OpenRouter and AssemblyAI.

import { assert, assertEquals, assertMatch, assertStringIncludes } from 'jsr:@std/assert@1';

(globalThis as any).__CLUB_TEST__ = true;
const summarize = await import('../summarize/index.ts');
const transcribe = await import('../transcribe/index.ts');

const SB = 'https://proj.supabase.co';
const SID = '11111111-2222-4333-8444-555555555555';
const MEMBER = 'Bearer member-token';
const STRANGER = 'Bearer stranger-token';

type Row = Record<string, any>;

function fakeWorld() {
  const db: Record<string, Row[]> = {
    sessions: [{ id: SID, title: 'Lorem session', starts_at: '2026-11-26T17:00:00Z', lead: 'Ipsum', description: null, readings: [{ author: 'Clark', title: 'The Extended Mind' }] }],
    session_notes: [{ session_id: SID, summary: 'human notes', transcript: '[00:00:01] Speaker A: Hello.' }],
    transcription_jobs: [],
  };
  const storage = new Set([`${SID}/1.webm`]);
  const calls: { url: string; method: string; body?: any; headers: Headers }[] = [];
  const ext = { openrouter: null as null | ((body: any) => Response), assembly: new Map<string, any>() };
  let jobN = 0;

  const filters = (url: URL) => [...url.searchParams].filter(([k]) => !['select', 'on_conflict', 'order', 'limit'].includes(k))
    .map(([k, v]) => { const [op, ...rest] = v.split('.'); return { k, op, v: rest.join('.') }; });
  const match = (row: Row, fs: ReturnType<typeof filters>) => fs.every(({ k, op, v }) => op === 'eq' ? String(row[k]) === v : op === 'neq' ? String(row[k]) !== v : true);

  async function fetchImpl(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
    const req = new Request(input, init);
    const url = new URL(req.url);
    const text = req.method === 'GET' || req.method === 'HEAD' ? '' : await req.text();
    const body = text ? JSON.parse(text) : undefined;
    calls.push({ url: req.url, method: req.method, body, headers: req.headers });
    const res = (status: number, b: unknown) => new Response(b === undefined ? null : JSON.stringify(b), { status, headers: { 'content-type': 'application/json' } });

    if (url.origin === SB) {
      const member = req.headers.get('authorization') === MEMBER;
      const known = member || req.headers.get('authorization') === STRANGER;
      if (url.pathname === '/rest/v1/rpc/is_member') return known ? res(200, member) : res(401, { message: 'JWT invalid' });
      if (url.pathname.startsWith('/storage/v1/object/sign/recordings/')) {
        const p = decodeURIComponent(url.pathname.slice('/storage/v1/object/sign/recordings/'.length));
        return member && storage.has(p) ? res(200, { signedURL: `/object/sign/recordings/${p}?token=t` }) : res(400, { message: 'Object not found' });
      }
      if (url.pathname === '/storage/v1/object/recordings' && req.method === 'DELETE') {
        if (member) for (const p of body.prefixes) storage.delete(p);
        return res(200, []);
      }
      const table = url.pathname.replace('/rest/v1/', '');
      if (!(table in db)) return res(404, { message: 'no table' });
      const rows = db[table];
      const visible = table === 'sessions' || member;
      const fs = filters(url);
      const single = (req.headers.get('accept') ?? '').includes('vnd.pgrst.object');
      const out = (list: Row[]) => single
        ? (list.length === 1 ? res(200, list[0]) : res(406, { code: 'PGRST116', details: `The result contains ${list.length} rows`, message: 'JSON object requested, multiple (or no) rows returned' }))
        : res(200, list);
      if (req.method === 'GET') return out(visible ? rows.filter((r) => match(r, fs)) : []);
      if (!member) return res(403, { code: '42501', message: 'new row violates row-level security policy' });
      if (req.method === 'PATCH') { const hit = rows.filter((r) => match(r, fs)); hit.forEach((r) => Object.assign(r, body)); return out(hit); }
      if (req.method === 'POST') {
        const items = (Array.isArray(body) ? body : [body]) as Row[];
        const upsert = (req.headers.get('prefer') ?? '').includes('resolution=merge-duplicates');
        const result = items.map((item) => {
          const key = url.searchParams.get('on_conflict');
          const existing = upsert && key ? rows.find((r) => r[key] === item[key]) : undefined;
          if (existing) return Object.assign(existing, item);
          const row = { ...(table === 'transcription_jobs' ? { id: `aaaaaaaa-bbbb-4ccc-8ddd-${String(++jobN).padStart(12, '0')}`, created_at: '2026-12-14T18:00:00Z', error: null } : {}), ...item };
          rows.push(row);
          return row;
        });
        return out(result);
      }
    }
    if (url.hostname === 'openrouter.ai') return ext.openrouter!(body);
    if (url.hostname === 'api.assemblyai.com') {
      if (req.headers.get('authorization') !== 'aai-key') return res(401, { error: 'bad key' });
      if (req.method === 'POST') return res(200, { id: 'tx1', status: 'queued' });
      const id = url.pathname.split('/').pop()!;
      if (req.method === 'DELETE') { ext.assembly.delete(id); return res(200, {}); }
      return res(200, ext.assembly.get(id) ?? { status: 'processing' });
    }
    throw new Error(`unexpected fetch ${req.method} ${req.url}`);
  }

  const env = (extra: Record<string, string> = {}) => (k: string) => ({
    SUPABASE_URL: SB, SUPABASE_PUBLISHABLE_KEYS: '{"default":"sb_publishable_x"}', ...extra,
  } as Record<string, string>)[k];
  return { db, storage, calls, ext, fetchImpl, env };
}

const post = (body: unknown, auth?: string, origin = 'https://bastlan3.github.io') =>
  new Request('https://fn.test/', { method: 'POST', body: JSON.stringify(body), headers: { 'content-type': 'application/json', Origin: origin, ...(auth ? { Authorization: auth } : {}) } });

const MODEL_OUTPUT = {
  overview: 'We discussed parity.', key_points: ['Parity matters'],
  questions: [{ id: 'q1', text: 'Is Otto’s notebook part of his mind?' }],
  claims: [
    { id: 'c1', text: 'Yes, by parity.', speakers: ['Speaker A'], question_id: 'q1' },
    { id: 'c2', text: 'No, Otto must perceive it.', speakers: ['Speaker B'], question_id: 'q1' },
  ],
  relations: [{ from: 'c2', to: 'c1', type: 'objects_to' }, { from: 'c2', to: 'ghost', type: 'supports' }],
  agreements: [], disagreements: ['Perception'], open_questions: ['Extended belief?'], quotes: [],
};

// ------------------------------------------------------------ summarize

Deno.test('summarize: rejects visitors, non-members, and bad input', async () => {
  const w = fakeWorld();
  const deps = { env: w.env({ OPENROUTER_API_KEY: 'or-key' }), fetch: w.fetchImpl };
  assertEquals((await summarize.handler(post({ session_id: SID }), deps)).status, 401);
  const r403 = await summarize.handler(post({ session_id: SID }, STRANGER), deps);
  assertEquals(r403.status, 403);
  assertEquals((await summarize.handler(post({ session_id: 'nope' }, MEMBER), deps)).status, 400);
  assert(!w.calls.some((c) => c.url.includes('openrouter')), 'never calls OpenRouter');
});

Deno.test('summarize: CORS preflight and origin allow-list', async () => {
  const w = fakeWorld();
  const deps = { env: w.env(), fetch: w.fetchImpl };
  const pre = await summarize.handler(new Request('https://fn.test/', { method: 'OPTIONS', headers: { Origin: 'http://localhost:4000' } }), deps);
  assertEquals(pre.headers.get('access-control-allow-origin'), 'http://localhost:4000');
  const evil = await summarize.handler(new Request('https://fn.test/', { method: 'OPTIONS', headers: { Origin: 'https://evil.test' } }), deps);
  assertEquals(evil.headers.get('access-control-allow-origin'), 'https://bastlan3.github.io');
});

Deno.test('summarize: explains missing key, missing transcript', async () => {
  const w = fakeWorld();
  const noKey = await summarize.handler(post({ session_id: SID }, MEMBER), { env: w.env(), fetch: w.fetchImpl });
  assertEquals(noKey.status, 503);
  assertStringIncludes((await noKey.json()).error, 'OPENROUTER_API_KEY');
  w.db.session_notes[0].transcript = '   ';
  const empty = await summarize.handler(post({ session_id: SID }, MEMBER), { env: w.env({ OPENROUTER_API_KEY: 'k' }), fetch: w.fetchImpl });
  assertEquals(empty.status, 400);
});

Deno.test('summarize: calls OpenRouter correctly and stores a normalized summary', async () => {
  const w = fakeWorld();
  let sent: any;
  w.ext.openrouter = (body) => { sent = body; return Response.json({ model: 'anthropic/claude-sonnet-5', choices: [{ message: { content: '```json\n' + JSON.stringify(MODEL_OUTPUT) + '\n```' } }] }); };
  const r = await summarize.handler(post({ session_id: SID }, MEMBER), { env: w.env({ OPENROUTER_API_KEY: 'or-key' }), fetch: w.fetchImpl });
  const out = await r.json();
  assertEquals(r.status, 200, JSON.stringify(out));
  const call = w.calls.find((c) => c.url.includes('openrouter'))!;
  assertEquals(call.headers.get('authorization'), 'Bearer or-key');
  assertEquals(sent.model, summarize.DEFAULT_MODEL);
  assertEquals(sent.response_format.type, 'json_schema');
  assertEquals(sent.response_format.json_schema.strict, true);
  assertEquals(sent.provider.require_parameters, true);
  assertStringIncludes(sent.messages[1].content, '<transcript>\n[00:00:01] Speaker A: Hello.\n</transcript>');
  assertStringIncludes(sent.messages[1].content, 'Clark, The Extended Mind');
  assertEquals(out.summary.relations.length, 1, 'dangling relation dropped');
  const note = w.db.session_notes[0];
  assertEquals(note.ai_summary.claims.length, 2);
  assertEquals(note.ai_summary_model, 'anthropic/claude-sonnet-5');
  assertEquals(note.summary, 'human notes', 'human notes untouched');
});

Deno.test('summarize: honours OPENROUTER_MODEL and maps provider errors', async () => {
  const w = fakeWorld();
  let model = '';
  w.ext.openrouter = (b) => { model = b.model; return Response.json({ error: { message: 'Insufficient credits' } }, { status: 402 }); };
  const r = await summarize.handler(post({ session_id: SID }, MEMBER), { env: w.env({ OPENROUTER_API_KEY: 'k', OPENROUTER_MODEL: 'google/gemini-x' }), fetch: w.fetchImpl });
  assertEquals(model, 'google/gemini-x');
  assertEquals(r.status, 502);
  assertStringIncludes((await r.json()).error, 'out of credits');
  w.ext.openrouter = () => Response.json({ choices: [{ message: { content: 'Sorry, I cannot.' } }] });
  const bad = await summarize.handler(post({ session_id: SID }, MEMBER), { env: w.env({ OPENROUTER_API_KEY: 'k' }), fetch: w.fetchImpl });
  assertEquals(bad.status, 502);
  assertEquals(w.db.session_notes[0].ai_summary, undefined, 'nothing stored on failure');
});

// ------------------------------------------------------------ transcribe

Deno.test('transcribe: helpers', () => {
  assertEquals(transcribe.clock(3_725_000), '01:02:05');
  assertEquals(transcribe.formatTranscript({ utterances: [
    { speaker: 'A', start: 1000, text: ' Hi ' }, { speaker: 'B', start: 65000, text: 'Hello' }, { speaker: 'C', start: 0, text: '' },
  ] }), '[00:00:01] Speaker A: Hi\n[00:01:05] Speaker B: Hello');
  assertEquals(transcribe.formatTranscript({ text: 'plain' }), 'plain');
});

Deno.test('transcribe: start validates and submits with speaker range', async () => {
  const w = fakeWorld();
  const deps = { env: w.env({ ASSEMBLYAI_API_KEY: 'aai-key' }), fetch: w.fetchImpl };
  assertEquals((await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 4 }, STRANGER), deps)).status, 403);
  assertEquals((await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: 'other/1.webm', max_speakers: 4 }, MEMBER), deps)).status, 400);
  assertEquals((await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/../x`, max_speakers: 4 }, MEMBER), deps)).status, 400);
  assertEquals((await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 9 }, MEMBER), deps)).status, 400);
  assertEquals((await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/missing.webm`, max_speakers: 4 }, MEMBER), deps)).status, 404);
  const noKey = await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 4 }, MEMBER), { env: w.env(), fetch: w.fetchImpl });
  assertEquals(noKey.status, 503);

  const r = await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 4 }, MEMBER), deps);
  const out = await r.json();
  assertEquals(r.status, 200, JSON.stringify(out));
  const sub = w.calls.find((c) => c.url === 'https://api.assemblyai.com/v2/transcript' && c.method === 'POST')!;
  assertMatch(sub.body.audio_url, /^https:\/\/proj\.supabase\.co\/storage\/v1\/object\/sign\/recordings\/.+token=/);
  assertEquals(sub.body.speaker_labels, true);
  assertEquals(sub.body.speaker_options, { min_speakers_expected: 1, max_speakers_expected: 4 });
  assertEquals(sub.body.language_detection, true);
  assertEquals(out.job.status, 'processing');
  assertEquals(out.job.provider_id, 'tx1');
});

Deno.test('transcribe: status appends once, cleans up, and reports errors', async () => {
  const w = fakeWorld();
  const deps = { env: w.env({ ASSEMBLYAI_API_KEY: 'aai-key', ASSEMBLYAI_LANGUAGE: 'fr' }), fetch: w.fetchImpl };
  const started = await (await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 2 }, MEMBER), deps)).json();
  assertEquals(w.calls.find((c) => c.method === 'POST' && c.url.endsWith('/v2/transcript'))!.body.language_code, 'fr');
  const id = started.job.id;

  const pending = await (await transcribe.handler(post({ action: 'status', job_id: id }, MEMBER), deps)).json();
  assertEquals(pending.job.status, 'processing');

  w.ext.assembly.set('tx1', { status: 'completed', utterances: [{ speaker: 'A', start: 0, text: 'First.' }, { speaker: 'B', start: 2000, text: 'Second.' }] });
  const done = await (await transcribe.handler(post({ action: 'status', job_id: id }, MEMBER), deps)).json();
  assertEquals(done.job.status, 'completed');
  const t = w.db.session_notes[0].transcript;
  assertStringIncludes(t, '[00:00:01] Speaker A: Hello.\n\n--- Recording of 2026-12-14 18:00 UTC ---\n\n[00:00:00] Speaker A: First.\n[00:00:02] Speaker B: Second.');
  assert(!w.storage.has(`${SID}/1.webm`), 'audio deleted');
  assert(w.calls.some((c) => c.method === 'DELETE' && c.url.endsWith('/v2/transcript/tx1')), 'provider copy deleted');

  await transcribe.handler(post({ action: 'status', job_id: id }, MEMBER), deps);
  assertEquals(w.db.session_notes[0].transcript, t, 'second poll does not append again');

  // two tabs polling at the same moment must not both append
  w.storage.add(`${SID}/3.webm`);
  const j3 = (await (await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/3.webm`, max_speakers: 2 }, MEMBER), deps)).json()).job;
  w.ext.assembly.set('tx1', { status: 'completed', utterances: [{ speaker: 'A', start: 0, text: 'Concurrent.' }] });
  const writesBefore = w.calls.filter((c) => c.method === 'POST' && c.url.includes('/rest/v1/session_notes')).length;
  await Promise.all([1, 2, 3].map(() => transcribe.handler(post({ action: 'status', job_id: j3.id }, MEMBER), deps)));
  const writes = w.calls.filter((c) => c.method === 'POST' && c.url.includes('/rest/v1/session_notes')).length - writesBefore;
  assertEquals(writes, 1, 'only one of three concurrent pollers writes the transcript');
  assertEquals(w.db.session_notes[0].transcript.split('Concurrent.').length - 1, 1, 'appended exactly once');

  // a failing job
  w.storage.add(`${SID}/2.webm`);
  const j2 = (await (await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/2.webm`, max_speakers: 2 }, MEMBER), deps)).json()).job;
  w.ext.assembly.set('tx1', { status: 'error', error: 'Audio file is too short' });
  const failed = await (await transcribe.handler(post({ action: 'status', job_id: j2.id }, MEMBER), deps)).json();
  assertEquals(failed.job.status, 'error');
  assertStringIncludes(failed.job.error, 'too short');
  assert(w.storage.has(`${SID}/2.webm`), 'audio kept so it can be retried');
});
