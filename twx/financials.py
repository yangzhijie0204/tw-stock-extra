"""Quarterly income statement and balance sheet summary for all companies (公開資訊觀測站 t163sb04 / t163sb05).
Output: data/financials/YYYYQn.csv. Income items are CUMULATIVE from January, in 千元 (EPS in 元).
Numbers are as shown today, so later restatements are included.
Use only after the filing deadline: Q1 5/15, Q2 8/14, Q3 11/14, Q4 3/31 next year (financials: later)."""
import io, logging
import datetime as dt
import pandas as pd
from .common import get, num, write_csv
log = logging.getLogger("twx")
U = "https://mopsov.twse.com.tw/mops/web/ajax_"
INC = {"revenue": ["營業收入", "淨收益", "收益", "收入"], "gross": ["營業毛利（毛損）淨額", "營業毛利（毛損）"],
       "op_income": ["營業利益（損失）", "營業利益"], "net_parent": ["淨利（淨損）歸屬於母公司業主", "淨利（損）歸屬於母公司業主"],
       "net": ["本期淨利（淨損）", "本期稅後淨利（淨損）"], "eps": ["基本每股盈餘（元）"]}
BAL = {"assets": ["資產總額", "資產總計"], "liab": ["負債總額", "負債總計"], "equity": ["權益總額", "權益總計"],
       "bvps": ["每股參考淨值"]}


def quarters(y0, today):
    dl = {1: (0, 5, 15), 2: (0, 8, 14), 3: (0, 11, 14), 4: (1, 3, 31)}
    return [(y, q) for y in range(y0, today.year + 1) for q in (1, 2, 3, 4)
            if dt.date(y + dl[q][0], dl[q][1], dl[q][2]) < today]


def _norm(s):
    return str(s).replace("(", "（").replace(")", "）").replace(" ", "").replace("\u3000", "")


def _page(rep, kind, y, q, want):
    r = get(U + rep, method="POST", encoding="utf-8", data={
        "encodeURIComponent": 1, "step": 1, "firstin": 1, "off": 1, "isQuery": "Y",
        "TYPEK": kind, "year": y - 1911, "season": f"{q:02d}"})
    if r is None or "代號" not in r.text:
        return None
    out = {}
    for t in pd.read_html(io.StringIO(r.text), converters=None):
        cols = [_norm(c[-1] if isinstance(c, tuple) else c) for c in t.columns]
        if not cols or "代號" not in cols[0]:
            continue
        pick = {k: next((cols.index(n) for n in names if n in cols), None) for k, names in want.items()}
        for row in t.itertuples(index=False):
            code = str(row[0]).strip()
            if code[:4].isdigit():
                out[code] = {k: (None if i is None else num(row[i])) for k, i in pick.items()}
    return out or None


def fetch(y, q, root="data"):
    rows = []
    for kind, mk in (("sii", "twse"), ("otc", "tpex")):
        a, b = _page("t163sb04", kind, y, q, INC), _page("t163sb05", kind, y, q, BAL)
        if a is None or b is None:
            log.error("financials %dQ%d %s failed", y, q, kind)
            return False
        for c in sorted(set(a) | set(b)):
            rows.append([c, mk] + [a.get(c, {}).get(k) for k in INC] + [b.get(c, {}).get(k) for k in BAL])
    write_csv(f"{root}/financials/{y}Q{q}.csv", ["code", "market", *INC, *BAL], rows)
    log.info("financials %dQ%d: %d", y, q, len(rows))
    return True
