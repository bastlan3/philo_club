import {
  $, h, config, configured, libraryLoaded, sb, authReady, renderAuth, message, describeError, membersGate, signIn,
  fetchSessions, fetchSession, isUpcoming, hasStarted, sessionMeta, readingList, sessionItem,
  sessionUrl, link, paragraphs, dayDate, toLocalInput, downloadIcs, safeUrl, drafts, debounce, timeOf, siteNotice, withStatus,
} from './core.js';

window.clubStarted = true; // tells fallback.js that the scripts loaded

const discussion = (auth) => import('./discussion.js').then((m) => m.default(auth));
const pages = { home, sessions, session, edit, notes, readings, discussion, members };
const page = document.body.dataset.page;

const auth = await authReady.catch(() => ({ user: null, member: false, checkFailed: true }));
renderAuth(auth);

if (pages[page]) {
  const region = document.querySelector('[aria-busy="true"]');
  if (!configured) {
    if (region) message(region, 'The database is not connected yet (see supabase/README.md).', { error: true });
  } else if (!libraryLoaded) {
    if (region) {
      message(region, 'This part of the page could not be loaded: a script it needs did not download (a network problem or a content blocker). Everything else on the page still works.', { error: true, retry: true });
    }
  } else {
    pages[page](auth).catch((err) => {
      const busy = document.querySelector('[aria-busy="true"]') ?? region;
      if (busy) {
        const heading = busy.querySelector('h1'); // keep the page's heading (the session page's is inside its region)
        message(busy, describeError(err), { error: true, retry: true });
        if (heading) busy.prepend(heading);
      } else siteNotice('page', describeError(err), { error: true, action: ['Reload', () => location.reload()] });
    });
  }
}

