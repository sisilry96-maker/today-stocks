// 막대(안정 0 ~ 공격 100)로 비중을 정하고, 넣고 뺀 종목까지 합쳐 점수를 매긴다. 점수는 성향에 맞는지이지 수익 예측이 아니다.
(function (root) {
  const ORDER = ['QQQ', 'QLD', 'SCHD', 'GLDM', 'SGOV', 'TLT'];
  // 막대 위치별 비중. 사이 값은 이어서 계산. 공격 쪽으로 갈수록 QLD(나스닥 2배)가 늘어난다
  const STOPS = [
    [0, [10, 0, 20, 10, 50, 10]],
    [50, [35, 0, 20, 15, 20, 10]],
    [80, [25, 20, 20, 15, 10, 10]],
    [100, [20, 35, 15, 15, 5, 10]]];
  const START = { 안정형: 0, 균형형: 50, 적극형: 80 };
  const LIMIT = { 안정형: .2, 균형형: .35, 적극형: .5 };      // 폭락 때 견딜 만한 하락
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));

  function base(risk) {
    risk = clamp(risk, 0, 100); let i = 1; while (i < STOPS.length - 1 && risk > STOPS[i][0]) i++;
    const [x0, a] = STOPS[i - 1], [x1, b] = STOPS[i], t = (risk - x0) / (x1 - x0);
    return ORDER.map((s, k) => [s, a[k] + (b[k] - a[k]) * t]);
  }
  // 합이 꼭 100이 되게 정수로 맞춤
  function round(L) {
    const sum = L.reduce((a, x) => a + x[1], 0); if (!sum) return [];
    const R = L.map(([s, w]) => { const v = w / sum * 100, f = Math.floor(v + 1e-9); return [s, f, v - f]; }); let left = 100 - R.reduce((a, x) => a + x[1], 0);
    for (const x of [...R].sort((a, b) => b[2] - a[2])) if (left-- > 0) x[1]++;
    return R.filter(x => x[1] > 0).map(x => [x[0], x[1]]);
  }
  // p: {risk, off:[뺀 기본 종목], add:[{s, w}]}
  function weights(p) {
    const add = p.add.map(x => [x.s, x.w]), used = Math.min(100, add.reduce((a, x) => a + x[1], 0));
    const b = base(p.risk).filter(x => !p.off.includes(x[0]) && x[1] > 0), sum = b.reduce((a, x) => a + x[1], 0);
    return round([...b.map(([s, w]) => [s, w / sum * (100 - used)]), ...add]).sort((a, b) => b[1] - a[1]);
  }
  // info(s): {name, loss 폭락 때 예상 하락 0~1, vol, lev, etf}  week(s): 주간 수익률 배열(없는 주는 null) 또는 null
  // own: 막대로 짠 것이 아니라 실제로 가진 주식일 때
  function score(W, me, info, week, own) {
    const type = me ? me.type : '균형형', limit = LIMIT[type], may = me && me.lev ? 20 : 0;
    const X = W.map(([s, w]) => ({ s, w: w / 100, ...info(s) })), fix = [];
    const crash = X.reduce((a, x) => a + x.w * x.loss, 0);
    let fall = 40 * clamp(1 - (crash - limit) / .3);
    const timid = type !== '안정형' && crash < limit * .3; if (timid) fall -= 10;
    const single = X.filter(x => !x.etf || (x.lev !== 1 && !['QLD', 'SSO', 'TQQQ'].includes(x.s))).sort((a, b) => b.w - a.w), top = single[0], all = single.reduce((a, x) => a + x.w, 0);
    const focus = 25 * clamp(1 - Math.max(0, (top ? top.w : 0) - .1) / .4 - Math.max(0, all - .3) / .7 * .5);
    const L = X.filter(x => x.lev !== 1), lev = L.reduce((a, x) => a + x.w * (['QLD', 'SSO'].includes(x.s) ? 1 : 1.5), 0) * 100, real = L.reduce((a, x) => a + x.w, 0) * 100;
    const boost = 20 * clamp(1 - Math.max(0, lev - may) / 30);
    // 분산: 따로 볼 때 흔들림의 합 ÷ 합쳤을 때 흔들림. 같이 움직이면 1, 서로 덜어 주면 커진다
    const S = X.map(x => ({ ...x, r: week(x.s) })).filter(x => x.r && x.r.filter(v => v != null).length >= 26);
    let spread = 0, twin = null;
    if (S.length > 1) {
      const sd = a => { const m = a.reduce((x, y) => x + y, 0) / a.length; return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / a.length); };
      const cor = (a, b) => { const A = [], B = []; a.forEach((v, i) => { if (v != null && b[i] != null) { A.push(v); B.push(b[i]); } }); if (A.length < 26) return .5; const p = sd(A), q = sd(B); if (!p || !q) return 0; const m = A.reduce((x, y) => x + y, 0) / A.length, n = B.reduce((x, y) => x + y, 0) / B.length; return A.reduce((x, v, i) => x + (v - m) * (B[i] - n), 0) / A.length / p / q; };
      const v = S.map(x => sd(x.r.filter(y => y != null))); let sum = 0, tot = 0, best = .85;
      S.forEach((x, i) => { sum += x.w * v[i]; S.forEach((y, j) => { const c = i === j ? 1 : cor(x.r, y.r); tot += x.w * y.w * v[i] * v[j] * c; if (i < j && c > best && x.w >= .05 && y.w >= .05 && !(ORDER.includes(x.s) && ORDER.includes(y.s))) { best = c; twin = [x, y]; } }); });
      spread = tot > 0 ? 15 * clamp((sum / Math.sqrt(tot) - 1) / .3) : 0;
    }
    const pc = x => Math.round(x * 100) + '%';
    const big = X.filter(x => own || !ORDER.includes(x.s)).sort((a, b) => b.w * b.loss - a.w * a.loss)[0], cut = big && big.w * big.loss > crash * .25;   // 넣은 종목이 원인이면 막대가 아니라 그 종목을 줄이라고 한다
    if (crash > limit && fall < 36) fix.push([40 - fall, `폭락 때 ${pc(crash)} 떨어질 수 있어요. ${type}은 ${pc(limit)} 안쪽이 좋아요. ${cut ? big.name + ' 비중을 줄여 보세요.' : own ? 'SGOV 같은 현금 상품을 섞어 보세요.' : '막대를 안정 쪽으로 옮겨 보세요.'}`]);
    if (timid) fix.push([10, own ? '성향보다 많이 안전해요. 지수 ETF를 조금 늘려도 돼요.' : '성향보다 많이 안전해요. 막대를 공격 쪽으로 조금 옮겨도 돼요.']);
    if (lev > may) fix.push([20 - boost, may ? `레버리지·인버스가 ${Math.round(real)}%예요. QLD 같은 지수 2배 상품만 20% 아래로 두세요.` : `${me ? type : '테스트 전'}에는 레버리지를 넣지 않는 게 좋아요. 지금 ${Math.round(real)}%예요.`]);
    if (focus < 24.5) fix.push([25 - focus, top.w > .1 ? `${top.name} 비중이 ${pc(top.w)}예요. 한 종목은 10% 아래가 좋아요.` : `개별 종목이 모두 ${pc(all)}예요. 30% 아래가 좋아요.`]);
    if (spread < 9 || twin) fix.push([15 - spread, twin ? `${twin[0].name}, ${twin[1].name} 둘은 거의 같이 움직여요. 하나만 두거나 국채와 금을 섞어 보세요.` : '비슷하게 움직이는 것끼리 모여 있어요. 국채나 금을 섞어 보세요.']);
    const total = Math.round(fall + focus + boost + spread);
    return { total, crash, parts: [['하락 견디기', fall, 40], ['한 종목 쏠림', focus, 25], ['레버리지', boost, 20], ['나눠 담기', spread, 15]].map(x => [x[0], Math.round(x[1]), x[2]]),
      word: total >= 85 ? '성향에 잘 맞아요' : total >= 65 ? '조금 손보면 좋아요' : '성향보다 위험해요', tone: total >= 85 ? 'ok' : total >= 65 ? 'warn' : 'bad', fix: fix.sort((a, b) => b[0] - a[0]).map(x => x[1]) };
  }
  // 폭락 때 예상 하락으로 지금 계좌의 성향을 부른다
  const kind = crash => crash <= .2 ? '안정형' : crash <= .35 ? '균형형' : crash <= .5 ? '적극형' : '초공격형';
  // 줄여 본 모습: 레버리지·인버스는 합쳐 20%, 한 종목은 20%까지. 남는 몫은 SGOV
  function trim(W, info) {
    const X = W.map(([s, w]) => ({ s, w, ...info(s) })), lev = X.filter(x => x.lev !== 1).reduce((a, x) => a + x.w, 0), cut = [];
    if (lev > 20.5) cut.push(['레버리지', lev, 20]);
    let left = 0; const out = X.map(x => { let w = x.lev !== 1 && lev > 20.5 ? x.w * 20 / lev : x.w; if (!x.etf && w > 20.5) { cut.push([x.name, w, 20]); w = 20; } left += x.w - w; return [x.s, w]; });
    const g = out.find(x => x[0] === 'SGOV'); if (left > 0) g ? g[1] += left : out.push(['SGOV', left]);
    return { W: out, cut };
  }
  const api = { kind, trim, ORDER, START, LIMIT, base, weights, score };
  if (typeof module !== 'undefined') module.exports = api; else root.Port = api;
})(this);
