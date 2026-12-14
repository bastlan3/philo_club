// AI discussion summary → Markdown file and JSON Canvas file.
//
// The model returns one structured "argument map" (see SUMMARY_SCHEMA in
// supabase/functions/summarize/index.ts). Everything here is deterministic and
// DOM-free, so the Markdown, the canvas and the on-page view always agree,
// and it can be unit-tested in Node.
//
// JSON Canvas spec: https://jsoncanvas.org/spec/1.0/ (opens in Obsidian and others).

export const RELATIONS = {
  supports:    { label: 'supports',    prefix: 'Support',    color: '4' }, // green
  objects_to:  { label: 'objects to',  prefix: 'Objection',  color: '1' }, // red
  refines:     { label: 'refines',     prefix: 'Refinement', color: '5' }, // cyan
  responds_to: { label: 'responds to', prefix: 'Response',   color: '6' }, // purple
};

// Lone UTF-16 surrogates (invalid in a UTF-8 file), control characters, and bidi
// embedding/override/isolate characters (which can make text display out of order).
const JUNK = /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]|[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F\u202A-\u202E\u2066-\u2069]/g;
/** Truncate by code points, so an emoji is never cut in half. */
const cut = (t, max) => (t.length <= max ? t : Array.from(t.slice(0, max * 2)).slice(0, max).join('').trimEnd());
/** Any value → one clean line of at most `max` characters ('' for non-strings). */
const str = (v, max = 2000) => (typeof v === 'string' ? cut(v.replace(JUNK, '').replace(/\s+/g, ' ').trim(), max) : '');
const list = (v, max) => (Array.isArray(v) ? v.slice(0, max) : []);
const strings = (v, n, m = 600) => list(v, n).map((x) => str(x, m)).filter(Boolean);

/**
 * Make any stored/returned object safe and self-consistent: drop unknown ids,
 * dangling or duplicate relations, cap sizes. Mirrored in the summarize function.
 */
export function normalizeSummary(raw) {
  const s = raw && typeof raw === 'object' ? raw : {};
  const questions = [];
  const qids = new Set();
  for (const q of list(s.questions, 12)) {
    const id = str(q?.id, 40);
    const text = str(q?.text, 500);
    if (id && text && !qids.has(id)) { qids.add(id); questions.push({ id, text }); }
  }
  const claims = [];
  const cids = new Set();
  for (const c of list(s.claims, 80)) {
    const id = str(c?.id, 40);
    const text = str(c?.text, 1000);
    if (!id || !text || cids.has(id) || qids.has(id)) continue;
    cids.add(id);
    const qid = str(c?.question_id, 40);
    claims.push({
      id,
      text,
      speakers: [...new Set(strings(c?.speakers, 6, 60))],
      question_id: qids.has(qid) ? qid : '',
    });
  }
  const relations = [];
  const seen = new Set();
  for (const r of list(s.relations, 160)) {
    const from = str(r?.from, 40);
    const to = str(r?.to, 40);
    const type = str(r?.type, 20);
    const key = `${from}>${to}`;
    if (!cids.has(from) || !cids.has(to) || from === to || !RELATIONS[type] || seen.has(key)) continue;
    seen.add(key);
    relations.push({ from, to, type });
  }
  return {
    overview: str(s.overview, 2000),
    key_points: strings(s.key_points, 15),
    questions,
    claims,
    relations,
    agreements: strings(s.agreements, 12),
    disagreements: strings(s.disagreements, 12),
    open_questions: strings(s.open_questions, 12),
    quotes: list(s.quotes, 12)
      .map((q) => ({ speaker: str(q?.speaker, 60), text: str(q?.text, 600) }))
      .filter((q) => q.text),
  };
}

/**
 * Arrange claims as a forest: each claim's first relation to another claim
 * makes it a child of that claim (skipping any that would form a cycle or
 * would move it away from its own question).
 * Roots hang under their question, or under "other points". Relations not
 * used in the tree are returned as cross-links.
 */
