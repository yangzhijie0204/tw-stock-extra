import datetime as dt, re
from twx.common import get, roc, SESSION
d = dt.date(2026, 12, 18)
def show(tag, url, params=None):
    r = get(url, params, tries=1)
    print(tag, None if r is None else (r.status_code, len(r.text), r.text[:400].replace("\n", " ")))
base = "https://www.tpex.org.tw/web/stock/trading/"
for path in ["intraday_stat/intraday_trading_stat_result.php", "intraday_trading/intraday_trading_stat_result.php",
             "intraday_stat/intraday_stat_result.php", "intraday_trading/intraday_trading_vol_result.php"]:
    show("tpex " + path, base + path, {"l": "zh-tw", "o": "json", "d": roc(d)})
for u in ["https://www.tpex.org.tw/www/zh-tw/intraday/stat", "https://www.tpex.org.tw/www/zh-tw/intraday/trading", "https://www.tpex.org.tw/www/zh-tw/intraday/tradingVolume"]:
    for p in [{"date": "2026/12/18", "type": "Daily", "response": "json"}, {"date": "2026/12/18", "id": "", "response": "json"}]:
        show("tpexnew " + u.split("/")[-1] + str(list(p)), u, p)
r = get("https://mopsov.twse.com.tw/nas/t21/sii/t21sc03_104_1_0.html", tries=1)
raw = r.content
for enc in ["big5", "cp950", "utf-8"]:
    try:
        t = raw.decode(enc, errors="replace")
        i = t.find("1101")
        print("rev", enc, "公司代號" in t, "代號" in t, t[max(0, i - 300):i + 200].replace("\n", " ") if i > 0 else "no 1101")
    except Exception as e:
        print(enc, e)
m = re.search(rb'charset=([\w-]+)', raw[:2000]); print("meta charset", m.group(1) if m else None)
