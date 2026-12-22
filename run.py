"""Entry point used by the GitHub Actions workflows.
  python run.py daily                 # last ~7 trading days + recent revenue months
  python run.py backfill --minutes 45 # fill missing history back to START, newest first
  python run.py test                  # fetch one recent day + one month, print a summary, write nothing"""
import argparse, datetime as dt, json, logging, os, sys, time
from twx import valuation, margin, revenue, holding, financials, buyback, directors
from twx.common import trading_days

START = dt.date(2015, 1, 1)
ROOT = "data"
FAIL = f"{ROOT}/_failed.json"
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("twx")


def taipei_today():
    return (dt.datetime.utcnow() + dt.timedelta(hours=8)).date()


def load_fail():
    try:
        return json.load(open(FAIL))
    except Exception:
        return {}


def save_fail(f):
    os.makedirs(ROOT, exist_ok=True)
    json.dump(f, open(FAIL, "w"), ensure_ascii=False, indent=1, sort_keys=True)


def have(kind, d):
    return os.path.exists(f"{ROOT}/{kind}/{d.year}/{d:%Y%m%d}.csv")


def do_day(d, fails, force=False):
    key = d.isoformat()
    if not force and fails.get(key, 0) >= 3:
        return
    ok = True
    if force or not have("valuation", d):
        ok &= valuation.fetch(d, ROOT)
    if force or not (have("margin", d) and have("daytrade", d)):
        ok &= margin.fetch(d, ROOT)
    if ok:
        fails.pop(key, None)
    else:
        fails[key] = fails.get(key, 0) + 1


def months(start, end):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["daily", "backfill", "test"])
    ap.add_argument("--minutes", type=float, default=45)
    a = ap.parse_args()
    today = taipei_today()
    fails = load_fail()
    t0 = time.time()
    if a.mode == "test":
        d = next(x for x in trading_days(today - dt.timedelta(days=10), today - dt.timedelta(days=1)))
        print("valuation twse", (valuation.twse(d) or [])[:3])
        print("valuation tpex", (valuation.tpex(d) or [])[:3])
        print("margin twse", (margin.twse_margin(d) or [])[:3])
        print("margin tpex", (margin.tpex_margin(d) or [])[:3])
        for d2 in (d, dt.date(2015, 3, 4), dt.date(2015, 2, 19)):  # recent, old, holiday
            for n, f in (("val twse", valuation.twse), ("val tpex", valuation.tpex), ("mar twse", margin.twse_margin),
                         ("mar tpex", margin.tpex_margin), ("dt twse", margin.twse_daytrade), ("dt tpex", margin.tpex_daytrade),
                         ("hold twse", holding.twse), ("hold tpex", holding.tpex)):
                x = f(d2)
                print("T", d2, n, None if x is None else len(x), (x or [])[:1])
        import tempfile, pandas as pd
        tmp = tempfile.mkdtemp()
        print("T fin", financials.fetch(2026, 3, tmp), financials.fetch(2015, 1, tmp))
        print("T buyback", buyback.fetch(2026, tmp), buyback.fetch(2015, tmp))
        print("T directors", directors.fetch(tmp))
        for root, _, fs in os.walk(tmp):
            for fn in fs:
                x = pd.read_csv(os.path.join(root, fn), dtype={"code": str})
                print("T", fn, x.shape); print(x[x.code.isin(["2330", "1101", "2881", "3105", "6488"])].head(5).to_csv(index=False)); print(x.isna().mean().round(2).to_dict())
        return
    if a.mode == "daily":
        for d in list(trading_days(today - dt.timedelta(days=10), today)):
            # today's data appears after ~16:00; re-fetch the last 2 days to catch late corrections
            do_day(d, fails, force=(today - d).days <= 2)
        for y, m in months(today - dt.timedelta(days=62), today - dt.timedelta(days=28)):
            revenue.fetch(y, m, ROOT)
        holding.fetch_latest(today, ROOT)
        directors.fetch(ROOT)
        buyback.fetch(today.year, ROOT)
        for y, q in financials.quarters(START.year, today)[-2:]:
            financials.fetch(y, q, ROOT)
        save_fail(fails)
        return
    def budget():
        return time.time() - t0 < a.minutes * 60

    def once(key, path, fn, *args):
        if budget() and not os.path.exists(path) and fails.get(key, 0) < 3:
            if fn(*args, ROOT):
                fails.pop(key, None)
            else:
                fails[key] = fails.get(key, 0) + 1

    # small sets first (few requests), then daily files newest -> oldest
    for y in range(START.year, today.year + 1):
        once(f"buyback{y}", f"{ROOT}/buyback/{y}.csv", buyback.fetch, y)
    for y, q in financials.quarters(START.year, today):
        once(f"fin{y}Q{q}", f"{ROOT}/financials/{y}Q{q}.csv", financials.fetch, y, q)
    for w in holding.weeks(START, today):
        once(f"hold{w}", f"{ROOT}/holding/{w[:4]}/{w}.csv", holding.fetch_week, w)
    save_fail(fails)
    for y, m in months(START, today - dt.timedelta(days=28)):
        if time.time() - t0 > a.minutes * 60:
            break
        if not os.path.exists(f"{ROOT}/revenue/{y}{m:02d}.csv") and fails.get(f"rev{y}{m:02d}", 0) < 3:
            if not revenue.fetch(y, m, ROOT):
                fails[f"rev{y}{m:02d}"] = fails.get(f"rev{y}{m:02d}", 0) + 1
    for d in trading_days(START, today - dt.timedelta(days=1)):
        if time.time() - t0 > a.minutes * 60:
            break
        if have("valuation", d) and have("margin", d) and have("daytrade", d):
            continue
        do_day(d, fails)
        save_fail(fails)
    save_fail(fails)
    left = sum(1 for d in trading_days(START, today - dt.timedelta(days=1))
               if not (have("valuation", d) and have("margin", d) and have("daytrade", d)) and fails.get(d.isoformat(), 0) < 3)
    log.info("backfill: %d trading days still missing", left)


if __name__ == "__main__":
    sys.exit(main())
