// Members-only discussion page: record → transcribe → AI summary → session summary.
// "Stop and save" runs all of it (see "one-page flow"); each step can also be done by hand.
//
// Nothing the member made should be lost when something fails:
//  - transcript edits are kept in localStorage until saved (restored on reload);
//  - recordings are written to IndexedDB in 10-second chunks while recording, so
//    a crash, a reload or a failed upload can be recovered on the next visit;
//  - every request has a time limit (core.js) and every failure says what to do.

import {
  $, h, sb, config, message, describeError, membersGate, callFunction, download,
  fetchSession, sessionUrl, dayDate, link, paragraphs, drafts, debounce, timeOf, withStatus,
} from './core.js';
import { normalizeSummary, argumentTree, toMarkdown, toCanvas, fileBase, RELATIONS } from './summary-format.js';

const MAX_BYTES = 50 * 1024 * 1024;
const MAX_TRANSCRIPT = 1_000_000;
const MAX_NOTES = 50_000;
const EXT = {
  'audio/webm': 'webm', 'audio/ogg': 'ogg', 'audio/mp4': 'm4a', 'audio/x-m4a': 'm4a', 'audio/m4a': 'm4a',
  'audio/mpeg': 'mp3', 'audio/aac': 'aac', 'audio/wav': 'wav', 'audio/x-wav': 'wav', 'audio/flac': 'flac',
};
const BY_EXT = { webm: 'audio/webm', ogg: 'audio/ogg', m4a: 'audio/mp4', mp3: 'audio/mpeg', aac: 'audio/aac', wav: 'audio/wav', flac: 'audio/flac' };
const LABEL_RE = /^(?:\[\d{1,2}:\d{2}(?::\d{2})?\]\s*)?(Speaker [A-Z])(?=:)/gm;
const POLL_MS = 6000;
const MAX_POLL_ERRORS = 3;

const baseType = (t) => String(t || '').split(';')[0].trim().toLowerCase();
const mb = (bytes) => (bytes / 1048576).toFixed(1);
const pad = (n) => String(n).padStart(2, '0');
const clock = (ms) => { const s = Math.floor(ms / 1000); return `${pad(Math.floor(s / 3600))}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}`; };
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const num = (n) => n.toLocaleString(document.documentElement.lang || 'en');

/** Show an error (string or Error) in a region, with an optional extra line and action button. */
function showError(where, err, extra = '', action = null) {
  const text = typeof err === 'string' ? err : describeError(err);
  $(where).replaceChildren(h('div', { class: 'notice notice-error', role: 'alert' },
    h('p', null, text),
    extra ? h('p', null, extra) : null,
    action ? h('p', null, h('button', { type: 'button', class: 'link-button', onclick: action[1] }, action[0])) : null));
}
function showInfo(where, ...content) {
  $(where).replaceChildren(h('div', { class: 'notice notice-info', role: 'status' }, h('p', null, ...content)));
}
const clearError = (where) => $(where).replaceChildren();

/** Run fn with the button disabled, so a double click can't run it twice. */
async function busy(btn, fn) {
  if (btn.disabled) return undefined;
  btn.disabled = true;
  try { return await fn(); } finally {
    btn.disabled = false;
    if (document.activeElement === document.body) btn.focus(); // a disabled button drops focus
  }
}

export default async function discussion(auth) {
  const gate = $('#discussion');
  if (!membersGate(gate, auth, 'Recording and transcripts')) return;
  const id = new URLSearchParams(location.search).get('id');
  const session = id ? await fetchSession(id) : null;
  if (!session) {
    message(gate, id ? 'Session not found. The link may be wrong, or the session was deleted.' : 'No session was chosen.', { error: true });
    gate.append(h('p', null, h('a', { href: link('/notes/') }, 'Go to the session notes')));
    return;
  }

  const { data: note, error } = await withStatus(sb.from('session_notes')
    .select('summary, transcript, ai_summary, ai_summary_model, ai_summary_at')
    .eq('session_id', session.id).maybeSingle());
  if (error) throw error;

  document.title = `${session.title}: discussion | ${config.title}`;
  $('#d-title').textContent = session.title;
  $('#d-meta').textContent = `${dayDate(session.starts_at)}${session.lead ? ` · led by ${session.lead}` : ''}`;
  $('#d-session-link').href = sessionUrl(session.id);
  gate.removeAttribute('aria-busy');
  gate.hidden = true;
  $('#d-content').hidden = false;

  const state = {
    session,
    note: { summary: '', transcript: '', ai_summary: null, ...(note ?? {}) },
    dirty: false,
    saving: false,
    jobs: [],
    pollTimer: null,
    pollFailed: false,
    pollErrors: 0,
    polling: false,
    flowing: false,
    addedText: '', // the AI summary as it stands in the session summary, so a newer one can take its place
  };
  $('#d-notes-link').href = link(`/notes/#s-${session.id}`);
  renderNotes(state);
  setupTranscript(state);
  setupRecorder(state);
  setupSummary(state);
  addEventListener('online', () => {
    if (state.pollFailed) { state.pollFailed = false; state.pollErrors = 0; poll(state); }
  });
  await refreshJobs(state);
}

