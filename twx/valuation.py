"""Daily P/E, P/B and dividend yield for every listed (TWSE) and OTC (TPEx) stock.
Output: data/valuation/YYYY/YYYYMMDD.csv  code,market,pe,pb,yield"""
import datetime as dt, logging
from .common import get_json, num, roc, same_state, write_csv
log = logging.getLogger("twx")


def _cols(fields, *names):
    for n in names:
        for i, f in enumerate(fields):
            if n in f:
                return i
    return None


def twse(d: dt.date):
    for url in ("https://www.twse.com.tw/rwd/zh/afterTrading/BWIBBU_d",
                "https://www.twse.com.tw/exchangeReport/BWIBBU_d"):
        j = get_json(url, {"date": d.strftime("%Y%m%d"), "selectType": "ALL", "response": "json"}, d)
        if j is None:
            continue
        if not j.get("data"):
            return []  # holiday / no data
        f = j["fields"]
        ic, ipe, ipb, iy = _cols(f, "證券代號"), _cols(f, "本益比"), _cols(f, "股價淨值比"), _cols(f, "殖利率")
        return [(row[ic].strip(), "twse", num(row[ipe]), num(row[ipb]), num(row[iy])) for row in j["data"]]
    return None


def tpex(d: dt.date):
    # new TPEx site first, then the legacy endpoint
    tries = [("https://www.tpex.org.tw/www/zh-tw/afterTrading/peQryDate",
              {"date": d.strftime("%Y/%m/%d"), "response": "json"}),
             ("https://www.tpex.org.tw/web/stock/aftertrading/peratio_analysis/pera_result.php",
              {"l": "zh-tw", "o": "json", "d": roc(d)})]
    for url, p in tries:
        j = get_json(url, p, d)
        if j is None:
            continue
        if "tables" in j:
            t = j["tables"][0] if j["tables"] else {}
            f, data = t.get("fields", []), t.get("data", [])
        else:
            f = ["股票代號", "名稱", "本益比", "每股股利", "股利年度", "殖利率", "股價淨值比"]
            data = j.get("aaData", [])
        if not data:
            return []
        ic = _cols(f, "代號")
        ipe, ipb, iy = _cols(f, "本益比"), _cols(f, "淨值比"), _cols(f, "殖利率")
        return [(row[ic].strip(), "tpex", num(row[ipe]), num(row[ipb]), num(row[iy])) for row in data]
    return None


def fetch(d: dt.date, root="data"):
    a, b = twse(d), tpex(d)
    if not same_state(a, b):
        log.error("valuation %s failed (twse=%s tpex=%s)", d, None if a is None else len(a), None if b is None else len(b))
        return False
    rows = a + b
    if not rows:
        log.info("valuation %s: no trading", d)
        write_csv(f"{root}/valuation/{d.year}/{d:%Y%m%d}.csv", ["code", "market", "pe", "pb", "yield"], [])
        return True
    write_csv(f"{root}/valuation/{d.year}/{d:%Y%m%d}.csv", ["code", "market", "pe", "pb", "yield"], rows)
    log.info("valuation %s: %d rows", d, len(rows))
    return True