export function argumentTree(s) {
  const byId = new Map(s.claims.map((c) => [c.id, c]));
  const order = new Map(s.claims.map((c, i) => [c.id, i]));
  const parent = new Map();
  const treeEdges = new Set();
  for (const r of s.relations) {
    if (parent.has(r.from)) continue;
    // Only nest within one question; links across questions stay cross-links.
    const q = byId.get(r.from).question_id;
    if (q && q !== byId.get(r.to).question_id) continue;
    let p = r.to;
    let cycle = false;
    for (let guard = 0; p && guard < 200; guard++) {
      if (p === r.from) { cycle = true; break; }
      p = parent.get(p)?.to;
    }
    if (cycle) continue;
    parent.set(r.from, r);
    treeEdges.add(r);
  }
  const kids = new Map();
  for (const [child, r] of parent) {
    if (!kids.has(r.to)) kids.set(r.to, []);
    kids.get(r.to).push({ id: child, type: r.type });
  }
  for (const arr of kids.values()) arr.sort((a, b) => order.get(a.id) - order.get(b.id));
  const node = (id, type = null, depth = 0) => ({
    claim: byId.get(id),
    type,
    depth,
    children: (kids.get(id) ?? []).map((k) => node(k.id, k.type, depth + 1)),
  });
  const roots = s.claims.filter((c) => !parent.has(c.id));
  return {
    sections: s.questions.map((q) => ({
      question: q,
      roots: roots.filter((c) => c.question_id === q.id).map((c) => node(c.id)),
    })),
    loose: roots.filter((c) => !c.question_id).map((c) => node(c.id)),
    crossLinks: s.relations.filter((r) => !treeEdges.has(r)),
    byId,
  };
}

export function participants(s) {
  const all = [...s.claims.flatMap((c) => c.speakers), ...s.quotes.map((q) => q.speaker)].filter(Boolean);
  return [...new Set(all)].sort((a, b) => a.localeCompare(b));
}

/** 'YYYY-MM-DD', or '' if the date is missing or invalid. */
const isoDay = (iso) => { const d = new Date(iso ?? NaN); return Number.isNaN(d.getTime()) ? '' : d.toISOString().slice(0, 10); };
const yaml = (v) => JSON.stringify(String(v)); // a JSON string is a valid YAML double-quoted scalar
/** An http(s) URL, normalised and safe inside a Markdown link target, or null. */
export function safeHttp(u) {
  if (typeof u !== 'string') return null;
  try {
    const url = new URL(u.trim());
    if (url.protocol !== 'https:' && url.protocol !== 'http:') return null;
    return url.href.replace(/\(/g, '%28').replace(/\)/g, '%29');
  } catch { return null; }
}
/** A session field (title, lead, author…) as one clean line of text. */
const line = (v, max = 300) => str(v == null ? '' : String(v), max);

/**
 * Escape text so Markdown shows it literally: no raw HTML, no links or images
 * smuggled in, no emphasis or list/heading markers from the model's text.
 * With `plain`, text is left as is (for places that show plain text).
 */
