// 내 주식 조언 규칙. 예측이 아니라 가격 위치·상품 종류·비중으로만 판단한다.
// s: {p 현재가, ma 224일선, hi 1년 고점, vol 연 변동성, lev 배수(인버스는 음수), etf}  avg: 평단가  w: 내 주식에서 차지하는 비중(0~1, 모르면 null)
(function (root) {
  const pct = x => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x * 100).toFixed(1) + '%';
  function advise(s, avg, w, market, me) {   // me: 성향 {type, lev}, 테스트 전이면 없음
    const gain = s.p / avg - 1, need = avg / s.p - 1, up = s.ma ? s.p >= s.ma : null;
    const out = (badge, tone, why, more = []) => ({ badge, tone, why, more: more.filter(Boolean), gain, need });
    const single = !s.etf || s.lev !== 1;
    const heavy = w != null && w >= .3 && single && `이 종목이 내 주식의 ${Math.round(w * 100)}%예요. 한 종목은 30% 아래가 덜 위험해요.`;
    const back = gain < 0 && `평단가까지 ${pct(need)} 올라야 본전이에요.`;
    const calm = market === '하락' && '시장이 하락장이라 새로 사는 돈은 쉬는 편이 안전해요.';
    if (s.lev < 0) return out('정리 검토', 'bad', '시장이 내려야 버는 상품이라 오래 들고 있을수록 불리해요.', [back, heavy]);
    if (s.lev > 1) {
      const drag = `하루 움직임의 ${s.lev}배로 움직여서, 오르내리기만 반복해도 값이 줄어요.`;
      const fit = me && !me.lev && `${me.type}에는 레버리지가 맞지 않아요.`;
      const much = me && me.lev && w > .2 && `이 종목이 내 주식의 ${Math.round(w * 100)}%예요. 레버리지는 20% 아래로 두세요.`;
      if (gain < 0 && me && me.lev && s.index && up) return out('보유', 'ok', '손실 중이지만 224일선 위예요. 레버리지 20% 안에서만 나눠 사세요.', [back, drag, much, calm]);
      if (gain < 0) return out('추가 매수 금지', 'bad', `${s.lev}배 상품이라 물타기하면 손실이 더 빨리 커져요.`, [fit, back, drag, '본전 근처에 오면 줄이는 걸 먼저 생각해 보세요.', much || heavy]);
      if (fit) return out('정리 검토', 'warn', `${fit} 이익일 때 줄이는 게 좋아요.`, [drag, heavy]);
      if (up === false) return out('일부 매도 검토', 'warn', '이익일 때 줄이기 좋은 자리예요. 224일선 아래로 내려왔어요.', [drag, much || heavy]);
      return out('보유', 'ok', `이익 중이에요. ${s.lev}배 상품이라 비중은 더 키우지 마세요.`, [drag, much || heavy, calm]);
    }
    if (s.etf && s.vol != null && s.vol < .03) return out('보유', 'ok', '현금처럼 보관하는 상품이라 그대로 두면 돼요.', []);
    if (up === null) return out('판단 보류', 'mute', '상장한 지 얼마 안 돼 224일선을 아직 그릴 수 없어요.', [back, heavy]);
    if (s.etf) return up
      ? out('보유', 'ok', '224일선 위예요. 하던 대로 나눠서 모으면 돼요.', [back, calm])
      : out('보유', 'ok', '224일선 아래예요. 한 번에 사지 말고 조금씩 나눠 사세요.', [back, calm]);
    if (gain < 0 && !up) return out('추가 매수 보류', 'warn', '224일선 아래로 내려가는 흐름이에요. 물타기보다 회복 확인이 먼저예요.',
      [back, gain <= -.3 && '손실이 30%를 넘었어요. 지금 처음 봐도 살 종목인지 다시 따져 보세요.', heavy]);
    if (gain < 0) return out('보유', 'ok', '손실 중이지만 224일선 위라 흐름은 살아 있어요. 더 산다면 나눠서 사세요.', [back, heavy, calm]);
    if (!up) return out('일부 매도 검토', 'warn', '이익 중인데 224일선 아래로 내려왔어요. 번 돈 일부는 챙길 때예요.', [heavy]);
    return out('보유', 'ok', '이익 중이고 224일선 위예요. 이 선이 깨지면 다시 판단하세요.', [heavy, calm]);
  }
  // 더 샀을 때 평단가
  const average = (avg, qty, price, add) => (avg * qty + price * add) / (qty + add);
  const api = { advise, average, pct };
  if (typeof module !== 'undefined') module.exports = api; else root.Advice = api;
})(this);