// ======================================================================= transcript

function setupTranscript(state) {
  const ta = $('#transcript');
  const status = $('#tr-status');
  const draftKey = `transcript:${state.session.id}`;
  ta.value = state.note.transcript ?? '';

  // Edits not saved last time (failed save, closed tab, crash) come back.
  const draft = drafts.load(draftKey);
  if (draft && typeof draft.text === 'string' && draft.text !== ta.value) {
    ta.value = draft.text;
    // Save merges anything transcribed since against the text the edits started from.
    if (typeof draft.base === 'string') state.note.transcript = draft.base;
    state.dirty = true;
    status.textContent = 'Unsaved changes.';
    showInfo('#tr-error', `Restored transcript edits you had not saved (from ${timeOf(draft.at)}). Save to keep them, or `,
      h('button', { type: 'button', class: 'link-button', onclick: () => { drafts.clear(draftKey); state.dirty = false; location.reload(); } }, 'discard them'), '.');
  }

  state.keepDraft = debounce(() => {
    if (state.dirty) drafts.save(draftKey, { text: ta.value, base: state.note.transcript });
  }, 800);
  state.draftKey = draftKey;
  const speakers = debounce(() => renderSpeakerFields(state), 300);

  ta.addEventListener('input', () => {
    state.dirty = true;
    status.textContent = 'Unsaved changes.';
    speakers();
    state.keepDraft();
  });
  $('#transcript-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    await saveTranscript(state);
  });
  $('#apply-names').addEventListener('click', () => {
    let text = ta.value;
    let changed = 0;
    for (const input of $('#speaker-fields').querySelectorAll('input')) {
      const name = input.value.replace(/[\r\n:[\]]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40);
      if (!name) continue;
      const re = new RegExp(`^((?:\\[\\d{1,2}:\\d{2}(?::\\d{2})?\\]\\s*)?)${escapeRe(input.dataset.label)}(?=:)`, 'gm');
      text = text.replace(re, `$1${name}`);
      changed++;
    }
    if (!changed) { status.textContent = 'Type at least one name first.'; return; }
    ta.value = text;
    state.dirty = true;
    state.keepDraft();
    renderSpeakerFields(state);
    status.textContent = 'Names applied. Save the transcript to keep them.';
    $('#tr-save').focus();
  });
  addEventListener('beforeunload', (e) => { if (state.dirty) { state.keepDraft.flush(); e.preventDefault(); e.returnValue = ''; } });
  addEventListener('pagehide', () => { if (state.dirty) state.keepDraft.flush(); });
  renderSpeakerFields(state);
}

function renderSpeakerFields(state) {
  const labels = [...new Set([...$('#transcript').value.matchAll(LABEL_RE)].map((m) => m[1]))].sort();
  const box = $('#speaker-fields');
  const previous = Object.fromEntries([...box.querySelectorAll('input')].map((i) => [i.dataset.label, i.value]));
  $('#speaker-names').hidden = labels.length === 0;
  box.replaceChildren(...labels.map((label) => {
    const fid = `spk-${label.slice(-1)}`;
    const input = h('input', { id: fid, 'data-label': label, maxlength: '40', autocomplete: 'off' });
    input.value = previous[label] ?? '';
    return h('div', { class: 'field' }, h('label', { for: fid }, label), input);
  }));
}

const tooLong = (text) => `The transcript is ${num(text.length)} characters long; the limit is ${num(MAX_TRANSCRIPT)}. Remove ${num(text.length - MAX_TRANSCRIPT)} characters (for example an old recording you no longer need), then save.`;

/** Save; if a transcription was appended on the server meanwhile, keep it. */
async function saveTranscript(state) {
  const ta = $('#transcript');
  const status = $('#tr-status');
  const btn = $('#tr-save');
  if (state.saving) return false;
  clearError('#tr-error');
  if (ta.value.length > MAX_TRANSCRIPT) { showError('#tr-error', tooLong(ta.value)); return false; }
  state.saving = true;
  btn.disabled = true;
  status.textContent = 'Saving…';
  state.keepDraft.flush();
  const keptNote = 'Your edits are still in the box above, and kept in this browser. Try saving again.';
  try {
    let text = ta.value;
    const { data: current, error: readErr } = await withStatus(sb.from('session_notes')
      .select('transcript').eq('session_id', state.session.id).maybeSingle());
    if (readErr) { status.textContent = 'Not saved.'; showError('#tr-error', readErr, keptNote); return false; }
    const server = current?.transcript ?? '';
    const base = state.note.transcript ?? '';
    let merged = false;
    if (server !== base) {
      if (server.startsWith(base)) {
        text = `${text.trimEnd()}${server.slice(base.length)}`; // keep the newly transcribed part
        merged = true;
      } else if (!confirm('The transcript was changed elsewhere since you opened this page. Overwrite it with your version?')) {
        status.textContent = 'Not saved.';
        return false;
      }
    }
    if (text.length > MAX_TRANSCRIPT) { status.textContent = 'Not saved.'; showError('#tr-error', tooLong(text)); return false; }
    const { error } = await withStatus(sb.from('session_notes')
      .upsert({ session_id: state.session.id, transcript: text }, { onConflict: 'session_id' }));
    if (error) { status.textContent = 'Not saved.'; showError('#tr-error', error, keptNote); return false; }
    ta.value = text;
    state.note.transcript = text;
    state.dirty = false;
    drafts.clear(state.draftKey);
    renderSpeakerFields(state);
    status.textContent = merged ? 'Transcript saved, including a newly transcribed recording.' : 'Transcript saved.';
    return true;
  } catch (err) {
    status.textContent = 'Not saved.';
    showError('#tr-error', err, keptNote);
    return false;
  } finally {
    state.saving = false;
    btn.disabled = false;
  }
}

