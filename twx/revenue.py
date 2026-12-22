"""Monthly revenue of every listed and OTC company (公開資訊觀測站 彙總報表).
Output: data/revenue/YYYYMM.csv code,market,revenue,last_month,last_year,mom,yoy,cum,cum_last,cum_yoy  (revenue in 千元)"""
import io, logging
import pandas as pd
from .common import get, num, write_csv
log = logging.getLogger("twx")
H = ["code", "market", "revenue", "last_month", "last_year", "mom", "yoy", "cum", "cum_last", "cum_yoy"]


def _one(kind, y, m):
    ry = y - 1911
    for host in ("https://mopsov.twse.com.tw", "https://mops.twse.com.tw"):
        for suffix in ("_0", ""):
            url = f"{host}/nas/t21/{kind}/t21sc03_{ry}_{m}{suffix}.html"
            r = get(url, encoding="big5", tries=2)
            if r is None or "代號" not in r.text or "當月營收" not in r.text:
                continue
            tables = pd.read_html(io.StringIO(r.text))
            out = []
            for t in tables:
                if t.shape[1] < 10:
                    continue
                t = t.copy()
                t.columns = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in t.columns]
                for row in t.itertuples(index=False):
                    code = str(row[0]).strip()
                    if not code[:4].isdigit():
                        continue
                    vals = [num(v) for v in row[2:10]]
                    out.append([code, "twse" if kind == "sii" else "tpex"] + vals)
            if out:
                return out
    return None


def fetch(y, m, root="data"):
    a, b = _one("sii", y, m), _one("otc", y, m)
    if a is None or b is None:
        log.error("revenue %d-%02d failed (sii=%s otc=%s)", y, m, a is not None, b is not None)
        return False
    write_csv(f"{root}/revenue/{y}{m:02d}.csv", H, a + b)
    log.info("revenue %d-%02d: %d", y, m, len(a) + len(b))
    return True
