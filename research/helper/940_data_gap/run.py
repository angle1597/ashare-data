#!/usr/bin/env python3
"""940 data-gap audit: measure local files only. No network, no writes outside stdout.
Checks data-3y csv.gz (streaming) + gap files + v2 panel npz latest day.
"""
import csv, gzip, hashlib, json, os
from collections import Counter, defaultdict

D3 = os.path.expanduser("~/workspace/data-3y")
CSV_GZ = os.path.join(D3, "ashare_mainboard_daily_20231212_20261211.csv.gz")
PANELS = [
    os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz"),
    os.path.expanduser("~/workspace/18w-work/bs_aligned_v2.npz"),
    os.path.expanduser("~/workspace/18w-work/turn_aligned_v2.npz"),
    os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz"),
    os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz"),
]
FOCUS = ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12"]

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    print("== files data-3y ==")
    for name in sorted(os.listdir(D3)):
        p = os.path.join(D3, name)
        print(f"file {name} size={os.path.getsize(p)}")
    print(f"csv_gz_sha256 {sha256(CSV_GZ)}")

    print("== csv.gz streaming scan ==")
    total = 0; dates = set(); symbols = set()
    per_day = Counter(); per_source_day = Counter()
    focus_syms = defaultdict(set); blanks = defaultdict(Counter)
    dup_focus = Counter(); seen_focus = set()
    dmin = dmax = None
    with gzip.open(CSV_GZ, "rt", newline="") as f:
        r = csv.DictReader(f)
        print("header", ",".join(r.fieldnames))
        for row in r:
            total += 1; d = row["date"]; s = row["symbol"]
            dates.add(d); symbols.add(s); per_day[d] += 1
            per_source_day[(d, row["source"])] += 1
            dmin = d if dmin is None or d < dmin else dmin
            dmax = d if dmax is None or d > dmax else dmax
            if d in FOCUS:
                focus_syms[d].add(s)
                key = (d, s)
                if key in seen_focus: dup_focus[d] += 1
                seen_focus.add(key)
                for col in ("open","high","low","close","volume","amount","prev_close","isST","turnover"):
                    if row[col] == "": blanks[d][col] += 1
    print(f"total_rows {total}")
    print(f"date_min {dmin} date_max {dmax} trading_days {len(dates)} distinct_symbols {len(symbols)}")
    for d in sorted(dates)[-8:]:
        print(f"day {d} rows={per_day[d]}")
    for d in FOCUS:
        src = {k[1]: v for k, v in per_source_day.items() if k[0] == d}
        print(f"focus {d} rows={per_day.get(d,0)} distinct_symbols={len(focus_syms.get(d,()))} "
              f"dup_date_symbol={dup_focus.get(d,0)} sources={src} blanks={dict(blanks.get(d,{}))}")
    if focus_syms.get("2026-12-11") and focus_syms.get("2026-12-08"):
        a, b = focus_syms["2026-12-08"], focus_syms["2026-12-11"]
        print(f"sym_1208_not_1211 {sorted(a-b)}")
        print(f"sym_1211_not_1208 {sorted(b-a)}")
        print(f"universe_minus_1211_rows {3446-len(b)} (vs 3446 v2 universe, reason per stock not checked)")

    print("== gap raw files ==")
    gap_csv = os.path.join(D3, "gap_sina.csv")
    gc = Counter(); gsym = defaultdict(set)
    with open(gap_csv) as f:
        for row in csv.DictReader(f):
            gc[row["date"]] += 1; gsym[row["date"]].add(row["symbol"])
    print(f"gap_sina_by_day {dict(sorted(gc.items()))} total={sum(gc.values())}")
    for name in ("gap_done.txt", "gap_failures.txt"):
        lines = [x for x in open(os.path.join(D3, name)).read().splitlines() if x.strip()]
        print(f"{name} lines={len(lines)} unique_first_field={len({x.split()[0] for x in lines})}")
    summ = json.load(open(os.path.join(D3, "summary.json")))
    print(f"summary_json total_rows={summ['total_rows']} gap_by_day={summ['gap_by_day']} sha_match={summ['sha256']==sha256(CSV_GZ)}")
    man = open(os.path.join(D3, "manifest.md")).read()
    print(f"manifest_exists True chars={len(man)} mentions_2026-12-11={'2026-12-11' in man}")

    print("== panels npz latest day (local read only) ==")
    import numpy as np
    for p in PANELS:
        if not os.path.exists(p):
            print(f"panel {p} MISSING"); continue
        z = np.load(p, allow_pickle=True)
        keys = list(z.files)
        days = [str(x) for x in z["days"]] if "days" in keys else []
        syms = [str(x) for x in z["syms"]] if "syms" in keys else []
        shapes = {k: tuple(z[k].shape) for k in keys if k not in ("days","syms")}
        print(f"panel {os.path.basename(p)} size={os.path.getsize(p)} days={len(days)} "
              f"first={days[0] if days else None} last={days[-1] if days else None} "
              f"last5={days[-5:]} syms={len(syms)} shapes={shapes}")
    pq = os.path.expanduser("~/workspace/18w-work/data/daily_bs.parquet")
    print(f"daily_bs_parquet size={os.path.getsize(pq)} parsed=False reason=no_pyarrow_in_env")
    print("network_calls 0 writes 0")

if __name__ == "__main__":
    main()