async function reloadTranscript(state) {
  let data;
  try {
    ({ data } = await sb.from('session_notes').select('transcript').eq('session_id', state.session.id).maybeSingle());
  } catch { return; } // the next poll or a reload picks it up
  if (!data) return;
  const server = data.transcript ?? '';
  if (server === state.note.transcript) return;
  if (state.dirty) {
    $('#tr-status').textContent = 'A new recording was transcribed. It will be added when you save.';
    return; // saveTranscript() merges the appended part
  }
  state.note.transcript = server;
  $('#transcript').value = server;
  renderSpeakerFields(state);
  $('#tr-status').textContent = 'The transcript was updated with the new recording.';
}

// ======================================================================= recording backup (IndexedDB)

/**
 * Recording chunks, keyed "<session id>|<start time>|<sequence>". Every call
 * fails soft: without IndexedDB (some private modes) recording still works,
 * just without crash recovery.
 */
const backup = (() => {
  let opened = null;
  const open = () => (opened ??= new Promise((resolve, reject) => {
    if (!window.indexedDB) { reject(new Error('IndexedDB unavailable')); return; }
    const req = indexedDB.open('philo-club', 1);
    req.onupgradeneeded = () => req.result.createObjectStore('chunks');
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
    req.onblocked = () => reject(new Error('IndexedDB blocked'));
  }));
  const run = async (mode, fn) => {
    const db = await open();
    return new Promise((resolve, reject) => {
      const tx = db.transaction('chunks', mode);
      const req = fn(tx.objectStore('chunks'));
      tx.oncomplete = () => resolve(req?.result);
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error);
    });
  };
  const range = (sid) => IDBKeyRange.bound(`${sid}|`, `${sid}|￿`);
  return {
    add: (sid, started, seq, type, blob) =>
      run('readwrite', (st) => st.put({ started, type, blob }, `${sid}|${started}|${String(seq).padStart(6, '0')}`)).then(() => true, () => false),
    /** The latest recording kept for this session, or null. */
    async load(sid) {
      try {
        const all = await run('readonly', (st) => st.getAll(range(sid)));
        if (!all?.length) return null;
        const started = Math.max(...all.map((c) => c.started));
        const parts = all.filter((c) => c.started === started); // keys sort by sequence
        return { started, type: parts[0].type, blob: new Blob(parts.map((c) => c.blob), { type: parts[0].type }) };
      } catch { return null; }
    },
    clear: (sid) => run('readwrite', (st) => st.delete(range(sid))).catch(() => {}),
  };
})();

// ======================================================================= recording

function micError(err) {
  switch (err?.name) {
    case 'NotAllowedError':
    case 'SecurityError':
      return 'Microphone access was refused. Allow it in your browser’s site settings (the icon next to the address), then try again. You can also record on another device and upload the file below.';
    case 'NotFoundError':
    case 'OverconstrainedError':
      return 'No microphone was found. Connect one, then try again, or upload a recording below.';
    case 'NotReadableError':
    case 'AbortError':
      return 'The microphone could not be started: another app may be using it. Close that app, then try again.';
    default:
      return `Could not open the microphone: ${err?.message ?? err}`;
  }
}

