"""공유용 주식 앱 자료 만들기. 계좌·토큰 없이 공개 시세와 뉴스 제목만 쓴다.  python build.py site"""
import base64, json, math, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
import fetch, lock, market_score, news, patterns
from aliases import KO, WORDS

US = {"NMS", "NYQ", "NGM", "NCM", "ASE", "PCX", "BTS"}
KR = re.compile(r"^\d{4}[0-9A-Z]\d\.K[SQ]$")
MUST = "SPY QQQ VOO VTI VXUS QLD TQQQ SSO UPRO SCHD SGOV BIL SHY TLT IEF VGLT GLDM GLD JEPI JEPQ TSLL NVDL SOXL SOXX SMH USD ETHU IBIT ETHA DIA IWM SLV".split()
BASE = ["QQQ", "QLD", "SCHD", "GLDM", "SGOV", "TLT"]      # 막대로 섞는 기본 ETF. site/portfolio.js 의 ORDER 와 같음
STEADY = {"up": ["QQQ", "SCHD"], "bond": ["TLT"], "gold": ["GLDM"], "cash": ["SGOV"]}   # 기존 적립 규칙. 남에게 보여 주므로 2배 상품(QLD) 대신 QQQ


def lev(name, kind):
    """레버리지 배수. 인버스는 음수, 보통 종목은 1"""
    if kind != "ETF":
        return 1
    n = name.lower()
    m = re.search(r"(?<![\d.])(1\.25|1\.5|1\.75|2|3)x\b", n) or re.search(r"(2|3)배", n)
    double = re.search(r"proshares ultra(short)?\b(?! ?-)|레버리지|leverage\b", n)
    k = float(m[1]) if m else 3. if "ultrapro" in n else 2. if double else 1.
    inv = re.search(r"\bbear\b|inverse|인버스|곱버스|proshares ultrashort|ultrapro short|(?<!ultra[- ])(?<!long/)\bshort\b(?![- ]?(term|duration|maturity|dur|treasury|bond|income|govern|corporate|muni|high|t-))", n)
    return -k if inv else k


def nice(q):
    s, etf = q["symbol"], q.get("quoteType") == "ETF"
    if s in KO:
        return KO[s]
    n = (q.get("shortName") if etf and KR.match(s) else q.get("longName")) or q.get("shortName") or s
    if KR.match(s) and etf:                              # "삼성KODEX200상장지수투자신탁[주식]" -> "KODEX200"
        k = re.sub(r"\s*증권?\s*상장지수\s*(증권)?\s*투자신탁.*|\s*상장지수\s*(증권)?\s*투자신탁.*|[\[(（].*$", "", q.get("longName") or "")
        k = re.search(r"(KODEX|TIGER|RISE|ACE|SOL|PLUS|HANARO|KIWOOM|KoAct|TIME|1Q|WON|KBSTAR|ARIRANG|KOSEF|마이티|파워|히어로즈|BNK|DAISHIN343|UNICORN|TRUSTON|FOCUS|ITF|IBK|TREX|VITA|에셋플러스|MASTER).*", k)
        return k[0].strip() if k and re.search("[가-힣0-9]", k[0]) else n
    if KR.match(s):
        n = re.sub(r"\(주\)|주식회사|㈜", "", n).strip()
        for a, b in WORDS:
            n = n.replace(a, b)
        if not etf and s[5] != "0":
            n += " 우선주"
    return re.sub(r",? (Inc|Corp|Corporation|Company|Limited|Ltd|plc|PLC|N\.V|Co)\.?$", "", n).strip()


def rsi(c, n=14):
    d = np.diff(c[-250:])
    if len(d) < n * 3:
        return None
    a = 1 / n
    up = pd.Series(np.clip(d, 0, None)).ewm(alpha=a, adjust=False).mean().iloc[-1]
    dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=a, adjust=False).mean().iloc[-1]
    return round(100 * up / (up + dn)) if up + dn else 50


def sig(x):
    return None if x is None or not math.isfinite(x) else float(f"{x:.6g}")


def row(s, q, x):
    c = x["c"]
    name = nice(q)
    raw = f'{q.get("longName") or ""} {q.get("shortName") or ""}'
    return [s, name, sig(c[-1]), sig(c[-1] / c[-2] - 1) if len(c) > 1 else 0, sig(np.mean(c[-224:])) if len(c) >= 224 else None,
            sig(max(c[-252:])), sig(min(c[-252:])), rsi(c), sig(np.std(np.diff(np.log(c[-64:]))) * 252 ** .5) if len(c) > 30 else None,
            lev(raw, q.get("quoteType")), 1 if q.get("quoteType") == "ETF" else 0]


