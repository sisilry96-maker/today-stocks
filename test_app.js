const { advise, average } = require('./site/advice.js'), A = require('assert');
const s = o => ({ p: 100, ma: 90, hi: 120, vol: .3, lev: 1, etf: 0, ...o });
const b = (o, avg, w = null, m = '횡보') => advise(s(o), avg, w, m).badge;
A.equal(b({}, 80), '보유');
A.equal(b({}, 120), '보유');
A.equal(b({ ma: 110 }, 120), '추가 매수 보류');
A.equal(b({ ma: 110 }, 80), '일부 매도 검토');
A.equal(b({ lev: 2, etf: 1 }, 120), '지켜보기');
A.equal(b({ lev: 2, etf: 1, ma: 110 }, 80), '이익 챙기기');
A.equal(b({ lev: 2, etf: 1, ma: 110 }, 110), '더 사지 않기');
A.equal(b({ lev: 2, etf: 1, ma: 110 }, 200), '반등 때 줄이기');
A.equal(b({ lev: -1, etf: 1 }, 80), '정리 검토');
A.equal(b({ etf: 1, vol: .2, ma: 110 }, 120), '조금씩 사기');
A.equal(b({ etf: 1, vol: .2 }, 120), '나눠 사기');
A.equal(b({ etf: 1, vol: .5 }, 120), '보유');
A.equal(b({ etf: 1, vol: .5, ma: 110 }, 120), '기다리기');
A.equal(b({ etf: 1, vol: .01, ma: 101 }, 101), '보유');
A.equal(b({ ma: null }, 80), '판단 보류');
A.ok(advise(s({}), 80, .5, '횡보').more.some(x => x.includes('50%')));
A.ok(!advise(s({ etf: 1 }), 80, .9, '횡보').more.some(x => x.includes('90%')));   // 지수 ETF는 쏠림 경고 없음
A.ok(advise(s({}), 80, null, '하락').more.some(x => x.includes('하락장')));
A.ok(Math.abs(advise(s({}), 125, null).need - .25) < 1e-9);
A.equal(average(100, 10, 50, 10), 75);
const { judge, PORT } = require('./site/profile.js'), L = { type: '적극형', lev: true }, N = { type: '균형형', lev: false };
const c = (o, avg, me, share) => advise(s({ lev: 2, etf: 1, ...o }), avg, null, '횡보', me, share).badge;
A.equal(c({}, 80, N), '이익일 때 정리');
A.equal(c({}, 120, N), '반등 때 정리');
A.equal(c({ ma: 110 }, 120, N), '더 사지 않기');
A.equal(c({}, 80, L), '보유');
A.equal(c({ index: 1 }, 120, L, .1), '나눠 사기');
A.equal(c({ index: 1 }, 120, null, .1), '보유');             // 질문에 답하기 전에는 레버리지를 더 사라고 하지 않는다
A.equal(c({ index: 1 }, 120, L, .2), '보유');
A.equal(c({ index: 1, ma: 110 }, 120, L, .1), '기다리기');
A.equal(c({ index: 1 }, 120, L, .6), '오를 때 줄이기');
A.equal(c({ ma: 110 }, 120, L, .6), '반등 때 줄이기');
A.equal(c({ ma: 110 }, 80, L, .6), '이익일 때 줄이기');
for (const g of [50, 100, 300]) for (const ma of [90, 110, null]) for (const sh of [undefined, .1, .6]) for (const m of [null, N, L]) if (!(m === L && sh === .1)) A.notEqual(c({ index: 1, ma }, g, m, sh), '나눠 사기');
A.deepEqual([judge([3, 3, 3, 3, 3]).type, judge([3, 3, 3, 3, 3]).lev], ['적극형', true]);
A.deepEqual([judge([3, 2, 2, 2, 3]).type, judge([3, 2, 2, 2, 3]).lev], ['적극형', true]);
for (let i = 0; i < 5; i++) { const a = [3, 3, 3, 3, 3]; a[i] = 1; A.equal(judge(a).lev, false); A.equal(judge(a).no.length, 1); }   // 하나만 모자라도 레버리지 안 됨
A.equal(judge([0, 3, 3, 3, 3]).type, '안정형');
A.equal(judge([3, 0, 3, 3, 3]).type, '안정형');
A.equal(judge([1, 1, 1, 1, 1]).type, '안정형');
A.equal(judge([2, 2, 2, 2, 2]).type, '균형형');
A.equal(judge([1, 3, 3, 3, 3]).type, '안정형');
A.equal(judge([3, 3, 0, 3, 3]).type, '안정형');
A.ok(judge([0, 3, 3, 3, 3]).soon && !judge([1, 3, 3, 3, 3]).soon);
for (const [k, p] of Object.entries(PORT)) { A.equal(p.w.reduce((a, x) => a + x[1], 0), 100); A.equal(p.w.some(x => x[0] === 'QLD'), k === '적극형'); }
let n = 0; for (let i = 0; i < 1024; i++) { const a = [0, 1, 2, 3, 4].map(k => (i >> (2 * k)) & 3), j = judge(a); if (j.lev) { n++; A.equal(j.type, '적극형'); } else A.notEqual(j.type, '적극형'); }
A.equal(judge([1, 2]), null);
// 포트폴리오 점수
const P = require('./site/portfolio.js'), LOSS = { QQQ: .6, QLD: .95, SCHD: .35, GLDM: .14, SGOV: 0, TLT: 0, NVDA: .95, KO: .35, TSLL: .95 };
const inf = s => ({ name: s, loss: LOSS[s], vol: .2, lev: ['QLD', 'TSLL'].includes(s) ? 2 : 1, etf: !['NVDA', 'KO'].includes(s) }), pts = (m, me) => P.score(P.weights({ risk: 50, off: [], add: [], ...m }), me, inf, () => null);
for (const [k, p] of Object.entries(PORT)) A.deepEqual(P.weights({ risk: P.START[k], off: [], add: [] }).map(x => x.join()).sort(), p.w.map(x => x.join()).sort());   // 막대 시작 자리 = 추천 비중
let q = 0; for (let k = 0; k <= 100; k += 5) { const W = P.weights({ risk: k, off: [], add: [{ s: 'NVDA', w: 15 }] }), n = W.find(x => x[0] === 'QLD')?.[1] || 0; A.equal(W.reduce((a, x) => a + x[1], 0), 100); A.equal(W.find(x => x[0] === 'NVDA')[1], 15); A.ok(n >= q); q = n; }   // 공격 쪽일수록 QLD가 는다
A.ok(!P.weights({ risk: 80, off: ['QLD'], add: [] }).some(x => x[0] === 'QLD'));
A.deepEqual(P.weights({ risk: 0, off: P.ORDER, add: [] }), []);
A.deepEqual(P.weights({ risk: 0, off: P.ORDER, add: [{ s: 'KO', w: 10 }] }), [['KO', 100]]);
A.ok(pts({ add: [{ s: 'NVDA', w: 40 }] }, N).total < pts({ add: [{ s: 'NVDA', w: 10 }] }, N).total);
A.ok(pts({ risk: 100 }, N).total < pts({ risk: 80 }, L).total);
A.ok(pts({ risk: 80 }, N).fix.some(x => x.includes('레버리지')) && !pts({ risk: 80 }, L).fix.some(x => x.includes('레버리지')));
A.ok(pts({ add: [{ s: 'TSLL', w: 20 }], risk: 50 }, L).fix.some(x => x.includes('레버리지')));
A.ok(pts({ add: [{ s: 'NVDA', w: 40 }] }, N).fix.some(x => x.includes('NVDA 비중을 줄여')));
{ const z = P.score([['NVDA', 100]], N, inf, () => null); A.ok(z.total >= 0 && z.total < 40 && z.tone === 'bad'); }
{ const a = Array.from({ length: 60 }, (_, i) => Math.sin(i * 7)), f = P.score([['NVDA', 50], ['KO', 50]], N, inf, s => a.map(v => s === 'KO' ? v * .9 : v)); A.ok(f.parts[3][1] === 0 && f.fix.some(x => x.includes('같이 움직여요'))); }
// 가진 주식: 성향 이름과 줄여 본 모습
A.deepEqual([.1, .3, .45, .7].map(P.kind), ['안정형', '균형형', '적극형', '초공격형']);
{ const W = [['TSLL', 50], ['QLD', 20], ['NVDA', 30]], z = P.trim(W, inf); A.ok(Math.abs(z.W.reduce((a, x) => a + x[1], 0) - 100) < 1e-9); A.equal(z.cut.length, 2); A.ok(P.score(z.W, L, inf, () => null, true).total > P.score(W, L, inf, () => null, true).total); A.ok(P.score(W, L, inf, () => null, true).fix.every(x => !x.includes('막대'))); }
A.equal(P.trim([['QQQ', 90], ['QLD', 10]], inf).cut.length, 0);
// 캡처 읽기: 낱말 위치만 흉내 내서 확인
{ const Z = require('./site/scan.js'); A.deepEqual(['2,637.000', '1,753,000', '42.5', '$1,874.00', '-49.86%', '원'].map(Z.num), [2637000, 1753000, 42.5, 1874, 49.86, null]);
  const w = (t, x, y) => ({ t, x0: x, x1: x + t.length * 10, y0: y, y1: y + 20, c: 90 }), ctx = { krw: 1300, rows: [{ s: '009150.KS', name: '삼성전기', p: 879000 }, { s: 'QLD', name: 'QLD (나스닥 2배)', p: 76.4 }] };
  const one = (K, E = []) => Z.read(K, E, ctx)[0];
  const a = one([w('삼성', 0, 0), w('전기', 22, 0), w('2,637.000원', 300, 0), w('3주', 0, 30), w('-2,622,000원', 250, 30), w('(49.9%)', 380, 30)]); A.ok(a.s === '009150.KS' && a.qty === 3 && Math.abs(a.avg / 1753000 - 1) < .002 && a.sure);
  const b = one([w('4,221,100원', 300, 0), w('42.5주', 0, 30), w('+905,000원', 250, 30), w('(273%)', 380, 30)], [w('QLD', 0, 0)]); A.ok(b.s === 'QLD' && b.qty === 42.5 && Math.abs(b.avg / 60 - 1) < .01);   // 점을 놓친 27.3%
  A.deepEqual(Z.read([w('오늘의', 0, 0), w('뉴스', 80, 0)], [w('ETF', 0, 30)], ctx), []); }
console.log(`조언·성향 규칙 통과. 답 조합 1024개 중 레버리지 허용 ${n}개`);
