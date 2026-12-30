"""뉴스 제목과 원문 링크만 모은다(본문은 가져오지 않음). 국내 뉴스가 안 되면 야후 영어 뉴스."""
import email.utils, html, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from fetch import UA, get

ASK = ["뉴욕증시 마감 when:1d", "코스피 마감 when:1d", "나스닥 when:1d", "연준 금리 when:2d", "원/달러 환율 when:1d"]
WORDS = re.compile("증시|코스피|코스닥|나스닥|S&P|다우|금리|연준|환율|달러|반도체|주가|주식|국채|유가|ETF|실적|관세|비트코인|상장|외국인|엔비디아|테슬라|삼성전자|하이닉스")

# 성향마다 자기 포트폴리오에 영향을 주는 주제. (찾을 말, 제목에 꼭 있어야 하는 말)
TYPES = {
    "안정형": [("미국 국채 금리", "국채|금리"), ("배당주 배당 ETF", "배당"), ("금값 시세", "금값|금 가격|금 시세|골드"), ("연준 기준금리", "금리|연준|FOMC"), ("원달러 환율 전망", "환율|달러")],
    "균형형": [("나스닥100 ETF", "ETF|나스닥"), ("S&P500 전망", "S&P|S&P500|증시"), ("미국 기업 실적", "실적"), ("미국 증시 전망 2027", "증시|주식"), ("배당 ETF", "배당")],
    "적극형": [("엔비디아 주가", "엔비디아"), ("반도체주 마이크론", "반도체|마이크론"), ("AI 관련주 빅테크", "AI|빅테크"), ("레버리지 ETF", "레버리지"), ("나스닥 급등 급락", "나스닥")],
}


def rss(url):
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read()
        if b"<!ENTITY" in raw:
            return []
        out = []
        for i in ET.fromstring(raw).iter("item"):
            t, l, d = (i.findtext(k) or "" for k in ("title", "link", "pubDate"))
            when = email.utils.parsedate_to_datetime(d).timestamp() if d else 0
            src = i.findtext("source") or ""
            t = html.unescape(t).strip()
            if t.endswith(" - " + src):
                t = t[:-len(src) - 3]
            if l.strip().startswith("https://"):
                out.append({"t": t, "u": l.strip(), "s": src, "d": int(when)})
        return out
    except Exception as e:
        print("뉴스 못 받음:", urllib.parse.urlsplit(url).netloc, type(e).__name__)
        return []


def google(q):
    return rss("https://news.google.com/rss/search?hl=ko&gl=KR&ceid=KR:ko&q=" + urllib.parse.quote(q))


def yahoo(sym, n=4):
    j = get(f"https://query1.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(sym)}&newsCount={n}&quotesCount=0") or {}
    return [{"t": x["title"], "u": x["link"], "s": x.get("publisher", ""), "d": x.get("providerPublishTime", 0)}
            for x in j.get("news", []) if x.get("link", "").startswith("https://")]


def pick(items, n, hours):
    """최근 것부터, 비슷한 제목은 하나만"""
    seen, out = [], []
    for x in sorted(items, key=lambda x: -x["d"]):
        w = set(re.findall(r"\w{2,}", x["t"]))
        if time.time() - x["d"] > hours * 3600 or any(len(w & s) >= .5 * min(len(w), len(s)) for s in seen if w and s):
            continue
        seen.append(w); out.append(x)
    return out[:n]


def market(n=10):
    ko = []
    for q in ASK:                                        # 주제마다 최근 것 몇 개씩만 뽑아 한쪽으로 쏠리지 않게
        ko += pick([x for x in google(q) if WORDS.search(x["t"])], 3, 48)
    return pick(ko, n, 48) or pick([x for s in ("SPY", "QQQ", "^VIX", "KRW=X") for x in yahoo(s, 6)], n, 72)


def stock(sym, name):
    return pick(google(f'"{name}" 주가 when:14d'), 2, 24 * 14) or pick(yahoo(sym), 2, 24 * 14)


def by_type(common, n=7):
    """성향별 뉴스. 시장 전체 뉴스와 겹치는 것은 뺀다"""
    skip, out = {x["u"] for x in common}, {}
    for k, asks in TYPES.items():
        L = []
        for q, must in asks:
            L += pick([x for x in google(q + " when:3d") if re.search(must, x["t"]) and x["u"] not in skip], 2, 72)
        out[k] = pick(L, n, 72)
    return out
