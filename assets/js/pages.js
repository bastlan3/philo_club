import {
  $, h, config, configured, sb, authReady, renderAuth, signIn, message, describeError,
  fetchSessions, fetchSession, isUpcoming, hasStarted, sessionMeta, readingList, sessionItem,
  sessionUrl, link, paragraphs, dayDate, toLocalInput, downloadIcs, safeUrl,
} from './core.js';

const pages = { home, sessions, session, edit, notes, readings };
const page = document.body.dataset.page;

const auth = await authReady.catch(() => ({ user: null, member: false }));
renderAuth(auth);

if (pages[page]) {
  const region = document.querySelector('[aria-busy="true"]');
  if (!configured) {
    if (region) message(region, 'The database is not connected yet (see supabase/README.md).', { error: true });
  } else {
    pages[page](auth).catch((err) => { if (region) message(region, describeError(err), { error: true }); });
  }
}

/** Block shown to people who must sign in, or who aren't members. */
function membersGate(container, auth, what) {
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

// ------------------------------------------------------------------ home

async function home() {
  const all = await fetchSessions();
  const upcoming = all.filter((s) => isUpcoming(s));
  const next = upcoming.find((s) => !s.cancelled);
  const box = $('#next-session');
  box.removeAttribute('aria-busy');
  if (next) {
    box.replaceChildren(h('div', { class: 'card' },
      h('h3', null, h('a', { href: sessionUrl(next.id) }, next.title)),
      sessionMeta(next),
      next.readings?.length ? [h('h4', null, 'Reading'), readingList(next.readings)] : null,
    ));
  } else {
    box.replaceChildren(h('p', null, 'Nothing scheduled yet.'));
  }
  const later = upcoming.filter((s) => s !== next);
  if (later.length) {
    $('#later').replaceChildren(...later.map(sessionItem));
    $('#later-section').hidden = false;
  }
}

// ------------------------------------------------------------------ sessions list

async function sessions() {
  const all = await fetchSessions();
  const upcoming = all.filter((s) => isUpcoming(s));
  const past = all.filter((s) => !isUpcoming(s)).reverse();
  const box = $('#session-lists');
  box.removeAttribute('aria-busy');

  const parts = [
    h('section', { 'aria-labelledby': 'upcoming-heading' },
      h('h2', { id: 'upcoming-heading' }, 'Upcoming'),
      upcoming.length ? h('ul', { class: 'session-list' }, upcoming.map(sessionItem)) : h('p', null, 'Nothing scheduled yet.')),
  ];
  if (past.length) {
    const years = Map.groupBy(past, (s) => new Date(s.starts_at).getFullYear());
    parts.push(h('section', { 'aria-labelledby': 'past-heading' },
      h('h2', { id: 'past-heading' }, 'Past'),
      [...years].map(([year, list]) => [h('h3', null, String(year)), h('ul', { class: 'session-list' }, list.map(sessionItem))])));
  }
  box.replaceChildren(...parts);
}

// ------------------------------------------------------------------ one session

async function session(auth) {
  const box = $('#session');
  const id = new URLSearchParams(location.search).get('id');
  const s = id ? await fetchSession(id) : null;
  box.removeAttribute('aria-busy');
  if (!s) {
    box.replaceChildren(h('h1', null, 'Session not found'),
      h('p', null, 'It may have been deleted. ', h('a', { href: link('/sessions/') }, 'See all sessions'), '.'));
    return;
  }
  document.title = `${s.title} | ${config.title}`;
  const tag = s.cancelled ? h('strong', { class: 'tag tag-cancelled' }, 'Cancelled')
    : isUpcoming(s) ? h('span', { class: 'tag' }, 'Upcoming')
    : h('span', { class: 'tag tag-past' }, 'Past session');

  box.replaceChildren(
    h('p', { class: 'eyebrow' }, tag),
    h('h1', null, s.title),
    sessionMeta(s),
    s.readings?.length ? h('section', { 'aria-labelledby': 'readings-heading' },
      h('h2', { id: 'readings-heading' }, 'Reading'), readingList(s.readings)) : null,
    s.description ? h('section', { class: 'session-body' }, paragraphs(s.description)) : null,
    h('p', { class: 'actions' },
      isUpcoming(s) && !s.cancelled ? h('button', { type: 'button', class: 'button-secondary', onclick: () => downloadIcs(s) }, 'Add to calendar') : null,
      auth.member ? h('a', { class: 'button-secondary', href: link(`/edit/?id=${encodeURIComponent(s.id)}`) }, 'Edit session') : null,
      auth.member && hasStarted(s) ? h('a', { class: 'button-secondary', href: link(`/notes/#s-${s.id}`) }, 'Session notes') : null,
    ),
    h('p', { class: 'back' }, h('a', { href: link('/sessions/') }, '← All sessions')),
  );
}

// ------------------------------------------------------------------ edit / create

async function edit(auth) {
  const status = $('#edit-status');
  if (!membersGate(status, auth, 'Adding and editing sessions')) return;

  const form = $('#session-form');
  const rows = $('#reading-rows');
  const id = new URLSearchParams(location.search).get('id');
  let rowCount = 0;

  function addReading(r = {}, focus = false) {
    const n = ++rowCount;
    const row = $('#reading-template').content.firstElementChild.cloneNode(true);
    row.querySelector('legend').textContent = `Reading ${rows.children.length + 1}`;
    for (const input of row.querySelectorAll('[data-name]')) {
      const name = input.dataset.name;
      input.id = `r${n}-${name}`;
      row.querySelector(`label[data-for="${name}"]`).htmlFor = input.id;
      if (input.type === 'checkbox') input.checked = Boolean(r[name]);
      else input.value = r[name] ?? '';
    }
    row.querySelector('.remove-reading').addEventListener('click', () => {
      row.remove();
      [...rows.children].forEach((el, i) => { el.querySelector('legend').textContent = `Reading ${i + 1}`; });
      $('#add-reading').focus();
    });
    rows.append(row);
    if (focus) row.querySelector('[data-name="author"]').focus();
  }

  $('#add-reading').addEventListener('click', () => addReading({}, true));
  form.elements.duration_minutes.value = config.defaultLength;
  form.elements.location.placeholder = config.defaultLocation;

  let current = null;
  if (id) {
    current = await fetchSession(id);
    if (!current) { message(status, 'That session no longer exists.', { error: true }); return; }
    $('#edit-heading').textContent = 'Edit session';
    document.title = `Edit: ${current.title} | ${config.title}`;
    const f = form.elements;
    f.title.value = current.title;
    f.starts_at.value = toLocalInput(current.starts_at);
    f.duration_minutes.value = current.duration_minutes;
    f.location.value = current.location ?? '';
    f.lead.value = current.lead ?? '';
    f.description.value = current.description ?? '';
    f.cancelled.checked = current.cancelled;
    (current.readings ?? []).forEach((r) => addReading(r));
    $('#cancel-link').href = sessionUrl(id);
    const del = $('#delete-session');
    del.hidden = false;
    del.addEventListener('click', async () => {
      if (!confirm(`Delete "${current.title}"? Its notes will be deleted too. This can't be undone.`)) return;
      const { error } = await sb.from('sessions').delete().eq('id', id);
      if (error) { showError(error); return; }
      location.href = link('/sessions/');
    });
  } else {
    $('#cancel-link').href = link('/sessions/');
  }

  status.replaceChildren();
  status.removeAttribute('aria-busy');
  form.hidden = false;

  function showError(err) {
    status.replaceChildren(h('p', { class: 'notice notice-error', role: 'alert', tabindex: '-1' }, describeError(err)));
    status.firstChild.focus();
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const f = form.elements;
    const readings = [...rows.children].map((row) => {
      const get = (n) => row.querySelector(`[data-name="${n}"]`);
      const year = parseInt(get('year').value, 10);
      const r = {
        author: get('author').value.trim(),
        title: get('title').value.trim(),
        year: Number.isFinite(year) ? year : undefined,
        url: safeUrl(get('url').value) ?? undefined,
        note: get('note').value.trim() || undefined,
        optional: get('optional').checked || undefined,
      };
      return Object.fromEntries(Object.entries(r).filter(([, v]) => v !== undefined && v !== ''));
    }).filter((r) => r.title);

    const payload = {
      title: f.title.value.trim(),
      starts_at: new Date(f.starts_at.value).toISOString(),
      duration_minutes: parseInt(f.duration_minutes.value, 10) || config.defaultLength,
      location: f.location.value.trim() || null,
      lead: f.lead.value.trim() || null,
      description: f.description.value.trim() || null,
      cancelled: f.cancelled.checked,
      readings,
    };
    const submit = form.querySelector('[type="submit"]');
    submit.disabled = true;
    submit.textContent = 'Saving…';
    const q = id ? sb.from('sessions').update(payload).eq('id', id) : sb.from('sessions').insert(payload);
    const { data, error } = await q.select('id').single();
    if (error) {
      submit.disabled = false;
      submit.textContent = 'Save session';
      showError(error);
      return;
    }
    location.href = sessionUrl(data.id);
  });
}

