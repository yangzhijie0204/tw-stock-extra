"""Every daily / monthly / quarterly set, read only from the official open-data APIs:
  https://openapi.twse.com.tw  and  https://www.tpex.org.tw/openapi
The APIs give the latest day only, so a missed trading day cannot be fetched later.
CSV layouts are the same as the older files in data/."""
import csv, glob, logging, os
from .common import get, num, write_csv
log = logging.getLogger("twx")
A, B = "https://openapi.twse.com.tw/v1", "https://www.tpex.org.tw/openapi/v1"
VH = ["code", "market", "pe", "pb", "yield"]
MH = ["code", "market", "mbuy", "msell", "mbal", "mlimit", "sbuy", "ssell", "sbal", "offset"]
HH = ["date", "code", "market", "shares", "foreign_shares", "foreign_pct"]
RH = ["code", "market", "revenue", "last_month", "last_year", "mom", "yoy", "cum", "cum_last", "cum_yoy"]
INC = {"revenue": ["營業收入", "淨收益", "收益", "收入"], "gross": ["營業毛利（毛損）淨額", "營業毛利（毛損）"],
       "op_income": ["營業利益（損失）", "營業利益"], "net_parent": ["淨利（淨損）歸屬於母公司業主", "淨利（損）歸屬於母公司業主"],
       "net": ["本期淨利（淨損）", "本期稅後淨利（淨損）"], "eps": ["基本每股盈餘（元）"]}
BAL = {"assets": ["資產總額", "資產總計"], "liab": ["負債總額", "負債總計"], "equity": ["權益總額", "權益總計"],
       "bvps": ["每股參考淨值"]}


def rows(url):
    """List of dicts with normalised keys, or None when the call failed."""
    r = get(url, tries=3, timeout=150)
    try:
        j = r.json()
    except Exception:
        log.error("no JSON from %s", url)
        return None
    if not isinstance(j, list) or not j:
        log.error("no rows from %s", url)
        return None
    return [{str(k).strip().replace("(", "（").replace(")", "）").replace(" ", ""): v for k, v in x.items()} for x in j]


def code(x):
    for k in ("Code", "SecuritiesCompanyCode", "公司代號", "股票代號"):
        if x.get(k):
            return str(x[k]).strip()
    return ""


def ymd(s):
    """'1151224' or '20261224' -> '20261224'"""
    s = str(s).strip()
    return s if len(s) == 8 else str(int(s[:3]) + 1911) + s[3:]


def one_date(data):
    d = {ymd(x["Date"]) for x in data}
    return d.pop() if len(d) == 1 else None


def path(root, kind, d):
    return f"{root}/{kind}/{d[:4]}/{d}.csv"


def previous(root, kind, d):
    """Rows of the newest non-empty stored day before d, keyed by code."""
    for p in sorted(glob.glob(f"{root}/{kind}/*/*.csv"), key=os.path.basename, reverse=True)[:40]:
        if os.path.basename(p)[:8] < d:
            x = {r["code"]: r for r in csv.DictReader(open(p, encoding="utf-8"))}
            if x:
                return x
    return {}


def share(pairs):
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
    return sum(a == b for a, b in pairs) / len(pairs) if pairs else 0.0


def valuation(root="data"):
    """Writes the day's P/E, P/B, yield. Returns (twse_date, tpex_date)."""
    a, b = rows(A + "/exchangeReport/BWIBBU_ALL"), rows(B + "/tpex_mainboard_peratio_analysis")
    da, db = one_date(a) if a else None, one_date(b) if b else None
    if not da or da != db:
        log.error("valuation: dates differ or missing (twse=%s tpex=%s), nothing written", da, db)
        return da, db
    write_csv(path(root, "valuation", da), VH,
              [(code(x), "twse", num(x["PEratio"]), num(x["PBratio"]), num(x["DividendYield"]) or 0.0) for x in a] +
              [(code(x), "tpex", num(x["PriceEarningRatio"]), num(x["PriceBookRatio"]), num(x["YieldRatio"]) or 0.0) for x in b])
    log.info("valuation %s: %d", da, len(a) + len(b))
    return da, db


