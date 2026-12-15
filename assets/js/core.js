// Shared helpers: config, Supabase client, auth state, rendering.
// All user-supplied text is inserted with textContent, never innerHTML.

export const config = JSON.parse(document.getElementById('club-config').textContent);
export const configured = Boolean(config.supabaseUrl && config.supabaseKey);
/** False when the Supabase library failed to load (network, blocker…). */
export const libraryLoaded = Boolean(window.supabase?.createClient);

// ------------------------------------------------------------------ requests with time limits

const SECOND = 1000;
/** How long a request may take before we give up and say so. */
function timeLimit(url, method) {
  const path = new URL(url, location.href).pathname;
  if (path.startsWith('/storage/v1/object/') && (method === 'POST' || method === 'PUT')) return 20 * 60 * SECOND; // uploads up to 50 MB
  if (path.endsWith('/functions/v1/summarize')) return 170 * SECOND; // the function itself allows 140 s
  if (path.includes('/functions/v1/')) return 60 * SECOND;
  return 20 * SECOND;
}

/**
 * Named AbortError on purpose: supabase-js retries failed GETs, but not aborted
 * ones, and retrying a request that already took 20 s would only make the
 * person wait longer. describeError() recognises it by `timeout` / its message.
 */
export class TimeoutError extends Error {
  constructor() { super('The server took too long to answer.'); this.name = 'AbortError'; this.timeout = true; }
}

/** fetch() that gives up after a time limit, so nothing waits forever. */
export function timedFetch(input, init = {}) {
  if (navigator.onLine === false) {
    // Fail at once rather than after the client library's retries. Named AbortError so they are skipped.
    const err = new Error('You seem to be offline.');
    err.name = 'AbortError'; err.offline = true;
    return Promise.reject(err);
  }
  const url = typeof input === 'string' ? input : input.url;
  const method = (init.method ?? input.method ?? 'GET').toUpperCase();
  const ctrl = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => { timedOut = true; ctrl.abort(); }, timeLimit(url, method));
  const outer = init.signal;
  if (outer) {
    if (outer.aborted) ctrl.abort(); else outer.addEventListener('abort', () => ctrl.abort(), { once: true });
  }
  return fetch(input, { ...init, signal: ctrl.signal })
    .catch((err) => { throw timedOut ? new TimeoutError() : err; })
    .finally(() => clearTimeout(timer));
}

/** Resolve with the promise's value, or reject with a TimeoutError after `ms`. */
export function withTimeout(promise, ms) {
  let timer;
  return Promise.race([promise, new Promise((_, reject) => { timer = setTimeout(() => reject(new TimeoutError()), ms); })])
    .finally(() => clearTimeout(timer));
}

export const sb = configured && libraryLoaded
  ? window.supabase.createClient(config.supabaseUrl, config.supabaseKey, {
      auth: { flowType: 'pkce', persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
      global: { fetch: timedFetch },
    })
  : null;

// ------------------------------------------------------------------ auth

const isAuthError = (error, status) => status === 401 || status === 403 || error?.code === 'PGRST301' || /jwt/i.test(error?.message ?? '');

/**
 * { user, member } plus, when something went wrong:
 *   expired: the stored sign-in was refused (signed out locally, so public pages still work)
 *   checkFailed: the server could not be asked (offline, down, slow)
 */
async function loadAuth() {
  if (!sb) return { user: null, member: false };
  let session = null;
  try {
    ({ data: { session } } = await withTimeout(sb.auth.getSession(), 12 * SECOND));
  } catch (err) {
    console.error(err);
    return { user: null, member: false, checkFailed: true };
  }
  const user = session?.user ?? null;
  if (!user) return { user: null, member: false };
  try {
    const { data, error, status } = await withTimeout(sb.rpc('is_member'), 15 * SECOND);
    if (!error) {
      const member = data === true;
      // Admins accept membership requests. A failure here only hides the admin page.
      const admin = member && await withTimeout(sb.rpc('is_admin'), 10 * SECOND)
        .then((r) => r.data === true, () => false);
      return { user, member, admin };
    }
    if (isAuthError(error, status)) {
      // A stale or broken token would make every request fail, even public ones.
      await sb.auth.signOut({ scope: 'local' }).catch(() => {});
      return { user: null, member: false, expired: true };
    }
    console.error(error);
  } catch (err) {
    console.error(err);
  }
  return { user, member: false, checkFailed: true };
}
export const authReady = loadAuth();

export async function signIn() {
  const back = new URL(location.href);
  back.hash = '';
  back.searchParams.delete('code');
  let error;
  try {
    ({ error } = await sb.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: back.href } }));
  } catch (err) { error = err; }
  if (error) siteNotice('signin', `Could not start signing in. ${describeError(error)}`, { error: true });
}

