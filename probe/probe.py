import sys, json, io, re
sys.path.insert(0, ".")
from twx.common import get, SESSION
def show(tag, url, params=None, method="GET", data=None, enc=None, n=250, js=None):
    r = get(url, params, tries=1, encoding=enc, method=method, data=data)
    if r is None: print("##", tag, "NONE"); return
    print("##", tag, r.status_code, len(r.content), r.headers.get("content-type"))
    try:
        j = r.json()
        if isinstance(j, list): print("   list", len(j), j[:1]); return
        for k, v in j.items():
            if k == "tables":
                for i, t in enumerate(v): print("   table", i, t.get("title"), t.get("fields"), len(t.get("data") or []), (t.get("data") or [])[:2])
            elif isinstance(v, list): print("   ", k, len(v), v[:2])
            else: print("   ", k, str(v)[:150])
    except ValueError:
        t = re.sub(r"<[^>]+>|\s+", " ", r.text); print("   text", re.sub(r"\s+", " ", t)[:n])
for d, s in (("20261218", "2026/12/18"), ("20160104", "2016/01/04")):
    show("qfii twse "+d, "https://www.twse.com.tw/rwd/zh/fund/MI_QFIIS", {"date": d, "selectType": "ALLBUT0999", "response": "json"})
    show("qfii tpex "+d, "https://www.tpex.org.tw/www/zh-tw/insti/qfii", {"date": s, "response": "json"})
    show("qfii tpex old "+d, "https://www.tpex.org.tw/web/stock/3insti/qfii/qfii_result.php", {"l": "zh-tw", "o": "json", "d": f"{int(d[:4])-1911}/{d[4:6]}/{d[6:]}"})
M = "https://mopsov.twse.com.tw/mops/web/"
base = {"encodeURIComponent": 1, "step": 1, "firstin": 1, "off": 1, "isQuery": "Y"}
for y, q in ((115, "03"), (104, "01")):
    for t in ("t163sb04", "t163sb05"):
        show(f"{t} {y}Q{q}", M+"ajax_"+t, method="POST", data={**base, "TYPEK": "sii", "year": y, "season": q}, enc="utf-8", n=500)
for y, m in ((115, "11"), (104, "01")):
    show(f"director stapap1_all {y}{m}", M+"ajax_stapap1_all", method="POST", data={**base, "TYPEK": "sii", "year": y, "month": m}, enc="utf-8", n=500)
    show(f"director IRB110 {y}{m}", M+"ajax_IRB110", method="POST", data={**base, "TYPEK": "sii", "year": y, "month": m}, enc="utf-8", n=500)
    show(f"director stapap1 2330 {y}{m}", M+"ajax_stapap1", method="POST", data={**base, "TYPEK": "sii", "co_id": "2330", "year": y, "month": m, "queryName": "co_id", "inpuType": "co_id", "TYPEK2": "", "keyword4": "", "code1": "", "checkbtn": ""}, enc="utf-8", n=500)
for a, b in (("1150101", "1151221"), ("1040101", "1041231")):
    show(f"buyback {a}", M+"ajax_t35sc09", method="POST", data={**base, "TYPEK": "sii", "d1": a, "d2": b, "RD": 1}, enc="utf-8", n=700)
for p in ("opendata/t187ap03_L", "opendata/t187ap11_L", "opendata/t187ap14_L"):
    show("openapi "+p, "https://openapi.twse.com.tw/v1/"+p)
