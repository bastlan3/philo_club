// Members-only discussion page: record → transcribe → edit transcript → AI summary.

import {
  $, h, sb, config, message, describeError, membersGate, callFunction, download,
  fetchSession, sessionUrl, dayDate,
} from './core.js';
import { normalizeSummary, argumentTree, toMarkdown, toCanvas, fileBase, RELATIONS } from './summary-format.js';

const MAX_BYTES = 50 * 1024 * 1024;
const EXT = {
  'audio/webm': 'webm', 'audio/ogg': 'ogg', 'audio/mp4': 'm4a', 'audio/x-m4a': 'm4a', 'audio/m4a': 'm4a',
  'audio/mpeg': 'mp3', 'audio/aac': 'aac', 'audio/wav': 'wav', 'audio/x-wav': 'wav', 'audio/flac': 'flac',
};
const BY_EXT = { webm: 'audio/webm', ogg: 'audio/ogg', m4a: 'audio/mp4', mp3: 'audio/mpeg', aac: 'audio/aac', wav: 'audio/wav', flac: 'audio/flac' };
const LABEL_RE = /^(?:\[\d{1,2}:\d{2}(?::\d{2})?\]\s*)?(Speaker [A-Z])(?=:)/gm;
const POLL_MS = 6000;

const baseType = (t) => String(t || '').split(';')[0].trim().toLowerCase();
const mb = (bytes) => (bytes / 1048576).toFixed(1);
const pad = (n) => String(n).padStart(2, '0');
const clock = (ms) => { const s = Math.floor(ms / 1000); return `${pad(Math.floor(s / 3600))}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}`; };
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function showError(where, err) {
  const text = typeof err === 'string' ? err : describeError(err);
  $(where).replaceChildren(h('p', { class: 'notice notice-error', role: 'alert' }, text));
}
const clearError = (where) => $(where).replaceChildren();

export default async function discussion(auth) {
  const gate = $('#discussion');
  if (!membersGate(gate, auth, 'Recording and transcripts')) return;
  const id = new URLSearchParams(location.search).get('id');
  const session = id ? await fetchSession(id) : null;
  if (!session) { message(gate, 'Session not found.', { error: true }); return; }

  const { data: note, error } = await sb.from('session_notes')
    .select('summary, transcript, ai_summary, ai_summary_model, ai_summary_at')
    .eq('session_id', id).maybeSingle();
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
    jobs: [],
    pollTimer: null,
    pollFailed: false,
  };
  setupTranscript(state);
  setupRecorder(state);
  setupSummary(state);
  await refreshJobs(state);
}

// ======================================================================= transcript

