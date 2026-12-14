// Shared helpers: config, Supabase client, auth state, rendering.
// All user-supplied text is inserted with textContent, never innerHTML.

export const config = JSON.parse(document.getElementById('club-config').textContent);
export const configured = Boolean(config.supabaseUrl && config.supabaseKey && window.supabase);

export const sb = configured
  ? window.supabase.createClient(config.supabaseUrl, config.supabaseKey, {
      auth: { flowType: 'pkce', persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
    })
  : null;

// ------------------------------------------------------------------ auth

async function loadAuth() {
  if (!sb) return { user: null, member: false };
  const { data: { session } } = await sb.auth.getSession();
  const user = session?.user ?? null;
  if (!user) return { user: null, member: false };
  const { data, error } = await sb.rpc('is_member');
  return { user, member: !error && data === true };
}
export const authReady = loadAuth();

export function signIn() {
  const back = new URL(location.href);
  back.hash = '';
  back.searchParams.delete('code');
  return sb.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: back.href } });
}

export async function signOut() {
  await sb.auth.signOut();
  location.reload();
}

export function renderAuth(auth) {
  const box = document.getElementById('auth');
  document.querySelectorAll('[data-members-only]').forEach((el) => { el.hidden = !auth.member; });
  if (!sb || !box) return;
  if (auth.user) {
    box.replaceChildren(
      h('span', { class: 'auth-who', title: auth.user.email }, auth.user.email),
      h('button', { type: 'button', class: 'link-button', onclick: signOut }, 'Sign out'),
    );
  } else {
    box.replaceChildren(h('button', { type: 'button', class: 'link-button', onclick: signIn }, 'Sign in'));
  }
}

// ------------------------------------------------------------------ DOM

export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs ?? {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const c of children.flat(Infinity)) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : String(c));
  }
  return el;
}

export const $ = (sel) => document.querySelector(sel);

/** Only http(s) links; anything else (javascript:, data:…) is dropped. */
export function safeUrl(s) {
  try {
    const u = new URL(String(s ?? '').trim());
    return u.protocol === 'https:' || u.protocol === 'http:' ? u.href : null;
  } catch { return null; }
}

/** Plain text → paragraphs (blank line separates; single newlines kept by CSS). */
export function paragraphs(text) {
  return String(text ?? '').trim().split(/\n\s*\n/).filter(Boolean)
    .map((p) => h('p', { class: 'user-text' }, p));
}

export function link(path) { return config.baseurl + path; }
export function sessionUrl(id) { return link(`/session/?id=${encodeURIComponent(id)}`); }

export function message(container, text, { error = false } = {}) {
  container.removeAttribute('aria-busy');
  container.replaceChildren(h('p', { class: error ? 'notice notice-error' : 'notice', role: error ? 'alert' : null }, text));
}

/** Block shown to people who must sign in, or who aren't members. Returns true for members. */
export function membersGate(container, auth, what) {
  if (auth.member) return true;
  container.removeAttribute('aria-busy');
  if (!auth.user) {
    container.replaceChildren(
      h('p', null, `${what} is for club members. Sign in with your Google account to continue.`),
      h('p', null, h('button', { type: 'button', class: 'button', onclick: signIn }, 'Sign in with Google')),
    );
  } else {
    container.replaceChildren(h('p', { class: 'notice' },
      `You're signed in as ${auth.user.email}, but that address isn't on the member list. Ask an organiser to add you.`));
  }
  return false;
}

/** Call an Edge Function; throws an Error carrying the function's own message. */
export async function callFunction(name, body) {
  const { data, error } = await sb.functions.invoke(name, { body });
  if (error) {
    let msg = error.message;
    try { const j = await error.context?.json(); if (j?.error) msg = j.error; } catch { /* keep generic message */ }
    throw new Error(msg);
  }
  return data;
}

export function download(filename, text, type) {
  const a = h('a', { href: URL.createObjectURL(new Blob([text], { type })), download: filename });
  document.body.append(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 0);
}

export function describeError(err) {
  console.error(err);
  if (!navigator.onLine) return 'You seem to be offline.';
  return `Something went wrong: ${err?.message ?? err}`;
}

// ------------------------------------------------------------------ dates

