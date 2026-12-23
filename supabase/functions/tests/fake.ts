// In-memory fake of Supabase (PostgREST + Storage + the two RPCs, with the
// members-only rule), OpenRouter and AssemblyAI, shared by the function tests.

export const SB = 'https://proj.supabase.co';
export const SID = '11111111-2222-4333-8444-555555555555';
export const MEMBER = 'Bearer member-token';
export const STRANGER = 'Bearer stranger-token';

export type Row = Record<string, any>;

export function fakeWorld() {
  const db: Record<string, Row[]> = {
    sessions: [{ id: SID, title: 'Lorem session', starts_at: '2026-11-26T17:00:00Z', lead: 'Ipsum', description: null, readings: [{ author: 'Clark', title: 'The Extended Mind' }] }],
    session_notes: [{ session_id: SID, summary: 'human notes', transcript: '[00:00:01] Speaker A: Hello.' }],
    transcription_jobs: [],
    settings: [],
  };
  const storage = new Set([`${SID}/1.webm`]);
  const calls: { url: string; method: string; body?: any; headers: Headers }[] = [];
  const ext = {
    openrouter: null as null | ((body: any) => Response | Promise<Response>),
    models: [] as any[], // OpenRouter's public model list
    assembly: new Map<string, any>(),
    assemblyFail: null as null | ((req: Request) => Response | Promise<Response> | null),
    sbFail: null as null | ((url: URL, req: Request) => Response | null), // inject Supabase failures
    transcriptCap: 1_000_000,
    nextProviderId: () => 'tx1',
  };
  let jobN = 0;

  const filters = (url: URL) => [...url.searchParams].filter(([k]) => !['select', 'on_conflict', 'order', 'limit'].includes(k))
    .map(([k, v]) => { const [op, ...rest] = v.split('.'); return { k, op, v: rest.join('.') }; });
  const match = (row: Row, fs: ReturnType<typeof filters>) => fs.every(({ k, op, v }) => op === 'eq' ? String(row[k]) === v : op === 'neq' ? String(row[k]) !== v : true);
  const tick = () => new Promise((r) => setTimeout(r, 0)); // let concurrent requests interleave

  async function fetchImpl(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
    const req = new Request(input, init);
    const url = new URL(req.url);
    const text = req.method === 'GET' || req.method === 'HEAD' ? '' : await req.text();
    const body = text ? JSON.parse(text) : undefined;
    calls.push({ url: req.url, method: req.method, body, headers: req.headers });
    const res = (status: number, b: unknown) => new Response(b === undefined ? null : JSON.stringify(b), { status, headers: { 'content-type': 'application/json' } });
    await tick();

    if (url.origin === SB) {
      const injected = ext.sbFail?.(url, req);
      if (injected) return injected;
      const member = req.headers.get('authorization') === MEMBER;
      const known = member || req.headers.get('authorization') === STRANGER;
      if (url.pathname === '/rest/v1/rpc/is_member') return known ? res(200, member) : res(401, { message: 'JWT invalid' });
      if (url.pathname === '/rest/v1/rpc/append_transcript') {
        if (!member) return res(403, { code: '42501', message: 'new row violates row-level security policy' });
        const row = db.session_notes.find((r) => r.session_id === body.p_session_id);
        const prev = row?.transcript ?? '';
        const next = prev.trim() ? `${prev.trimEnd()}\n\n${body.p_header}\n\n${body.p_text}` : body.p_text;
        if (next.length > ext.transcriptCap) return res(400, { code: '23514', message: 'new row for relation "session_notes" violates check constraint "session_notes_transcript_check"' });
        if (row) row.transcript = next; else db.session_notes.push({ session_id: body.p_session_id, summary: '', transcript: next });
        return res(204, undefined);
      }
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
        if (table === 'transcription_jobs' && items.some((it) => rows.some((r) => r.audio_path === it.audio_path && r.status !== 'error'))) {
          return res(409, { code: '23505', message: 'duplicate key value violates unique constraint "transcription_jobs_one_active_per_file"' });
        }
        const result = items.map((item) => {
          const key = url.searchParams.get('on_conflict');
          const existing = upsert && key ? rows.find((r) => r[key] === item[key]) : undefined;
          if (existing) return Object.assign(existing, item);
          const row = { ...(table === 'transcription_jobs' ? { id: `aaaaaaaa-bbbb-4ccc-8ddd-${String(++jobN).padStart(12, '0')}`, created_at: new Date().toISOString(), error: null } : {}), ...item };
          rows.push(row);
          return row;
        });
        return out(result);
      }
    }
    if (url.hostname === 'openrouter.ai' && url.pathname.endsWith('/models')) return Response.json({ data: ext.models });
    if (url.hostname === 'openrouter.ai') return ext.openrouter!(body);
    if (url.hostname === 'api.assemblyai.com') {
      const injected = await ext.assemblyFail?.(req);
      if (injected) return injected;
      if (req.headers.get('authorization') !== 'aai-key') return res(401, { error: 'bad key' });
      if (req.method === 'POST') return res(200, { id: ext.nextProviderId(), status: 'queued' });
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

export const post = (body: unknown, auth?: string, origin = 'https://bastlan3.github.io') =>
  new Request('https://fn.test/', { method: 'POST', body: JSON.stringify(body), headers: { 'content-type': 'application/json', Origin: origin, ...(auth ? { Authorization: auth } : {}) } });

