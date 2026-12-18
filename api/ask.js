// Live question about ONE platform's full policy history, answered by SubQ Savant,
// with every quote re-checked word for word against that platform's policy text.
const fs = require('fs'), path = require('path');
const API = 'https://api.subq.ai/v1/responses', MODEL = 'subq-savant-1.4';
const DIR = path.join(__dirname, '_data');
const NAMES = fs.readdirSync(DIR).map(f => f.replace(/\.txt$/, ''));
const norm = s => String(s).replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/[‘’]/g, "'").replace(/[“”]/g, '"')
  .replace(/[*_#>|`]/g, '').replace(/\s+/g, ' ').toLowerCase().trim();
function parseSnapshots(text, loadSource = name => fs.readFileSync(path.join(DIR, name + '.txt'), 'utf8'), depth = 0) {
  const re = /^===\\s*(.*?)\\s*\\|\\s*Privacy Policy\\s*\\|\\s*as of\\s*(\\d{4}-\\d{2}-\\d{2})(?:\\s*\\|\\s*SAME TEXT AS ([A-Za-z]+) (\\d{4}-\\d{2}-\\d{2}))?\\s*===\\s*$/gm;
  const matches = [...text.matchAll(re)];
  return matches.map((m, i) => {
    let body = text.slice(m.index + m[0].length, i + 1 < matches.length ? matches[i + 1].index : text.length);
    // Some archive entries point to an identical snapshot stored under another platform.
    const sourceName = m[3], sourceDate = m[4];
    if (sourceName && sourceDate && depth < 3 && NAMES.includes(sourceName)) {
      const source = parseSnapshots(loadSource(sourceName), loadSource, depth + 1)
        .find(s => s.platform.toLowerCase() === sourceName.toLowerCase() && s.as_of === sourceDate);
      body = source ? source.text : '';
    }
    return { platform: m[1].trim(), as_of: m[2], text: body };
  });
}
const hits = new Map(); // ip -> [timestamps], best-effort limit per warm instance
let active = 0, deep = false;
const MAX_ACTIVE = 4, PER_HOUR = 8;

function sse(res, o) { res.write(JSON.stringify(o) + '\n'); }

module.exports = async (req, res) => {
  if (req.method !== 'POST') { res.statusCode = 405; return res.end('POST only'); }
  const b = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {});
  const question = String(b.question || '').trim();
  const all = b.platforms === 'ALL';
  const picked = all ? NAMES.slice() : [...new Set([].concat(b.platforms || b.platform || []).map(String))];
  res.setHeader('Content-Type', 'application/x-ndjson; charset=utf-8'); res.setHeader('Cache-Control', 'no-store');
  const fail = (msg, code = 400) => { res.statusCode = code; res.end(JSON.stringify({ error: msg }) + '\n'); };
  if (!picked.length || picked.some(p => !NAMES.includes(p))) return fail('Pick at least one platform.');
  if (question.length < 8 || question.length > 300) return fail('Ask a question between 8 and 300 characters.');
  const texts = Object.fromEntries(picked.map(p => [p, fs.readFileSync(path.join(DIR, p + '.txt'), 'utf8')]));
  const snapshots = new Map();
  for (const p of picked) {
    for (const snap of parseSnapshots(texts[p])) snapshots.set(p + '|' + snap.as_of, norm(snap.text));
  }
  const text = picked.map(p => texts[p]).join('\n');
  const toks = Math.round(text.length / 4);
  if (!all && toks > 700000) return fail('That is ' + Math.round(toks / 1000) + 'K tokens; pick fewer platforms (up to about 700K), or choose All 21 platforms.');
  const key = process.env.SUBQ_API_KEY;
  const ip = String(req.headers['x-forwarded-for'] || 'x').split(',')[0].trim();
  const now = Date.now(), list = (hits.get(ip) || []).filter(t => now - t < 3600e3);
  if (list.length >= PER_HOUR) return fail('You have used your live questions for this hour. The saved examples are still open, or try again later.', 429);
  if (active >= MAX_ACTIVE) return fail('Savant is busy with other visitors. Try again in a minute.', 429);
  if (all && deep) return fail('Another visitor is running an all-platform question (they take a few minutes). Try one platform, or try again shortly.', 429);
  list.push(now); hits.set(ip, list); active++; if (all) deep = true;
  const multi = picked.length > 1;
  const prompt = text + `\n\nAbove are the full privacy policy histories of ${all ? 'all 21 platforms' : picked.join(', ')}, captured every six months (blocks start with '=== <platform> | Privacy Policy | as of <date> ===').
Question from a reader: ${question}
RULES: Answer only from the text above. If it does not say, answer that the policy does not say. Do not use the words 'every', 'all', 'always' or 'never' unless a quotation shows it. Name a platform only if a quotation from it supports the statement. Give 2 to 6 evidence quotes copied EXACTLY (under 40 words each) with the platform and the snapshot date of their block${multi ? ', from different platforms where possible' : ''}.
Return ONLY JSON: {"answer": "2-5 plain sentences", "evidence": [{"platform": "name", "as_of": "YYYY-MM-DD", "quote": "exact words"}]}`;
  const t0 = Date.now();
  const hb = setInterval(() => sse(res, { wait: Math.round((Date.now() - t0) / 1000) }), 4000);
  try {
    const headers = { 'Content-Type': 'application/json' };
    if (key) headers.Authorization = 'Bearer ' + key;
    let out = '';
    for (let attempt = 0; attempt < 3 && !out.trim(); attempt++) {
      const r = await fetch(API, { method: 'POST', headers, body: JSON.stringify({ model: MODEL, input: prompt, reasoning: { effort: 'low' }, max_output_tokens: 8000 * (attempt + 1), stream: true }) });
      if (!r.ok) { const e = await r.text(); if (r.status === 429 && attempt < 2) { await new Promise(s => setTimeout(s, 15000)); continue; } throw new Error(r.status === 401 ? 'That key was not accepted by SubQ.' : 'Savant said ' + r.status + ': ' + e.slice(0, 160)); }
      const dec = new TextDecoder(); let buf = '';
      for await (const chunk of r.body) {
        buf += dec.decode(chunk, { stream: true });
        let i; while ((i = buf.indexOf('\n')) >= 0) {
          const line = buf.slice(0, i).trim(); buf = buf.slice(i + 1);
          if (!line.startsWith('data:')) continue;
          try { const ev = JSON.parse(line.slice(5)); if (ev.type === 'response.output_text.delta') out += ev.delta; } catch (_) {}
        }
      }
    }
    clearInterval(hb);
    const m = out.match(/\{[\s\S]*\}/);
    if (!m) throw new Error('Savant did not return an answer in time. Try a more specific question.');
    const j = JSON.parse(m[0]);
    const alias = n => { n = String(n || '').toLowerCase().replace(/[^a-z]/g, ''); return picked.find(p => p.toLowerCase() === n) || (n === 'meta' ? 'Facebook' : (picked.length === 1 ? picked[0] : null)); };
    const ev = (j.evidence || []).map(e => {
      const p = alias(e.platform), as_of = String(e.as_of || '').trim();
      const snapshot = p && /^\d{4}-\d{2}-\d{2}$/.test(as_of) ? snapshots.get(p + '|' + as_of) : null;
      return { platform: p, as_of, quote: e.quote, ok: !!snapshot && norm(e.quote).length > 12 && snapshot.includes(norm(e.quote)) };
    });
    sse(res, { done: true, seconds: Math.round((Date.now() - t0) / 1000), tokens: toks, scope: all ? 'all 21 platforms' : picked.join(', '), answer: j.answer, evidence: ev.filter(e => e.ok), dropped: ev.filter(e => !e.ok).length });
  } catch (e) { clearInterval(hb); sse(res, { error: String(e.message || e) }); }
  finally { active--; if (all) deep = false; res.end(); }
};

module.exports.parseSnapshots = parseSnapshots;
module.exports.norm = norm;