/** Ask before leaving a page with unsaved changes. */
function guardUnsaved(isDirty) {
  addEventListener('beforeunload', (e) => { if (isDirty()) { e.preventDefault(); e.returnValue = ''; } });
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
      auth.member && !s.cancelled ? h('a', { class: 'button-secondary', href: link(`/discussion/?id=${encodeURIComponent(s.id)}`) }, 'Record & transcribe') : null,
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

  $('#add-reading').addEventListener('click', () => { addReading({}, true); keepDraft(); });
  form.elements.duration_minutes.value = config.defaultLength;
  form.elements.location.placeholder = config.defaultLocation;

  let current = null;
  if (id) {
    current = await fetchSession(id);
    if (!current) {
      drafts.clear(`edit:${id}`);
      message(status, 'That session no longer exists, or the link is wrong.', { error: true });
      status.append(h('p', null, h('a', { href: link('/sessions/') }, 'See all sessions')));
      return;
    }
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
      if (del.disabled || !confirm(`Delete "${current.title}"? Its notes will be deleted too. This can't be undone.`)) return;
      del.disabled = true;
      let error;
      try { ({ error } = await withStatus(sb.from('sessions').delete().eq('id', id))); } catch (err) { error = err; }
      del.disabled = false;
      if (error) { showError(error, 'Nothing was deleted.'); return; }
      drafts.clear(`edit:${id}`);
      saving = true;
      location.href = link('/sessions/');
    });
  } else {
    $('#cancel-link').href = link('/sessions/');
  }

  status.replaceChildren();
  status.removeAttribute('aria-busy');
  form.hidden = false;

  // ---- unsaved changes survive a failed save, a crash or a closed tab
  const draftKey = `edit:${id || 'new'}`;
  const snapshot = () => ({
    fields: Object.fromEntries(['title', 'starts_at', 'duration_minutes', 'location', 'lead', 'description']
      .map((n) => [n, form.elements[n].value]).concat([['cancelled', form.elements.cancelled.checked]])),
    readings: [...rows.children].map((row) => Object.fromEntries([...row.querySelectorAll('[data-name]')]
      .map((i) => [i.dataset.name, i.type === 'checkbox' ? i.checked : i.value]))),
  });
  const pristine = JSON.stringify(snapshot());
  let dirty = false;
  let saving = false;
  const keepDraft = debounce(() => {
    const now = snapshot();
    dirty = JSON.stringify(now) !== pristine;
    if (dirty) drafts.save(draftKey, now); else drafts.clear(draftKey);
  }, 400);
  form.addEventListener('input', keepDraft);
  form.addEventListener('change', keepDraft);
  rows.addEventListener('click', (e) => { if (e.target.closest('.remove-reading')) keepDraft(); });
  guardUnsaved(() => dirty && !saving);

  const draft = drafts.load(draftKey);
  if (draft?.fields && JSON.stringify({ fields: draft.fields, readings: draft.readings }) !== pristine) {
    for (const [n, v] of Object.entries(draft.fields)) {
      if (n === 'cancelled') form.elements.cancelled.checked = Boolean(v); else if (form.elements[n]) form.elements[n].value = String(v ?? '');
    }
    rows.replaceChildren();
    (Array.isArray(draft.readings) ? draft.readings : []).forEach((r) => addReading(r));
    dirty = true;
    const discard = () => { drafts.clear(draftKey); dirty = false; location.reload(); };
    status.replaceChildren(h('div', { class: 'notice notice-info', role: 'status' },
      h('p', null, `Restored changes you had not saved (from ${timeOf(draft.at)}). Save to keep them, or `,
        h('button', { type: 'button', class: 'link-button', onclick: discard }, 'discard them'), '.')));
  }

  function showError(err, extra = '') {
    status.replaceChildren(h('div', { class: 'notice notice-error', role: 'alert', tabindex: '-1' },
      h('p', null, describeError(err)), extra ? h('p', null, extra) : null));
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
    if (Number.isNaN(new Date(f.starts_at.value).getTime())) { showError('Enter a valid date and start time.'); f.starts_at.focus(); return; }
    const submit = form.querySelector('[type="submit"]');
    if (submit.disabled) return; // already saving (double click / double Enter)
    submit.disabled = true;
    submit.textContent = 'Saving…';
    keepDraft.flush();
    let data, error;
    try {
      const q = id ? sb.from('sessions').update(payload).eq('id', id) : sb.from('sessions').insert(payload);
      ({ data, error } = await withStatus(q.select('id').maybeSingle()));
      if (!error && !data) error = id ? 'That session no longer exists, so it could not be saved.' : 'The session was not saved.';
    } catch (err) { error = err; }
    if (error) {
      submit.disabled = false;
      submit.textContent = 'Save session';
      showError(error, 'Your changes are still in the form (and kept in this browser). Try saving again.');
      return;
    }
    drafts.clear(draftKey);
    saving = true;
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
    withStatus(sb.from('session_notes').select('session_id, summary, updated_at')),
  ]);
  const editing = new Set(); // sessions whose summary has unsaved changes
  guardUnsaved(() => editing.size > 0);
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
      h('p', { class: 'actions' }, editBtn,
        h('a', { href: link(`/discussion/?id=${encodeURIComponent(s.id)}`), 'aria-describedby': headingId }, 'Recording, transcript & AI summary')),
    );

    const openEditor = (restored = null) => {
      const draftKey = `notes:${s.id}`;
      const taId = `ta-${s.id}`;
      const ta = h('textarea', { id: taId, rows: '10', maxlength: '50000', 'aria-describedby': `hint-${s.id}` });
      ta.value = restored?.text ?? note?.summary ?? '';
      const save = h('button', { type: 'submit', class: 'button' }, 'Save');
      const cancel = h('button', { type: 'button', class: 'button-secondary' }, 'Cancel');
      const err = h('div');
      if (restored) {
        err.append(h('p', { class: 'notice notice-info', role: 'status' }, `Restored text you had not saved (from ${timeOf(restored.at)}).`));
        editing.add(s.id);
      }
      const form = h('form', { class: 'note-form' },
        h('label', { for: taId }, `Summary of "${s.title}"`),
        h('p', { class: 'hint', id: `hint-${s.id}` }, 'Plain text. Leave a blank line between paragraphs.'),
        ta, err, h('p', { class: 'actions' }, save, cancel));
      body.replaceWith(form);
      editBtn.parentElement.hidden = true;
      ta.focus();

      const keep = debounce(() => {
        if (ta.value !== (note?.summary ?? '')) { drafts.save(draftKey, { text: ta.value }); editing.add(s.id); } else { drafts.clear(draftKey); editing.delete(s.id); }
      }, 400);
      ta.addEventListener('input', keep);
      const close = () => { form.replaceWith(body); editBtn.parentElement.hidden = false; editBtn.focus(); };

      cancel.addEventListener('click', () => {
        if (ta.value !== (note?.summary ?? '') && !confirm('Discard the changes to this summary?')) return;
        drafts.clear(draftKey);
        editing.delete(s.id);
        close();
      });
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (save.disabled) return;
        save.disabled = true;
        save.textContent = 'Saving…';
        keep.flush();
        let data, error;
        try {
          ({ data, error } = await withStatus(sb.from('session_notes')
            .upsert({ session_id: s.id, summary: ta.value.trim() }, { onConflict: 'session_id' })
            .select('session_id, summary, updated_at').single()));
        } catch (x) { error = x; }
        if (error) {
          save.disabled = false;
          save.textContent = 'Save';
          err.replaceChildren(h('div', { class: 'notice notice-error', role: 'alert' },
            h('p', null, describeError(error)),
            h('p', null, 'Your text is still here and kept in this browser. Try saving again.')));
          return;
        }
        drafts.clear(draftKey);
        editing.delete(s.id);
        byId.set(s.id, data);
        const fresh = article(s);
        el.replaceWith(fresh);
        live.textContent = `Summary of "${s.title}" saved.`;
        fresh.querySelector('.actions button').focus();
      });
    };
    editBtn.addEventListener('click', () => openEditor());
    const pending = drafts.load(`notes:${s.id}`);
    if (pending && typeof pending.text === 'string' && pending.text !== (note?.summary ?? '')) queueMicrotask(() => openEditor(pending));
    return el;
  }

  box.replaceChildren(...done.map(article));
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}

