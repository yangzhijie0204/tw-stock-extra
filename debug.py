"""Print raw responses for endpoints still being worked out."""
import datetime as dt, json
from twx.common import get, roc
d = dt.date(2026, 12, 18)
def show(tag, url, params=None, enc=None):
    r = get(url, params, tries=1, encoding=enc)
    if r is None:
        print(tag, "NONE"); return
    t = r.text
    print(tag, r.status_code, len(t), repr(t[:300]).replace("\\n", " "))
    try:
        j = r.json()
        for k, v in j.items():
            if k == "tables":
                for i, tb in enumerate(v):
                    print("   table", i, tb.get("title"), tb.get("fields"), len(tb.get("data") or []), (tb.get("data") or [None])[:2])
            elif isinstance(v, list):
                print("   ", k, len(v), v[:2])
            else:
                print("   ", k, str(v)[:120])
    except Exception:
        pass
show("twse_dt", "https://www.twse.com.tw/rwd/zh/dayTrading/TWTB4U", {"date": "20261218", "selectType": "All", "response": "json"})
for u, p in [("https://www.tpex.org.tw/www/zh-tw/afterTrading/intradayTrading", {"date": "2026/12/18", "response": "json"}),
             ("https://www.tpex.org.tw/www/zh-tw/intraday/stat", {"date": "2026/12/18", "response": "json"}),
             ("https://www.tpex.org.tw/www/zh-tw/afterTrading/dayTrading", {"date": "2026/12/18", "response": "json"}),
             ("https://www.tpex.org.tw/web/stock/trading/intraday_trading/intraday_trading_list_result.php", {"l": "zh-tw", "o": "json", "d": roc(d), "stock_code": "", "type": "Daily"}),
             ("https://www.tpex.org.tw/web/stock/trading/intraday_trading/intraday_trading_list_result.php", {"l": "zh-tw", "o": "json", "d": roc(d)})]:
    show("tpex_dt " + u.split("/")[-1], u, p)
for host in ["https://mopsov.twse.com.tw", "https://mops.twse.com.tw"]:
    for name in ["t21sc03_104_1_0.html", "t21sc03_104_1.html", "t21sc03_115_11_0.html"]:
        for kind in ["sii", "otc"]:
            r = get(f"{host}/nas/t21/{kind}/{name}", tries=1, encoding="big5")
            print("rev", host, kind, name, None if r is None else (r.status_code, len(r.text), "公司代號" in r.text, repr(r.text[:150])))
