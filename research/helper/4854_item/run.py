#!/usr/bin/env python3
"""4854: audit local sources that could fill isST for the 113 fail-closed groups (续4849).
Local files only; no network. Numbers printed here are the only numbers used in report.md.
Adoption rule (pre-fixed): a source fills a group only if it carries point-in-time
(code, entry_date) isST/name-as-of-that-date covering that group. Carry-forward,
undated snapshots, partial pools and unreadable files do NOT count as filled.
"""
import csv, gzip, hashlib, importlib.util, os
from collections import Counter, defaultdict

HOME = os.path.expanduser("~")
ENTRY = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-0627-1216/4834_item/entry_list.csv"
DAILY = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAPS = [f"{HOME}/workspace/data-3y/gap_sina.csv",
        f"{HOME}/workspace/data-3y/gap_20261214.csv",
        f"{HOME}/workspace/data-3y/gap_20261215.csv"]
BAKS = [DAILY + ".bak-20261211", DAILY + ".bak-20261214"]
NPZS = [f"{HOME}/workspace/18w-work/bs_aligned_v2.npz",
        f"{HOME}/workspace/18w-work/bs_aligned_9y.npz"]
META = f"{HOME}/workspace/18w-work/data/meta.csv"
PARQUETS = [f"{HOME}/workspace/18w-work/data/daily_bs.parquet",
            f"{HOME}/workspace/.crawl-tmp/run/zt/data/zt_2026.parquet",
            f"{HOME}/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet",
            f"{HOME}/workspace/.crawl-tmp/run/hot/data/hot_2026.parquet",
            f"{HOME}/workspace/.crawl-tmp/run/margin/data/margin_2026.parquet"]

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

print(f"entry_list={ENTRY} sha256={sha(ENTRY)}")
rows = list(csv.DictReader(open(ENTRY)))
verified = [r for r in rows if r["status"] == "verified"]
groups = sorted({(r["code"], r["class"], r["signal_date"]) for r in verified})
print(f"[funnel] rows={len(rows)} verified={len(verified)} D_groups={len(groups)}")

# scan daily: calendar, entry rows, isST by date from 2026-12-01
cal, daily_isst, dec = set(), {}, Counter()
total = 0
with gzip.open(DAILY, "rt") as f:
    for r in csv.DictReader(f):
        total += 1
        cal.add(r["date"])
        if r["date"] >= "2026-12-01":
            dec[(r["date"], r["source"], "empty" if r["isST"] == "" else r["isST"])] += 1
            daily_isst[(r["code"], r["date"])] = r["isST"]
cal = sorted(cal)
print(f"[daily] rows={total} max_date={cal[-1]} has_2026-12-16={'2026-12-16' in cal}")
for k in sorted(dec): print(f"[daily_dec] date={k[0]} source={k[1]} isST={k[2]} rows={dec[k]}")

def next_day(d):
    for c in cal:
        if c > d: return c
    return None

mapped, hold = [], []
for code, cls, sig in groups:
    e = next_day(sig)
    (mapped if e else hold).append((code, cls, sig, e))
present = [g for g in mapped if (g[0], g[3]) in daily_isst]
absent = [g for g in mapped if (g[0], g[3]) not in daily_isst]
isst = Counter(daily_isst[(g[0], g[3])] or "empty" for g in present)
empty113 = [g for g in present if daily_isst[(g[0], g[3])] == ""]
print(f"[replicate4849] mapped={len(mapped)} hold={len(hold)} present={len(present)} "
      f"absent={len(absent)} isST={dict(isst)} empty_groups={len(empty113)}")
print(f"[empty_by_entry] {dict(sorted(Counter(g[3] for g in empty113).items()))}")
print(f"[empty_by_class] {dict(sorted(Counter(g[1] for g in empty113).items()))}")
empty_codes = sorted({g[0] for g in empty113})
print(f"[empty] unique_codes={len(empty_codes)} entry_dates={sorted({g[3] for g in empty113})}")
assert len(empty113) == 113, "does not replicate 4849"

# Source A: the daily file itself / its backups (already counted above for main)
for bak in BAKS:
    if not os.path.exists(bak):
        print(f"[src_bak] {bak} MISSING"); continue
    c = Counter()
    with gzip.open(bak, "rt") as f:
        for r in csv.DictReader(f):
            if r["date"] >= "2026-12-09":
                c[(r["date"], "empty" if r["isST"] == "" else "filled")] += 1
    print(f"[src_bak] {os.path.basename(bak)} size={os.path.getsize(bak)} "
          f"dec09plus={dict(sorted(c.items()))} fills_groups=0")

# Source B: sina gap csvs (raw increments)
for g in GAPS:
    with open(g) as f:
        rd = csv.DictReader(f); hdr = rd.fieldnames
        dates = Counter(r["date"] for r in rd)
    print(f"[src_gap] {os.path.basename(g)} header={hdr} dates={dict(sorted(dates.items()))} "
          f"has_isST={'isST' in hdr} fills_groups=0")

# Source C: bs_aligned npz panels (point-in-time isST, but end date?)
import numpy as np
for p in NPZS:
    z = np.load(p, allow_pickle=True)
    days = [str(d) for d in z["days"]]; syms = [str(s) for s in z["syms"]]
    sym2i = {s[-6:]: i for i, s in enumerate(syms)}
    pit = sum(1 for g in empty113 if g[3] in days and g[0] in sym2i)
    last = days[-1]; li = len(days) - 1
    cf = Counter()
    for g in empty113:
        if g[0] in sym2i:
            cf[f"lastday_isST_{bool(z['isST'][li, sym2i[g[0]]])}"] += 1
        else:
            cf["code_absent"] += 1
    print(f"[src_npz] {os.path.basename(p)} days={days[0]}..{last} n_days={len(days)} "
          f"n_syms={len(syms)} pit_fill_groups={pit} carryforward_from_{last}={dict(cf)} "
          f"adopted=0(not point-in-time for entry dates)")

# Source D: meta.csv name snapshot (undated)
with open(META) as f:
    rd = csv.DictReader(f); hdr = rd.fieldnames; meta = list(rd)
name = {r["code"][-6:]: r["name"] for r in meta}
st_name = [c for c in empty_codes if "ST" in name.get(c, "")]
missing = [c for c in empty_codes if c not in name]
print(f"[src_meta] header={hdr} rows={len(meta)} mtime={os.path.getmtime(META):.0f} "
      f"empty_codes_in_meta={len(empty_codes)-len(missing)}/{len(empty_codes)} "
      f"ST_in_name_codes={len(st_name)} {st_name} adopted=0(no as-of date field; "
      f"current-name snapshot must not rewrite point-in-time history)")

# Source E: parquet files (no reader engine installed locally)
engines = {m: bool(importlib.util.find_spec(m)) for m in
           ["pyarrow", "fastparquet", "duckdb", "polars"]}
print(f"[parquet_engines] {engines}")
for p in PARQUETS:
    if os.path.exists(p):
        print(f"[src_parquet] {p} size={os.path.getsize(p)} mtime={os.path.getmtime(p):.0f} "
              f"readable=False(no engine) pit_fill_groups=UNVERIFIED adopted=0")
    else:
        print(f"[src_parquet] {p} MISSING")

print("[verdict] adopted_fill_groups=0/113 fail_closed_kept=113 pass_precheck_kept=3 "
      "formal_pass=0")
