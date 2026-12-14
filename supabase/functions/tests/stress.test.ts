// Run with the other tests: deno test --allow-net=deno.land --allow-env --allow-read supabase/functions/tests/
// Failure modes: hostile input, concurrency, and every way the providers or the
// database can misbehave. Every error must be friendly JSON with CORS headers
// and must never echo a secret or a database internal.

import { assert, assertEquals, assertMatch, assertStringIncludes } from 'jsr:@std/assert@1';
import { fakeWorld, MEMBER, post, SID } from './fake.ts';

(globalThis as any).__CLUB_TEST__ = true;
const summarize = await import('../summarize/index.ts');
const transcribe = await import('../transcribe/index.ts');

const SECRETS = ['or-key', 'aai-key', 'sb_publishable_x', 'deadbeefdeadbeefdeadbeefdeadbeef'];
const OPENROUTER_KEY = { OPENROUTER_API_KEY: 'or-key' };
const ASSEMBLY_KEY = { ASSEMBLYAI_API_KEY: 'aai-key' };
const GOOD = {
  overview: 'Fine.', key_points: [], questions: [], claims: [{ id: 'c1', text: 'A claim.', speakers: [], question_id: '' }],
  relations: [], agreements: [], disagreements: [], open_questions: [], quotes: [],
};

