"""Shares outstanding and foreign holding ratio (weekly history, daily going forward).
Output: data/holding/YYYY/YYYYMMDD.csv  code,market,shares,foreign_shares,foreign_pct
Backfill files are named by the week's Friday; `date` holds the day the numbers are really from."""
import datetime as dt, logging
from .common import get_json, num, same_state, write_csv
log = logging.getLogger("twx")
H = ["date", "code", "market", "shares", "foreign_shares", "foreign_pct"]


def twse(d):
    j = get_json("https://www.twse.com.tw/rwd/zh/fund/MI_QFIIS",
                 {"date": d.strftime("%Y%m%d"), "selectType": "ALLBUT0999", "response": "json"}, d)
    if j is None:
        return None
    # 代號 名稱 ISIN 發行股數 尚可投資股數 持有股數 尚可投資比率 持股比率 ...
    return [(d.isoformat(), r[0].strip(), "twse", num(r[3]), num(r[5]), num(r[7])) for r in j.get("data") or []]


def tpex(d):
    j = get_json("https://www.tpex.org.tw/www/zh-tw/insti/qfii", {"date": d.strftime("%Y/%m/%d"), "response": "json"}, d)
    if j is None:
        return None
    t = (j.get("tables") or [{}])[0]
    # 排行 代號 名稱 發行股數 尚可投資股數 持有股數 尚可投資比率 持股比率 ...
    return [(d.isoformat(), str(r[1]).strip(), "tpex", num(r[3]), num(r[5]), num(r[7])) for r in t.get("data") or []]


def weeks(start, today):
    """Fridays of finished weeks, newest first, as YYYYMMDD."""
    d = today - dt.timedelta(days=1)
    while d.weekday() != 4:
        d -= dt.timedelta(days=1)
    out = []
    while d >= start:
        out.append(d.strftime("%Y%m%d"))
        d -= dt.timedelta(days=7)
    return out


def fetch_week(w, root="data"):
    fri = dt.datetime.strptime(w, "%Y%m%d").date()
    for k in range(5):
        d = fri - dt.timedelta(days=k)
        a = twse(d)
        if a is None:
            return False
        if not a:
            continue
        b = tpex(d)
        if not same_state(a, b):
            return False
        write_csv(f"{root}/holding/{w[:4]}/{w}.csv", H, a + b)
        log.info("holding %s (%s): %d", w, d, len(a) + len(b))
        return True
    write_csv(f"{root}/holding/{w[:4]}/{w}.csv", H, [])  # whole week closed
    return True


def fetch_latest(today, root="data"):
    for k in range(5):
        d = today - dt.timedelta(days=k)
        if d.weekday() > 4:
            continue
        a = twse(d)
        b = tpex(d) if a else None
        if a and b:
            write_csv(f"{root}/holding/{d.year}/{d:%Y%m%d}.csv", H, a + b)
            return True
    return False
