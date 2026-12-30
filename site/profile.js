// 성향 테스트 5문항. 점수로 유형을 정하고, 레버리지는 점수와 별개로 다섯 조건을 모두 넘어야 허용한다.
(function (root) {
  const Q = [
    { q: '이 돈은 언제 쓸 예정인가요?', a: ['1년 안에', '1~3년 뒤', '3~5년 뒤', '5년 넘게 안 써요'], need: 3, no: '5년 안에 쓸 돈이라 크게 떨어지면 회복을 기다릴 시간이 부족해요.' },
    { q: '이 돈을 절반 잃으면 생활이 어떻게 되나요?', a: ['바로 어려워져요', '꽤 빠듯해져요', '조금 불편해요', '지장 없어요'], need: 2, no: '절반을 잃으면 생활이 흔들리는 돈이에요.' },
    { q: '산 주식이 한 달 만에 30% 떨어지면?', a: ['전부 팔아요', '일부 팔아요', '그대로 기다려요', '계획대로 더 사요'], need: 2, no: '크게 떨어졌을 때 팔 가능성이 커서 손실이 굳어지기 쉬워요.' },
    { q: '주식이나 ETF를 직접 사 본 지 얼마나 됐나요?', a: ['처음이에요', '1년이 안 됐어요', '1~3년', '3년 넘었어요'], need: 2, no: '큰 하락을 겪어 본 경험이 아직 적어요.' },
    { q: '나스닥 2배 상품은 본전까지 4년 넘게 걸린 적이 있어요. 기다릴 수 있나요?', a: ['못 기다려요', '1년까지는요', '2~3년은요', '4년 넘어도요'], need: 3, no: '2배 상품의 긴 회복 기간을 기다리기 어려워요.' }
  ];
  const ok = a => Array.isArray(a) && a.length === Q.length && a.every(x => Number.isInteger(x) && x >= 0 && x < 4);
  function judge(a) {
    if (!ok(a)) return null;
    const no = Q.filter((q, i) => a[i] < q.need).map(q => q.no), sum = a.reduce((x, y) => x + y, 0), lev = !no.length;
    // 3년 안에 쓸 돈, 잃으면 생활이 어려운 돈, 떨어지면 다 팔 사람은 다른 답과 관계없이 안정형
    const type = a[0] <= 1 || a[1] === 0 || a[2] === 0 || sum <= 5 ? '안정형' : lev ? '적극형' : '균형형';
    return { type, lev, no, soon: a[0] === 0 };          // soon: 1년 안에 쓸 돈이라 투자보다 예금
  }
  // 비중은 단순하게 정한 값. worst·back은 2007-05~2026-12 과거 계산(달러, 배당 포함, 해마다 1월에 비중 다시 맞춤)
  const PORT = {
    안정형: { w: [['SGOV', 50], ['SCHD', 20], ['QQQ', 10], ['TLT', 10], ['GLDM', 10]], worst: 14, back: '2년', year: 6 },
    균형형: { w: [['QQQ', 35], ['SCHD', 20], ['SGOV', 20], ['GLDM', 15], ['TLT', 10]], worst: 28, back: '2년', year: 10 },
    적극형: { w: [['QQQ', 25], ['QLD', 20], ['SCHD', 20], ['GLDM', 15], ['SGOV', 10], ['TLT', 10]], worst: 42, back: '2년 2개월', year: 14 }
  };
  const api = { Q, judge, PORT };
  if (typeof module !== 'undefined') module.exports = api; else root.Profile = api;
})(this);