export async function signOut() {
  try {
    const { error } = await withTimeout(sb.auth.signOut(), 8 * SECOND);
    if (error) throw error;
  } catch {
    // Offline or the server didn't answer: forget the session in this browser anyway.
    await sb.auth.signOut({ scope: 'local' }).catch(() => {});
  }
  location.reload();
}

export function renderAuth(auth) {
  const box = document.getElementById('auth');
  document.querySelectorAll('[data-members-only]').forEach((el) => { el.hidden = !auth.member; });
  document.querySelectorAll('[data-admin-only]').forEach((el) => { el.hidden = !auth.admin; });
  if (auth.admin) showPendingCount();
  if (auth.user && !auth.member && !auth.checkFailed && !GATED.has(document.body.dataset.page)) suggestJoining();
  if (auth.expired) {
    siteNotice('auth', 'Your sign-in has expired, so you are signed out. Sign in again to see members-only pages.', {
      action: sb ? ['Sign in again', signIn] : null,
    });
  } else if (auth.checkFailed) {
    siteNotice('auth', 'Could not check your sign-in because the server did not answer. Members-only features are hidden for now.', {
      error: true, action: ['Try again', () => location.reload()],
    });
  }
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

/**
 * Replace a region's content with a message. With `retry`, adds a "Try again"
 * button (the default retry reloads the page, which is always safe).
 */
export function message(container, text, { error = false, retry = null } = {}) {
  container.removeAttribute('aria-busy');
  const again = retry === true ? () => location.reload() : retry;
  container.replaceChildren(h('div', { class: error ? 'notice notice-error' : 'notice', role: error ? 'alert' : null },
    h('p', null, text),
    again ? h('p', null, h('button', { type: 'button', class: 'button-secondary', onclick: again }, 'Try again')) : null));
}

/** Block shown to people who must sign in, or who aren't members. Returns true for members. */
export function membersGate(container, auth, what) {
  if (auth.member) return true;
  container.removeAttribute('aria-busy');
  if (auth.checkFailed) {
    message(container, `${what} is for club members, and we could not check your membership: the server did not answer.`, { error: true, retry: true });
  } else if (!auth.user) {
    container.replaceChildren(
      h('p', null, `${what} is for club members. Sign in with your Google account to continue.`),
      h('p', null, h('button', { type: 'button', class: 'button', onclick: signIn }, 'Sign in with Google')),
    );
  } else {
    container.replaceChildren(h('p', null,
      `${what} is for club members. You're signed in as ${auth.user.email}, which isn't on the member list yet.`));
    const box = h('div', { class: 'membership-request', 'aria-live': 'polite' }, h('p', { class: 'small' }, 'Checking for a membership request…'));
    container.append(box);
    membershipRequest(box);
  }
  return false;
}

// ------------------------------------------------------------------ membership requests

// Pages that show the request form themselves (they call membersGate).
const GATED = new Set(['notes', 'edit', 'discussion', 'members']);

/** Signed in but not a member, and hasn't asked yet: say how to join. */
async function suggestJoining() {
  try {
    const { data, error } = await withTimeout(sb.from('membership_requests').select('status').maybeSingle(), 10 * SECOND);
    if (error || data) return;
    siteNotice('join', "You're signed in, but not a club member yet.", {
      action: ['Request membership', () => { location.href = link('/notes/'); }],
    });
  } catch { /* only a hint */ }
}

/** For admins: "Members (n)" in the menu when requests are waiting. */
async function showPendingCount() {
  try {
    const { count, error } = await withTimeout(sb.from('membership_requests')
      .select('user_id', { count: 'exact', head: true }).eq('status', 'pending'), 10 * SECOND);
    if (error || !count) return;
    const a = document.querySelector('[data-admin-only] a');
    if (a && !a.querySelector('.badge')) {
      a.append(' ', h('span', { class: 'badge' }, String(count)),
        h('span', { class: 'visually-hidden' }, count === 1 ? ' request waiting' : ' requests waiting'));
    }
  } catch { /* the count is a convenience */ }
}

/** Signed in, not a member: ask to join, or see where the request stands. */
async function membershipRequest(box) {
  const fallback = 'Ask an organiser to add you.';
  let req = null;
  try {
    const { data, error } = await withTimeout(sb.from('membership_requests').select('status, requested_at, message').maybeSingle(), 10 * SECOND);
    if (error) throw error;
    req = data;
  } catch (err) {
    console.error(err);
    box.replaceChildren(h('p', null, `Could not check for a membership request. ${fallback}`));
    return;
  }
  if (req?.status === 'pending') {
    box.replaceChildren(h('p', { class: 'notice notice-info' },
      `You asked to join on ${new Date(req.requested_at).toLocaleDateString()}. An organiser will review it; once you're accepted, reload this page.`));
    return;
  }
  if (req?.status === 'declined') {
    box.replaceChildren(h('p', { class: 'notice' }, 'Your membership request was declined. If you think this is a mistake, contact an organiser.'));
    return;
  }
  const ta = h('textarea', { id: 'join-message', rows: '3', maxlength: '1000', 'aria-describedby': 'join-hint' });
  const send = h('button', { type: 'submit', class: 'button' }, 'Request membership');
  const err = h('div');
  const form = h('form', { class: 'join-form' },
    h('label', { for: 'join-message' }, 'Message to the organisers (optional)'),
    h('p', { class: 'hint', id: 'join-hint' }, 'Who you are, or who told you about the club.'),
    ta, err, h('p', { class: 'actions' }, send));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    send.disabled = true;
    err.replaceChildren();
    try {
      const { data, error } = await withTimeout(sb.rpc('request_membership', { p_message: ta.value }), 15 * SECOND);
      if (error) throw error;
      if (data === 'member') { location.reload(); return; }
      if (data === 'declined') {
        box.replaceChildren(h('p', { class: 'notice' }, 'Your membership request was declined. If you think this is a mistake, contact an organiser.'));
        return;
      }
      box.replaceChildren(h('p', { class: 'notice notice-info', role: 'status' },
        'Request sent. An organiser will review it; once you\'re accepted, reload this page.'));
    } catch (e2) {
      send.disabled = false;
      err.replaceChildren(h('p', { class: 'notice notice-error', role: 'alert' }, describeError(e2)));
    }
  });
  box.replaceChildren(form);
}

