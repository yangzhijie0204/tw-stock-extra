"""Daily margin purchase / short sale balances and day-trading volume.
Output: data/margin/YYYY/YYYYMMDD.csv  code,market,mbuy,msell,mbal,mlimit,sbuy,ssell,sbal,offset
        data/daytrade/YYYY/YYYYMMDD.csv code,market,dt_shares,dt_buy_value,dt_sell_value"""
import datetime as dt, logging
from .common import get, num, roc, write_csv
log = logging.getLogger("twx")
MH = ["code", "market", "mbuy", "msell", "mbal", "mlimit", "sbuy", "ssell", "sbal", "offset"]
DH = ["code", "market", "dt_shares", "dt_buy_value", "dt_sell_value"]


def twse_margin(d):
    r = get("https://www.twse.com.tw/rwd/zh/marginTrading/MI_MARGN",
            {"date": d.strftime("%Y%m%d"), "selectType": "ALL", "response": "json"})
    if r is None:
        return None
    j = r.json()
    if j.get("stat") not in ("OK", "ok"):
        return []
    tables = j.get("tables") or []
    t = next((t for t in tables if t.get("data") and len(t["data"][0]) >= 15), None)
    if t is None:
        return []
    out = []
    for row in t["data"]:
        # 代號 名稱 | 融資: 買進 賣出 現金償還 前日餘額 今日餘額 限額 | 融券: 買進 賣出 現券償還 前日餘額 今日餘額 限額 | 資券互抵 註記
        out.append((row[0].strip(), "twse", num(row[2]), num(row[3]), num(row[6]), num(row[7]),
                    num(row[8]), num(row[9]), num(row[12]), num(row[14])))
    return out


def tpex_margin(d):
    tries = [("https://www.tpex.org.tw/www/zh-tw/margin/balance", {"date": d.strftime("%Y/%m/%d"), "response": "json"}),
             ("https://www.tpex.org.tw/web/stock/margin_trading/margin_balance/margin_bal_result.php",
              {"l": "zh-tw", "o": "json", "d": roc(d)})]
    for url, p in tries:
        r = get(url, p)
        if r is None:
            continue
        try:
            j = r.json()
        except ValueError:
            continue
        data = (j["tables"][0].get("data", []) if j.get("tables") else j.get("aaData", []))
        if not data:
            return []
        out = []
        for row in data:
            # 代號 名稱 前資餘額 資買 資賣 現償 資餘額 資屬證金 資使用率 資限額 前券餘額 券賣 券買 券償 券餘額 券屬證金 券使用率 券限額 資券相抵
            if len(row) < 19:
                continue
            out.append((str(row[0]).strip(), "tpex", num(row[3]), num(row[4]), num(row[6]), num(row[9]),
                        num(row[12]), num(row[11]), num(row[14]), num(row[18])))
        return out
    return None


def _dt_rows(j, market):
    """Pick the per-stock table (the one whose fields include a code column) and map by field name."""
    for t in (j.get("tables") or []):
        f = t.get("fields") or []
        if not t.get("data") or not any("代號" in x for x in f):
            continue
        ic = next(i for i, x in enumerate(f) if "代號" in x)
        iq = next((i for i, x in enumerate(f) if "成交股數" in x), None)
        ib = next((i for i, x in enumerate(f) if "買進成交金額" in x), None)
        isl = next((i for i, x in enumerate(f) if "賣出成交金額" in x), None)
        if iq is None or ib is None or isl is None:
            continue
        return [(str(r[ic]).strip(), market, num(r[iq]), num(r[ib]), num(r[isl])) for r in t["data"]]
    return []


def twse_daytrade(d):
    r = get("https://www.twse.com.tw/rwd/zh/dayTrading/TWTB4U",
            {"date": d.strftime("%Y%m%d"), "selectType": "All", "response": "json"})
    if r is None:
        return None
    j = r.json()
    if j.get("stat") not in ("OK", "ok"):
        return []
    return _dt_rows(j, "twse")


def tpex_daytrade(d):
    for url, p in [("https://www.tpex.org.tw/web/stock/trading/intraday_stat/intraday_trading_stat_result.php",
                    {"l": "zh-tw", "o": "json", "d": roc(d)}),
                   ("https://www.tpex.org.tw/www/zh-tw/intraday/stat",
                    {"date": d.strftime("%Y/%m/%d"), "type": "Daily", "response": "json"})]:
        r = get(url, p)
        if r is None:
            continue
        try:
            j = r.json()
        except ValueError:
            continue
        return _dt_rows(j, "tpex")
    return None


def fetch(d, root="data"):
    ok = True
    a, b = twse_margin(d), tpex_margin(d)
    if a is None or b is None:
        log.error("margin %s failed (twse=%s tpex=%s)", d, a is not None, b is not None); ok = False
    else:
        write_csv(f"{root}/margin/{d.year}/{d:%Y%m%d}.csv", MH, a + b); log.info("margin %s: %d", d, len(a) + len(b))
    a, b = twse_daytrade(d), tpex_daytrade(d)
    if a is None or b is None:
        log.error("daytrade %s failed (twse=%s tpex=%s)", d, a is not None, b is not None); ok = False
    else:
        write_csv(f"{root}/daytrade/{d.year}/{d:%Y%m%d}.csv", DH, a + b); log.info("daytrade %s: %d", d, len(a) + len(b))
    return ok
