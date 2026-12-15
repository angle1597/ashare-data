#!/usr/bin/env python3
"""4758: 62 paper isST gap (post 2026-12-08) local-source inventory. Read-only, no network.
Scans candidate local sources for existence/columns/date coverage/isST non-null counts.
Does not modify any data file; does not fill isST."""
import csv, gzip, io, os, zipfile, datetime
from collections import Counter, defaultdict

W = os.path.expanduser("~/workspace")
CUT = "2026-12-09"  # first missing day; last complete day 2026-12-08

def meta(p):
    if not os.path.exists(p):
        return f"exists=0 path={p}"
    st = os.stat(p)
    mt = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
    return f"exists=1 size={st.st_size} mtime={mt} path={p}"

def npz_member(p, name):
    import numpy as np
    with zipfile.ZipFile(p) as z:
        if name not in z.namelist():
            return None
        return np.load(io.BytesIO(z.read(name)), allow_pickle=False)

def scan_npz(p):
    print(meta(p))
    if not os.path.exists(p):
        return None
    with zipfile.ZipFile(p) as z:
        keys = [n[:-4] for n in z.namelist()]
    print(f"  keys={keys}")
    days = npz_member(p, "days.npy")
    if days is not None:
        days = [str(d) for d in days]
        print(f"  days n={len(days)} min={days[0]} max={days[-1]} tail={days[-6:]}")
    isst = npz_member(p, "isST.npy")
    syms = npz_member(p, "syms.npy")
    if syms is not None:
        print(f"  syms n={len(syms)} sample={str(syms[0])}")
    if isst is not None and days is not None:
        for d, row in list(zip(days, isst))[-6:]:
            print(f"  isST {d} true={int(row.sum())} n={len(row)} dtype={isst.dtype}")
        return {"days": days, "isST": isst, "syms": [str(s) for s in syms] if syms is not None else []}
    print("  isST column: absent")
    return None

def scan_csv(p, date_col="date"):
    print(meta(p))
    if not os.path.exists(p):
        return
    rows = 0; dates = Counter(); isst_nn = Counter(); isst_true = Counter()
    with open(p, newline="", encoding="utf-8", errors="replace") as f:
        r = csv.DictReader(f)
        print(f"  columns={r.fieldnames}")
        for row in r:
            rows += 1
            d = row.get(date_col, "")
            dates[d] += 1
            if "isST" in row and row["isST"] not in ("", None):
                isst_nn[d] += 1
                if str(row["isST"]).strip() in ("1", "True", "true"):
                    isst_true[d] += 1
    if dates:
        print(f"  rows={rows} date_min={min(dates)} date_max={max(dates)} n_dates={len(dates)}")
        for d in sorted(dates)[-6:]:
            print(f"  {d} rows={dates[d]} isST_nn={isst_nn[d]} isST_true={isst_true[d]}")

print("== A. data-3y merged daily csv.gz (isST column, full scan) ==")
p = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print(meta(p))
rows = 0; per = defaultdict(lambda: [0, 0, 0])  # date -> rows, isST_nn, isST_true
with gzip.open(p, "rt", encoding="utf-8", errors="replace") as f:
    header = f.readline().strip().split(",")
    print(f"  columns={header}")
    di, ii = header.index("date"), header.index("isST")
    for line in f:
        rows += 1
        parts = line.rstrip("\n").split(",")
        d = parts[di]
        if d >= "2026-12-07":
            per[d][0] += 1
            v = parts[ii] if ii < len(parts) else ""
            if v != "":
                per[d][1] += 1
                if v in ("1", "True", "true", "1.0"):
                    per[d][2] += 1
print(f"  total_rows={rows}")
for d in sorted(per):
    print(f"  {d} rows={per[d][0]} isST_nn={per[d][1]} isST_true={per[d][2]}")

print("== B. gap incremental csvs (sina) ==")
for name in ["gap_sina.csv", "gap_20261214.csv", "gap_20261215.csv"]:
    scan_csv(f"{W}/data-3y/{name}")

print("== C. panel npz sources ==")
bs_v2 = scan_npz(f"{W}/18w-work/bs_aligned_v2.npz")
bs_v3 = scan_npz(f"{W}/helper942/bs_aligned_v3_ext.npz")
scan_npz(f"{W}/18w-work/data/cache_full5_v2.npz")
scan_npz(f"{W}/helper942/cache_full5_v3_ext.npz")
scan_npz(f"{W}/helper2679/cache_full5_v2_plus_20261209_20261214.npz")
scan_npz(f"{W}/18w-work/turn_aligned_v2.npz")

print("== D. parquet sources (readability) ==")
try:
    import pyarrow  # noqa
    print("  pyarrow available=1")
