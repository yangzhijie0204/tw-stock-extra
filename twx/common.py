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


def get(url, params=None, tries=4, encoding=None, method="GET", data=None):
    """GET/POST with a pause between calls and exponential backoff."""
    for i in range(tries):
        wait = PAUSE - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait + random.random() * 0.5)
        try:
            if method == "POST":
                r = SESSION.post(url, data=data, params=params, timeout=40)
            else:
                r = SESSION.get(url, params=params, timeout=40)
            _last[0] = time.time()
            if r.status_code == 200 and r.content:
                if encoding:
                    r.encoding = encoding
                return r
            log.warning("HTTP %s for %s %s", r.status_code, url, params)
        except requests.RequestException as e:
            _last[0] = time.time()
            log.warning("error %s for %s %s", e, url, params)
        time.sleep(10 * (i + 1) ** 2)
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