// ------------------------------------------------------------------ readings

async function readings(auth) {
  // The two lists load independently: a problem with one doesn't hide the other.
  const [a, b] = await Promise.allSettled([interest(auth), discussed()]);
  for (const [r, id] of [[a, '#interest'], [b, '#reading-index']]) {
    if (r.status === 'rejected') message($(id), describeError(r.reason), { error: true, retry: true });
  }
}

async function discussed() {
  const box = $('#reading-index');
  const all = (await fetchSessions()).filter((s) => !s.cancelled && s.readings?.length && hasStarted(s)).reverse();
  box.removeAttribute('aria-busy');
  if (!all.length) { box.replaceChildren(h('p', null, 'Nothing yet.')); return; }
  box.replaceChildren(h('ul', { class: 'reading-index' }, all.map((s) => h('li', null,
    readingList(s.readings),
    h('p', { class: 'small' }, 'Discussed ', h('a', { href: sessionUrl(s.id) }, dayDate(s.starts_at))),
  ))));
}

const KINDS = { text: 'Text', article: 'Article or blog post', video: 'Video', podcast: 'Podcast', book: 'Book', paper: 'Paper', other: 'Other' };

async function interest(auth) {
  const box = $('#interest');
  const live = $('#interest-live');
  const { data, error } = await withStatus(sb.from('suggestions')
    .select('id, title, url, kind, note, added_by, created_at').order('created_at', { ascending: false }).limit(300));
  if (error) throw error;
  const list = h('ul', { class: 'interest-list' });
  const empty = h('p', null, 'Nothing yet. Be the first.');

  function item(s) {
    const href = safeUrl(s.url);
    const titleId = `sg-${s.id}`;
    const mine = auth.user && (s.added_by === auth.user.id || auth.admin);
    const remove = mine ? h('button', { type: 'button', class: 'link-button', 'aria-describedby': titleId }, 'Remove') : null;
    const li = h('li', { class: 'interest-item' },
      h('p', { class: 'interest-title', id: titleId },
        href ? h('a', { href, rel: 'noopener noreferrer', target: '_blank' }, s.title) : s.title,
        ' ', h('span', { class: 'interest-kind' }, KINDS[s.kind] ?? 'Other')),
      s.note ? h('p', { class: 'user-text' }, s.note) : null,
      h('p', { class: 'small' }, `Added ${dayDate(s.created_at)}`, remove ? [' · ', remove] : null));
    remove?.addEventListener('click', async () => {
      if (!confirm(`Remove "${s.title}" from the list?`)) return;
      remove.disabled = true;
      try {
        const res = await withStatus(sb.from('suggestions').delete().eq('id', s.id).select('id'));
        if (res.error) throw res.error;
        if (!res.data?.length) throw new Error('It was not removed: you can only remove what you added.');
        li.remove();
        live.textContent = `Removed "${s.title}".`;
        if (!list.children.length) list.replaceWith(empty);
      } catch (err) {
        remove.disabled = false;
        li.append(h('p', { class: 'notice notice-error', role: 'alert' }, describeError(err)));
      }
    });
    return li;
  }

  list.append(...data.map(item));
  box.removeAttribute('aria-busy');
  box.replaceChildren(data.length ? list : empty);

  // The form, for members; everyone else is told how to take part.
  const slot = $('#suggest');
  if (!auth.member) {
    if (auth.user) slot.replaceChildren(h('p', { class: 'small' }, 'Only members can add to the list. ', h('a', { href: link('/notes/') }, 'Request membership')));
    else if (!auth.checkFailed) slot.replaceChildren(h('p', { class: 'small' }, 'Members can add to the list: ', h('button', { type: 'button', class: 'link-button', onclick: signIn }, 'sign in'), ' first.'));
    return;
  }
  const f = {
    title: h('input', { id: 'sg-title', type: 'text', required: true, maxlength: '300', autocomplete: 'off' }),
    url: h('input', { id: 'sg-url', type: 'url', maxlength: '2000', placeholder: 'https://', 'aria-describedby': 'sg-url-hint' }),
    kind: h('select', { id: 'sg-kind' }, Object.entries(KINDS).map(([v, t]) => h('option', { value: v }, t))),
    note: h('textarea', { id: 'sg-note', rows: '2', maxlength: '1000', 'aria-describedby': 'sg-note-hint' }),
  };
  const add = h('button', { type: 'submit', class: 'button' }, 'Add to the list');
  const err = h('div');
  const form = h('form', { class: 'suggest-form' },
    h('div', { class: 'field' }, h('label', { for: 'sg-title' }, 'Title'), f.title),
    h('div', { class: 'field' }, h('label', { for: 'sg-url' }, 'Link (optional)'), h('p', { class: 'hint', id: 'sg-url-hint' }, 'A web address starting with https://'), f.url),
    h('div', { class: 'field' }, h('label', { for: 'sg-kind' }, 'What is it?'), f.kind),
    h('div', { class: 'field' }, h('label', { for: 'sg-note' }, 'Why it is interesting (optional)'), h('p', { class: 'hint', id: 'sg-note-hint' }, 'A line or two is plenty.'), f.note),
    err, h('p', { class: 'actions' }, add));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    err.replaceChildren();
    const url = f.url.value.trim();
    if (url && !safeUrl(url)) { err.append(h('p', { class: 'notice notice-error', role: 'alert' }, 'The link must start with https:// or http://')); f.url.focus(); return; }
    add.disabled = true;
    try {
      const res = await withStatus(sb.from('suggestions').insert({
        title: f.title.value.trim(), url: url || null, kind: f.kind.value, note: f.note.value.trim() || null,
      }).select('id, title, url, kind, note, added_by, created_at').single());
      if (res.error) throw res.error;
      if (!list.isConnected) empty.replaceWith(list);
      list.prepend(item(res.data));
      form.reset();
      live.textContent = `Added "${res.data.title}".`;
    } catch (e2) {
      err.append(h('p', { class: 'notice notice-error', role: 'alert' }, describeError(e2)));
    } finally {
      add.disabled = false;
    }
  });
  const details = h('details', { class: 'suggest' }, h('summary', { class: 'button-secondary' }, 'Add something'), form);
  slot.replaceChildren(details);
}

