"""야후 무료 시세 받기(키·계좌 없음). 종목 목록 -> 최근 2년 종가와 한글 이름."""
import json, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar

UA = {"User-Agent": "Mozilla/5.0"}
OP = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))


def get(url, tries=4):
    for i in range(tries):
        try:
            return json.loads(OP.open(urllib.request.Request(url, headers=UA), timeout=30).read())
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            time.sleep(2 * 2 ** i)
        except Exception:
            time.sleep(1 + i)


def chunks(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def closes(symbols):
    """{종목: {t:[초], c:[종가], price, time}}"""
    out = {}

    def one(part):
        j = get("https://query1.finance.yahoo.com/v7/finance/spark?range=2y&interval=1d&symbols=" + urllib.parse.quote(",".join(part)))
        for r in ((j or {}).get("spark") or {}).get("result") or []:
            x = r["response"][0]
            c = ((x.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
            t, m = x.get("timestamp") or [], x["meta"]
            p = [(a, b) for a, b in zip(t, c) if b]
            if m.get("regularMarketPrice") and p:
                day = lambda s: (s + m.get("gmtoffset", 0)) // 86400
                if day(p[-1][0]) == day(m["regularMarketTime"]):
                    p[-1] = (p[-1][0], m["regularMarketPrice"])
                elif day(p[-1][0]) < day(m["regularMarketTime"]):      # 야후가 마지막 날 종가를 비워 줄 때
                    p.append((m["regularMarketTime"], m["regularMarketPrice"]))
                out[r["symbol"]] = {"t": [a for a, _ in p], "c": [b for _, b in p], "time": m["regularMarketTime"], "off": m.get("gmtoffset", 0)}
    with ThreadPoolExecutor(10) as ex:
        list(ex.map(one, chunks(symbols, 20)))
    return out


def crumb():
    try:
        OP.open(urllib.request.Request("https://fc.yahoo.com", headers=UA), timeout=20)
    except Exception:
        pass                                             # 쿠키만 받으면 되고 404가 정상
    return OP.open(urllib.request.Request("https://query1.finance.yahoo.com/v1/test/getcrumb", headers=UA), timeout=20).read().decode()


def screen(kind, region, limit, cr, sort="intradaymarketcap"):
    """지금 거래되는 종목 목록(큰 것부터). kind: EQUITY·ETF, region: us·kr"""
    url = "https://query1.finance.yahoo.com/v1/finance/screener?lang=ko-KR&region=KR&crumb=" + urllib.parse.quote(cr)

    def page(off):
        body = {"size": 250, "offset": off, "sortField": sort, "sortType": "DESC", "quoteType": kind, "userId": "", "userIdType": "guid",
                "query": {"operator": "AND", "operands": [{"operator": "EQ", "operands": ["region", region]}]}}
        for i in range(4):
            try:
                r = urllib.request.Request(url, data=json.dumps(body).encode(), headers={**UA, "Content-Type": "application/json"})
                return json.loads(OP.open(r, timeout=30).read())["finance"]["result"][0]["quotes"]
            except Exception:
                time.sleep(1 + 2 * i)
        return []
    with ThreadPoolExecutor(4) as ex:
        return [q for p in ex.map(page, range(0, limit, 250)) for q in p]


def quotes(symbols, crumb):
    """이름·시총·종류. 야후가 주는 한국어 이름을 쓴다."""
    out = {}

    def one(part):
        j = get("https://query1.finance.yahoo.com/v7/finance/quote?lang=ko-KR&region=KR&crumb=" + urllib.parse.quote(crumb) + "&symbols=" + urllib.parse.quote(",".join(part)))
        for q in ((j or {}).get("quoteResponse") or {}).get("result") or []:
            out[q["symbol"]] = q
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(one, chunks(symbols, 150)))
    return out