/** Check a response is well-formed, then return its status and parsed body. */
async function inspect(r: Response): Promise<{ status: number; body: any }> {
  const text = await r.text();
  assert(r.headers.get('access-control-allow-origin'), 'CORS header on every response');
  assertEquals(r.headers.get('content-type'), 'application/json');
  for (const s of SECRETS) assert(!text.includes(s), `response leaks ${s}: ${text}`);
  assert(!/\bat \w+ \(|stack|relation "|violates|PGRST|42501|SQLSTATE/i.test(text), `response leaks internals: ${text}`);
  const body = JSON.parse(text);
  if (r.status >= 400) {
    assertEquals(typeof body.error, 'string');
    assert(body.error.length > 5 && body.error.length < 400, `error message length: ${body.error}`);
  }
  return { status: r.status, body };
}

const raw = (body: BodyInit | null, headers: Record<string, string> = {}) =>
  new Request('https://fn.test/', { method: 'POST', body, headers: { Authorization: MEMBER, Origin: 'https://bastlan3.github.io', ...headers } });

// ------------------------------------------------------------ both: request bodies

for (const [name, mod, env] of [['summarize', summarize, OPENROUTER_KEY], ['transcribe', transcribe, ASSEMBLY_KEY]] as const) {
  Deno.test(`${name}: malformed, odd and huge request bodies`, async () => {
    const w = fakeWorld();
    const deps = { env: w.env(env), fetch: w.fetchImpl };
    const cases: [BodyInit | null, Record<string, string>, number][] = [
      ['{not json', {}, 400],
      ['', {}, 400],
      ['null', {}, 400],
      ['[1,2]', {}, 400],
      ['"a string"', {}, 400],
      ['{"session_id":', {}, 400],
      [new Uint8Array([0xff, 0xfe, 0x00]), {}, 400],
      ['{"session_id":"' + 'x'.repeat(100_000) + '"}', {}, 413],
      // claims to be small but streams more than the limit
      [new ReadableStream({ start(c) { for (let i = 0; i < 40; i++) c.enqueue(new Uint8Array(1024).fill(32)); c.close(); } }), {}, 413],
      ['{}', { 'content-length': '999999999' }, 413],
    ];
    for (const [body, headers, want] of cases) {
      const { status } = await inspect(await mod.handler(raw(body, headers), deps));
      assertEquals(status, want, `body ${String(body).slice(0, 40)}`);
    }
    // GET and other methods
    assertEquals((await inspect(await mod.handler(new Request('https://fn.test/', { method: 'GET', headers: { Origin: 'x' } }), deps))).status, 405);
  });

  Deno.test(`${name}: database down vs. expired sign-in`, async () => {
    const w = fakeWorld();
    const deps = { env: w.env(env), fetch: w.fetchImpl };
    w.ext.sbFail = (url) => url.pathname.endsWith('/is_member') ? new Response('<html>Bad gateway</html>', { status: 502 }) : null;
    let r = await inspect(await mod.handler(post({ action: 'status', session_id: SID }, MEMBER), deps));
    assertEquals(r.status, 503, 'database unreachable is not reported as a sign-in problem');
    w.ext.sbFail = () => { throw new TypeError('fetch failed'); };
    r = await inspect(await mod.handler(post({ action: 'status', session_id: SID }, MEMBER), deps));
    assertEquals(r.status, 503);
    w.ext.sbFail = (url) => url.pathname.endsWith('/is_member') ? Response.json({ code: 'PGRST301', message: 'JWT expired' }, { status: 401 }) : null;
    r = await inspect(await mod.handler(post({ action: 'status', session_id: SID }, MEMBER), deps));
    assertEquals(r.status, 401);
    assertStringIncludes(r.body.error, 'expired');
    // a missing Supabase URL in the environment is a 500, not a crash
    r = await inspect(await mod.handler(post({}, MEMBER), { env: (k: string) => (k === 'SUPABASE_URL' ? undefined : w.env(env)(k)), fetch: w.fetchImpl }));
    assertEquals(r.status, 500);
  });
}

// ------------------------------------------------------------ summarize

const orCases: [string, () => Response | Promise<Response>, number, RegExp][] = [
  ['non-JSON 200', () => new Response('<html>oops</html>', { status: 200 }), 502, /no answer/],
  ['HTML 500', () => new Response('<html>Internal error</html>', { status: 500 }), 502, /having trouble/],
  ['502 JSON', () => Response.json({ error: { message: 'upstream' } }, { status: 502 }), 502, /having trouble/],
  ['429', () => Response.json({ error: { message: 'rate' } }, { status: 429 }), 503, /rate-limiting/],
  ['402', () => Response.json({ error: { message: 'credits' } }, { status: 402 }), 502, /out of credits/],
  ['401', () => Response.json({ error: { message: 'No auth credentials found' } }, { status: 401 }), 502, /API key/],
  ['408', () => Response.json({}, { status: 408 }), 504, /too long/],
  ['400 structured', () => Response.json({ error: { message: 'response_format is not supported' } }, { status: 400 }), 502, /structured output/],
  ['error in a 200', () => Response.json({ error: { code: 429, message: 'slow down' } }), 503, /rate-limiting/],
  ['empty choices', () => Response.json({ choices: [] }), 502, /no answer/],
  ['null content', () => Response.json({ choices: [{ message: { content: null } }] }), 502, /no text/],
  ['refusal text', () => Response.json({ choices: [{ message: { content: 'I cannot help with that.' } }] }), 502, /valid JSON/],
  ['partial JSON', () => Response.json({ choices: [{ message: { content: '{"overview": "We talked about' } }] }), 502, /valid JSON/],
  ['cut off', () => Response.json({ choices: [{ finish_reason: 'length', message: { content: '{"overview": "We' } }] }), 502, /cut off/],
  ['JSON array', () => Response.json({ choices: [{ message: { content: '[1,2,3]' } }] }), 502, /empty summary/],
  ['empty object', () => Response.json({ choices: [{ message: { content: '{}' } }] }), 502, /empty summary/],
  ['key echoed back', () => Response.json({ error: { message: 'Invalid key sk-or-v1-abcdef0123456789' } }, { status: 400 }), 502, /\[redacted\]/],
  ['timeout', () => { throw new DOMException('timed out', 'TimeoutError'); }, 504, /too long/],
  ['network down', () => { throw new TypeError('fetch failed'); }, 504, /Could not reach/],
];

Deno.test('summarize: every OpenRouter failure maps to a clear message and stores nothing', async () => {
  for (const [label, reply, status, msg] of orCases) {
    const w = fakeWorld();
    w.ext.openrouter = reply;
    const r = await inspect(await summarize.handler(post({ session_id: SID }, MEMBER), { env: w.env(OPENROUTER_KEY), fetch: w.fetchImpl }));
    assertEquals(r.status, status, label);
    assertMatch(r.body.error, msg, label);
    assertEquals(w.db.session_notes[0].ai_summary, undefined, `${label}: nothing stored`);
  }
});

Deno.test('summarize: accepts fenced or chatty JSON and normalizes hostile output', async () => {
  const w = fakeWorld();
  const hostile = {
    overview: 'x‮\u0000' + 'y'.repeat(5000), key_points: Array(50).fill('kp'),
    questions: [{ id: 'q1', text: 'Q' }, { id: 'q1', text: 'dup' }, null, 7],
    claims: [...Array.from({ length: 120 }, (_, i) => ({ id: `c${i}`, text: `claim ${i} <script>`, speakers: Array(20).fill('S'), question_id: 'q1' })), { id: 'c0', text: 'dup' }],
    relations: [{ from: 'c1', to: 'c0', type: 'supports' }, { from: 'c0', to: 'c1', type: 'supports' }, { from: 'c1', to: 'c1', type: 'supports' }, { from: 'c2', to: 'nope', type: 'supports' }, { from: 'c3', to: 'c0', type: '__proto__' }],
    quotes: 'not a list',
  };
  w.ext.openrouter = () => Response.json({ model: 'x/y', choices: [{ message: { content: 'Sure! Here it is:\n```json\n' + JSON.stringify(hostile) + '\n```\nHope that helps.' } }] });
  const r = await inspect(await summarize.handler(post({ session_id: SID }, MEMBER), { env: w.env(OPENROUTER_KEY), fetch: w.fetchImpl }));
  assertEquals(r.status, 200);
  const s = r.body.summary;
  assertEquals(s.claims.length, 80);
  assertEquals(s.questions.length, 1);
  assertEquals(s.relations.length, 2, 'self-loop, dangling and bad-type relations dropped; the 2-cycle is kept for the tree to resolve');
  assertEquals(s.key_points.length, 15);
  assertEquals(s.overview.length, 2000);
  assert(!/[\u0000‮]/.test(s.overview), 'control and bidi-override characters removed');
  assertEquals(s.claims[0].speakers, ['S']);
  assertEquals(s.quotes, []);
});

Deno.test('summarize: transcript size cap and database failures', async () => {
  const w = fakeWorld();
  w.ext.openrouter = () => Response.json({ choices: [{ message: { content: JSON.stringify(GOOD) } }] });
  const deps = { env: w.env(OPENROUTER_KEY), fetch: w.fetchImpl };
  w.db.session_notes[0].transcript = 'x'.repeat(400_000);
  assertEquals((await inspect(await summarize.handler(post({ session_id: SID }, MEMBER), deps))).status, 200, 'exactly at the cap');
  w.db.session_notes[0].transcript = 'x'.repeat(400_001);
  assertEquals((await inspect(await summarize.handler(post({ session_id: SID }, MEMBER), deps))).status, 413);
  w.db.session_notes[0].transcript = 'ok';
  assertEquals((await inspect(await summarize.handler(post({ session_id: '22222222-2222-4222-8222-222222222222' }, MEMBER), deps))).status, 404);

  // the database errors out on read: the message must not be passed on
  w.ext.sbFail = (url) => url.pathname === '/rest/v1/sessions' ? Response.json({ code: '42P01', message: 'relation "secret_internal" does not exist' }, { status: 500 }) : null;
  let r = await inspect(await summarize.handler(post({ session_id: SID }, MEMBER), deps));
  assertEquals(r.status, 500);
  assertStringIncludes(r.body.error, 'Could not read the session');
  // the write fails after the model answered
  w.ext.sbFail = (url, req) => url.pathname === '/rest/v1/session_notes' && req.method === 'PATCH' ? Response.json({ code: '57014', message: 'canceling statement due to statement timeout' }, { status: 500 }) : null;
  r = await inspect(await summarize.handler(post({ session_id: SID }, MEMBER), deps));
  assertEquals(r.status, 500);
  assertStringIncludes(r.body.error, 'could not be saved');
  // the row vanished meanwhile (0 rows updated) is also reported, not a silent success
  w.ext.sbFail = (url, req) => url.pathname === '/rest/v1/session_notes' && req.method === 'PATCH' ? Response.json([]) : null;
  r = await inspect(await summarize.handler(post({ session_id: SID }, MEMBER), deps));
  assertEquals(r.status, 500);
});

Deno.test('summarize: 20 concurrent requests all answer', async () => {
  const w = fakeWorld();
  let n = 0;
  w.ext.openrouter = async () => { n++; await new Promise((r) => setTimeout(r, 5)); return Response.json({ choices: [{ message: { content: JSON.stringify(GOOD) } }] }); };
  const deps = { env: w.env(OPENROUTER_KEY), fetch: w.fetchImpl };
  const rs = await Promise.all(Array.from({ length: 20 }, () => summarize.handler(post({ session_id: SID }, MEMBER), deps).then(inspect)));
  assert(rs.every((r) => r.status === 200));
  assertEquals(n, 20);
  assertEquals(w.db.session_notes[0].ai_summary.claims.length, 1);
});

// ------------------------------------------------------------ transcribe

Deno.test('transcribe: hostile ids, paths and speaker counts are refused', async () => {
  const w = fakeWorld();
  const deps = { env: w.env(ASSEMBLY_KEY), fetch: w.fetchImpl };
  const other = '99999999-2222-4333-8444-555555555555';
  w.storage.add(`${SID}/..`);
  w.storage.add(`${SID}/.hidden`);
  const badPaths = [
    `${SID}/..`, `${SID}/../x.webm`, `${SID}/.hidden`, `${SID}/a/b.webm`, `${SID}/%2e%2e`, `${SID}/a.webm\u0000`,
    `/${SID}/a.webm`, `${other}/a.webm`, `${SID}/${'a'.repeat(200)}.webm`, `${SID}/`, `https://evil.test/${SID}/a.webm`,
    `${SID}\\a.webm`, `${SID}/a b.webm`, `${SID}/a.webm/..`, '', `${SID}/ä.webm`,
  ];
  for (const audio_path of badPaths) {
    const r = await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path, max_speakers: 2 }, MEMBER), deps));
    assertEquals(r.status, 400, `path ${JSON.stringify(audio_path)}`);
  }
  for (const session_id of ['', 'nope', `${SID}x`, `${SID}' or 1=1--`, 42, null, { $ne: 1 }, ['a']]) {
    const r = await inspect(await transcribe.handler(post({ action: 'start', session_id, audio_path: `${SID}/1.webm`, max_speakers: 2 }, MEMBER), deps));
    assertEquals(r.status, 400, `session_id ${JSON.stringify(session_id)}`);
  }
  // null (and NaN, which JSON turns into null) means the default, 6
  for (const max_speakers of [0, 7, -1, 2.5, 'two', 1e9, [], {}]) {
    const r = await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers }, MEMBER), deps));
    assertEquals(r.status, 400, `max_speakers ${JSON.stringify(max_speakers)}`);
  }
  for (const job_id of ['', '../x', 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee/../x', 123]) {
    assertEquals((await inspect(await transcribe.handler(post({ action: 'status', job_id }, MEMBER), deps))).status, 400);
  }
  assertEquals((await inspect(await transcribe.handler(post({ action: 'status', job_id: 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee' }, MEMBER), deps))).status, 404);
  for (const action of [undefined, 'delete', 'START', '__proto__']) {
    assertEquals((await inspect(await transcribe.handler(post({ action }, MEMBER), deps))).status, 400);
  }
  assert(!w.calls.some((c) => c.url.includes('assemblyai')), 'nothing reached the provider');
});

Deno.test('transcribe: five concurrent starts for one file make one job', async () => {
  const w = fakeWorld();
  let id = 0;
  w.ext.nextProviderId = () => `tx${++id}`;
  const deps = { env: w.env(ASSEMBLY_KEY), fetch: w.fetchImpl };
  const rs = await Promise.all(Array.from({ length: 5 }, () =>
    transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 3 }, MEMBER), deps).then(inspect)));
  const ok = rs.filter((r) => r.status === 200);
  assertEquals(ok.length, 1, rs.map((r) => r.status).join());
  assert(rs.filter((r) => r.status !== 200).every((r) => r.status === 409 && /already being transcribed/.test(r.body.error)));
  assertEquals(w.db.transcription_jobs.length, 1);
  const submitted = w.calls.filter((c) => c.method === 'POST' && c.url.endsWith('/v2/transcript')).length;
  const dropped = w.calls.filter((c) => c.method === 'DELETE' && c.url.includes('/v2/transcript/')).length;
  assertEquals(submitted - dropped, 1, 'provider jobs from the losing starts are deleted');
  // and once it's running, a later start is refused before contacting the provider
  const before = w.calls.length;
  assertEquals((await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 3 }, MEMBER), deps))).status, 409);
  assert(!w.calls.slice(before).some((c) => c.url.includes('assemblyai')));
});

