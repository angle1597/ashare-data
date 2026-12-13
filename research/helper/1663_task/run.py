#!/usr/bin/env python3
"""1663: 12-14 six-source backfill execution-check dry-run (record only).

Sources per 1658 checklist: isST / amount / official preclose / name /
auction snapshot / first-minute price.
LOCAL ONLY: no network calls (avoids 403/429 and weekend no-data
misjudgment). Checks (a) local data files: existence, fields, last date,
blank counts; (b) local scripts: field tokens they claim to capture.
Reachability of any external source is NOT tested here -> unverified.
No strategy judgment, no candidate list.
"""
import csv, gzip, json, os, re, collections

HOME = os.path.expanduser("~")
CSV = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
TARGET_DATES = ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]
CHECK_FIELDS = ["isST", "amount", "turnover", "prev_close"]

print("MODE local-dry-run no-network record-only")
print("NOTE external reachability not tested in this run -> unverified for all six sources")

# ---------- 1. local daily csv coverage ----------
stats = {d: {"n": 0, "blank": collections.Counter()} for d in TARGET_DATES}
last_nonblank = {}   # field -> last date with >=1 nonblank
total = 0
header = []
if os.path.exists(CSV):
    with gzip.open(CSV, "rt", newline="") as f:
        r = csv.DictReader(f)
        header = r.fieldnames or []
        for row in r:
            total += 1
            d = row["date"]
            for fld in CHECK_FIELDS:
                if row.get(fld, "") not in ("", None):
                    if d > last_nonblank.get(fld, ""):
                        last_nonblank[fld] = d
            if d in stats:
                s = stats[d]; s["n"] += 1
                for fld in CHECK_FIELDS:
                    if row.get(fld, "") in ("", None):
                        s["blank"][fld] += 1
print(f"\nCSV {CSV} exists={os.path.exists(CSV)} size={os.path.getsize(CSV) if os.path.exists(CSV) else 'NA'}")
print("CSV_HEADER", header)
print("CSV_HAS_NAME_FIELD", "name" in header)
print("CSV_HAS_OFFICIAL_PRECLOSE_FIELD",
      any("preclose" in (c or "").lower() and c != "prev_close" for c in header))
print("CSV_TOTAL_ROWS", total)
for fld in CHECK_FIELDS:
    print(f"CSV_LAST_NONBLANK {fld}={last_nonblank.get(fld, 'NONE')}")
for d in TARGET_DATES:
    s = stats[d]
    blanks = " ".join(f"{fld}={s['blank'][fld]}/{s['n']}" for fld in CHECK_FIELDS)
    print(f"CSV_DATE {d} n={s['n']} blank: {blanks}")

# ---------- 2. local panel npz ----------
try:
    import numpy as np
    for path in [f"{HOME}/workspace/18w-work/data/cache_full5_v2.npz",
                 f"{HOME}/workspace/18w-work/bs_aligned_v2.npz",
                 f"{HOME}/workspace/18w-work/turn_aligned_v2.npz"]:
        print(f"\nNPZ {path} exists={os.path.exists(path)} "
              f"size={os.path.getsize(path) if os.path.exists(path) else 'NA'}")
        if not os.path.exists(path):
            continue
        z = np.load(path, allow_pickle=True)
        print("NPZ_KEYS", z.files)
        if "days" in z.files and z["days"].size:
            print(f"NPZ_DAYS first={z['days'].flat[0]} last={z['days'].flat[-1]}")
        z.close()
except Exception as e:
    print("NPZ_CHECK_FAILED", type(e).__name__, e)

# ---------- 3. local script field evidence (grep, no execution) ----------
# source -> list of (script path, token regex describing the claimed field)
SCRIPT_CHECKS = {
    "isST": [
        ("workspace/ashare-data/fetch_bs.py", r"FIELDS\s*=.*isST"),
        ("workspace/data-3y/collect_3y.py", r"isST"),
    ],
    "amount": [
        ("workspace/ashare-data/fetch_bs.py", r"FIELDS\s*=.*amount"),
        ("workspace/data-3y/collect_3y.py", r"amount"),
        ("workspace/helper-02-auction/collect_auction_0930.py", r"amount_at_snapshot"),
    ],
    "official_preclose": [
        ("workspace/ashare-data/fetch_bs.py", r"FIELDS\s*=.*preclose"),
        ("workspace/helper-02-auction/collect_auction_0930.py", r'preclose.*昨收|昨收.*preclose|preclose=df'),
        ("workspace/data-3y/collect_3y.py", r"prev_close"),
    ],
    "name": [
        ("workspace/ashare-data/fetch_bs.py", r'query_stock_basic|\"name\"'),
        ("workspace/helper-02-auction/collect_auction_0930.py", r'"名称": "name"'),
        ("workspace/ashare-data/crawl/zt.py", r'n="name"'),
        ("workspace/ashare-data/crawl/ann.py", r"short_name|secName"),
    ],
    "auction": [
        ("workspace/ashare-data/crawl/auction.py", r"auc_price|opening_match_history"),
        ("workspace/helper-02-auction/collect_auction_0930.py", r"stock_zh_a_spot_sina|今开"),
        ("workspace/ashare-data/crawl/hf_backfill.py", r'09:30|auc_price'),
    ],
    "first_minute": [
        ("workspace/ashare-data/crawl/hf_backfill.py", r"1min|09:31|first_min|resample"),
        ("workspace/helper-02-auction/collect_auction_0930.py", r"09:31|first_min"),
    ],
}
print("\nSCRIPT_FIELD_EVIDENCE (grep only, scripts not executed, no network)")
script_hits = {}
for src, checks in SCRIPT_CHECKS.items():
    hits = 0
    for rel, pat in checks:
        path = os.path.join(HOME, rel)
        if not os.path.exists(path):
            print(f"SCRIPT {src} {rel} exists=False")
            continue
        lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
        matched = [ln.strip()[:120] for ln in lines if re.search(pat, ln)]
        hits += len(matched)
        print(f"SCRIPT {src} {rel} exists=True size={os.path.getsize(path)} "
              f"pattern_hits={len(matched)} first={matched[0] if matched else 'NONE'}")
    script_hits[src] = hits

