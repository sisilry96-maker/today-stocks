// 내 주식 조언 규칙. 예측이 아니라 가격 위치·상품 종류·비중으로만 판단한다.
// s: {p 현재가, ma 224일선, hi 1년 고점, vol 연 변동성, lev 배수(인버스는 음수), etf}  avg: 평단가  w: 내 주식에서 차지하는 비중(0~1, 모르면 null)
(function (root) {
  const pct = x => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x * 100).toFixed(1) + '%';
  const LEV = .2;                          // 계좌에서 레버리지는 여기까지
  function advise(s, avg, w, market, me, share) {   // me: 성향 {type, lev}, 테스트 전이면 없음  share: 계좌에서 레버리지가 차지하는 비중(0~1, 모르면 없음)
    const gain = s.p / avg - 1, need = avg / s.p - 1, up = s.ma ? s.p >= s.ma : null;
    const out = (badge, tone, why, more = []) => ({ badge, tone, why, more: more.filter(Boolean), gain, need });
    const single = !s.etf || s.lev !== 1;
    const heavy = w != null && w >= .3 && single && `이 종목이 내 주식의 ${Math.round(w * 100)}%예요. 한 종목은 30% 아래가 덜 위험해요.`;
    const back = gain < 0 && `평단가까지 ${pct(need)} 올라야 본전이에요.`;
    const calm = market === '하락' && '시장이 하락장이라 새로 사는 돈은 쉬는 편이 안전해요.';
    if (s.lev < 0) return out('정리 검토', 'bad', '시장이 내려야 버는 상품이라 오래 들고 있을수록 불리해요.', [back, heavy]);
    if (s.lev > 1) {
      const drag = `하루 움직임의 ${s.lev}배로 움직여서, 오르내리기만 반복해도 값이 줄어요.`, one = !s.index && '종목 하나나 한 업종의 배수 상품은 회사 문제 하나로 크게 무너질 수 있어요. 지수 2배(QLD, SSO)보다 위험해요.';
      const fit = me && !me.lev && `테스트 결과인 ${me.type}에는 레버리지가 맞지 않아요.`, more = [fit, back, one, drag, calm], n = share != null && Math.round(share * 100);
      if (share > LEV) more.unshift(s.index ? '지수 2배는 종목 2배보다 덜 위험하니, 종목 2배 상품이 있으면 그걸 먼저 줄이세요.' : '줄일 때는 지수 2배(QLD, SSO)보다 이런 상품을 먼저 줄이는 게 나아요.');
      if (share > LEV) return up ? out('오를 때 줄이기', 'warn', `레버리지가 계좌의 ${n}%예요. 오르는 흐름이라 지금부터 나눠 줄이기 좋아요.`, more)
        : gain >= 0 ? out('이익일 때 줄이기', 'warn', `레버리지가 계좌의 ${n}%예요. 흐름이 꺾였으니 이익이 남아 있을 때 줄이세요.`, more)
        : out('반등 때 줄이기', 'bad', `레버리지가 계좌의 ${n}%예요. 더 사지 말고 오르는 날 나눠 줄이세요.`, more);
      if (fit) return gain >= 0 ? out('이익일 때 정리', 'warn', '이익이 났을 때 줄이면 마음도 계좌도 편해져요.', more) : up ? out('반등 때 정리', 'warn', '흐름이 살아 있으니 본전 근처에서 줄이는 걸 생각해 보세요.', more) : out('더 사지 않기', 'bad', '내려가는 흐름의 배수 상품이라 물타기하면 손실이 더 빨리 커져요.', more);
      if (up === null) return out('더 사지 않기', 'warn', '상장한 지 얼마 안 돼 흐름을 아직 알 수 없어요.', more);
      if (s.index) return !up ? out('기다리기', 'warn', '224일선 아래예요. 선 위로 올라온 뒤에 나눠 사는 게 덜 위험해요.', more)
        : me && share != null && share < LEV - .02 ? out('나눠 사기', 'ok', `224일선 위이고 레버리지가 계좌의 ${n}%예요. ${LEV * 100}%까지만 나눠 사세요.`, more) : out('보유', 'ok', '224일선 위라 흐름이 좋아요. 비중은 더 키우지 마세요.', more);
      if (gain >= 0) return up ? out('보유', 'ok', '이익 중이고 흐름도 좋아요. 더 사지는 말고 224일선이 깨지면 줄이세요.', more) : out('이익 챙기기', 'warn', '이익 중인데 224일선 아래로 내려왔어요. 일부는 팔아 두세요.', more);
      return up ? out('지켜보기', 'mute', '손실 중이지만 224일선 위로 올라와 있어요. 물타기 없이 회복을 지켜보세요.', more)
        : gain <= -.3 ? out('반등 때 줄이기', 'bad', '손실이 크고 흐름도 아래예요. 본전만 기다리기보다 오르는 날 조금씩 줄이세요.', more) : out('더 사지 않기', 'bad', '내려가는 흐름의 배수 상품이라 물타기하면 손실이 더 빨리 커져요.', more);
    }
    if (s.etf && s.vol != null && s.vol < .03) return out('보유', 'ok', '현금처럼 보관하는 상품이라 그대로 두면 돼요.', []);
    if (up === null) return out('판단 보류', 'mute', '상장한 지 얼마 안 돼 224일선을 아직 그릴 수 없어요.', [back, heavy]);
    if (s.etf) { const wide = s.vol == null || s.vol < .3; return up
      ? wide ? out('나눠 사기', 'ok', '224일선 위예요. 하던 대로 나눠서 모으면 돼요.', [back, calm]) : out('보유', 'ok', '224일선 위예요. 많이 흔들리는 ETF라 비중은 작게 두세요.', [back, calm])
      : wide ? out('조금씩 사기', 'ok', '224일선 아래예요. 한 번에 사지 말고 조금씩 나눠 사세요.', [back, calm]) : out('기다리기', 'warn', '많이 흔들리는 ETF인데 224일선 아래예요. 선 위로 올라오는지 먼저 보세요.', [back, calm]); }
    if (gain < 0 && !up) return out('추가 매수 보류', 'warn', '224일선 아래로 내려가는 흐름이에요. 물타기보다 회복 확인이 먼저예요.',
      [back, gain <= -.3 && '손실이 30%를 넘었어요. 지금 처음 봐도 살 종목인지 다시 따져 보세요.', heavy]);
    if (gain < 0) return out('보유', 'ok', '손실 중이지만 224일선 위라 흐름은 살아 있어요. 더 산다면 나눠서 사세요.', [back, heavy, calm]);
    if (!up) return out('일부 매도 검토', 'warn', '이익 중인데 224일선 아래로 내려왔어요. 번 돈 일부는 챙길 때예요.', [heavy]);
    return out('보유', 'ok', '이익 중이고 224일선 위예요. 이 선이 깨지면 다시 판단하세요.', [heavy, calm]);
  }
  // 더 샀을 때 평단가
  const average = (avg, qty, price, add) => (avg * qty + price * add) / (qty + add);
  const api = { LEV, advise, average, pct };
  if (typeof module !== 'undefined') module.exports = api; else root.Advice = api;
})(this);