Deno.test('transcribe: 25 simultaneous polls append exactly once', async () => {
  const w = fakeWorld();
  const deps = { env: w.env(ASSEMBLY_KEY), fetch: w.fetchImpl };
  const job = (await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 2 }, MEMBER), deps))).body.job;
  w.ext.assembly.set('tx1', { status: 'completed', utterances: [{ speaker: 'A', start: 0, text: 'Once.' }] });
  const rs = await Promise.all(Array.from({ length: 25 }, () => transcribe.handler(post({ action: 'status', job_id: job.id }, MEMBER), deps).then(inspect)));
  assert(rs.every((r) => r.status === 200 && r.body.job.status === 'completed'));
  assertEquals(w.db.session_notes[0].transcript.split('Once.').length - 1, 1);
});

Deno.test('transcribe: provider failures leave the job retryable', async () => {
  const cases: [string, (req: Request) => Response | Promise<Response> | null, number, RegExp][] = [
    ['network', () => { throw new TypeError('fetch failed'); }, 504, /Could not reach/],
    ['timeout', () => { throw new DOMException('t', 'TimeoutError'); }, 504, /too long/],
    ['500', () => new Response('oops', { status: 500 }), 502, /having trouble/],
    ['429', () => Response.json({ error: 'slow' }, { status: 429 }), 503, /busy/],
    ['non-JSON 200', (req) => (req.method !== 'DELETE' ? new Response('<html>', { status: 200 }) : null), 502, /unreadable/],
    ['bad key', () => Response.json({ error: 'Authentication error, API token missing/invalid' }, { status: 401 }), 502, /API key/],
  ];
  for (const [label, fail, status, msg] of cases) {
    const w = fakeWorld();
    const deps = { env: w.env(ASSEMBLY_KEY), fetch: w.fetchImpl };
    const job = (await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 2 }, MEMBER), deps))).body.job;
    w.ext.assemblyFail = fail;
    const r = await inspect(await transcribe.handler(post({ action: 'status', job_id: job.id }, MEMBER), deps));
    assertEquals(r.status, status, label);
    assertMatch(r.body.error, msg, label);
    assertEquals(w.db.transcription_jobs[0].status, 'processing', `${label}: job untouched, polling can resume`);
    w.ext.assemblyFail = null;
    w.ext.assembly.set('tx1', { status: 'completed', utterances: [{ speaker: 'A', start: 0, text: 'Recovered.' }] });
    assertEquals((await inspect(await transcribe.handler(post({ action: 'status', job_id: job.id }, MEMBER), deps))).body.job.status, 'completed', `${label}: recovers`);
    // start failing at the provider: no job row is left behind
    w.storage.add(`${SID}/2.webm`);
    w.ext.assemblyFail = fail;
    const s = await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/2.webm`, max_speakers: 2 }, MEMBER), deps));
    assertEquals(s.status, status, `${label} (start)`);
    assert(!w.db.transcription_jobs.some((j) => j.audio_path === `${SID}/2.webm`));
  }
});

Deno.test('transcribe: odd provider results', async () => {
  const run = async (result: any) => {
    const w = fakeWorld();
    w.db.session_notes[0].transcript = '';
    const deps = { env: w.env(ASSEMBLY_KEY), fetch: w.fetchImpl };
    const job = (await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 6 }, MEMBER), deps))).body.job;
    w.ext.assembly.set('tx1', result);
    const r = await inspect(await transcribe.handler(post({ action: 'status', job_id: job.id }, MEMBER), deps));
    return { w, job: r.body.job, text: w.db.session_notes[0].transcript as string };
  };
  // provider error, with something key-like in the message
  let o = await run({ status: 'error', error: 'Download failed for deadbeefdeadbeefdeadbeefdeadbeef' });
  assertEquals(o.job.status, 'error');
  assertStringIncludes(o.job.error, '[redacted]');
  assert(o.w.storage.has(`${SID}/1.webm`), 'audio kept for a retry');
  // no utterances, plain text only
  o = await run({ status: 'completed', text: 'Just text.' });
  assertEquals(o.text, 'Just text.');
  // nothing said at all
  for (const empty of [{ status: 'completed', text: '' }, { status: 'completed', utterances: [], text: null }, { status: 'completed', utterances: [{ speaker: 'A', text: '   ' }] }]) {
    o = await run(empty);
    assertEquals(o.job.status, 'error');
    assertStringIncludes(o.job.error, 'No speech');
    assertEquals(o.text, '', 'nothing appended');
  }
  // more speakers than asked for, odd labels, multi-line text
  o = await run({ status: 'completed', utterances: [
    ...'ABCDEFGH'.split('').map((s, i) => ({ speaker: s, start: i * 1000, text: `Line ${s}` })),
    { start: 9000, text: 'no label' }, { speaker: '<b>', start: 10000, text: 'odd\nlabel\n\nspread' }, null, { speaker: 'A', text: 12 },
  ] });
  assertEquals(o.job.status, 'completed');
  assertEquals(o.text.split('\n').length, 10, o.text);
  assertStringIncludes(o.text, '[00:00:07] Speaker H: Line H');
  assertStringIncludes(o.text, '[00:00:09] Speaker X: no label');
  assertStringIncludes(o.text, '[00:00:10] Speaker b: odd label spread');
  // unknown status keeps polling; a job stuck for over 12 hours is failed
  o = await run({ status: 'queued' });
  assertEquals(o.job.status, 'processing');
  o.w.db.transcription_jobs[0].created_at = new Date(Date.now() - 13 * 3600e3).toISOString();
  const r = await inspect(await transcribe.handler(post({ action: 'status', job_id: o.job.id }, MEMBER), { env: o.w.env(ASSEMBLY_KEY), fetch: o.w.fetchImpl }));
  assertEquals(r.body.job.status, 'error');
});

Deno.test('transcribe: storage clean-up failing does not lose the transcript', async () => {
  const w = fakeWorld();
  const deps = { env: w.env(ASSEMBLY_KEY), fetch: w.fetchImpl };
  const job = (await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 2 }, MEMBER), deps))).body.job;
  w.ext.assembly.set('tx1', { status: 'completed', utterances: [{ speaker: 'A', start: 0, text: 'Kept.' }] });
  w.ext.sbFail = (url, req) => url.pathname.startsWith('/storage/') && req.method === 'DELETE' ? new Response('down', { status: 503 }) : null;
  w.ext.assemblyFail = (req) => (req.method === 'DELETE' ? (() => { throw new TypeError('fetch failed'); })() : null);
  const r = await inspect(await transcribe.handler(post({ action: 'status', job_id: job.id }, MEMBER), deps));
  assertEquals(r.body.job.status, 'completed');
  assertStringIncludes(w.db.session_notes[0].transcript, 'Kept.');
});

Deno.test('transcribe: a full transcript fails the job cleanly and can be retried', async () => {
  const w = fakeWorld();
  const deps = { env: w.env(ASSEMBLY_KEY), fetch: w.fetchImpl };
  w.ext.transcriptCap = 1_000_000;
  w.db.session_notes[0].transcript = 'x'.repeat(999_950);
  const job = (await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 2 }, MEMBER), deps))).body.job;
  w.ext.assembly.set('tx1', { status: 'completed', utterances: [{ speaker: 'A', start: 0, text: 'y'.repeat(200) }] });
  const r = await inspect(await transcribe.handler(post({ action: 'status', job_id: job.id }, MEMBER), deps));
  assertEquals(r.body.job.status, 'error');
  assertStringIncludes(r.body.job.error, 'transcript is full');
  assertEquals(w.db.session_notes[0].transcript.length, 999_950, 'transcript untouched');
  assert(w.storage.has(`${SID}/1.webm`), 'audio kept');
  // after making room, the same file can be started again
  w.db.session_notes[0].transcript = 'short';
  assertEquals((await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 2 }, MEMBER), deps))).status, 200);
  // a transcript exactly at the cap is accepted
  const w2 = fakeWorld();
  const d2 = { env: w2.env(ASSEMBLY_KEY), fetch: w2.fetchImpl };
  w2.db.session_notes[0].transcript = '';
  const j2 = (await inspect(await transcribe.handler(post({ action: 'start', session_id: SID, audio_path: `${SID}/1.webm`, max_speakers: 2 }, MEMBER), d2))).body.job;
  const line = '[00:00:00] Speaker A: ';
  w2.ext.assembly.set('tx1', { status: 'completed', utterances: [{ speaker: 'A', start: 0, text: 'z'.repeat(1_000_000 - line.length) }] });
  assertEquals((await inspect(await transcribe.handler(post({ action: 'status', job_id: j2.id }, MEMBER), d2))).body.job.status, 'completed');
  assertEquals(w2.db.session_notes[0].transcript.length, 1_000_000);
});