# fetch_bs local outputs (baostock route would land here)
for rel in ["workspace/ashare-data/daily_bs.parquet", "workspace/ashare-data/meta.csv",
            "workspace/ashare-data/out"]:
    p = os.path.join(HOME, rel)
    print(f"LOCAL_ARTIFACT {rel} exists={os.path.exists(p)}")

# ---------- 4. local auction / minute data artifacts ----------
print("\nLOCAL_AUCTION_MINUTE_ARTIFACTS")
helper_json = f"{HOME}/workspace/helper-02-auction/results/auction_2026-12-11_test.json"
print(f"ARTIFACT {helper_json} exists={os.path.exists(helper_json)}")
if os.path.exists(helper_json):
    j = json.load(open(helper_json, encoding="utf-8"))
    print("ARTIFACT_JSON", {k: j.get(k) for k in
          ("date", "test_mode", "snapshot_time", "rows_main_board", "unverified")})
parquet = f"{HOME}/workspace/helper-02-auction/results/auction_2026-12-11_test.parquet"
print(f"ARTIFACT {parquet} exists={os.path.exists(parquet)} "
      f"size={os.path.getsize(parquet) if os.path.exists(parquet) else 'NA'}")
try:
    import pyarrow.parquet as pq  # noqa
    print("PARQUET_READABLE True")
except Exception as e:
    print(f"PARQUET_READABLE False ({type(e).__name__}: no pyarrow/fastparquet) "
          "-> parquet columns unverified in this run")
for rel in ["workspace/.crawl-tmp/run/auction/data"]:
    p = os.path.join(HOME, rel)
    n = len(os.listdir(p)) if os.path.isdir(p) else "NA"
    print(f"ARTIFACT_DIR {rel} exists={os.path.isdir(p)} entries={n}")
# any local hf auc/m5 parquet under workspace top levels
found = []
for root, dirs, files in os.walk(f"{HOME}/workspace"):
    depth = root[len(f"{HOME}/workspace"):].count(os.sep)
    if depth > 2:
        dirs[:] = []
        continue
    for fn in files:
        if re.match(r"hf_(auc|m5)_.*\.parquet$|auc_\d{6}\.parquet$", fn):
            found.append(os.path.join(root, fn))
print(f"LOCAL_HF_AUC_M5_PARQUET count={len(found)} {found[:5]}")

# ---------- 5. six-source record summary (no judgment) ----------
print("\nSIX_SOURCE_RECORD (local coverage + script evidence; external reachability unverified)")
rows = [
    ("isST", f"csv last_nonblank={last_nonblank.get('isST')}, blank 12-09~11 all rows (see CSV_DATE)",
     "fetch_bs.py FIELDS has isST; collect_3y sina segment leaves blank",
     "12-09~11 + 12-14 values absent locally"),
    ("amount", f"csv last_nonblank={last_nonblank.get('amount')}, blank 12-09~11 all rows",
     "fetch_bs.py FIELDS has amount; helper-02 spot has amount_at_snapshot (snapshot, not daily amount)",
     "12-09~11 daily amount absent locally"),
    ("official_preclose", "csv has no preclose field; prev_close last_nonblank="
     f"{last_nonblank.get('prev_close')} (derived prior close per 1658/manifest)",
     "fetch_bs.py FIELDS has preclose; helper-02 labels sina 昨收 as preclose (official nature unverified)",
     "no local official-preclose series; 12-14 value absent"),
    ("name", "csv has no name field; no local meta.csv (see LOCAL_ARTIFACT)",
     "fetch_bs meta name / helper-02 名称->name / zt.py pool name / ann.py short_name (partial universes)",
     "no local full-universe name table"),
    ("auction", "helper-02 test parquet 2026-12-11 test_mode snapshot 13:29 (not 09:25); "
     ".crawl-tmp auction data dir entries printed above; hf auc parquet count printed above",
     "crawl/auction.py TDX auc_price; helper-02 sina 今开; hf_backfill 09:30 bar (hist. to 2026-08 per docstring, unverified here)",
     "no local 12-14 09:25 snapshot (future); source reachability unverified (no network)"),
    ("first_minute", "no local first-minute artifact found above",
     "hf_backfill 1min source + 5min resample; no explicit 09:31/first_min extraction token in checked scripts",
     "09:31 first-minute price has no local data and no explicit extraction script; unverified"),
]
for src, local, script, gap in rows:
    print(f"SOURCE {src} | local: {local} | script: {script} | gap: {gap} | "
          f"script_pattern_hits={script_hits.get(src)} | reachability=unverified-no-network")
print("\nDONE record-only, no network, no strategy judgment, no candidate list")