function setupRecorder(state) {
  const sid = state.session.id;
  const say = (t) => { $('#rec-status').textContent = t; };
  const supported = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
  if (!supported) { $('#rec-unsupported').hidden = false; $('#rec-controls').hidden = true; }

  let rec = null;
  let stream = null;
  let chunks = [];
  let seq = 0;
  let started = 0;
  let elapsed = 0;
  let lastStart = 0;
  let tick = null;
  let wake = null;
  let blob = null;
  let url = null;
  let starting = false;
  let saveOnStop = false;
  const timeEl = $('#rec-time');
  const running = () => rec && rec.state !== 'inactive';
  const now = () => elapsed + (rec?.state === 'recording' ? Date.now() - lastStart : 0);
  const guard = (e) => { e.preventDefault(); e.returnValue = ''; };
  const holdWake = async () => {
    try { wake = await navigator.wakeLock.request('screen'); return true; } catch { wake = null; return false; }
  };
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && rec?.state === 'recording') holdWake(); });

  const setRecordingUi = (on) => {
    $('#rec-start').hidden = on;
    $('#rec-pause').hidden = !on;
    $('#rec-stop').hidden = !on;
    $('#rec-halt').hidden = !on;
    timeEl.hidden = !on;
    $('#consent').disabled = on;
    $('#speakers').disabled = on;
    $('#upload-go').disabled = on;
  };

  const showRecording = (b, filenameType) => {
    blob = b;
    if (url) URL.revokeObjectURL(url);
    url = URL.createObjectURL(blob);
    $('#rec-audio').src = url;
    const dl = $('#rec-download');
    dl.href = url;
    dl.download = `${fileBase(state.session)}.${EXT[filenameType] ?? 'webm'}`;
    $('#rec-result').hidden = false;
    addEventListener('beforeunload', guard);
  };

  const clearRecording = () => {
    if (url) URL.revokeObjectURL(url);
    url = null;
    blob = null;
    $('#rec-audio').removeAttribute('src');
    $('#rec-result').hidden = true;
    removeEventListener('beforeunload', guard);
    backup.clear(sid);
  };

  // A recording that never got transcribed (failed upload, crash, closed tab) comes back.
  backup.load(sid).then((kept) => {
    if (!kept || kept.blob.size < 1024 || blob || running()) return;
    showRecording(kept.blob, baseType(kept.type));
    say(`Recovered a recording from ${timeOf(new Date(kept.started).toISOString())} (${mb(kept.blob.size)} MB) that was not transcribed. Transcribe it, download a copy, or discard it.`);
  });

  $('#rec-start').addEventListener('click', async () => {
    if (starting || running()) return;
    clearError('#rec-error');
    if (!$('#consent').checked) {
      showError('#rec-error', 'Tick the box to confirm everyone present agreed to be recorded.');
      $('#consent').focus();
      return;
    }
    if (blob && !confirm('Start a new recording? The current one has not been transcribed and will be discarded.')) return;
    starting = true;
    try {
      clearRecording();
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          audio: { channelCount: 1, echoCancellation: false, noiseSuppression: true, autoGainControl: true },
        });
      } catch (err) {
        showError('#rec-error', micError(err));
        return;
      }
      const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm']
        .find((t) => MediaRecorder.isTypeSupported?.(t));
      try {
        try {
          rec = new MediaRecorder(stream, { ...(mimeType ? { mimeType } : {}), audioBitsPerSecond: 32000 });
        } catch {
          rec = new MediaRecorder(stream); // the browser's own defaults
        }
        chunks = [];
        seq = 0;
        elapsed = 0;
        started = Date.now();
        rec.ondataavailable = (e) => {
          if (!e.data?.size) return;
          chunks.push(e.data);
          backup.add(sid, started, seq++, baseType(rec.mimeType) || 'audio/webm', e.data);
        };
        rec.onstop = finish;
        rec.onerror = (e) => {
          showError('#rec-error', `Recording error: ${e.error?.message ?? 'unknown'}. What was recorded so far is kept below.`);
          if (running()) rec.stop();
        };
        rec.start(10_000); // a chunk every 10 s, so little is lost if the tab crashes
      } catch (err) {
        stream.getTracks().forEach((t) => t.stop());
        rec = null;
        showError('#rec-error', `This browser could not start recording (${err?.message ?? err}). Record on another device and upload the file below.`);
        return;
      }
      // The microphone disappearing (unplugged, taken by another app) ends the recording cleanly.
      stream.getAudioTracks().forEach((t) => t.addEventListener('ended', () => {
        if (!running()) return;
        showError('#rec-error', 'The microphone stopped (unplugged, or taken by another app). What was recorded so far is kept below.');
        if (rec.state === 'recording') elapsed += Date.now() - lastStart;
        rec.stop();
      }));
      lastStart = Date.now();
      addEventListener('beforeunload', guard);
      const awake = 'wakeLock' in navigator && await holdWake();
      timeEl.textContent = clock(0);
      tick = setInterval(() => { timeEl.textContent = clock(now()); }, 1000);
      setRecordingUi(true);
      say(awake ? 'Recording.' : 'Recording. This browser can’t keep the screen on by itself: stop the device from going to sleep, or the recording may stop.');
      $('#rec-stop').focus();
    } finally {
      starting = false;
    }
  });

  $('#rec-pause').addEventListener('click', () => {
    if (rec?.state === 'recording') {
      rec.pause();
      elapsed += Date.now() - lastStart;
      $('#rec-pause').textContent = 'Resume';
      say(`Paused at ${clock(elapsed)}.`);
    } else if (rec?.state === 'paused') {
      rec.resume();
      lastStart = Date.now();
      $('#rec-pause').textContent = 'Pause';
      say('Recording resumed.');
    }
  });

  const stop = (save) => {
    if (!running()) return;
    saveOnStop = save;
    if (rec.state === 'recording') elapsed += Date.now() - lastStart;
    rec.stop();
  };
  $('#rec-stop').addEventListener('click', () => stop(true));
  $('#rec-halt').addEventListener('click', () => stop(false));

  function finish() {
    const save = saveOnStop;
    saveOnStop = false;
    clearInterval(tick);
    stream?.getTracks().forEach((t) => t.stop());
    wake?.release?.().catch(() => {});
    setRecordingUi(false);
    $('#rec-pause').textContent = 'Pause';
    const type = baseType(rec.mimeType) || 'audio/webm';
    const done = new Blob(chunks, { type });
    chunks = [];
    if (done.size === 0) {
      showError('#rec-error', 'Nothing was recorded. Check the microphone, then try again.');
      removeEventListener('beforeunload', guard);
      $('#rec-start').focus();
      return;
    }
    showRecording(done, type);
    say(`Recording stopped after ${clock(elapsed)} (${mb(done.size)} MB). Save it, download a copy, or discard it.`);
    if (done.size > MAX_BYTES) showError('#rec-error', `This recording is ${mb(done.size)} MB, over the 50 MB upload limit. Download it and split it, or upload a compressed copy.`);
    $('#rec-transcribe').focus();
    if (save && done.size <= MAX_BYTES) $('#rec-transcribe').click();
  }

  $('#rec-discard').addEventListener('click', () => {
    if (!confirm('Discard this recording? It has not been transcribed.')) return;
    clearRecording();
    say('Recording discarded.');
    $('#rec-start').focus();
  });

  $('#rec-transcribe').addEventListener('click', () => busy($('#rec-transcribe'), async () => {
    if (!blob) return;
    const ok = await uploadAndTranscribe(state, blob, say);
    if (ok) { clearRecording(); $('#rec-start').focus(); }
  }));

  $('#upload-go').addEventListener('click', () => busy($('#upload-go'), async () => {
    const file = $('#upload-file').files?.[0];
    if (!file) { showError('#rec-error', 'Choose an audio file first.'); $('#upload-file').focus(); return; }
    if (!$('#consent').checked) {
      showError('#rec-error', 'Tick the box to confirm everyone in the recording agreed to it.');
      $('#consent').focus();
      return;
    }
    const ok = await uploadAndTranscribe(state, file, say);
    if (ok) $('#upload-file').value = '';
  }));
}

