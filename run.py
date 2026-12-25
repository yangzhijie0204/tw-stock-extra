"""Entry point used by the GitHub Actions workflows.
  python run.py daily   # save the latest day / month / quarter from the official open-data APIs
  python run.py test    # fetch into a temporary folder and compare with the stored files, write nothing"""
import argparse, logging, os, shutil, sys, tempfile
from twx import directors, openapi

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def fetch_all(root):
    day, _ = openapi.valuation(root)
    ok = {"valuation": day is not None and os.path.exists(openapi.path(root, "valuation", day)),
          "margin": bool(day) and openapi.margin(day, root), "holding": openapi.holding(root), "revenue": openapi.revenue(root),
          "financials": openapi.financials(root), "directors": directors.fetch(root)}
    print("RESULT", day, ok)
    return all(ok.values())


def compare(new, old):
    import pandas as pd
    for base, _, files in os.walk(new):
        for f in sorted(files):
            p = os.path.join(base, f); q = os.path.join(old, os.path.relpath(p, new))
            a = pd.read_csv(p, dtype={"code": str}).drop_duplicates(["code", "market"]).set_index(["code", "market"])
            print("FILE", os.path.relpath(p, new), len(a), "stored:", os.path.exists(q))
            if not os.path.exists(q):
                print(a.head(3).to_csv()); continue
            b = pd.read_csv(q, dtype={"code": str}).drop_duplicates(["code", "market"]).set_index(["code", "market"])
            i = a.index.intersection(b.index)
            print("  common", len(i), "only new", len(a.index.difference(b.index)), "only stored", len(b.index.difference(a.index)))
            for c in b.columns.intersection(a.columns):
                x, y = a.loc[i, c], b.loc[i, c]
                if x.dtype == object or y.dtype == object:
                    continue
                bad = ~(((x - y).abs() <= 0.011) | (x.isna() & y.isna()))
                if bad.any():
                    print("  DIFF", c, int(bad.sum()), [(k[0], x[k], y[k]) for k in i[bad][:4]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["daily", "test"])
    if ap.parse_args().mode == "daily":
        return 0 if fetch_all("data") else 1
    tmp = tempfile.mkdtemp()
    try:
        ok = fetch_all(tmp)
        compare(tmp, "data")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
