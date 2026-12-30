"""시황 점수(0~100)와 상승·횡보·하락. VIX와 QQQ 추세선만 본다. 종가 기준, 그날까지의 값만. 표시용, 주문·적립 규칙과 무관.

  점수 = 고점 대비 30점 + 224일선 30점 + 월봉 큰 추세선 20점 + VIX 20점
  고점 대비: QQQ가 1년 최고가면 만점, 20% 이상 빠졌으면 0점
  VIX: 12 이하 만점, 35 이상 0점 (그 사이는 비례)
  224일선: QQQ가 10% 이상 위면 만점, 10% 이상 아래면 0점
  큰 추세선(일반 차트): 2002-10 저점과 그 뒤 가장 높은 달의 고점을 잇고,
    종가가 선에서 가장 멀리 벌어졌던 폭만큼 위아래로 상단·하단(폭은 최소 고점의 10%). 상단이면 만점, 하단이면 0점
  65점 이상 상승, 35점 이하 하락, 그 사이 횡보. 단, 점수가 높아도 224일선 아래이거나
  1년 고점에서 10% 이상 빠져 있으면 상승으로 보지 않는다(횡보). 새 상태가 3거래일 이어져야 바꾼다(하루 만에 뒤집히지 않게).
  급락은 늦지 않게, 20점 이하면 그날 바로 하락
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

LOW_MONTH = "2002-10"                                   # 기준 저점: 닷컴 붕괴 바닥
W_HIGH, W_MA, W_LINE, W_VIX = 30, 30, 20, 20
PULLBACK = -.10                                         # 이보다 더 빠져 있으면 '상승' 아님
UP, DOWN, CONFIRM, CRASH = 65, 35, 3, 20


def state(score: float) -> str:
    return "상승" if score >= UP else "하락" if score <= DOWN else "횡보"


def confirm(raw: list[str], score: list[float] | None = None, days: int = CONFIRM) -> list[str]:
    cur, cand, run, out = raw[0], None, 0, []
    for i, w in enumerate(raw):
        run = 0 if w == cur else run + 1 if w == cand else 1
        cand = None if w == cur else w
        if run >= days or (w == "하락" and score is not None and score[i] <= CRASH):
            cur, cand, run = w, None, 0
        out.append(cur)
    return out


def band(M: pd.DataFrame, month: pd.Period) -> dict | None:
    """M: 월봉 high·low·close(월 단위 index). month 달의 추세선. 고점은 끝난 달만 쓴다."""
    m = M[(M.index >= pd.Period(LOW_MONTH, "M")) & (M.index < month)]
    if len(m) < 37:
        return None
    hi = int(np.argmax(m["high"].values))
    if hi < 12:
        return None
    lo_v, hi_v = float(m["low"].iloc[0]), float(m["high"].iloc[hi])
    slope = (hi_v - lo_v) / hi
    gap = m["close"].values[:hi + 1] - (lo_v + slope * np.arange(hi + 1))
    up, down = max(gap.max(), hi_v * .1), max(-gap.min(), hi_v * .1)
    mid = lo_v + slope * (month - m.index[0]).n
    return {"line": mid, "upper": mid + up, "lower": mid - down, "low_month": str(m.index[0]), "low": lo_v,
            "high_month": str(m.index[hi]), "high": hi_v}


def table(D: pd.DataFrame, vix: pd.Series) -> pd.DataFrame:
    """D: QQQ 일봉 high·low·close(배당 조정 안 한 값). 날마다 점수."""
    D = D.dropna()
    per = D.index.to_period("M")
    M = D.groupby(per).agg(high=("high", "max"), low=("low", "min"), close=("close", "last"))
    B = pd.DataFrame({p: band(M, p) or {} for p in per.unique()}).T.reindex(per)
    out = pd.DataFrame({"qqq": D["close"], "vix": vix.reindex(D.index).ffill(), "ma224": D["close"].rolling(224).mean()})
    for k in ("line", "upper", "lower"):
        out[k] = pd.to_numeric(B[k]).values
    out["from_high"] = D["close"] / D["high"].rolling(252, min_periods=60).max() - 1
    out["s_high"] = (out.from_high / .2 + 1).clip(0, 1) * W_HIGH
    out["s_vix"] = ((35 - out.vix) / 23).clip(0, 1) * W_VIX
    out["s_ma"] = ((out.qqq / out.ma224 - 1) / .2 + .5).clip(0, 1) * W_MA
    out["s_line"] = ((out.qqq - out.lower) / (out.upper - out.lower)).clip(0, 1) * W_LINE
    out = out.dropna()
    out["score"] = (out.s_high + out.s_ma + out.s_line + out.s_vix).round()
    held = (out.qqq < out.ma224) | (out.from_high <= PULLBACK)
    out["raw"] = out["score"].map(state).mask(held & (out["score"] >= UP), "횡보")
    out["state"] = confirm(out["raw"].tolist(), out["score"].tolist())
    out.attrs["anchor"] = band(M, per[-1])
    return out


def summary(T: pd.DataFrame) -> dict:
    x, a = T.iloc[-1], T.attrs["anchor"]
    same = (T.state != T.state.iloc[-1]).values[::-1]
    since = T.index[-int(same.argmax())] if same.any() else T.index[0]
    return {"date": str(T.index[-1].date()), "score": int(x.score), "state": x.state, "raw": x.raw, "since": str(since.date()),
            "prev_score": int(T["score"].iloc[-2]), "week_ago": int(T["score"].iloc[-6]),
            "parts": {"high": round(x.s_high), "vix": round(x.s_vix), "ma224": round(x.s_ma), "line": round(x.s_line)},
            "from_high": round(float(x.from_high), 3), "vix": round(float(x.vix), 1), "qqq": round(float(x.qqq), 2), "ma224": round(float(x.ma224), 2),
            "line": round(a["line"]), "upper": round(a["upper"]), "lower": round(a["lower"]),
            "anchor": {k: a[k] for k in ("low_month", "low", "high_month", "high")}}


def _yahoo(symbol: str) -> pd.DataFrame:
    """일봉 원값. 마지막 거래일 종가가 비어 오면(야후가 가끔 늦음) 정규장 가격으로 채운다."""
    import urllib.request
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(symbol)}?interval=1d&period1=900000000&period2=4000000000"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as f:
        r = json.loads(f.read())["chart"]["result"][0]
    d = pd.DataFrame({k: r["indicators"]["quote"][0][k] for k in ("high", "low", "close")}, dtype=float)
    day = lambda t: pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None).normalize()
    d.index = day(r["timestamp"])
    d = d[~d.index.duplicated(keep="last")]
    meta = r["meta"]
    last, px = day(meta["regularMarketTime"]), meta.get("regularMarketPrice")
    if px and last == d.index[-1] and d.loc[last].isna().any():
        d.loc[last] = d.loc[last].fillna(px)
    return d.dropna()


def fetch() -> tuple[pd.DataFrame, pd.Series]:
    return _yahoo("QQQ"), _yahoo("^VIX")["close"]