/** Storage error → what to do about it. */
function uploadError(err) {
  const status = Number(err?.status ?? err?.statusCode ?? 0);
  const msg = String(err?.message ?? '');
  if (status === 413 || /maximum allowed size|too large|payload/i.test(msg)) return 'Storage refused the file: it is larger than the 50 MB limit.';
  if (status === 415 || /mime|content.?type/i.test(msg)) return 'Storage refused this kind of file. Use WebM, Ogg, M4A, MP3, WAV or FLAC.';
  return describeError(err);
}

async function uploadAndTranscribe(state, file, say) {
  clearError('#rec-error');
  let type = baseType(file.type);
  if (!EXT[type]) type = BY_EXT[String(file.name ?? '').split('.').pop().toLowerCase()] ?? type;
  const ext = EXT[type];
  if (!ext) { showError('#rec-error', 'Unsupported audio format. Use WebM, Ogg, M4A, MP3, WAV or FLAC.'); return false; }
  if (file.size > MAX_BYTES) { showError('#rec-error', `The file is ${mb(file.size)} MB; the limit is 50 MB.`); return false; }
  if (file.size < 1024) { showError('#rec-error', 'The recording is empty.'); return false; }
  const isRecording = !(file instanceof File);
  const keep = isRecording
    ? 'The recording is safe: it is still on this page (and saved in this browser). Try again, or download a copy.'
    : 'Your file was not changed. Try again when the problem is fixed.';

  const path = `${state.session.id}/${Date.now()}.${ext}`;
  say(`Uploading ${mb(file.size)} MB…`);
  // supabase-js sends a Blob as multipart, where Storage reads the part's own type, so re-wrap
  // the file to make sure the bucket's MIME allow-list sees the normalised type.
  const body = new Blob([file], { type });
  let upErr;
  try {
    ({ error: upErr } = await sb.storage.from('recordings').upload(path, body, { contentType: type, upsert: false }));
  } catch (err) { upErr = err; }
  if (upErr) { say('Upload failed.'); showError('#rec-error', uploadError(upErr), keep); return false; }
  say('Starting transcription…');
  try {
    const out = await callFunction('transcribe', { action: 'start', session_id: state.session.id, audio_path: path, max_speakers: Number($('#speakers').value) });
    drafts.save(flowKey(state), { job: out?.job?.id });
    clearError('#flow-error');
  } catch (err) {
    try { await sb.storage.from('recordings').remove([path]); } catch { /* the file stays; harmless */ }
    say('Transcription did not start.');
    showError('#rec-error', err, keep);
    return false;
  }
  say('Transcribing. A long recording takes a few minutes; you can leave this page and come back.');
  state.pollFailed = false;
  state.pollErrors = 0;
  await refreshJobs(state);
  return true;
}

// ======================================================================= jobs

