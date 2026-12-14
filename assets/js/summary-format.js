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

const str = (v, max = 2000) => (typeof v === 'string' ? v.replace(/\s+/g, ' ').trim().slice(0, max) : '');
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

const isoDay = (iso) => new Date(iso).toISOString().slice(0, 10);
const speakers = (c) => (c.speakers.length ? ` — ${c.speakers.join(', ')}` : '');
const yaml = (v) => JSON.stringify(String(v)); // a JSON string is a valid YAML double-quoted scalar
const safeHttp = (u) => (typeof u === 'string' && /^https?:\/\//i.test(u.trim()) ? u.trim() : null);

export function fileBase(session) {
  const slug = String(session.title || 'discussion').toLowerCase().normalize('NFKD')
    .replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);
  return `${isoDay(session.starts_at)}-${slug || 'discussion'}`;
}

/**
 * @param s        normalized summary
 * @param session  {title, starts_at, lead, readings}
 * @param meta     {url, model, generatedAt}
 */
export function toMarkdown(s, session, meta = {}) {
  const tree = argumentTree(s);
  const out = [];
  const people = participants(s);
  const readings = (session.readings ?? []).filter((r) => r?.title);

  out.push('---');
  out.push(`title: ${yaml(session.title)}`);
  out.push(`date: ${isoDay(session.starts_at)}`);
  out.push('type: discussion-summary');
  if (session.lead) out.push(`lead: ${yaml(session.lead)}`);
  if (people.length) out.push(`participants: [${people.map(yaml).join(', ')}]`);
  if (readings.length) out.push(`readings: [${readings.map((r) => yaml([r.author, r.title].filter(Boolean).join(', '))).join(', ')}]`);
  if (meta.url) out.push(`source: ${yaml(meta.url)}`);
  if (meta.model) out.push(`generated_by: ${yaml(meta.model)}`);
  if (meta.generatedAt) out.push(`generated_at: ${yaml(meta.generatedAt)}`);
  out.push('---', '');

  out.push(`# ${session.title}`, '');
  if (s.overview) out.push(`> ${s.overview}`, '');

  if (s.key_points.length) {
    out.push('## Key points', '');
    s.key_points.forEach((p) => out.push(`- ${p}`));
    out.push('');
  }

  const claimLines = (n, indent = '') => {
    const lead = n.type ? `*${RELATIONS[n.type].prefix}:* ` : '';
    const text = n.type ? n.claim.text : `**${n.claim.text}**`;
    out.push(`${indent}- ${lead}${text}${speakers(n.claim)}`);
    n.children.forEach((k) => claimLines(k, `${indent}  `));
  };

  if (tree.sections.length || tree.loose.length) {
    out.push('## Questions and positions', '');
    tree.sections.forEach((sec, i) => {
      out.push(`### ${i + 1}. ${sec.question.text}`, '');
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
      tree.crossLinks.forEach((r) => out.push(`- “${tree.byId.get(r.from).text}” *${RELATIONS[r.type].label}* “${tree.byId.get(r.to).text}”`));
      out.push('');
    }
  }

  const section = (title, items) => {
    if (!items.length) return;
    out.push(`## ${title}`, '');
    items.forEach((t) => out.push(`- ${t}`));
    out.push('');
  };
  section('Where we agreed', s.agreements);
  section('Where we disagreed', s.disagreements);
  section('Open questions', s.open_questions);

  if (s.quotes.length) {
    out.push('## Quotes', '');
    s.quotes.forEach((q) => out.push(`> “${q.text}”${q.speaker ? `  \n> — ${q.speaker}` : ''}`, ''));
  }

  if (readings.length) {
    out.push('## Readings', '');
    readings.forEach((r) => {
      const title = safeHttp(r.url) ? `[${r.title}](${safeHttp(r.url)})` : `*${r.title}*`;
      out.push(`- ${[r.author, r.year ? `(${r.year})` : ''].filter(Boolean).join(' ')}${r.author || r.year ? '. ' : ''}${title}`);
    });
    out.push('');
  }
  return `${out.join('\n').trimEnd()}\n`;
}

// ---------------------------------------------------------------- canvas

const COL_W = 420;
const GAP = 80;
const INDENT = 36;
const VGAP = 24;

function textHeight(text, width) {
  const perLine = Math.max(20, Math.floor((width - 40) / 8.2));
  const lines = String(text).split('\n').reduce((n, line) => n + Math.max(1, Math.ceil(line.length / perLine)), 0);
  return Math.max(60, Math.round(lines * 26 + 44));
}

export function toCanvas(s, session, meta = {}) {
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

  // --- header row: title/overview + readings
  const columns = [...tree.sections.map((sec) => ({ title: sec.question.text, roots: sec.roots, qid: sec.question.id })),
    ...(tree.loose.length ? [{ title: tree.sections.length ? 'Other points' : 'Points raised', roots: tree.loose, qid: null }] : [])];
  const totalW = Math.max(1, columns.length) * (COL_W + GAP) - GAP;
  const headText = [`# ${session.title}`, isoDay(session.starts_at) + (session.lead ? ` · led by ${session.lead}` : ''),
    s.overview ? `\n${s.overview}` : '',
    s.key_points.length ? `\n**Key points**\n${s.key_points.map((p) => `- ${p}`).join('\n')}` : '',
    meta.url ? `\n[Session page](${meta.url})` : ''].filter(Boolean).join('\n');
  const headW = Math.max(COL_W, Math.min(totalW, 900));
  const head = textNode('overview', 0, 0, headW, headText);

  let rx = headW + GAP;
  (session.readings ?? []).filter((r) => r?.title).forEach((r, i) => {
    const url = safeHttp(r.url);
    const label = `**${r.title}**\n${[r.author, r.year].filter(Boolean).join(', ')}`;
    if (url) {
      const card = textNode(`reading-${i}`, rx, 0, 320, label, '3');
      nodes.push({ id: `reading-link-${i}`, type: 'link', x: rx, y: card.height + 20, width: 320, height: 240, url });
      edge(card.id, `reading-link-${i}`, { fromSide: 'bottom', toSide: 'top' });
    } else {
      textNode(`reading-${i}`, rx, 0, 320, label, '3');
    }
    rx += 320 + 40;
  });

  // --- one column (group) per question
  const top = head.height + 120;
  let bottom = top;
  columns.forEach((col, ci) => {
    const x = ci * (COL_W + GAP);
    const groupIndex = nodes.length;
    nodes.push(null); // placeholder: groups must precede their contents (z-order)
    let y = top + 40;
    const qNode = textNode(col.qid ? `q-${col.qid}` : 'q-other', x + 20, y, COL_W - 40, col.qid ? `**${col.title}**` : `*${col.title}*`, col.qid ? '2' : null);
    y += qNode.height + VGAP;
    const place = (n) => {
      const indent = n.depth * INDENT;
      const label = n.type ? `*${RELATIONS[n.type].prefix}*\n` : '';
      const who = n.claim.speakers.length ? `\n— ${n.claim.speakers.join(', ')}` : '';
      const node = textNode(`c-${n.claim.id}`, x + 20 + indent, y, COL_W - 40 - indent, `${label}${n.claim.text}${who}`, n.type ? RELATIONS[n.type].color : null);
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
  const footer = (id, title, items, color) => {
    if (!items.length) return;
    textNode(id, fx, fy, COL_W, `**${title}**\n${items.map((t) => `- ${t}`).join('\n')}`, color);
    fx += COL_W + GAP;
  };
  footer('agreements', 'Where we agreed', s.agreements, '4');
  footer('disagreements', 'Where we disagreed', s.disagreements, '1');
  footer('open-questions', 'Open questions', s.open_questions, '3');
  footer('quotes', 'Quotes', s.quotes.map((q) => `“${q.text}”${q.speaker ? ` — ${q.speaker}` : ''}`), '6');

  return { nodes, edges };
}
