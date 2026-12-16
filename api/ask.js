// Live question about ONE platform's full policy history, answered by SubQ Savant,
// with every quote re-checked word for word against that platform's policy text.
const fs = require('fs'), path = require('path');
const API = 'https://api.subq.ai/v1/responses', MODEL = 'subq-savant-1.4';
const DIR = path.join(__dirname, '_data');
const NAMES = fs.readdirSync(DIR).map(f => f.replace(/\.txt$/, ''));
const norm = s => String(s).replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/[‘’]/g, "'").replace(/[“”]/g, '"')
  .replace(/[*_#>|`]/g, '').replace(/\s+/g, ' ').toLowerCase().trim();
const hits = new Map(); // ip -> [timestamps], best-effort limit per warm instance
let active = 0;
const MAX_ACTIVE = 4, PER_HOUR = 8;

function sse(res, o) { res.write(JSON.stringify(o) + '\n'); }

module.exports = async (req, res) => {
  if (req.method !== 'POST') { res.statusCode = 405; return res.end('POST only'); }
  const b = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {});
  const platform = String(b.platform || ''), question = String(b.question || '').trim();
  res.setHeader('Content-Type', 'application/x-ndjson; charset=utf-8'); res.setHeader('Cache-Control', 'no-store');
  const fail = (msg, code = 400) => { res.statusCode = code; res.end(JSON.stringify({ error: msg }) + '\n'); };
  if (!NAMES.includes(platform)) return fail('Unknown platform.');
  if (question.length < 8 || question.length > 300) return fail('Ask a question between 8 and 300 characters.');
  const key = process.env.SUBQ_API_KEY;
  const ip = String(req.headers['x-forwarded-for'] || 'x').split(',')[0].trim();
  const now = Date.now(), list = (hits.get(ip) || []).filter(t => now - t < 3600e3);
  if (list.length >= PER_HOUR) return fail('Hourly limit reached for this visitor. Try again later.', 429);
  if (active >= MAX_ACTIVE) return fail('Savant is busy with other visitors. Try again in a minute.', 429);
  list.push(now); hits.set(ip, list); active++;
  const text = fs.readFileSync(path.join(DIR, platform + '.txt'), 'utf8');
  const prompt = text + `\n\nAbove is the full privacy policy history of ${platform}, captured every six months (blocks start with '=== ${platform} | Privacy Policy | as of <date> ===').
Question from a reader: ${question}
RULES: Answer only from the text above. If it does not say, answer that the policy does not say. Do not use the words 'every', 'all', 'always' or 'never' unless a quote shows it. Mention dates only if a quote shows them. Give 1 to 4 evidence quotes copied EXACTLY (under 40 words each) with the snapshot date of their block.
Return ONLY JSON: {"answer": "2-4 plain sentences", "evidence": [{"as_of": "YYYY-MM-DD", "quote": "exact words"}]}`;
  const t0 = Date.now();
  const hb = setInterval(() => sse(res, { wait: Math.round((Date.now() - t0) / 1000) }), 4000);
  try {
    const headers = { 'Content-Type': 'application/json' };
    if (key) headers.Authorization = 'Bearer ' + key;
    let out = '';
    for (let attempt = 0; attempt < 3 && !out.trim(); attempt++) {
      const r = await fetch(API, { method: 'POST', headers, body: JSON.stringify({ model: MODEL, input: prompt, reasoning: { effort: 'low' }, max_output_tokens: 8000 * (attempt + 1), stream: true }) });
      if (!r.ok) { const e = await r.text(); if (r.status === 429 && attempt < 2) { await new Promise(s => setTimeout(s, 8000)); continue; } throw new Error('Savant said ' + r.status + ': ' + e.slice(0, 160)); }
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
    const hay = norm(text);
    const ev = (j.evidence || []).map(e => ({ as_of: e.as_of, quote: e.quote, ok: norm(e.quote).length > 12 && hay.includes(norm(e.quote)) }));
    sse(res, { done: true, seconds: Math.round((Date.now() - t0) / 1000), tokens: Math.round(text.length / 4), answer: j.answer, evidence: ev.filter(e => e.ok), dropped: ev.filter(e => !e.ok).length });
  } catch (e) { clearInterval(hb); sse(res, { error: String(e.message || e) }); }
  finally { active--; res.end(); }
};