/** An Error whose message is already written for the user. */
export class FriendlyError extends Error {
  constructor(msg, status) { super(msg); this.friendly = true; this.status = status; }
}

/** Call an Edge Function; throws an Error carrying the function's own message. */
export async function callFunction(name, body) {
  // A network failure or time-out rejects here; describeError() explains it.
  const { data, error } = await sb.functions.invoke(name, { body });
  if (error) {
    const res = error.context instanceof Response ? error.context : null;
    let msg = null;
    try { const j = await res?.json(); if (typeof j?.error === 'string') msg = j.error; } catch { /* not JSON */ }
    if (msg) throw new FriendlyError(msg, res.status);
    if (res) throw new FriendlyError(res.status >= 500 ? `The ${name} service had a problem (error ${res.status}). Try again in a moment.` : `The ${name} service refused the request (error ${res.status}).`, res.status);
    // FunctionsFetchError / FunctionsRelayError: wraps the network error
    throw error.context instanceof Error ? error.context : error;
  }
  return data;
}

export function download(filename, text, type) {
  const a = h('a', { href: URL.createObjectURL(new Blob([text], { type })), download: filename });
  document.body.append(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 0);
}

/** Any error (thrown, or a Supabase { error }) → one plain sentence for the user. */
export function describeError(err) {
  console.error(err);
  if (typeof err === 'string') return err;
  if (err?.friendly) return err.message;
  const msg = String(err?.message ?? err ?? '');
  const status = Number(err?.status ?? err?.statusCode ?? 0);
  const code = String(err?.code ?? '');
  if (!navigator.onLine) return 'You seem to be offline. Check your connection, then try again.';
  if (err?.timeout || err?.name === 'TimeoutError' || /TimeoutError|timed? ?out|took too long/i.test(msg)) return 'The server took too long to answer. Try again in a moment.';
  if (err?.name === 'AbortError' || /AbortError/.test(msg)) return 'The request was interrupted. Try again.';
  if (/Failed to fetch|NetworkError|Load failed|fetch failed|network/i.test(msg)) return 'Could not reach the server. Check your connection, then try again.';
  if (code === 'PGRST301' || /jwt|expired/i.test(msg)) return 'Your sign-in has expired. Sign out, sign in again, then retry.';
  if (code === '42501' || status === 401 || status === 403 || /row-level security|permission denied/i.test(msg)) {
    return 'You are not allowed to do that. If you are a member, sign out and in again, then retry.';
  }
  if (code === '23514' || /check constraint/i.test(msg)) return 'That is too long, or a value is out of range. Shorten it and try again.';
  if (code === '22P02' || /invalid input syntax/i.test(msg)) return 'That link points to something that does not exist.';
  if (status >= 500 || /^5\d\d$/.test(code) || /^PGRST0/.test(code) || /^\s*</.test(msg)) return 'The server had a problem. Try again in a moment.';
  // Other database errors: name the code for whoever maintains the site, not the internals.
  if (/^[0-9A-Z]{5}$/.test(code)) return `The database refused the request (code ${code}). Try again, or tell an organiser.`;
  return `Something went wrong: ${msg.slice(0, 200) || 'unknown error'}`;
}

