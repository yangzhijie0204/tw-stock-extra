"""Shared helpers: polite HTTP with retries, dates, CSV writing."""
import time, random, datetime as dt, os, csv, io, logging
import requests

log = logging.getLogger("twx")
UA = {"User-Agent": "Mozilla/5.0 (tw-stock-extra data collector; personal research)",
      "Accept-Language": "zh-TW,zh;q=0.9"}
SESSION = requests.Session()
SESSION.headers.update(UA)
_last = [0.0]
PAUSE = float(os.environ.get("TWX_PAUSE", "3.5"))  # TWSE blocks IPs that request too fast


def get(url, params=None, tries=4, encoding=None, method="GET", data=None, timeout=40):
    """GET/POST with a pause between calls and exponential backoff."""
    for i in range(tries):
        wait = PAUSE - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait + random.random() * 0.5)
        try:
            if method == "POST":
                r = SESSION.post(url, data=data, params=params, timeout=timeout)
            else:
                r = SESSION.get(url, params=params, timeout=timeout)
            _last[0] = time.time()
            if r.status_code == 200 and r.content:
                if encoding:
                    r.encoding = encoding
                return r
            log.warning("HTTP %s for %s %s", r.status_code, url, params)
        except requests.RequestException as e:
            _last[0] = time.time()
            log.warning("error %s for %s %s", e, url, params)
        if i < tries - 1:
            time.sleep(8 * (i + 1))
    return None


def roc(d: dt.date, sep="/"):
    return f"{d.year - 1911}{sep}{d.month:02d}{sep}{d.day:02d}"


def num(x):
    """'1,234.5' -> 1234.5 ; '-'/'' -> None"""
    if x is None:
        return None
    s = str(x).replace(",", "").replace("%", "").strip()
    if s in ("", "-", "--", "---", "N/A", "X", "除權息", "除息", "除權"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def trading_days(start: dt.date, end: dt.date):
    d = end
    while d >= start:
        if d.weekday() < 5:
            yield d
        d -= dt.timedelta(days=1)


NODATA = ("沒有符合", "查無", "無資料", "沒有資料")


def get_json(url, params, d):
    """Return parsed JSON, {} for a genuine no-data day, None when blocked / malformed / wrong date."""
    r = get(url, params)
    if r is None:
        return None
    try:
        j = r.json()
    except ValueError:
        log.warning("not JSON (blocked?) %s %s", url, params)
        return None
    if not isinstance(j, dict):
        return None
    stat = str(j.get("stat", "ok"))
    if stat.lower() != "ok":
        if any(x in stat for x in NODATA):
            return {}
        log.warning("stat %s for %s %s", stat, url, params)
        return None
    got = str(j.get("date") or "").replace("/", "").replace("-", "")
    if got and got != d.strftime("%Y%m%d"):
        log.warning("asked %s got %s from %s", d, got, url)
        return {}
    return j


def same_state(a, b):
    """Both markets trade on the same days: one empty and one full means a bad answer."""
    return a is not None and b is not None and bool(a) == bool(b)