const JOB_TEXT = {
  submitted: 'Uploaded, waiting…',
  processing: 'Transcribing…',
  completed: 'Added to the transcript.',
  error: 'Failed',
};
const isPending = (j) => j.status === 'submitted' || j.status === 'processing';

async function refreshJobs(state) {
  let data, error;
  try {
    ({ data, error } = await withStatus(sb.from('transcription_jobs').select('*')
      .eq('session_id', state.session.id).order('created_at', { ascending: false }).limit(10)));
  } catch (err) { error = err; }
  if (error) {
    showError('#rec-error', error, 'The list of transcriptions could not be loaded.', ['Try again', () => refreshJobs(state)]);
    return;
  }
  state.jobs = data ?? [];
  const list = $('#jobs');
  $('#jobs-heading').hidden = state.jobs.length === 0;
  list.replaceChildren(...state.jobs.map((job) => {
    const when = new Date(job.created_at).toLocaleString(document.documentElement.lang || 'en', { dateStyle: 'medium', timeStyle: 'short' });
    const button = (label, fn, extra = {}) => {
      const b = h('button', { type: 'button', class: 'link-button', ...extra }, label);
      b.addEventListener('click', () => busy(b, fn));
      return b;
    };
    return h('li', { class: `job job-${job.status}` },
      h('span', null, `Recording from ${when}: `, h('strong', null, JOB_TEXT[job.status] ?? job.status), job.error ? ` ${job.error}` : ''),
      isPending(job) && state.pollFailed ? button('Check again', () => { state.pollFailed = false; state.pollErrors = 0; return poll(state); }) : null,
      job.status === 'error' ? button('Try again', () => retry(state, job)) : null,
      job.status === 'completed' || job.status === 'error'
        ? button('Remove', () => removeJob(state, job), { 'aria-label': `Remove the entry for the recording from ${when}` })
        : null,
    );
  }));
  if (state.jobs.some(isPending) && !state.pollTimer && !state.pollFailed) {
    state.pollTimer = setTimeout(() => poll(state), POLL_MS * 2 ** state.pollErrors);
  }
  continueFlow(state); // not awaited: the summary takes a minute or two
}

async function poll(state) {
  clearTimeout(state.pollTimer);
  state.pollTimer = null;
  if (state.polling) return;
  state.polling = true;
  let completed = false;
  let failure = null;
  try {
    for (const job of state.jobs.filter(isPending)) {
      try {
        const out = await callFunction('transcribe', { action: 'status', job_id: job.id });
        if (out?.job?.status === 'completed') completed = true;
        if (out?.job?.status === 'error') $('#rec-status').textContent = 'A transcription failed; see below.';
      } catch (err) {
        failure = err;
      }
    }
  } finally {
    state.polling = false;
  }
  if (failure) {
    state.pollErrors++;
    if (state.pollErrors >= MAX_POLL_ERRORS || !navigator.onLine) {
      state.pollFailed = true;
      showError('#rec-error', failure, 'The transcription carries on without this page. Use "Check again" below, or come back later.');
    } else {
      $('#rec-status').textContent = 'Could not check on the transcription; trying again shortly.';
    }
  } else if (state.pollErrors) {
    state.pollErrors = 0;
    clearError('#rec-error');
  }
  if (completed) {
    $('#rec-status').textContent = 'Transcription finished.';
    await reloadTranscript(state);
  }
  await refreshJobs(state);
}

async function retry(state, job) {
  clearError('#rec-error');
  try {
    const out = await callFunction('transcribe', { action: 'start', session_id: job.session_id, audio_path: job.audio_path, max_speakers: job.max_speakers });
    drafts.save(flowKey(state), { job: out?.job?.id });
    await sb.from('transcription_jobs').delete().eq('id', job.id);
    state.pollFailed = false;
    state.pollErrors = 0;
    $('#rec-status').textContent = 'Transcription restarted.';
  } catch (err) {
    showError('#rec-error', err);
  }
  await refreshJobs(state);
}

async function removeJob(state, job) {
  if (job.status === 'error' && !confirm('Remove this failed transcription? Its audio will be deleted.')) return;
  let error;
  try {
    if (job.status === 'error') await sb.storage.from('recordings').remove([job.audio_path]);
    ({ error } = await withStatus(sb.from('transcription_jobs').delete().eq('id', job.id)));
  } catch (err) { error = err; }
  if (error) showError('#rec-error', error, 'The entry was not removed.');
  else $('#rec-status').textContent = 'Entry removed.';
  await refreshJobs(state);
}

// ======================================================================= one-page flow

const FLOW = ['Recording saved', 'Transcribed', 'Summarized', 'Added to the session summary'];
const flowKey = (state) => `flow:${state.session.id}`;

/** Show the steps, `at` being the one under way (or failed); FLOW.length = all done. */
function showFlow(at, failed = false) {
  const el = $('#flow');
  el.hidden = false;
  el.replaceChildren(...FLOW.map((text, i) => {
    const now = i < at ? 'done' : i > at ? 'waiting' : failed ? 'failed' : 'active';
    const word = { done: 'done', active: 'in progress…', failed: 'failed', waiting: '' }[now];
    return h('li', { class: `flow-${now}`, 'aria-current': now === 'active' ? 'step' : null }, text, word ? h('span', { class: 'small' }, ` ${word}`) : null);
  }));
}