function escaper(plain) {
  if (plain) return (t) => t;
  return (t) => String(t)
    .replace(/[\\`*_[\]<>|~]/g, '\\$&') // inline markup, links, raw HTML, tables
    .replace(/^(\d+)([.)])/, '$1\\$2') // "1. " would start a numbered list
    .replace(/^([-+#=])/, '\\$1'); // "- ", "# ", "===" would start a list, heading or rule
}

export function fileBase(session) {
  const slug = line(session?.title, 200).toLowerCase().normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);
  return `${isoDay(session?.starts_at) || 'undated'}-${slug || 'discussion'}`;
}

/** The session's readings that have a title, as clean one-line fields. */
function readingsOf(session) {
  return (Array.isArray(session?.readings) ? session.readings : [])
    .filter((r) => r && typeof r === 'object')
    .map((r) => ({
      title: line(r.title),
      author: line(r.author),
      year: /^-?\d{1,4}$/.test(String(r.year ?? '')) ? String(r.year) : '',
      url: safeHttp(r.url),
    }))
    .filter((r) => r.title);
}

/**
 * @param s        normalized summary
 * @param session  {title, starts_at, lead, readings}
 * @param meta     {url, model, generatedAt}
 * @param opts     {plain}: don't escape Markdown (for text shown as plain text)
 */
export function toMarkdown(s, session, meta = {}, { plain = false } = {}) {
  const e = escaper(plain);
  const tree = argumentTree(s);
  const out = [];
  const people = participants(s);
  const title = line(session?.title, 200) || 'Discussion';
  const lead = line(session?.lead, 200);
  const day = isoDay(session?.starts_at);
  const readings = readingsOf(session);
  const source = safeHttp(meta.url);
  const speakers = (c) => (c.speakers.length ? ` — ${e(c.speakers.join(', '))}` : '');

  out.push('---');
  out.push(`title: ${yaml(title)}`);
  if (day) out.push(`date: ${day}`);
  out.push('type: discussion-summary');
  if (lead) out.push(`lead: ${yaml(lead)}`);
  if (people.length) out.push(`participants: [${people.map(yaml).join(', ')}]`);
  if (readings.length) out.push(`readings: [${readings.map((r) => yaml([r.author, r.title].filter(Boolean).join(', '))).join(', ')}]`);
  if (source) out.push(`source: ${yaml(source)}`);
  if (line(meta.model)) out.push(`generated_by: ${yaml(line(meta.model))}`);
  if (line(meta.generatedAt)) out.push(`generated_at: ${yaml(line(meta.generatedAt))}`);
  out.push('---', '');

  out.push(`# ${e(title)}`, '');
  if (s.overview) out.push(`> ${e(s.overview)}`, '');

  if (s.key_points.length) {
    out.push('## Key points', '');
    s.key_points.forEach((p) => out.push(`- ${e(p)}`));
    out.push('');
  }

  const claimLines = (n, indent = '') => {
    const prefix = n.type ? `*${RELATIONS[n.type].prefix}:* ` : '';
    const text = n.type ? e(n.claim.text) : `**${e(n.claim.text)}**`;
    out.push(`${indent}- ${prefix}${text}${speakers(n.claim)}`);
    n.children.forEach((k) => claimLines(k, `${indent}  `));
  };

  if (tree.sections.length || tree.loose.length) {
    out.push('## Questions and positions', '');
    tree.sections.forEach((sec, i) => {
      out.push(`### ${i + 1}. ${e(sec.question.text)}`, '');
      if (sec.roots.length) sec.roots.forEach((n) => claimLines(n));
      else out.push('- *(no positions recorded)*');
      out.push('');
    });
    if (tree.loose.length) {
      out.push(tree.sections.length ? '### Other points' : '### Points raised', '');
      tree.loose.forEach((n) => claimLines(n));
      out.push('');
    }
    if (tree.crossLinks.length) {
      out.push('### Further connections', '');
      tree.crossLinks.forEach((r) => out.push(`- “${e(tree.byId.get(r.from).text)}” *${RELATIONS[r.type].label}* “${e(tree.byId.get(r.to).text)}”`));
      out.push('');
    }
  }

  const section = (heading, items) => {
    if (!items.length) return;
    out.push(`## ${heading}`, '');
    items.forEach((t) => out.push(`- ${e(t)}`));
    out.push('');
  };
  section('Where we agreed', s.agreements);
  section('Where we disagreed', s.disagreements);
  section('Open questions', s.open_questions);

  if (s.quotes.length) {
    out.push('## Quotes', '');
    s.quotes.forEach((q) => out.push(`> “${e(q.text)}”${q.speaker ? `  \n> — ${e(q.speaker)}` : ''}`, ''));
  }

  if (readings.length) {
    out.push('## Readings', '');
    readings.forEach((r) => {
      const t = e(r.title);
      const linked = r.url ? `[${t}](${r.url})` : plain ? t : `*${t}*`;
      const by = [r.author ? e(r.author) : '', r.year ? `(${r.year})` : ''].filter(Boolean).join(' ');
      out.push(`- ${by}${by ? '. ' : ''}${linked}`);
    });
    out.push('');
  }
  return `${out.join('\n').trimEnd()}\n`;
}

// ---------------------------------------------------------------- canvas

const COL_W = 420;
const GAP = 80;
const INDENT = 36;
const MAX_INDENT_LEVELS = 6; // deeper replies line up with the 6th level, so cards stay readable
const VGAP = 24;

function textHeight(text, width) {
  const perLine = Math.max(20, Math.floor((width - 40) / 8.2));
  const lines = String(text).split('\n').reduce((n, l) => n + Math.max(1, Math.ceil(l.length / perLine)), 0);
  return Math.max(60, Math.round(lines * 26 + 44));
}

export function toCanvas(s, session, meta = {}) {
  const e = escaper(false);
  const tree = argumentTree(s);
  const nodes = [];
  const edges = [];
  let edgeN = 0;
  const textNode = (id, x, y, width, text, color) => {
    const n = { id, type: 'text', x, y, width, height: textHeight(text, width), text };
    if (color) n.color = color;
    nodes.push(n);
    return n;
  };
  const edge = (from, to, opts = {}) => edges.push({ id: `e${++edgeN}`, fromNode: from, toNode: to, ...opts });
  const title = line(session?.title, 200) || 'Discussion';
  const lead = line(session?.lead, 200);
  const source = safeHttp(meta.url);

  // --- header row: title/overview + readings
  const columns = [...tree.sections.map((sec) => ({ title: sec.question.text, roots: sec.roots, qid: sec.question.id })),
    ...(tree.loose.length ? [{ title: tree.sections.length ? 'Other points' : 'Points raised', roots: tree.loose, qid: null }] : [])];
  const totalW = Math.max(1, columns.length) * (COL_W + GAP) - GAP;
  const headText = [`# ${e(title)}`, [isoDay(session?.starts_at), lead ? `led by ${e(lead)}` : ''].filter(Boolean).join(' · '),
    s.overview ? `\n${e(s.overview)}` : '',
    s.key_points.length ? `\n**Key points**\n${s.key_points.map((p) => `- ${e(p)}`).join('\n')}` : '',
    source ? `\n[Session page](${source})` : ''].filter(Boolean).join('\n');
  const headW = Math.max(COL_W, Math.min(totalW, 900));
  const head = textNode('overview', 0, 0, headW, headText);

  let rx = headW + GAP;
  let rowBottom = head.height;
  readingsOf(session).forEach((r, i) => {
    const label = `**${e(r.title)}**\n${e([r.author, r.year].filter(Boolean).join(', '))}`;
    const card = textNode(`reading-${i}`, rx, 0, 320, label, '3');
    rowBottom = Math.max(rowBottom, card.height);
    if (r.url) {
      nodes.push({ id: `reading-link-${i}`, type: 'link', x: rx, y: card.height + 20, width: 320, height: 240, url: r.url });
      edge(card.id, `reading-link-${i}`, { fromSide: 'bottom', toSide: 'top' });
      rowBottom = Math.max(rowBottom, card.height + 20 + 240);
    }
    rx += 320 + 40;
  });

  // --- one column (group) per question, below everything in the header row
  const top = rowBottom + 120;
  let bottom = top;
  columns.forEach((col, ci) => {
    const x = ci * (COL_W + GAP);
    const groupIndex = nodes.length;
    nodes.push(null); // placeholder: groups must precede their contents (z-order)
    let y = top + 40;
    const qNode = textNode(col.qid ? `q-${col.qid}` : 'other-points', x + 20, y, COL_W - 40, col.qid ? `**${e(col.title)}**` : `*${col.title}*`, col.qid ? '2' : null);
    y += qNode.height + VGAP;
    const place = (n) => {
      const indent = Math.min(n.depth, MAX_INDENT_LEVELS) * INDENT;
      const label = n.type ? `*${RELATIONS[n.type].prefix}*\n` : '';
      const who = n.claim.speakers.length ? `\n— ${e(n.claim.speakers.join(', '))}` : '';
      const node = textNode(`c-${n.claim.id}`, x + 20 + indent, y, COL_W - 40 - indent, `${label}${e(n.claim.text)}${who}`, n.type ? RELATIONS[n.type].color : null);
      y += node.height + VGAP;
      n.children.forEach(place);
    };
    col.roots.forEach((n) => {
      place(n);
      edge(qNode.id, `c-${n.claim.id}`, { fromSide: 'left', toSide: 'left' });
    });
    const walk = (n) => n.children.forEach((k) => {
      edge(`c-${k.claim.id}`, `c-${n.claim.id}`, { fromSide: 'left', toSide: 'left', label: RELATIONS[k.type].label, color: RELATIONS[k.type].color });
      walk(k);
    });
    col.roots.forEach(walk);
    nodes[groupIndex] = { id: `group-${ci}`, type: 'group', x, y: top, width: COL_W, height: y - top + 16, label: col.qid ? `Question ${ci + 1}` : col.title };
    bottom = Math.max(bottom, y + 16);
  });

  tree.crossLinks.forEach((r) => edge(`c-${r.from}`, `c-${r.to}`, {
    fromSide: 'right', toSide: 'right', label: RELATIONS[r.type].label, color: RELATIONS[r.type].color,
  }));

  // --- footer row
  let fx = 0;
  const fy = bottom + 120;
  const footer = (id, heading, items, color) => {
    if (!items.length) return;
    textNode(id, fx, fy, COL_W, `**${heading}**\n${items.map((t) => `- ${t}`).join('\n')}`, color);
    fx += COL_W + GAP;
  };
  footer('agreements', 'Where we agreed', s.agreements.map(e), '4');
  footer('disagreements', 'Where we disagreed', s.disagreements.map(e), '1');
  footer('open-questions', 'Open questions', s.open_questions.map(e), '3');
  footer('quotes', 'Quotes', s.quotes.map((q) => `“${e(q.text)}”${q.speaker ? ` — ${e(q.speaker)}` : ''}`), '6');

  return { nodes, edges };
}