def series(x):
    return pd.Series(x["c"], index=pd.to_datetime(np.array(x["t"]) + x["off"], unit="s").normalize()).groupby(level=0).last()


def weekly(C, syms, n=104):
    """최근 2년 주간 수익률 표. 열은 한 주(금요일로 끝남), 없는 주는 NaN"""
    end = pd.Timestamp.now("UTC").tz_localize(None).to_period("W-FRI")
    weeks = pd.period_range(end - n, end, freq="W-FRI")
    idx, M = {w.ordinal: i for i, w in enumerate(weeks)}, np.full((len(syms), n + 1), np.nan)
    first = weeks[0].ordinal
    for k, s in enumerate(syms):
        x = C[s]
        # 1970-01-01은 목요일. 토~금이 한 주
        w = (((np.array(x["t"]) + x["off"]) // 86400 + 5) // 7).astype(int)
        base = ((weeks[0].end_time.normalize() - pd.Timestamp("1970-01-01")).days + 5) // 7
        i = w - base
        ok = (i >= 0) & (i <= n)
        M[k, i[ok]] = np.array(x["c"])[ok]               # 같은 주는 마지막 값이 남는다
    return np.diff(np.log(M), axis=1)


def crash_loss(R, q, s, row):
    """2008년 같은 폭락(나스닥 100 -53%, S&P 500 -55%)이 오면 얼마나 떨어질지 어림. 2년 민감도로 계산하고 주식은 최소 35%로 본다"""
    name, L, etf = f'{q.get("longName") or ""} {q.get("shortName") or ""}'.lower(), row[9], row[10]
    if L < 0:
        return .5                                        # 인버스는 폭락 때 오르지만 오래 두면 줄어드는 상품
    r, out, cs = R[s], 0, []
    for m, fall in (("QQQ", .53), ("SPY", .55)):
        ok = ~np.isnan(r) & ~np.isnan(R[m])
        if ok.sum() < 26:
            return min(.95, (.5 if etf else .7) * L)
        a, b = r[ok], R[m][ok]
        out += .5 * fall * np.cov(a, b)[0, 1] / b.var(ddof=1)
        cs.append(np.corrcoef(a, b)[0, 1] if a.std() > 0 else 0)
    stock = not etf or (cs[1] > .4 and (row[8] or 0) > .06)
    if re.search("bitcoin|ether|비트코인|이더리움", name):
        out = max(out, .75)
    return float(np.clip(out, .35 * L if stock else 0, .95))


def picks(C, Q, n=3):
    """미국 큰 종목에서 두 모양을 찾는다. 과거 재생에서 아무 종목이나 산 것과 비슷했으므로 '살펴볼 종목'으로만 쓴다."""
    big = [s for s, q in Q.items() if q.get("quoteType") == "EQUITY" and "." not in s and (q.get("marketCap") or 0) >= 2e10
           and (q.get("averageDailyVolume3Month") or 0) * (q.get("regularMarketPrice") or 0) >= 1.5e8 and s in C]
    spy = series(C["SPY"])
    cup, reb, seen = [], [], set()
    for s in big:
        c = series(C[s])
        name = Q[s].get("longName")
        if len(c) < 300 or name in seen:                # 같은 회사의 다른 주식(GOOG·GOOGL)은 하나만
            continue
        a, b = patterns.find_cup_handle(c), patterns.find_overreaction_rebound(c, spy)
        if a and "추격" not in a["status"]:
            cup.append((a["status"] == "돌파", a["score"], Q[s]["marketCap"], s, a))
        elif b and b["status"] == "반등 중" and b["above_5d_avg"] and b["was_above_200d"]:
            reb.append((b["score"], Q[s]["marketCap"], s, b))
        else:
            continue
        seen.add(name)
    out = []
    for _, _, _, s, a in sorted(cup, key=lambda x: x[:3], reverse=True)[:n]:
        go = a["status"] == "돌파"
        out.append({"s": s, "kind": "컵앤핸들", "go": go, "line": sig(a["pivot"]), "stop": sig(a["stop_hint"]), "depth": round(a["cup_depth"], 3), "weeks": a["cup_weeks"]})
    for _, _, s, b in sorted(reb, key=lambda x: x[:2], reverse=True)[:n]:
        out.append({"s": s, "kind": "급락 후 반등", "go": False, "line": sig(b["pre_price"]), "stop": sig(b["low"]), "drop": round(b["shock_excess_ret"], 3),
                    "day": b["shock_date"], "rec": round(b["recovery"], 2)})
    print(f"후보 살펴본 종목 {len(big)}개, 컵앤핸들 {len(cup)}개, 급락 후 반등 {len(reb)}개")
    return out


def main(out):
    out.mkdir(exist_ok=True)
    t0 = time.time()
    cr = fetch.crumb()
    ask = [("EQUITY", "us", 8500), ("EQUITY", "kr", 2750), ("ETF", "us", 1500), ("ETF", "kr", 2000)]
    with ThreadPoolExecutor(4) as ex:
        L = [q for p in ex.map(lambda a: fetch.screen(*a, cr, "dayvolume" if a[0] == "ETF" else "intradaymarketcap"), ask) for q in p]
    Q = {q["symbol"]: q for q in L if q.get("exchange") in US and (q.get("quoteType") == "ETF" or (q.get("marketCap") or 0) >= 1e8) or KR.match(q["symbol"])}
    Q.update({s: q for s, q in fetch.quotes(MUST, cr).items()})
    C = fetch.closes(list(Q) + ["KRW=X", "^KS11", "^IXIC", "^GSPC", "^VIX", "^TNX"])
    print(f"종목 {len(Q)}개 중 시세 {len(C)}개 ({time.time() - t0:.0f}초)")
    rows = [row(s, q, C[s]) for s, q in Q.items() if s in C and len(C[s]["c"]) > 1]
    if len(rows) < 5000 or not all(s in C for s in ("QQQ", "SPY", "KRW=X", "^KS11", "^TNX", "GLDM", "005930.KS")):
        sys.exit("시세가 너무 적게 왔어요. 옛 자료를 그대로 둡니다.")

    syms = [x[0] for x in rows]
    W = weekly(C, syms)
    R = dict(zip(syms, W))
    for x in rows:
        x.append(round(crash_loss(R, Q[x[0]], x[0], x), 3))
    T = market_score.table(*market_score.fetch())
    m = market_score.summary(T)
    y = T.iloc[-252:]
    m["chart"] = {"d": [str(d.date()) for d in y.index], "q": [round(v, 1) for v in y.qqq], "m": [round(v, 1) for v in y.ma224]}
    m["idx"] = [{"n": n, "p": sig(C[s]["c"][-1]), "c": sig(C[s]["c"][-1] / C[s]["c"][-2] - 1), "h": sig(C[s]["c"][-1] / max(C[s]["c"][-252:]) - 1)}
                for n, s in (("나스닥", "^IXIC"), ("S&P 500", "^GSPC"), ("코스피", "^KS11"), ("원/달러", "KRW=X"))]
    month = series(C["QQQ"]).groupby(lambda d: d.to_period("M")).last()
    gold = series(C["GLDM"])
    rate = C["^TNX"]["c"]
    mode = "up" if month.iloc[-1] > month.iloc[-10:].mean() else "bond" if rate[-1] < rate[-126] else "gold" if gold.iloc[-1] > gold.iloc[-200:].mean() else "cash"
    P = picks(C, Q)
    for p in P:
        p["news"] = news.stock(p["s"], nice(Q[p["s"]]))
    common = news.market()
    app = {"made": int(time.time()), "krw": C["KRW=X"]["c"][-1], "market": m, "steady": {"mode": mode, "s": STEADY[mode]}, "picks": P, "news": common, "typed": news.by_type(common)}
    code = np.where(np.isnan(W), -128, np.clip(np.round(np.nan_to_num(W) * 200), -127, 127)).astype(np.int8)   # 0.5% 단위로 줄여 담기
    app["base"] = {s: code[syms.index(s)].tolist() for s in BASE if s in syms}
    (out / "hist.json").write_text(json.dumps(lock.seal({"made": app["made"], "n": W.shape[1], "d": base64.b64encode(code.tobytes()).decode()})))
    (out / "data.json").write_text(json.dumps(lock.seal({"app": app, "stocks": rows})))   # 잠근 자료만 올린다
    print(f'{m["date"]} {m["state"]}장 {m["score"]}점 · 후보 {len(P)}개 · 뉴스 {len(common)}개+성향별 {[len(v) for v in app["typed"].values()]} · 종목 {len(rows)}개 · 총 {time.time() - t0:.0f}초')


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "site"))