// ------------------------------------------------------------------ site-wide notices

/** A notice at the top of the main content, kept until replaced or dismissed (text = null). */
export function siteNotice(key, text, { error = false, action = null } = {}) {
  const main = document.getElementById('main');
  if (!main) return;
  let box = document.getElementById('site-notices');
  if (!box) {
    box = h('div', { id: 'site-notices', class: 'site-notices' });
    main.prepend(box);
  }
  box.querySelector(`[data-notice="${key}"]`)?.remove();
  if (!text) return;
  box.append(h('div', { class: `notice ${error ? 'notice-error' : 'notice-info'}`, 'data-notice': key, role: error ? 'alert' : 'status' },
    h('p', null, text,
      action ? [' ', h('button', { type: 'button', class: 'link-button', onclick: action[1] }, action[0])] : null)));
}

function watchConnection() {
  const update = () => {
    if (navigator.onLine) {
      if (document.querySelector('[data-notice="offline"]')) {
        siteNotice('offline', 'You are back online.');
        setTimeout(() => { if (navigator.onLine) siteNotice('offline', null); }, 5000);
      }
    } else {
      siteNotice('offline', 'You are offline. Pages already loaded still work, but nothing can be loaded or saved until the connection is back.', { error: true });
    }
  };
  addEventListener('online', update);
  addEventListener('offline', update);
  if (!navigator.onLine) update();
}
watchConnection();

// ------------------------------------------------------------------ drafts

/**
 * Unsaved text kept in this browser (localStorage), so a failed save, a crash
 * or a closed tab doesn't lose it. Fails silently where storage isn't available.
 */
export const drafts = {
  key: (name) => `philo-club:draft:${name}`,
  load(name) {
    try { const d = JSON.parse(localStorage.getItem(this.key(name)) ?? 'null'); return d && typeof d === 'object' ? d : null; } catch { return null; }
  },
  save(name, value) {
    try { localStorage.setItem(this.key(name), JSON.stringify({ ...value, at: new Date().toISOString() })); return true; } catch { return false; }
  },
  clear(name) { try { localStorage.removeItem(this.key(name)); } catch { /* ignore */ } },
};

/** Call fn at most every `ms` while events keep coming (trailing call guaranteed). */
export function debounce(fn, ms) {
  let t = null;
  const d = (...args) => { clearTimeout(t); t = setTimeout(() => { t = null; fn(...args); }, ms); };
  d.flush = (...args) => { clearTimeout(t); t = null; fn(...args); };
  return d;
}

export const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** Short local time for "saved at …" notices. */
export const timeOf = (iso) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? 'earlier' : d.toLocaleString(document.documentElement.lang || 'en', { dateStyle: 'medium', timeStyle: 'short' }); };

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

/**
 * Await a Supabase query and copy the HTTP status onto its error (the client
 * keeps it on the result only), so describeError() can tell a server problem
 * from a refusal.
 */
export async function withStatus(query) {
  const res = await query;
  if (!res?.error) return res;
  // A body that is not an error object (an HTML or plain-text page from a proxy) is not a message for people.
  if (typeof res.error !== 'object') res.error = { message: String(res.error) };
  res.error.status ??= res.status;
  return res;
}

export async function fetchSessions() {
  const { data, error } = await withStatus(sb.from('sessions').select('*').order('starts_at', { ascending: true }));
  if (error) throw error;
  return data ?? [];
}

export async function fetchSession(id) {
  if (!UUID_RE.test(String(id ?? ''))) return null; // not an id at all: "not found", not a database error
  const { data, error } = await withStatus(sb.from('sessions').select('*').eq('id', id).maybeSingle());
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
