// Run: deno test --allow-net=deno.land --allow-env --allow-read supabase/functions/tests/
// Exercises both Edge Functions against an in-memory fake of Supabase
// (see fake.ts), OpenRouter and AssemblyAI. stress.test.ts covers failure modes.

import { assert, assertEquals, assertMatch, assertStringIncludes } from 'jsr:@std/assert@1';

import { fakeWorld, MEMBER, post, SID, STRANGER } from './fake.ts';

(globalThis as any).__CLUB_TEST__ = true;
const summarize = await import('../summarize/index.ts');
const transcribe = await import('../transcribe/index.ts');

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
  const call = w.calls.find((c) => c.url.includes('chat/completions'))!;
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

Deno.test('summarize: a busy model hands over to the next free one', async () => {
  const w = fakeWorld();
  const p = ['response_format', 'structured_outputs', 'reasoning'];
  w.ext.models = [
    { id: '~a/busy-latest:free', name: 'Alias', supported_parameters: p }, { id: 'a/busy:free', name: 'A', supported_parameters: p },
    { id: 'b/down:free', name: 'B', supported_parameters: p }, { id: 'l/tiny-1.7b:free', name: 'Tiny', supported_parameters: p },
    { id: 'g/plain-31b-it:free', name: 'G', supported_parameters: ['response_format'] }, { id: 'c/paid', name: 'Paid', supported_parameters: p }, { id: 'n/none:free', name: 'None' },
  ];
  w.db.settings.push({ key: 'summary_model', value: '~a/busy-latest:free' });
  const sent: any[] = [];
  w.ext.openrouter = (b) => {
    sent.push(b);
    if (b.model === 'g/plain-31b-it:free') return Response.json({ model: b.model, choices: [{ message: { content: JSON.stringify(MODEL_OUTPUT) } }] });
    return b.model === 'b/down:free' ? Response.json({ choices: [{ message: { content: 'no' } }] }) : Response.json({ error: { message: 'Provider returned error' } }, { status: 429 });
  };
  const deps = { env: w.env({ OPENROUTER_API_KEY: 'k' }), fetch: w.fetchImpl };
  const r = await summarize.handler(post({ session_id: SID }, MEMBER), deps);
  assertEquals(r.status, 200);
  assertEquals(sent.map((b) => b.model), ['~a/busy-latest:free', 'a/busy:free', 'b/down:free', 'g/plain-31b-it:free'], 'free models only, no tiny one');
  assertEquals([sent[0].response_format.type, sent[3].response_format.type], ['json_schema', 'json_object']);
  assertStringIncludes(sent[3].messages[0].content, 'open_questions');
  assertEquals(w.db.session_notes[0].ai_summary_model, 'g/plain-31b-it:free');

  w.ext.openrouter = () => Response.json({ error: { message: 'busy' } }, { status: 429 });
  const all = await summarize.handler(post({ session_id: SID }, MEMBER), deps);
  assertEquals(all.status, 503);
  assertStringIncludes((await all.json()).error, '4 models were tried');
  let tries = 0;
  w.ext.openrouter = () => { tries++; return Response.json({ error: { message: 'bad key' } }, { status: 401 }); };
  await summarize.handler(post({ session_id: SID }, MEMBER), deps);
  assertEquals(tries, 1, 'a rejected key is not retried');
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
  // The header carries the job's creation time (jobs are created "now" in the fake).
  const stamp = new Date(w.db.transcription_jobs[0].created_at).toISOString().slice(0, 16).replace('T', ' ');
  assertStringIncludes(t, `[00:00:01] Speaker A: Hello.\n\n--- Recording of ${stamp} UTC ---\n\n[00:00:00] Speaker A: First.\n[00:00:02] Speaker B: Second.`);
  assert(!w.storage.has(`${SID}/1.webm`), 'audio deleted');
  assert(w.calls.some((c) => c.method === 'DELETE' && c.url.endsWith('/v2/transcript/tx1')), 'provider copy deleted');

  await transcribe.handler(post({ action: 'status', job_id: id }, MEMBER), deps);
  assertEquals(w.db.session_notes[0].transcript, t, 'second poll does not append again');

  // two tabs polling at the same moment must not both append
  w.storage.add(`${SID}/3.webm`);
  const j3 = (await (await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/3.webm`, max_speakers: 2 }, MEMBER), deps)).json()).job;
  w.ext.assembly.set('tx1', { status: 'completed', utterances: [{ speaker: 'A', start: 0, text: 'Concurrent.' }] });
  const writesBefore = w.calls.filter((c) => c.method === 'POST' && c.url.includes('/rest/v1/rpc/append_transcript')).length;
  await Promise.all([1, 2, 3].map(() => transcribe.handler(post({ action: 'status', job_id: j3.id }, MEMBER), deps)));
  const writes = w.calls.filter((c) => c.method === 'POST' && c.url.includes('/rest/v1/rpc/append_transcript')).length - writesBefore;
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

Deno.test('summarize: the settings table chooses the model, then the secret, then the default', async () => {
  const w = fakeWorld();
  let sent: any;
  w.ext.openrouter = (b) => { sent = b; return Response.json({ model: b.model, choices: [{ message: { content: JSON.stringify(MODEL_OUTPUT) } }] }); };
  const deps = { env: w.env({ OPENROUTER_API_KEY: 'k', OPENROUTER_MODEL: 'google/gemini-x' }), fetch: w.fetchImpl };
  w.db.settings.push({ key: 'summary_model', value: ' z-ai/glm-x:free ' });
  assertEquals((await summarize.handler(post({ session_id: SID }, MEMBER), deps)).status, 200);
  assertEquals(sent.model, 'z-ai/glm-x:free');
  w.db.settings[0].value = '~z-ai/glm-latest:free';
  assertEquals((await summarize.handler(post({ session_id: SID }, MEMBER), deps)).status, 200);
  assertEquals(sent.model, '~z-ai/glm-latest:free', 'a ~ "latest" alias is accepted');
  w.db.settings[0].value = '';
  await summarize.handler(post({ session_id: SID }, MEMBER), deps);
  assertEquals(sent.model, 'google/gemini-x', 'empty setting falls back to the secret');
  w.db.settings[0].value = 'not a model id';
  const r = await summarize.handler(post({ session_id: SID }, MEMBER), deps);
  assertEquals(r.status, 500);
  assertStringIncludes((await r.json()).error, 'summary_model');
  delete (w.db as any).settings;
  await summarize.handler(post({ session_id: SID }, MEMBER), deps);
  assertEquals(sent.model, 'google/gemini-x', 'a missing table never blocks summaries');
});
