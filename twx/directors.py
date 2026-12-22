"""Director/supervisor holdings per company, latest month only (open data has no history, so it accumulates).
Personal names are used only to drop duplicate rows and are not stored.
Output: data/directors/YYYYMM_market.csv  code,market,dir_shares,dir_pledged"""
import logging
from .common import get, num, write_csv
log = logging.getLogger("twx")
SRC = (("twse", "https://openapi.twse.com.tw/v1/opendata/t187ap11_L"),
       ("tpex", "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap11_O"))


def fetch(root="data"):
    return all([_one(mk, url, root) for mk, url in SRC])


def _one(mk, url, root):
    months = {}
    if True:
        r = get(url, tries=2, timeout=150)
        try:
            data = r.json()
        except Exception:
            log.error("directors %s failed", mk)
            return False
        seen, n = set(), 0
        for x in data:
            x = {str(k).strip(): v for k, v in x.items()}
            code = str(x.get("公司代號") or x.get("SecuritiesCompanyCode") or "").strip()
            title, who = str(x.get("職稱", "")), str(x.get("姓名", ""))
            ym = str(x.get("資料年月", ""))
            if not code or "本人" not in title or not ("董事" in title or "監察" in title) or (code, who) in seen:
                continue
            seen.add((code, who))
            ym = str(int(ym) + 191100)
            s = months.setdefault(ym, {}).setdefault((code, mk), [0, 0])
            s[0] += num(x.get("目前持股")) or 0
            s[1] += num(x.get("設質股數")) or 0
            n += 1
        if not n:
            log.error("directors %s parsed 0 rows, keys %s", mk, list(data[0]) if data else None)
            return False
    for ym, m in months.items():
        write_csv(f"{root}/directors/{ym}_{mk}.csv", ["code", "market", "dir_shares", "dir_pledged"],
                  [[c, k, *v] for (c, k), v in sorted(m.items())])
    log.info("directors %s: %s", mk, {k: len(v) for k, v in months.items()})
    return True
