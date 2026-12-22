"""Treasury stock buyback programmes by board-resolution year (公開資訊觀測站 t35sc09).
Output: data/buyback/YYYY.csv"""
import io, logging
import pandas as pd
from .common import get, num, write_csv
log = logging.getLogger("twx")
H = ["code", "market", "board_date", "purpose", "plan_shares", "price_low", "price_high", "start", "end", "done",
     "bought_shares", "bought_pct_of_plan", "bought_value", "avg_price", "pct_of_capital"]


def _date(x):
    p = str(x).strip().split("/")
    return f"{int(p[0]) + 1911}-{p[1]}-{p[2]}" if len(p) == 3 and p[0].isdigit() else ""


def fetch(y, root="data"):
    rows = []
    for kind, mk in (("sii", "twse"), ("otc", "tpex")):
        r = get("https://mopsov.twse.com.tw/mops/web/ajax_t35sc09", method="POST", encoding="utf-8", data={
            "encodeURIComponent": 1, "step": 1, "firstin": 1, "off": 1, "TYPEK": kind,
            "d1": f"{y - 1911}0101", "d2": f"{y - 1911}1231", "RD": 1})
        if r is None or "買回" not in r.text:
            log.error("buyback %d %s failed", y, kind)
            return False
        n = 0
        for t in pd.read_html(io.StringIO(r.text)):
            if t.shape[1] < 19:
                continue
            for v in t.itertuples(index=False):
                code = str(v[1]).strip().split(".")[0]
                if not code[:4].isdigit() or not _date(v[3]):
                    continue
                # 序號 代號 名稱 決議日 目的 金額上限 預定股數 最低 最高 起 迄 執行完畢 達標資料 已買回 註銷或轉讓 占預定% 總金額 均價 占股本% 原因
                rows.append([code, mk, _date(v[3]), str(v[4]).split(".")[0], num(v[6]), num(v[7]), num(v[8]), _date(v[9]), _date(v[10]),
                             str(v[11]), num(v[13]), num(v[15]), num(v[16]), num(v[17]), num(v[18])])
                n += 1
        if n == 0:
            log.error("buyback %d %s parsed 0 rows", y, kind)
            return False
    write_csv(f"{root}/buyback/{y}.csv", H, rows)
    log.info("buyback %d: %d", y, len(rows))
    return True