function setupTranscript(state) {
  const ta = $('#transcript');
  const status = $('#tr-status');
  ta.value = state.note.transcript ?? '';

  ta.addEventListener('input', () => {
    state.dirty = true;
    status.textContent = 'Unsaved changes.';
    renderSpeakerFields(state);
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
    renderSpeakerFields(state);
    status.textContent = 'Names applied. Save the transcript to keep them.';
    $('#tr-save').focus();
  });
  addEventListener('beforeunload', (e) => { if (state.dirty) { e.preventDefault(); e.returnValue = ''; } });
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

/** Save; if a transcription was appended on the server meanwhile, keep it. */
async function saveTranscript(state) {
  const ta = $('#transcript');
  const status = $('#tr-status');
  clearError('#tr-error');
  status.textContent = 'Saving…';
  let text = ta.value;
  const { data: current, error: readErr } = await sb.from('session_notes')
    .select('transcript').eq('session_id', state.session.id).maybeSingle();
  if (readErr) { status.textContent = ''; showError('#tr-error', readErr); return false; }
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
  const { error } = await sb.from('session_notes')
    .upsert({ session_id: state.session.id, transcript: text }, { onConflict: 'session_id' });
  if (error) { status.textContent = ''; showError('#tr-error', error); return false; }
  ta.value = text;
  state.note.transcript = text;
  state.dirty = false;
  renderSpeakerFields(state);
  status.textContent = merged ? 'Transcript saved, including a newly transcribed recording.' : 'Transcript saved.';
  return true;
}

async function reloadTranscript(state) {
  const { data } = await sb.from('session_notes').select('transcript').eq('session_id', state.session.id).maybeSingle();
  const server = data?.transcript ?? '';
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

// ======================================================================= recording

function setupRecorder(state) {
  const say = (t) => { $('#rec-status').textContent = t; };
  const supported = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
  if (!supported) { $('#rec-unsupported').hidden = false; $('#rec-controls').hidden = true; }

  let rec = null;
  let stream = null;
  let chunks = [];
  let elapsed = 0;
  let lastStart = 0;
  let tick = null;
  let wake = null;
  let blob = null;
  let url = null;
  const timeEl = $('#rec-time');
  const running = () => rec && rec.state !== 'inactive';
  const now = () => elapsed + (rec?.state === 'recording' ? Date.now() - lastStart : 0);
  const guard = (e) => { e.preventDefault(); e.returnValue = ''; };
  const holdWake = async () => { try { wake = await navigator.wakeLock?.request('screen'); } catch { wake = null; } };
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && rec?.state === 'recording') holdWake(); });

  const setRecordingUi = (on) => {
    $('#rec-start').hidden = on;
    $('#rec-pause').hidden = !on;
    $('#rec-stop').hidden = !on;
    timeEl.hidden = !on;
    $('#consent').disabled = on;
    $('#speakers').disabled = on;
    $('#upload-go').disabled = on;
  };

  const clearRecording = () => {
    if (url) URL.revokeObjectURL(url);
    url = null;
    blob = null;
    $('#rec-audio').removeAttribute('src');
    $('#rec-result').hidden = true;
    removeEventListener('beforeunload', guard);
  };

  $('#rec-start').addEventListener('click', async () => {
    clearError('#rec-error');
    if (!$('#consent').checked) {
      showError('#rec-error', 'Tick the box to confirm everyone present agreed to be recorded.');
      $('#consent').focus();
      return;
    }
    if (blob && !confirm('Start a new recording? The current one has not been transcribed and will be discarded.')) return;
    clearRecording();
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: false, noiseSuppression: true, autoGainControl: true },
      });
    } catch (err) {
      showError('#rec-error', err?.name === 'NotAllowedError'
        ? 'Microphone access was refused. Allow it in your browser’s site settings, then try again.'
        : `Could not open the microphone: ${err?.message ?? err}`);
      return;
    }
    const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm']
      .find((t) => MediaRecorder.isTypeSupported?.(t));
    rec = new MediaRecorder(stream, { ...(mimeType ? { mimeType } : {}), audioBitsPerSecond: 32000 });
    chunks = [];
    elapsed = 0;
    rec.ondataavailable = (e) => { if (e.data?.size) chunks.push(e.data); };
    rec.onstop = finish;
    rec.onerror = (e) => showError('#rec-error', `Recording error: ${e.error?.message ?? 'unknown'}`);
    rec.start(10_000); // a chunk every 10 s, so little is lost if the tab crashes
    lastStart = Date.now();
    addEventListener('beforeunload', guard);
    await holdWake();
    timeEl.textContent = clock(0);
    tick = setInterval(() => { timeEl.textContent = clock(now()); }, 1000);
    setRecordingUi(true);
    say('Recording.');
    $('#rec-stop').focus();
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

  $('#rec-stop').addEventListener('click', () => {
    if (!running()) return;
    if (rec.state === 'recording') elapsed += Date.now() - lastStart;
    rec.stop();
  });

  function finish() {
    clearInterval(tick);
    stream?.getTracks().forEach((t) => t.stop());
    wake?.release?.().catch(() => {});
    setRecordingUi(false);
    $('#rec-pause').textContent = 'Pause';
    const type = baseType(rec.mimeType) || 'audio/webm';
    blob = new Blob(chunks, { type });
    chunks = [];
    url = URL.createObjectURL(blob);
    $('#rec-audio').src = url;
    const dl = $('#rec-download');
    dl.href = url;
    dl.download = `${fileBase(state.session)}.${EXT[type] ?? 'webm'}`;
    $('#rec-result').hidden = false;
    say(`Recording stopped after ${clock(elapsed)} (${mb(blob.size)} MB). Transcribe it, or download a copy first.`);
    if (blob.size > MAX_BYTES) showError('#rec-error', `This recording is ${mb(blob.size)} MB, over the 50 MB upload limit. Download it and split it, or upload a compressed copy.`);
    $('#rec-transcribe').focus();
  }

  $('#rec-discard').addEventListener('click', () => {
    if (!confirm('Discard this recording? It has not been transcribed.')) return;
    clearRecording();
    say('Recording discarded.');
    $('#rec-start').focus();
  });

  $('#rec-transcribe').addEventListener('click', async () => {
    if (!blob) return;
    const btn = $('#rec-transcribe');
    btn.disabled = true;
    const ok = await uploadAndTranscribe(state, blob, say);
    btn.disabled = false;
    if (ok) { clearRecording(); $('#rec-start').focus(); }
  });

  $('#upload-go').addEventListener('click', async () => {
    const file = $('#upload-file').files?.[0];
    if (!file) { showError('#rec-error', 'Choose an audio file first.'); $('#upload-file').focus(); return; }
    if (!$('#consent').checked) {
      showError('#rec-error', 'Tick the box to confirm everyone in the recording agreed to it.');
      $('#consent').focus();
      return;
    }
    const btn = $('#upload-go');
    btn.disabled = true;
    const ok = await uploadAndTranscribe(state, file, say);
    btn.disabled = false;
    if (ok) $('#upload-file').value = '';
  });
}