// ------------------------------------------------------------------ members (admins only)

async function members(auth) {
  const box = $('#requests');
  if (!membersGate(box, auth, 'This page')) return;
  if (!auth.admin) { message(box, 'Only club admins can review membership requests.'); return; }
  const live = $('#members-live');

  const { data, error } = await withStatus(sb.from('membership_requests')
    .select('user_id, email, name, message, status, requested_at, decided_at, decided_by')
    .order('requested_at', { ascending: false }).limit(200));
  if (error) throw error;
  const pending = data.filter((r) => r.status === 'pending');
  const decided = data.filter((r) => r.status !== 'pending')
    .sort((a, b) => String(b.decided_at).localeCompare(String(a.decided_at))).slice(0, 30);

  const when = (t) => new Date(t).toLocaleDateString();
  const who = (r) => (r.name ? `${r.name} (${r.email})` : r.email);

  function item(r) {
    const headingId = `r-${r.user_id}`;
    const status = h('p', { class: 'small' }, `Asked on ${when(r.requested_at)}`);
    const accept = h('button', { type: 'button', class: 'button', 'aria-describedby': headingId }, 'Accept');
    const decline = h('button', { type: 'button', class: 'button-secondary', 'aria-describedby': headingId }, 'Decline');
    const actions = h('p', { class: 'actions' }, accept, decline);
    const el = h('li', { class: 'request' },
      h('h3', { id: headingId }, who(r)),
      status,
      r.message ? h('p', { class: 'user-text' }, r.message) : null,
      actions);
    const decide = async (yes) => {
      if (!yes && !confirm(`Decline ${who(r)}? They won't be able to ask again unless you delete their request in Supabase.`)) return;
      accept.disabled = decline.disabled = true;
      try {
        const res = await withStatus(sb.rpc('decide_membership', { p_user: r.user_id, p_accept: yes }));
        if (res.error) throw res.error;
        const text = res.data === 'missing' ? 'This request no longer exists.'
          : res.data === 'accepted' ? `Accepted: ${r.email} is now a member.` : 'Declined.';
        actions.replaceChildren(h('span', { class: 'notice notice-info', role: 'status' }, text));
        live.textContent = `${who(r)}: ${text}`;
      } catch (err) {
        accept.disabled = decline.disabled = false;
        actions.append(h('span', { class: 'notice notice-error', role: 'alert' }, ' ', describeError(err)));
      }
    };
    accept.addEventListener('click', () => decide(true));
    decline.addEventListener('click', () => decide(false));
    return el;
  }

  box.removeAttribute('aria-busy');
  box.replaceChildren(
    h('h2', null, `Waiting (${pending.length})`),
    pending.length ? h('ul', { class: 'plain-list' }, pending.map(item)) : h('p', null, 'No requests waiting.'),
    ...(decided.length ? [
      h('h2', null, 'Recently decided'),
      h('ul', { class: 'plain-list' }, decided.map((r) => h('li', { class: 'request' },
        h('p', null, `${who(r)}: ${r.status} on ${when(r.decided_at)}${r.decided_by ? ` by ${r.decided_by}` : ''}`)))),
    ] : []),
  );
}