def margin(twse_date, root="data"):
    """The TWSE margin set carries no date. It is published together with the P/E set, so that date is used,
    and the balances are compared with the previous stored day so an old set is never saved under a new date."""
    a, b = rows(A + "/exchangeReport/MI_MARGN"), rows(B + "/tpex_mainboard_margin_balance")
    db = one_date(b) if b else None
    if not a or not db or db != twse_date:
        log.error("margin: dates differ or missing (twse=%s tpex=%s), nothing written", twse_date, db)
        return False
    old = previous(root, "margin", twse_date)
    if old:
        k = [(num(x["融資今日餘額"]), num(x["融資前日餘額"]), num(old[code(x)]["mbal"])) for x in a if code(x) in old]
        same, prev = share([(t, o) for t, _, o in k]), share([(p, o) for _, p, o in k])
        if same > 0.95:
            log.error("margin: TWSE set is still the previous day (%.0f%% equal), nothing written", same * 100)
            return False
        if prev < 0.9:
            log.warning("margin: previous balances match the last stored day for only %.0f%%; a day may be missing", prev * 100)
    z = lambda v: num(v) or 0.0  # the API leaves zero blank
    out = [(code(x), "twse", z(x["融資買進"]), z(x["融資賣出"]), z(x["融資今日餘額"]), z(x["融資限額"]),
            z(x["融券買進"]), z(x["融券賣出"]), z(x["融券今日餘額"]), z(x["資券互抵"])) for x in a]
    out += [(code(x), "tpex", z(x["MarginPurchase"]), z(x["MarginSales"]), z(x["MarginPurchaseBalance"]), z(x["MarginPurchaseQuota"]),
             z(x["ShortConvering"]), z(x["ShortSale"]), z(x["ShortSaleBalance"]), z(x["Offsetting"])) for x in b]
    write_csv(path(root, "margin", twse_date), MH, out)
    log.info("margin %s: %d", twse_date, len(out))
    return True


def holding(root="data"):
    """Shares outstanding for all. Foreign holding for TPEx only: the TWSE API lists just its top 20."""
    a, b = rows(A + "/opendata/t187ap03_L"), rows(B + "/tpex_3insti_qfii")
    d = one_date(b) if b else None
    if not a or not d:
        return False
    iso = f"{d[:4]}-{d[4:6]}-{d[6:]}"
    out = [(iso, code(x), "twse", num(x["已發行普通股數或TDR原股發行股數"]), None, None) for x in a]
    out += [(iso, code(x), "tpex", num(x["NumberOfSharesIssued"]), num(x["CurrentlySharesOC/FIHeld"]),
             num(x["PercentageOfSharesOC/FMIHeld"])) for x in b]
    write_csv(path(root, "holding", d), HH, out)
    log.info("holding %s: %d", d, len(out))
    return True


def stored(p):
    try:
        return sum(1 for _ in open(p, encoding="utf-8")) - 1
    except OSError:
        return 0


def write_if_fuller(p, header, out):
    """Companies report over several days: never replace a file by one with clearly fewer companies."""
    if len(out) < stored(p) * 0.98:
        log.info("%s kept (%d rows stored, %d offered)", p, stored(p), len(out))
        return
    write_csv(p, header, out)
    log.info("%s: %d", p, len(out))


def revenue(root="data"):
    f = ["營業收入-當月營收", "營業收入-上月營收", "營業收入-去年當月營收", "營業收入-上月比較增減（%）", "營業收入-去年同月增減（%）",
         "累計營業收入-當月累計營收", "累計營業收入-去年累計營收", "累計營業收入-前期比較增減（%）"]
    months = {}
    for url, mk in ((A + "/opendata/t187ap05_L", "twse"), (B + "/mopsfin_t187ap05_O", "tpex")):
        data = rows(url)
        if data is None:
            return False
        for x in data:
            v = [num(x.get(k)) for k in f]
            months.setdefault(str(int(x["資料年月"]) + 191100), []).append(
                [code(x), mk] + [None if y is None else round(y, 2) for y in v])
    for ym, out in months.items():
        write_if_fuller(f"{root}/revenue/{ym}.csv", RH, out)
    return True


def financials(root="data"):
    """Income items are cumulative from January, in 千元. Use only after the filing deadline."""
    q = {}
    for mk, inc, bal in (("twse", A + "/opendata/t187ap06_L_", A + "/opendata/t187ap07_L_"),
                         ("tpex", B + "/mopsfin_t187ap06_O_", B + "/mopsfin_t187ap07_O_")):
        for kind in ("ci", "basi", "bd", "fh", "ins", "mim"):
            for base, want in ((inc, INC), (bal, BAL)):
                data = rows(base + kind)
                if data is None:
                    if kind == "ci":
                        return False
                    continue  # some industries have no company in one market
                for x in data:
                    y, s = (str(x.get(a) or x.get(b) or "").strip() for a, b in (("年度", "Year"), ("季別", "Season")))
                    if not y.isdigit() or not s.isdigit():
                        continue
                    e = q.setdefault(f"{int(y) + 1911}Q{int(s)}", {}).setdefault((code(x), mk), {})
                    for k, names in want.items():
                        if k == "revenue" and kind == "fh":  # the API's 淨收益 column holds another item here
                            names = ["利息以外淨收益"]
                        e[k] = next((num(x[n]) for n in names if num(x.get(n)) is not None), None)
    for name, d in q.items():
        write_if_fuller(f"{root}/financials/{name}.csv", ["code", "market", *INC, *BAL],
                        [[c, mk] + [e.get(k) for k in (*INC, *BAL)] for (c, mk), e in sorted(d.items())])
    return True