/**
 * Carry a recording saved in this browser through to the session summary. Which
 * recording is remembered in localStorage, so leaving the page only pauses it,
 * and another member who has the page open doesn't add the same summary twice.
 */
async function continueFlow(state) {
  const flow = drafts.load(flowKey(state));
  if (!flow || state.flowing) return;
  const job = state.jobs.find((j) => j.id === flow.job);
  if (!job) { drafts.clear(flowKey(state)); return; }
  if (isPending(job)) { showFlow(1); return; }
  if (job.status === 'error') { showFlow(1, true); return; } // "Try again" in the list restarts it
  state.flowing = true;
  try {
    clearError('#flow-error');
    showFlow(2);
    if (!(await generateSummary(state))) {
      showFlow(2, true);
      showInfo('#flow-error', 'The transcript is saved, but it could not be summarized: ', $('#ai-error').textContent || 'the transcript has to be saved first.', ' ',
        h('button', { type: 'button', class: 'link-button', onclick: () => continueFlow(state) }, 'Try again'));
      return;
    }
    showFlow(3);
    if (!(await addToNotes(state))) {
      showFlow(3, true);
      showInfo('#flow-error', 'The AI summary is saved, but it could not be added to the session summary: ', $('#ai-error').textContent, ' Use “Add to the session summary” at the bottom of the page.');
      drafts.clear(flowKey(state));
      return;
    }
    drafts.clear(flowKey(state));
    showFlow(FLOW.length);
    $('#rec-status').textContent = 'Done. The session summary is up to date.';
    $('#notes-heading').focus();
  } finally {
    state.flowing = false;
  }
}

// ======================================================================= session summary

function renderNotes(state) {
  $('#d-notes').replaceChildren(...(state.note.summary?.trim() ? paragraphs(state.note.summary) : [h('p', { class: 'small' }, 'No summary yet.')]));
}

const summaryMeta = (state) => ({
  url: new URL(sessionUrl(state.session.id), location.origin).href,
  model: state.note.ai_summary_model,
  generatedAt: state.note.ai_summary_at,
});