const lang = document.documentElement.lang || 'en';
const fmtLong = new Intl.DateTimeFormat(lang, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' });
const fmtShort = new Intl.DateTimeFormat(lang, { day: 'numeric', month: 'short', year: 'numeric' });
const fmtDay = new Intl.DateTimeFormat(lang, { day: 'numeric', month: 'long', year: 'numeric' });

export const longDate = (iso) => fmtLong.format(new Date(iso));
export const shortDate = (iso) => fmtShort.format(new Date(iso));
export const dayDate = (iso) => fmtDay.format(new Date(iso));

export function endTime(s) { return new Date(s.starts_at).getTime() + s.duration_minutes * 60000; }
export function isUpcoming(s, now = Date.now()) { return endTime(s) > now; }
export function hasStarted(s, now = Date.now()) { return new Date(s.starts_at).getTime() <= now; }

/** ISO timestamp → value for <input type="datetime-local"> in local time. */
export function toLocalInput(iso) {
  const d = new Date(iso);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
}

// ------------------------------------------------------------------ data

export async function fetchSessions() {
  const { data, error } = await sb.from('sessions').select('*').order('starts_at', { ascending: true });
  if (error) throw error;
  return data;
}

export async function fetchSession(id) {
  const { data, error } = await sb.from('sessions').select('*').eq('id', id).maybeSingle();
  if (error) throw error;
  return data;
}

// ------------------------------------------------------------------ renderers

export function sessionMeta(s) {
  const row = (label, value) => h('div', null, h('dt', null, label), h('dd', null, value));
  return h('dl', { class: 'meta' },
    row('When', h('time', { datetime: new Date(s.starts_at).toISOString() }, longDate(s.starts_at))),
    row('Where', s.location || config.defaultLocation),
    s.lead ? row('Led by', s.lead) : null,
  );
}

export function readingList(readings) {
  return h('ul', { class: 'readings' }, (readings ?? []).map((r) => {
    const url = safeUrl(r.url);
    const title = h('cite', null, r.title);
    return h('li', null,
      r.author ? h('span', { class: 'reading-author' }, r.author) : null,
      r.year ? ` (${r.year})` : null,
      r.author || r.year ? '. ' : null,
      url ? h('a', { href: url }, title) : title,
      r.note ? h('span', { class: 'reading-note' }, ` — ${r.note}`) : null,
      r.optional ? [' ', h('span', { class: 'tag tag-optional' }, 'Optional')] : null,
    );
  }));
}

export function sessionItem(s) {
  const first = s.readings?.[0];
  return h('li', { class: `session-item${s.cancelled ? ' is-cancelled' : ''}` },
    h('time', { datetime: new Date(s.starts_at).toISOString() }, shortDate(s.starts_at)),
    h('div', null,
      h('a', { href: sessionUrl(s.id) }, s.title),
      s.cancelled ? [' ', h('strong', { class: 'tag tag-cancelled' }, 'Cancelled')] : null,
      first ? h('span', { class: 'session-item-reading' },
        first.author ? `${first.author}, ` : '', h('cite', null, first.title),
        s.readings.length > 1 ? ` + ${s.readings.length - 1} more` : '') : null,
    ),
  );
}

// ------------------------------------------------------------------ calendar

export function downloadIcs(s) {
  const stamp = (d) => d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');
  const esc = (t) => String(t ?? '').replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/([,;])/g, '\\$1');
  const readings = (s.readings ?? []).map((r) => `Reading: ${[r.author, r.title].filter(Boolean).join(', ')}${safeUrl(r.url) ? ` ${safeUrl(r.url)}` : ''}`);
  const url = new URL(sessionUrl(s.id), location.origin).href;
  const ics = [
    'BEGIN:VCALENDAR', 'VERSION:2.0', `PRODID:-//${esc(config.title)}//EN`, 'METHOD:PUBLISH',
    'BEGIN:VEVENT',
    `UID:${s.id}@${location.hostname}`,
    `DTSTAMP:${stamp(new Date())}`,
    `DTSTART:${stamp(new Date(s.starts_at))}`,
    `DTEND:${stamp(new Date(endTime(s)))}`,
    `SUMMARY:${esc(`${config.title}: ${s.title}`)}`,
    `LOCATION:${esc(s.location || config.defaultLocation)}`,
    `DESCRIPTION:${esc([...readings, url].join('\n'))}`,
    `URL:${url}`,
    s.cancelled ? 'STATUS:CANCELLED' : null,
    'END:VEVENT', 'END:VCALENDAR', '',
  ].filter((l) => l !== null).join('\r\n');
  download('session.ics', ics, 'text/calendar');
}