except Exception as e:
    print(f"  pyarrow available=0 ({type(e).__name__})")
try:
    import fastparquet  # noqa
    print("  fastparquet available=1")
except Exception as e:
    print(f"  fastparquet available=0 ({type(e).__name__})")
for p in [f"{W}/18w-work/data/daily_bs.parquet", f"{W}/18w-work/data/fin_bs.parquet",
          f"{W}/helper-14-tail_lift/expanded_daily.parquet"]:
    print(meta(p))
crawl = []
for base, _, files in os.walk(f"{W}/.crawl-tmp"):
    for fn in files:
        if fn.endswith(".parquet"):
            crawl.append(os.path.join(base, fn))
print(f"  crawl_tmp_parquet_files={len(crawl)} total_size={sum(os.path.getsize(x) for x in crawl)}")
print(f"  daily_bs_head.pkl: {meta(W + '/18w-work/daily_bs_head.pkl')} (not loaded: head pickle, unverified)")

print("== E. meta.csv (name snapshot, no date column) ==")
p = f"{W}/18w-work/data/meta.csv"
print(meta(p))
with open(p, newline="", encoding="utf-8", errors="replace") as f:
    r = list(csv.DictReader(f))
    print(f"  columns={list(r[0].keys())} rows={len(r)}")
    st_names = [x for x in r if "ST" in (x.get("name") or "")]
    print(f"  name_contains_ST={len(st_names)} sample={[x['code'] for x in st_names[:5]]}")

print("== F. fin_bs.csv.gz header ==")
p = f"{W}/18w-work/data/fin_bs.csv.gz"
print(meta(p))
with gzip.open(p, "rt", encoding="utf-8", errors="replace") as f:
    print(f"  columns={f.readline().strip().split(',')}")

print("== G. name_has_ST snapshots (workspace depth<=2 discovery) ==")
snaps = []
for e in os.scandir(W):
    if e.is_dir(follow_symlinks=False):
        try:
            for f in os.scandir(e.path):
                if f.is_file() and "snapshot" in f.name.lower() and f.name.endswith(".csv"):
                    snaps.append(f.path)
        except Exception:
            pass
snaps.sort()
print(f"  snapshot_files={len(snaps)}")
# reference: bs_v2 last day (2026-12-08) ST set
ref_st, ref_syms = set(), set()
if bs_v2:
    ref_syms = set(bs_v2["syms"])
    last = bs_v2["isST"][-1]
    ref_st = {s for s, v in zip(bs_v2["syms"], last) if v}
    print(f"  ref bs_v2 last_day={bs_v2['days'][-1]} syms={len(ref_syms)} isST_true={len(ref_st)}")
for p in snaps:
    with open(p, newline="", encoding="utf-8", errors="replace") as f:
        r = list(csv.DictReader(f))
    dates = sorted({x["date"] for x in r}); syms = {x["symbol"] for x in r}
    st = {x["symbol"] for x in r if x.get("name_has_ST") == "1"}
    fetch = sorted({x.get("fetch_ts", "") for x in r})
    print(f"  {os.path.basename(os.path.dirname(p))}/{os.path.basename(p)} rows={len(r)} dates={dates} "
          f"name_has_ST={len(st)} fetch_ts_min={fetch[0]} fetch_ts_max={fetch[-1]} src={sorted({x.get('source','') for x in r})}")
    if ref_syms:
        print(f"    vs panel syms: in_panel={len(syms & ref_syms)} not_in_panel={len(syms - ref_syms)} "
              f"panel_not_in_snap={len(ref_syms - syms)}")
        print(f"    vs 12-08 isST set: both_ST={len(st & ref_st)} snap_only={len(st - ref_st)} "
              f"ref_only={len(ref_st - st)}")

print("== H. funnel / verdict inputs ==")
post = {d: v for d, v in sorted(per.items()) if d >= CUT}
print(f"  merged_csv post_1208_days={list(post)} rows={sum(v[0] for v in post.values())} "
      f"isST_nn={sum(v[1] for v in post.values())}")
if bs_v3:
    ext = [(d, int(r.sum())) for d, r in zip(bs_v3["days"], bs_v3["isST"]) if d >= CUT]
    print(f"  bs_v3_ext post_1208 isST_true_by_day={ext} (942 report: placeholder False, unverified)")
print(f"  snapshot_dates_covered={sorted({os.path.basename(p)[9:19] for p in snaps})}")
print("  real_PIT_isST_source_post_1208_local=0 (name snapshot 2026-12-15 only, definition equivalence unverified)")
print("  formal_pass=0 paper=0/30 HOLD=1")
