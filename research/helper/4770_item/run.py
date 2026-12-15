# HELPER 4770: classified freshness + refresh-channel inventory (cont. 4765).
# Local read-only. No network, no crawl, no return test, no parameter scan.
import collections, csv, glob, gzip, hashlib, os, re
from datetime import date

HOME = os.path.expanduser("~")
ANN_DIR = os.path.join(HOME, "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
DAILY_GZ = os.path.join(HOME, "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
TODAY = date(2026, 12, 16)          # run date (Asia/Shanghai), fixed for reproducibility
ANCHOR = date(2026, 11, 28)         # task anchor: classified announce_max per 4765

files = sorted(glob.glob(os.path.join(ANN_DIR, "classified/ann_classified_????.csv")))
rows = []
for f in files:
    with open(f, encoding="utf-8") as fh:
        rows += list(csv.DictReader(fh))
sub = [r for r in rows if r["category"] in ("buyback", "increase")]
print(f"[files] classified_year_csv={[os.path.basename(f) for f in files]}")
print(f"[funnel] classified_all={len(rows)} buyback+increase={len(sub)} "
      f"buyback={sum(r['category']=='buyback' for r in sub)} increase={sum(r['category']=='increase' for r in sub)}")
print(f"[funnel] category_all={dict(sorted(collections.Counter(r['category'] for r in rows).items()))}")
print(f"[funnel] source_all={dict(collections.Counter(r['source'] for r in rows))} "
      f"time_quality_all={dict(collections.Counter(r['time_quality'] for r in rows))}")

for label, s in (("all", rows), ("buyback+increase", sub)):
    print(f"[fresh:{label}] n={len(s)} disclose_ts(ei_time)={min(r['disclose_ts'] for r in s)}..{max(r['disclose_ts'] for r in s)} "
          f"announce_date={min(r['announce_date'] for r in s)}..{max(r['announce_date'] for r in s)} "
          f"signal_date={min(r['signal_date'] for r in s)}..{max(r['signal_date'] for r in s)}")
    print(f"[fresh:{label}] rows_announce_after_2026-11-28={sum(r['announce_date']>'2026-11-28' for r in s)} "
          f"rows_disclose_after_2026-11-28={sum(r['disclose_ts'][:10]>'2026-11-28' for r in s)} "
          f"rows_signal_after_2026-11-30={sum(r['signal_date']>'2026-11-30' for r in s)}")

# monthly tail (announce month and disclose month), all categories + subset
for field, key in (("announce_date", lambda r: r["announce_date"][:7]),
                   ("disclose_ts", lambda r: r["disclose_ts"][:7])):
    ca = collections.Counter(key(r) for r in rows)
    cs = collections.Counter(key(r) for r in sub)
    tail = sorted(ca)[-8:]
    print(f"[monthly:{field}] " + " ".join(f"{m}:all={ca[m]},sub={cs[m]}" for m in tail))
# daily tail by announce_date, last 10 present days
cd = collections.Counter(r["announce_date"] for r in rows)
print("[daily_tail:announce_date] " + " ".join(f"{d}={cd[d]}" for d in sorted(cd)[-10:]))

# trading calendar = distinct dates in local main-board daily bars (data-3y)
cal = set()
with gzip.open(DAILY_GZ, "rt", encoding="utf-8") as fh:
    rd = csv.reader(fh); header = next(rd)
    for r in rd:
        cal.add(r[0])
cal = sorted(cal)
print(f"[calendar] source=data-3y/{os.path.basename(DAILY_GZ)} header0={header[0]} "
      f"trading_days={len(cal)} range={cal[0]}..{cal[-1]}")
last_td = date.fromisoformat(cal[-1])
for name, anchor in (("announce_max_anchor", ANCHOR),
                     ("signal_max_sub", date.fromisoformat(max(r["signal_date"] for r in sub))),
                     ("disclose_date_max_sub", date.fromisoformat(max(r["disclose_ts"][:10] for r in sub)))):
    td_after = [d for d in cal if anchor.isoformat() < d <= last_td.isoformat()]
    print(f"[gap:{name}] anchor={anchor} natural_days_to_last_trading_day({last_td})={(last_td-anchor).days} "
          f"natural_days_to_today({TODAY})={(TODAY-anchor).days} "
          f"trading_days_in_(anchor,last_td]={len(td_after)} list={td_after}")
print(f"[gap] today={TODAY} weekday_mon0={TODAY.weekday()} today_in_calendar={TODAY.isoformat() in cal} "
      f"(calendar ends {last_td}; 2026-12-16 trading status not in local calendar)")

# raw shard tail + classified monthly parquet tail (filenames only)
for pat in ("data_raw_2026_h2/ann_raw_*.parquet", "classified/ann_classified_2026??.parquet"):
    fs = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ANN_DIR, pat)))
    print(f"[shards] {pat}: {fs}")

# ---- refresh/crawl script inventory (read-only: purpose line, 403/429 stop, network) ----
SCRIPTS = [
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/backfill.py",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/backfill2.py",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/fill_missing.py",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/merge.py",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classify.py",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/finalize.py",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/stats.py",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/cninfo_spotcheck.py",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/run_years.sh",
    "workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/run2.sh",
    "workspace/ashare-data/crawl/ann.py",
    "workspace/ashare-data/crawl/common.py",
    "workspace/ashare-data/research/crawl_draft/ann.py",
    "workspace/.crawl-tmp/fixes/draft/ann.py",
]
for rel in SCRIPTS:
    p = os.path.join(HOME, rel)
    if not os.path.exists(p):
        print(f"[script] {rel} MISSING"); continue
    txt = open(p, encoding="utf-8", errors="replace").read()
    purpose = ""
    m = re.search(r'"""(.+?)(?:\n|""")', txt, re.S)
    if m: purpose = " ".join(m.group(1).split())[:110]
    stop = bool(re.search(r"status_code in \(403, 429\)|403/429 -> stop|403/429.*stop immediately", txt))
    mentions = len(re.findall(r"\b403\b|\b429\b", txt))
    net = bool(re.search(r"requests\.(get|post)", txt))
    md5 = hashlib.md5(open(p, "rb").read()).hexdigest()[:8]
    print(f"[script] {rel} md5_8={md5} network_requests={int(net)} "
          f"mentions_403_429={mentions} explicit_stop_rule={int(stop)} purpose={purpose!r}")
probes = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ANN_DIR, "probe*.py")))
print(f"[script] 04-ann probe scripts (one-off API probes, not refresh pipeline): {probes}")

print("\nreturns_tested=0 parameter_scan=0 network_calls=0 crawl_executed=0 formal_pass=0")