async function uploadAndTranscribe(state, file, say) {
  clearError('#rec-error');
  let type = baseType(file.type);
  if (!EXT[type]) type = BY_EXT[String(file.name ?? '').split('.').pop().toLowerCase()] ?? type;
  const ext = EXT[type];
  if (!ext) { showError('#rec-error', 'Unsupported audio format. Use WebM, Ogg, M4A, MP3, WAV or FLAC.'); return false; }
  if (file.size > MAX_BYTES) { showError('#rec-error', `The file is ${mb(file.size)} MB; the limit is 50 MB.`); return false; }
  if (file.size < 1024) { showError('#rec-error', 'The recording is empty.'); return false; }

  const path = `${state.session.id}/${Date.now()}.${ext}`;
  say(`Uploading ${mb(file.size)} MB…`);
  // supabase-js sends a Blob as multipart, where Storage reads the part's own type, so re-wrap
  // the file to make sure the bucket's MIME allow-list sees the normalised type.
  const body = new Blob([file], { type });
  const { error: upErr } = await sb.storage.from('recordings').upload(path, body, { contentType: type, upsert: false });
  if (upErr) { say(''); showError('#rec-error', upErr); return false; }
  say('Starting transcription…');
  try {
    await callFunction('transcribe', { action: 'start', session_id: state.session.id, audio_path: path, max_speakers: Number($('#speakers').value) });
  } catch (err) {
    await sb.storage.from('recordings').remove([path]);
    say('');
    showError('#rec-error', err);
    return false;
  }
  say('Transcribing. A long recording takes a few minutes; you can leave this page and come back.');
  state.pollFailed = false;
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

async function refreshJobs(state) {
  const { data, error } = await sb.from('transcription_jobs').select('*')
    .eq('session_id', state.session.id).order('created_at', { ascending: false }).limit(10);
  if (error) { showError('#rec-error', error); return; }
  state.jobs = data;
  const list = $('#jobs');
  $('#jobs-heading').hidden = data.length === 0;
  list.replaceChildren(...data.map((job) => {
    const when = new Date(job.created_at).toLocaleString(document.documentElement.lang || 'en', { dateStyle: 'medium', timeStyle: 'short' });
    const pending = job.status === 'submitted' || job.status === 'processing';
    return h('li', { class: `job job-${job.status}` },
      h('span', null, `Recording from ${when}: `, h('strong', null, JOB_TEXT[job.status] ?? job.status), job.error ? ` ${job.error}` : ''),
      pending && state.pollFailed ? h('button', { type: 'button', class: 'link-button', onclick: () => { state.pollFailed = false; poll(state); } }, 'Check again') : null,
      job.status === 'error' ? h('button', { type: 'button', class: 'link-button', onclick: () => retry(state, job) }, 'Try again') : null,
      job.status === 'completed' || job.status === 'error'
        ? h('button', { type: 'button', class: 'link-button', 'aria-label': `Remove the entry for the recording from ${when}`, onclick: () => removeJob(state, job) }, 'Remove')
        : null,
    );
  }));
  const pending = data.some((j) => j.status === 'submitted' || j.status === 'processing');
  if (pending && !state.pollTimer && !state.pollFailed) state.pollTimer = setTimeout(() => poll(state), POLL_MS);
}

async function poll(state) {
  state.pollTimer = null;
  let completed = false;
  for (const job of state.jobs.filter((j) => j.status === 'submitted' || j.status === 'processing')) {
    try {
      const out = await callFunction('transcribe', { action: 'status', job_id: job.id });
      if (out?.job?.status === 'completed') completed = true;
      if (out?.job?.status === 'error') $('#rec-status').textContent = 'A transcription failed; see below.';
    } catch (err) {
      state.pollFailed = true;
      showError('#rec-error', err);
    }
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
    await callFunction('transcribe', { action: 'start', session_id: job.session_id, audio_path: job.audio_path, max_speakers: job.max_speakers });
    await sb.from('transcription_jobs').delete().eq('id', job.id);
    state.pollFailed = false;
    $('#rec-status').textContent = 'Transcription restarted.';
  } catch (err) {
    showError('#rec-error', err);
  }
  await refreshJobs(state);
}

async function removeJob(state, job) {
  if (job.status === 'error' && !confirm('Remove this failed transcription? Its audio will be deleted.')) return;
  if (job.status === 'error') await sb.storage.from('recordings').remove([job.audio_path]);
  const { error } = await sb.from('transcription_jobs').delete().eq('id', job.id);
  if (error) showError('#rec-error', error);
  await refreshJobs(state);
  $('#rec-status').textContent = 'Entry removed.';
}

// ======================================================================= AI summary

function setupSummary(state) {
  const status = $('#ai-status');
  if (state.note.ai_summary) renderSummary(state);

  $('#ai-generate').addEventListener('click', async () => {
    clearError('#ai-error');
    if (!$('#transcript').value.trim()) {
      showError('#ai-error', 'Record, upload or paste a transcript first.');
      $('#transcript').focus();
      return;
    }
    if (state.dirty && !(await saveTranscript(state))) return;
    if (state.note.ai_summary && !confirm('Replace the current AI summary with a new one?')) return;
    const btn = $('#ai-generate');
    btn.disabled = true;
    status.textContent = 'Summarizing… this can take a minute or two.';
    try {
      const out = await callFunction('summarize', { session_id: state.session.id });
      Object.assign(state.note, { ai_summary: out.summary, ai_summary_model: out.model, ai_summary_at: out.at });
      renderSummary(state);
      status.textContent = 'Summary ready.';
      $('#ai-heading').focus();
    } catch (err) {
      status.textContent = '';
      showError('#ai-error', err);
    } finally {
      btn.disabled = false;
    }
  });

  const meta = () => ({
    url: new URL(sessionUrl(state.session.id), location.origin).href,
    model: state.note.ai_summary_model,
    generatedAt: state.note.ai_summary_at,
  });
  const summary = () => normalizeSummary(state.note.ai_summary);

  $('#dl-md').addEventListener('click', () => {
    download(`${fileBase(state.session)}.md`, toMarkdown(summary(), state.session, meta()), 'text/markdown');
  });
  $('#dl-canvas').addEventListener('click', () => {
    download(`${fileBase(state.session)}.canvas`, JSON.stringify(toCanvas(summary(), state.session, meta()), null, 2), 'application/json');
  });
  $('#ai-to-notes').addEventListener('click', async () => {
    clearError('#ai-error');
    if (state.note.summary?.trim() && !confirm('Replace the written session notes with this summary?')) return;
    const md = toMarkdown(summary(), state.session, meta()).replace(/^---\n[\s\S]*?\n---\n\n/, '');
    const { error } = await sb.from('session_notes')
      .upsert({ session_id: state.session.id, summary: md }, { onConflict: 'session_id' });
    if (error) { showError('#ai-error', error); return; }
    state.note.summary = md;
    status.textContent = 'Copied into the session notes.';
  });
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
  out.replaceChildren(...[
    h('p', { class: 'small' }, `Generated${state.note.ai_summary_model ? ` by ${state.note.ai_summary_model}` : ''}${when ? ` on ${when}` : ''}. Check it against the transcript before sharing.`),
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