// ------------------------------------------------------------------ notes (members only)

async function notes(auth) {
  const box = $('#notes');
  if (!membersGate(box, auth, 'This page')) return;
  const live = $('#notes-live');

  const [all, notesRes] = await Promise.all([
    fetchSessions(),
    sb.from('session_notes').select('session_id, summary, updated_at'),
  ]);
  if (notesRes.error) throw notesRes.error;
  const byId = new Map(notesRes.data.map((n) => [n.session_id, n]));
  const done = all.filter((s) => hasStarted(s) && !s.cancelled).reverse();

  box.removeAttribute('aria-busy');
  if (!done.length) { box.replaceChildren(h('p', null, 'No sessions have taken place yet.')); return; }

  function article(s) {
    const note = byId.get(s.id);
    const headingId = `h-${s.id}`;
    const body = h('div', { class: 'note-body' },
      note?.summary ? paragraphs(note.summary) : h('p', { class: 'small' }, 'No summary yet.'));
    const editBtn = h('button', { type: 'button', class: 'button-secondary', 'aria-describedby': headingId }, note?.summary ? 'Edit summary' : 'Write summary');
    const el = h('article', { class: 'note', id: `s-${s.id}`, 'aria-labelledby': headingId },
      h('h2', { id: headingId }, h('a', { href: sessionUrl(s.id) }, s.title)),
      h('p', { class: 'small' }, dayDate(s.starts_at), s.lead ? ` · led by ${s.lead}` : ''),
      body,
      h('p', { class: 'actions' }, editBtn),
    );

    editBtn.addEventListener('click', () => {
      const taId = `ta-${s.id}`;
      const ta = h('textarea', { id: taId, rows: '10', maxlength: '50000', 'aria-describedby': `hint-${s.id}` });
      ta.value = note?.summary ?? '';
      const save = h('button', { type: 'submit', class: 'button' }, 'Save');
      const cancel = h('button', { type: 'button', class: 'button-secondary' }, 'Cancel');
      const err = h('div');
      const form = h('form', { class: 'note-form' },
        h('label', { for: taId }, `Summary of "${s.title}"`),
        h('p', { class: 'hint', id: `hint-${s.id}` }, 'Plain text. Leave a blank line between paragraphs.'),
        ta, err, h('p', { class: 'actions' }, save, cancel));
      body.replaceWith(form);
      editBtn.parentElement.hidden = true;
      ta.focus();

      cancel.addEventListener('click', () => { form.replaceWith(body); editBtn.parentElement.hidden = false; editBtn.focus(); });
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        save.disabled = true;
        const { data, error } = await sb.from('session_notes')
          .upsert({ session_id: s.id, summary: ta.value.trim() }, { onConflict: 'session_id' })
          .select('session_id, summary, updated_at').single();
        if (error) {
          save.disabled = false;
          err.replaceChildren(h('p', { class: 'notice notice-error', role: 'alert' }, describeError(error)));
          return;
        }
        byId.set(s.id, data);
        const fresh = article(s);
        el.replaceWith(fresh);
        live.textContent = `Summary of "${s.title}" saved.`;
        fresh.querySelector('.actions button').focus();
      });
    });
    return el;
  }

  box.replaceChildren(...done.map(article));
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}

// ------------------------------------------------------------------ readings

async function readings() {
  const all = (await fetchSessions()).filter((s) => !s.cancelled && s.readings?.length).reverse();
  const box = $('#reading-index');
  box.removeAttribute('aria-busy');
  if (!all.length) { box.replaceChildren(h('p', null, 'No readings yet.')); return; }
  box.replaceChildren(h('ul', { class: 'reading-index' }, all.map((s) => h('li', null,
    readingList(s.readings),
    h('p', { class: 'small' }, isUpcoming(s) ? 'For ' : 'Discussed ', h('a', { href: sessionUrl(s.id) }, dayDate(s.starts_at))),
  ))));
}
