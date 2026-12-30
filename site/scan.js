// 증권 앱 캡처에서 종목·수량·평단가 읽기. 글자 읽기(Tesseract)도 휴대폰 안에서 돌고 사진은 어디에도 보내지 않는다.
(function (root) {
  const norm = t => t.toLowerCase().replace(/[^0-9a-z가-힣&]/g, ''), isK = s => /\.K[SQ]$/.test(s);
  const SKIP = new Set('ETF ETN USD KRW ALL NOW PM AM LTE WIFI NEW TOP MY CMA ISA IRP PER EPS ROE'.split(' '));
  // '1,257.000'처럼 쉼표를 점으로 잘못 읽은 것까지 숫자로
  function num(t) {
    t = t.replace(/[^\d.,]/g, '').replace(/[.,]+$/, '').replace(/^[.,]+/, '').replace(/[.,]{2,}/g, ','); if (!/\d/.test(t)) return null;
    if (/^\d{1,3}([.,]\d{3})+$/.test(t)) return +t.replace(/[.,]/g, '');
    return +t.replace(/,/g, '') || null;
  }
  function far(a, b, max) {                              // 글자 몇 개가 다른지
    if (Math.abs(a.length - b.length) > max) return 9; let p = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) { const q = [i]; for (let j = 1; j <= b.length; j++) q[j] = Math.min(p[j] + 1, q[j - 1] + 1, p[j - 1] + (a[i - 1] !== b[j - 1])); p = q; } return p[b.length];
  }
  const near = (a, b, r) => Math.abs(a / b - 1) <= r;
  function lines(W) {
    const L = []; for (const w of [...W].sort((a, b) => a.y0 + a.y1 - b.y0 - b.y1)) { const m = (w.y0 + w.y1) / 2, l = L.find(l => Math.abs(l.y - m) < Math.max(l.h, w.y1 - w.y0) * .5); if (l) l.w.push(w); else L.push({ y: m, h: w.y1 - w.y0, w: [w] }); }
    for (const l of L) l.w.sort((a, b) => a.x0 - b.x0); return L.sort((a, b) => a.y - b.y);
  }
  // K: 한글로 읽은 낱말, E: 영어로 읽은 낱말 {t,x0,y0,x1,y1,c}. ctx: {rows, krw, tint(칸)} tint: 빨강 1, 파랑 -1, 모름 0
  function read(K, E, ctx) {
    const byName = new Map(), byCode = new Map(); for (const x of ctx.rows) { if (!byName.has(norm(x.name))) byName.set(norm(x.name), x); byCode.set(x.s.replace(/\.K[SQ]$/, ''), x); }
    const A = [];
    for (const l of lines(K)) for (let i = 0; i < l.w.length; i++) {
      let hit = null; for (let n = Math.min(6, l.w.length - i); n > 0 && !hit; n--) {
        const P = l.w.slice(i, i + n); if (P.some((w, k) => k && w.x0 - P[k - 1].x1 > l.h * 1.6)) continue; const k = norm(P.map(w => w.t).join('')); if (k.length < 2 || !/[가-힣]/.test(k)) continue;
        const x = byName.get(k); if (x) hit = { x, ok: true }; else if (k.length >= 5) { const c = []; for (const [m, y] of byName) { if (!/[가-힣]/.test(m)) continue; const d = far(k, m, 2); if (d <= 2) c.push([d, y]); } c.sort((a, b) => a[0] - b[0]); if (c.length) hit = { x: c[0][1], alt: c.slice(1, 4).map(z => z[1]), ok: false }; }
        if (hit) { A.push({ ...hit, y: l.y, h: l.h, x0: P[0].x0 }); i += n - 1; }
      }
    }
    for (const w of E) { const t = w.t.replace(/[^A-Za-z0-9]/g, ''); if (!/^[A-Z]{2,5}$/.test(t) && !/^\d{6}$/.test(t) || SKIP.has(t) || w.c < 50) continue; const x = byCode.get(t); if (x && !A.some(a => Math.abs(a.y - (w.y0 + w.y1) / 2) < a.h * 2.2 && a.ok)) A.push({ x, ok: true, tick: true, y: (w.y0 + w.y1) / 2, h: w.y1 - w.y0, x0: w.x0 }); }
    A.sort((a, b) => a.y - b.y); const H = Math.max(0, ...K.map(w => w.y1)) + 1, seen = new Map();
    A.forEach((a, i) => {
      const py = i ? A[i - 1].y : -1e9, ny = i < A.length - 1 ? A[i + 1].y : H + 1e6;
      let best = null; for (const x of [a.x, ...(a.alt || [])]) for (const [y0, y1] of [[a.y - a.h * .8, ny - a.h * .8], [Math.max((py + a.y) / 2, a.y - a.h * 5), Math.min((a.y + ny) / 2, a.y + a.h * 5)]]) { const r = block(K.filter(w => { const m = (w.y0 + w.y1) / 2; return m >= y0 && m < y1; }), x, ctx); r.x = x; r.a_ok = a.ok || r.fit; if (!best || r.pts > best.pts) best = r; }
      if (!best.qty && best.pct == null && !best.label || !a.ok && !best.fit) return;
      const o = { s: best.x.s, qty: best.qty || null, avg: best.avg || null, sure: !!(best.a_ok && best.fit && best.avg && best.checked), pts: best.pts }; if (!o.qty && !o.avg) return;
      if (!seen.has(o.s) || seen.get(o.s).pts < o.pts) seen.set(o.s, o);
    });
    return [...seen.values()].map(({ pts, ...o }) => o);
  }
  function block(W, x, ctx) {
    const N = [], p = x.p, rate = isK(x.s) ? 1 : ctx.krw; let qty = null, pct = null, label = null, sign = 0, dot = true;
    for (const l of lines(W)) {
      const text = l.w.map(w => w.t).join(' '), tag = /평균|평단|매입가|매입단가/.test(text.replace(/\s/g, ''));
      l.w.forEach((w, i) => {
        const v = num(w.t); if (v == null) return; const next = l.w[i + 1]?.t || '', neg = /^[(]?[-−–—~]/.test(w.t) || /^[-−–—▼]$/.test(l.w[i - 1]?.t || ''), pos = /^[(]?[+▲]/.test(w.t);
        if (/%/.test(w.t) || /^%/.test(next)) { if (pct == null && v < 20000) { pct = v; dot = /\d[.,]\d/.test(w.t); sign = ctx.tint?.(w) || (neg ? -1 : pos ? 1 : N.length && N[N.length - 1].l === l ? N[N.length - 1].sg : 0); } return; }
        if (/\d주/.test(w.t) || /^주/.test(next)) { if (tag) return; const q = +w.t.replace(/[^\d.,]/g, '').replace(/,(?=\d{3}(\D|$))/g, '').replace(/,/g, '.'); if (q > 0 && qty == null) qty = q; return; }
        N.push({ v, l, sg: neg ? -1 : pos ? 1 : 0, money: /[원$]/.test(w.t) }); if (tag && label == null && !neg && !pos) label = v;
      });
    }
    const worth = q => N.some(n => near(n.v, q * p, .08) || rate > 1 && near(n.v, q * p * rate, .08)); let fit = qty != null && worth(qty);
    if (!fit) for (const n of N) if (!n.sg && !n.money && n.v < 1e6 && Number.isInteger(n.v) && !near(n.v, p, .001) && worth(n.v)) { if (n.v === 1 && N.length < 4) continue; qty = n.v; fit = true; break; }
    // 수익률의 점을 놓치기 쉬워서(27.3 → 273) 평가금액과 손익으로 다시 계산해 맞춰 본다
    let checked = false, exact = false; if (fit && pct != null) { const v = N.find(n => !n.sg && (near(n.v, qty * p, .08) || near(n.v, qty * p * rate, .08))), g = v && N.filter(n => n !== v && n.v < v.v * 50).map(n => { const d = (sign || n.sg) * n.v; return d && v.v - d > 0 ? Math.abs(d / (v.v - d)) * 100 : null; }).filter(z => z != null); const gap = z => Math.min(...[1, 10, 100].map(k => Math.abs(pct / k - z))), hit = g && g.sort((a, b) => gap(a) - gap(b))[0]; if (hit != null && gap(hit) <= Math.max(.12, hit * .02)) { pct = hit; checked = true; } }
    if (!checked && pct != null && !dot) pct /= pct >= 1000 ? 100 : 10;
    let avg = null; if (pct != null && sign !== 0) { avg = p / (1 + sign * pct / 100); if (!(avg > 0) || avg > p * 50) avg = null; }
    if (label && (rate === 1 || label < p * 50)) avg = !avg || near(label, avg, .1) || !N.some(n => near(n.v, avg, .03)) ? label : avg; else if (label && rate > 1) avg = avg || label / rate;
    if (avg) { const e = N.filter(n => !n.sg && near(n.v, avg, .03) && !near(n.v, p, .0005)).sort((a, b) => Math.abs(a.v - avg) - Math.abs(b.v - avg))[0]; if (e) { avg = e.v; exact = true; } }
    return { qty, pct, label, avg: avg && +avg.toPrecision(6), fit, checked: checked || label != null || !!exact, pts: (qty ? 1 : 0) + (pct != null ? 1 : 0) + (avg ? 1 : 0) + (fit ? 3 : 0) };
  }

  let lib = null, base = ''; const words = d => (d.blocks || []).flatMap(b => b.paragraphs.flatMap(p => p.lines.flatMap(l => l.words))).map(w => ({ t: w.text, c: w.confidence, ...w.bbox }));
  async function photo(file, ctx, say) {
    base ||= new URL('ocr/', location.href).href;
    lib ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = base + 'tesseract.min.js'; s.onload = ok; s.onerror = () => { lib = null; no(new Error('load')); }; document.head.append(s); }); await lib;
    const img = await createImageBitmap(file), k = Math.min(1290 / img.width, Math.sqrt(12e6 / (img.width * img.height)), 2), c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0, c.width, c.height); const D = g.getImageData(0, 0, c.width, c.height), col = D.data.slice(), px = D.data; let sum = 0;
    for (let i = 0; i < px.length; i += 4) { const v = px[i] * .3 + px[i + 1] * .59 + px[i + 2] * .11; sum += v; px[i] = px[i + 1] = px[i + 2] = v; }
    if (sum / (px.length / 4) < 110) for (let i = 0; i < px.length; i += 4) px[i] = px[i + 1] = px[i + 2] = 255 - px[i]; g.putImageData(D, 0, 0);
    const tint = w => { let r = 0, b = 0; for (let y = w.y0; y < w.y1; y += 2) for (let x = w.x0; x < w.x1; x += 2) { const i = (y * c.width + x) * 4, d = col[i] - col[i + 2]; if (d > 60) r++; else if (d < -60) b++; } return r + b < 8 ? 0 : r > b * 2 ? 1 : b > r * 2 ? -1 : 0; };
    const opt = { workerPath: base + 'worker.min.js', corePath: base + 'tesseract-core-simd-lstm.wasm.js', langPath: base.replace(/\/$/, ''), gzip: false, workerBlobURL: false }, out = {};
    say('글자를 읽는 중이에요'); const W = await Tesseract.createWorker('kor', 1, opt);
    try { for (const l of ['kor', 'eng']) { if (l === 'eng') await W.reinitialize('eng', 1); await W.setParameters({ tessedit_pageseg_mode: l === 'kor' ? '6' : '11' }); out[l] = words((await W.recognize(c, {}, { blocks: true })).data); } } finally { await W.terminate(); }
    return read(out.kor, out.eng, { ...ctx, tint });
  }
  const api = { read, num, photo };
  if (typeof module !== 'undefined') module.exports = api; else root.Scan = api;
})(this);
