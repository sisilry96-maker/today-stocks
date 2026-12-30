"""
차트 모양 찾기: ① 컵앤핸들  ② 과한 악재로 급락 후 반등

※ 둘 다 '후보를 좁히는 도구'일 뿐 매수 신호가 아님. 주문 없음.
※ 악재가 정말 사소한지(일회성인지)는 숫자로 판단할 수 없어서 "확인할 뉴스"로 표시 → 사용자가 직접 판단.

데이터: 일봉 종가(필수), 거래량(있으면 가점 판단에 사용). 미래 데이터 사용 없음(모두 오늘까지 값).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# ① 컵앤핸들 (William O'Neil 규칙을 종가 기준으로 단순화)
# ---------------------------------------------------------------------------
def find_cup_handle(close: pd.Series, volume: pd.Series | None = None,
                    max_cup_days: int = 325, min_cup_days: int = 35,
                    handle_min: int = 5, handle_max: int = 25, handle_max_depth: float = 0.20) -> dict | None:
    """
    오늘 기준으로 '손잡이 형성 중' 또는 '막 돌파'한 컵앤핸들을 찾는다. 없으면 None.

    규칙
    - 컵 전 상승: 왼쪽 고점이 그 전 6개월 저점보다 25% 이상 높음
    - 컵 깊이 12~50%, 길이 7~65주, 바닥이 가운데쯤(U자, V자 제외)
    - 오른쪽 고점이 왼쪽 고점의 90~105%
    - 손잡이: 5~25거래일, 깊이 handle_max_depth 이하(기본 20%; 교과서는 12~15%), 컵 위쪽 절반에서 형성
    - 피벗(매수 기준가) = 오른쪽 고점. 오늘 종가가 피벗 위 0~5%면 '돌파', 아래면 '형성 중'
    """
    c = close.dropna()
    n = len(c)
    if n < min_cup_days + handle_max + 130:
        return None
    v = c.values
    t = n - 1
    best = None
    for hl in range(handle_min, handle_max + 1):
        r = t - hl                      # 오른쪽 고점(손잡이 시작)
        # 손잡이 구간에서 r 이 최고점이어야 함
        # 손잡이 안(r+1 ~ 어제)에서 r 보다 높은 날이 있으면 r 은 오른쪽 고점이 아님 (오늘은 돌파 허용)
        if hl > 1 and v[r + 1:t].max() > v[r]:
            continue
        # r 은 직전 10일보다도 높은 '봉우리'여야 함 (손잡이 내려가는 중간 지점 배제)
        if v[max(0, r - 10):r].max() > v[r]:
            continue
        lo_l, hi_l = max(0, r - max_cup_days), r - min_cup_days
        if hi_l <= lo_l + 5:
            continue
        l = lo_l + int(np.argmax(v[lo_l:hi_l]))
        b = l + int(np.argmin(v[l:r + 1]))
        rim_l, rim_r, bottom = v[l], v[r], v[b]
        depth = 1 - bottom / rim_l
        if not (0.12 <= depth <= 0.50):
            continue
        if not (0.90 * rim_l <= rim_r <= 1.05 * rim_l):
            continue
        pos = (b - l) / max(r - l, 1)
        if not (0.2 <= pos <= 0.8):
            continue
        # U자: 컵 아래쪽 1/3 구간에 머문 날이 10% 이상 (V자 급반등 제외)
        cup = v[l:r + 1]
        low_zone = bottom + (rim_r - bottom) / 3
        if (cup < low_zone).mean() < 0.10:
            continue
        # 컵 전 상승
        pre = v[max(0, l - 126):l + 1]
        if len(pre) < 20 or rim_l / pre.min() - 1 < 0.25:
            continue
        # 손잡이
        handle = v[r:t + 1]
        h_low = handle.min()
        h_depth = 1 - h_low / rim_r
        if h_depth > handle_max_depth or h_low < bottom + (rim_r - bottom) / 2:
            continue
        pivot = rim_r
        dist = v[t] / pivot - 1
        if dist > 0.05:                 # 이미 5% 넘게 올라감 → 추격 매수 구간
            status = "돌파 후 5% 넘게 상승(추격 주의)"
        elif dist >= 0:
            status = "돌파"
        else:
            status = "손잡이 형성 중"
        vol_note = None
        if volume is not None:
            vv = volume.reindex(c.index).values
            cup_vol, h_vol = np.nanmean(vv[l:r + 1]), np.nanmean(vv[r:t + 1])
            avg50 = np.nanmean(vv[max(0, t - 50):t])
            vol_note = {"handle_vs_cup_volume": float(h_vol / cup_vol) if cup_vol else None,
                        "today_vs_50d_volume": float(vv[t] / avg50) if avg50 else None}
        score = 0.5 + (0.2 if status == "돌파" else 0.1 if status == "손잡이 형성 중" else -0.1)
        score += 0.1 if 0.15 <= depth <= 0.33 else 0          # 교과서적인 깊이
        score += 0.1 if h_depth <= 0.08 else 0                  # 얕은 손잡이
        if vol_note and vol_note["handle_vs_cup_volume"] and vol_note["handle_vs_cup_volume"] < 0.8:
            score += 0.1                                        # 손잡이에서 거래량 마름
        cand = {"pattern": "컵앤핸들", "status": status, "score": round(score, 2),
                "left_rim": (str(c.index[l].date()), float(rim_l)),
                "bottom": (str(c.index[b].date()), float(bottom)),
                "right_rim": (str(c.index[r].date()), float(rim_r)),
                "cup_depth": float(depth), "cup_weeks": round((r - l) / 5, 1),
                "handle_days": hl, "handle_depth": float(h_depth),
                "pivot": float(pivot), "dist_to_pivot": float(dist),
                "stop_hint": float(h_low), "volume": vol_note}
        if best is None or cand["score"] > best["score"]:
            best = cand
    return best


# ---------------------------------------------------------------------------
# ② 과한 악재 급락 후 반등
# ---------------------------------------------------------------------------
def _beta(r: pd.Series, m: pd.Series, win: int = 252) -> float:
    d = pd.concat([r, m], axis=1).dropna().tail(win)
    if len(d) < 60 or d.iloc[:, 1].var() == 0:
        return 1.0
    return float(d.cov().iloc[0, 1] / d.iloc[:, 1].var())


def idiosyncratic_shocks(close: pd.Series, market: pd.Series, k: int = 3, thr: float = -0.10) -> pd.Series:
    """
    k일 '초과' 수익률(종목 − 베타×시장)이 thr 이하인 날 = 종목 고유 악재 급락일.
    같은 급락이 며칠 연속 잡히면 첫날만 남긴다.
    """
    rs, rm = close.pct_change(), market.reindex(close.index).pct_change()
    b = _beta(rs, rm)
    ex = np.log1p(rs).rolling(k).sum() - b * np.log1p(rm).rolling(k).sum()
    hit = ex <= np.log1p(thr)
    first = hit & ~hit.shift(1, fill_value=False).rolling(10, min_periods=1).max().astype(bool)
    return ex[first]


def find_overreaction_rebound(close: pd.Series, market: pd.Series, lookback: int = 30,
                              k: int = 3, thr: float = -0.10) -> dict | None:
    """
    최근 lookback일 안에 시장은 멀쩡한데 종목만 k일간 thr 이상 급락했고, 지금 반등 중인지 본다.
    반등 단계: 회복률 = (현재 − 저점) / (급락 전 − 저점)
      <30% 바닥 확인 전 / 30~90% 반등 중 / ≥90% 거의 회복
    과거 같은 종목의 비슷한 급락 뒤 21·63일 성적도 함께 낸다(근거).
    """
    c = close.dropna()
    if len(c) < 300:
        return None
    shocks = idiosyncratic_shocks(c, market, k, thr)
    recent = shocks[shocks.index >= c.index[-lookback]]
    if recent.empty:
        return None
    d0 = recent.index[-1]
    i0 = c.index.get_loc(d0)
    pre = float(c.iloc[max(0, i0 - k)])               # 급락 전 종가
    low_i = i0 + int(np.argmin(c.values[i0:]))
    low = float(c.iloc[low_i])
    now = float(c.iloc[-1])
    if pre <= low:
        return None
    recov = (now - low) / (pre - low)
    stage = "바닥 확인 전" if recov < 0.30 else ("반등 중" if recov < 0.90 else "거의 회복")
    ma5_up = now > float(c.tail(5).mean())
    was_healthy = bool(pre > c.iloc[max(0, i0 - 200):i0].mean())   # 급락 전 200일선 위 = 원래 추세 좋았음

    # 과거 같은 종목의 급락(최근 것 제외) 이후 성적
    hist = {}
    past = shocks[shocks.index < c.index[-lookback]]
    for h in (21, 63):
        fwd = [(c.iloc[c.index.get_loc(d) + h] / c.iloc[c.index.get_loc(d)] - 1)
               for d in past.index if c.index.get_loc(d) + h < len(c)]
        hist[h] = ({"n": len(fwd), "median": float(np.median(fwd)), "p_up": float(np.mean(np.array(fwd) > 0))}
                   if len(fwd) >= 3 else {"n": len(fwd)})
    score = 0.4 + (0.2 if stage == "반등 중" else 0.05 if stage == "바닥 확인 전" else 0)
    score += 0.1 if ma5_up else 0
    score += 0.1 if was_healthy else 0
    h63 = hist.get(63, {})
    if h63.get("n", 0) >= 3:
        score += 0.1 if h63["p_up"] >= 0.6 else (-0.1 if h63["p_up"] < 0.4 else 0)
    return {"pattern": "악재 급락 후 반등", "status": stage, "score": round(score, 2),
            "shock_date": str(d0.date()), "shock_excess_ret": float(np.expm1(recent.iloc[-1])),
            "pre_price": pre, "low": low, "now": now, "recovery": float(recov),
            "above_5d_avg": ma5_up, "was_above_200d": was_healthy, "history": hist,
            "check_news": f"{d0.date()} 전후 급락 원인 뉴스 확인: 일회성(루머·소송·매도 리포트·일시 비용)인지, "
                          f"실적·사업 구조가 훼손된 것인지"}
