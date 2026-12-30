from build import lev
import patterns
for n, w in {"Direxion Daily Semiconductor Bear 3X Shares": -3, "Leverage Shares 2X Short Anthropic": -2, "Leverage Shares 2X Long TSLA": 2, "ProShares Ultra QQQ": 2, "ProShares UltraPro QQQ": 3,
             "ProShares UltraPro Short QQQ": -3, "ProShares UltraShort S&P500": -2, "ProShares Short QQQ": -1, "JPMorgan Ultra-Short Income ETF": 1, "iShares Short Treasury Bond ETF": 1,
             "Vanguard Short-Term Bond Index Fund": 1, "iShares 0-3 Month Treasury Bond ETF": 1, "KODEX 200 Futures Inverse 2X": -2, "KODEX 레버리지": 2, "KODEX Leverage": 2, "Schwab U.S. Dividend Equity ETF": 1,
             "PIMCO Enhanced Short Maturity Active": 1, "First Trust Long/Short Equity ETF": 1, "SPDR Portfolio Short Term Treasury": 1, "T-REX 2X Inverse CRWV Daily": -2}.items():
    assert lev(n, "ETF") == w, (n, lev(n, "ETF"), w)
assert lev("Short Bear Co", "EQUITY") == 1
print("레버리지 구분 21개 통과")