/** The AI summary as plain text, the way the session summary is shown. */
function summaryText(state) {
  return toMarkdown(normalizeSummary(state.note.ai_summary), state.session, summaryMeta(state), { plain: true })
    .replace(/^---\n[\s\S]*?\n---\n\n/, '')
    .replace(/^# .*$/m, 'From the recording (AI summary)')
    .replace(/^#+ /gm, '')
    .replace(/^> ?/gm, '')
    .replace(/\*\*(.+?)\*\*/g, '$1')
    .replace(/(^\s*- )\*([^*\n]+:)\*/gm, '$1$2')
    .trim();
}

/** Add the AI summary to the session summary: what people wrote stays, an earlier AI summary is replaced. */
async function addToNotes(state) {
  clearError('#ai-error');
  try {
    const text = summaryText(state);
    const { data, error: readErr } = await withStatus(sb.from('session_notes').select('summary').eq('session_id', state.session.id).maybeSingle());
    if (readErr) throw readErr;
    const now = (data?.summary ?? '').trim();
    const next = now.includes(text) ? now
      : state.addedText && now.includes(state.addedText) ? now.replace(state.addedText, () => text)
      : [now, text].filter(Boolean).join('\n\n');
    if (next.length > MAX_NOTES) {
      showError('#ai-error', `With this summary added, the session summary would be ${num(next.length)} characters long; the limit is ${num(MAX_NOTES)}. Download it as Markdown instead.`);
      return false;
    }
    const { error } = await withStatus(sb.from('session_notes')
      .upsert({ session_id: state.session.id, summary: next }, { onConflict: 'session_id' }));
    if (error) throw error;
    state.note.summary = next;
    state.addedText = text;
    renderNotes(state);
    return true;
  } catch (err) {
    showError('#ai-error', err, 'The session summary was not changed.');
    return false;
  }
}

// ======================================================================= AI summary

/** Summarize the saved transcript. Shows what went wrong and returns false on failure. */
async function generateSummary(state) {
  const status = $('#ai-status');
  clearError('#ai-error');
  if (state.dirty && !(await saveTranscript(state))) {
    showError('#ai-error', 'The transcript has to be saved before it can be summarized; see the message under the transcript.');
    return false;
  }
  status.textContent = 'Summarizing… this can take a minute or two.';
  const picked = $('#ai-model').value;
  try {
    const out = await callFunction('summarize', { session_id: state.session.id, ...(picked ? { model: picked } : {}) });
    Object.assign(state.note, { ai_summary: out.summary, ai_summary_model: out.model, ai_summary_at: out.at });
    renderSummary(state);
    status.textContent = 'Summary ready.';
    return true;
  } catch (err) {
    status.textContent = '';
    showError('#ai-error', err, state.note.ai_summary ? 'The previous summary is unchanged.' : '');
    return false;
  }
}

function setupSummary(state) {
  const status = $('#ai-status');
  if (state.note.ai_summary) {
    renderSummary(state);
    const text = summaryText(state);
    if (state.note.summary?.includes(text)) state.addedText = text;
  }

  // Free models to pick from; "Default" leaves the choice to the summary_model setting.
  const pick = $('#ai-model');
  callFunction('summarize', { action: 'models' }).then((out) => {
    if (out?.default) pick.options[0].textContent = `Default (${out.default})`;
    for (const m of out?.models ?? []) {
      if (m.id !== out.default) pick.append(h('option', { value: m.id, title: m.id }, m.name));
    }
  }).catch(() => { /* the list is optional: Default still works */ });

  $('#ai-generate').addEventListener('click', () => busy($('#ai-generate'), async () => {
    clearError('#ai-error');
    if (!$('#transcript').value.trim()) {
      showError('#ai-error', 'Record, upload or paste a transcript first.');
      $('#transcript').focus();
      return;
    }
    if (state.note.ai_summary && !confirm('Replace the current AI summary with a new one?')) return;
    if (await generateSummary(state)) $('#ai-heading').focus();
  }));

  const meta = () => summaryMeta(state);
  const summary = () => normalizeSummary(state.note.ai_summary);
  const safely = (fn) => () => { try { fn(); } catch (err) { showError('#ai-error', err); } };

  $('#dl-md').addEventListener('click', safely(() => {
    download(`${fileBase(state.session)}.md`, toMarkdown(summary(), state.session, meta()), 'text/markdown');
  }));
  $('#dl-canvas').addEventListener('click', safely(() => {
    download(`${fileBase(state.session)}.canvas`, JSON.stringify(toCanvas(summary(), state.session, meta()), null, 2), 'application/json');
  }));
  $('#ai-to-notes').addEventListener('click', () => busy($('#ai-to-notes'), async () => {
    if (await addToNotes(state)) status.textContent = 'Added to the session summary.';
  }));
}

function renderSummary(state) {
  const s = normalizeSummary(state.note.ai_summary);
  const tree = argumentTree(s);
  const out = $('#ai-output');
  const who = (c) => (c.speakers.length ? h('span', { class: 'who' }, ` — ${c.speakers.join(', ')}`) : null);
  const claimItem = (n) => h('li', null,
    n.type ? h('em', { class: `rel rel-${n.type}` }, `${RELATIONS[n.type].prefix}: `) : null,
    n.type ? n.claim.text : h('strong', null, n.claim.text),
    who(n.claim),
    n.children.length ? h('ul', null, n.children.map(claimItem)) : null);
  const bullets = (title, items) => (items.length ? [h('h3', null, title), h('ul', null, items.map((t) => h('li', null, t)))] : null);

  const when = state.note.ai_summary_at ? new Date(state.note.ai_summary_at).toLocaleString(document.documentElement.lang || 'en', { dateStyle: 'medium', timeStyle: 'short' }) : '';
  const empty = !s.overview && !s.claims.length && !s.key_points.length;
  out.replaceChildren(...[
    h('p', { class: 'small' }, `Generated${state.note.ai_summary_model ? ` by ${state.note.ai_summary_model}` : ''}${when && when !== 'Invalid Date' ? ` on ${when}` : ''}. Check it against the transcript before sharing.`),
    empty ? h('p', { class: 'notice' }, 'The stored summary is empty or unreadable. Summarize the transcript again.') : null,
    s.overview ? h('blockquote', null, h('p', null, s.overview)) : null,
    bullets('Key points', s.key_points),
    tree.sections.length || tree.loose.length ? [
      h('h3', null, 'Questions and positions'),
      tree.sections.map((sec, i) => [
        h('h4', null, `${i + 1}. ${sec.question.text}`),
        sec.roots.length ? h('ul', { class: 'claims' }, sec.roots.map(claimItem)) : h('p', { class: 'small' }, 'No positions recorded.'),
      ]),
      tree.loose.length ? [h('h4', null, tree.sections.length ? 'Other points' : 'Points raised'), h('ul', { class: 'claims' }, tree.loose.map(claimItem))] : null,
      tree.crossLinks.length ? [h('h4', null, 'Further connections'), h('ul', null, tree.crossLinks.map((r) => h('li', null,
        `“${tree.byId.get(r.from).text}” `, h('em', { class: `rel rel-${r.type}` }, RELATIONS[r.type].label), ` “${tree.byId.get(r.to).text}”`)))] : null,
    ] : null,
    bullets('Where we agreed', s.agreements),
    bullets('Where we disagreed', s.disagreements),
    bullets('Open questions', s.open_questions),
    s.quotes.length ? [h('h3', null, 'Quotes'), s.quotes.map((q) => h('blockquote', null, h('p', null, `“${q.text}”`), q.speaker ? h('p', { class: 'small' }, `— ${q.speaker}`) : null))] : null,
  ].flat(Infinity).filter(Boolean));
  $('#ai-actions').hidden = false;
  $('#ai-files-hint').hidden = false;
}
