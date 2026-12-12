"""660 data-landed recheck17: repo (PAT) + local panel/daily_bs/data-3y/ann,
December-announcement testable scope, independent weighted spotcheck of 648.
Paper only, no push, no HELPER_TODO edit. Parquet dates from footer column
statistics (no pyarrow in sandbox); ann row counts from crawler log."""
import csv, gzip, json, os, re, struct, subprocess
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")
GH = f"{W}/custom-connectors/custom.github-pat/bin/gh_pat.py"

def footer_col_stats(path, col):
    b = open(path, "rb").read()
    flen = struct.unpack("<I", b[-8:-4])[0]
    foot = b[-8-flen:-8]
    toks = [m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{4,}", foot)]
    return [(toks[i+1], toks[i+2]) for i in range(len(toks)-2) if toks[i] == col
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+1])
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+2])]

# 1) repo latest state via PAT helper
try:
    out = subprocess.run(["python3", GH, "get-repo", "angle1597", "ashare-data"],
                         capture_output=True, text=True, timeout=60).stdout
    repo = json.loads(out)["payload"]
    print(f"REPO angle1597/ashare-data pushed_at={repo['pushed_at']} updated_at={repo['updated_at']} size_kb={repo['size']}")
    out = subprocess.run(["python3", GH, "get-file", "angle1597", "ashare-data",
                          "research/data/v2/README.md"],
                         capture_output=True, text=True, timeout=60).stdout
    content = json.loads(out)["content"]
    for line in content.splitlines():
        if "cache_full5_9y" in line or "cache_full5_v2" in line:
            print("REPO_V2", line.strip())
except Exception as e:
    print(f"REPO check failed: {e} (未核实)")

# 2) local panel
z = np.load(f"{W}/18w-work/data/cache_full5_9y.npz", allow_pickle=True)
days = [str(d) for d in z["days"]]
print(f"PANEL cache_full5_9y days={len(days)} {days[0]}..{days[-1]}")

# 3) daily_bs.parquet footer date stats
p = f"{W}/18w-work/data/daily_bs.parquet"
pairs = footer_col_stats(p, "date")
print(f"DAILY_BS bytes={os.path.getsize(p)} date_max={max(a for a,_ in pairs)} date_min={min(b for _,b in pairs)} row_groups={len(pairs)}")

# 4) data-3y actual scan 2026-12-08..11 key-field non-empty
cnt, nonempty = Counter(), defaultdict(Counter)
with gzip.open(f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-12-08":
            cnt[r["date"]] += 1
            for k in ("amount", "isST", "turnover", "close"):
                if r[k] not in ("", None):
                    nonempty[r["date"]][k] += 1
for d in sorted(cnt):
    print(f"DATA3Y {d} rows={cnt[d]} nonempty_amount={nonempty[d]['amount']} isST={nonempty[d]['isST']} turnover={nonempty[d]['turnover']} close={nonempty[d]['close']}")

# 5) December announcements: footer + log counts + testable scope
p = f"{W}/.crawl-tmp/run/ann/data/ann_202612.parquet"
pairs = footer_col_stats(p, "notice_date")
print(f"ANN ann_202612.parquet bytes={os.path.getsize(p)} notice_min={min(b for _,b in pairs)} notice_max={max(a for a,_ in pairs)} parquet_rows=未核实(no pyarrow)")
log = open(f"{W}/.crawl-tmp/run/ann.2026-12-11.log").read().splitlines()
ann_by_day = {}
for x in log:
    m = re.match(r"(2026-12-\d\d) (\d+)$", x)
    if m:
        ann_by_day[m.group(1)] = int(m.group(2))
print(f"ANN_LOG by_notice_day={ann_by_day} total={sum(ann_by_day.values())} fetched=2026-12-11")
# testable scope: panel prices to 2026-12-08, daily_bs complete to 2026-12-09,
# data-3y price-only to 2026-12-11. T+1 entry needs next trading day price.
# notice<=12-07: entry<=12-08 in panel; notice=12-08: entry 12-09 daily_bs only;
# notice=12-09/10: entry 12-10/11 price-only (no isST/amount); notice>=12-11: no entry price.
scope = {
    "notice<=2026-12-07 entry_in_panel": sum(v for k, v in ann_by_day.items() if k <= "2026-12-07"),
    "notice=2026-12-08 entry_12-09_daily_bs_only": ann_by_day.get("2026-12-08", 0),
    "notice=2026-12-09..10 entry_price_only_no_isST_amount": sum(v for k, v in ann_by_day.items() if "2026-12-09" <= k <= "2026-12-10"),
    "notice>=2026-12-11 no_entry_price_yet": sum(v for k, v in ann_by_day.items() if k >= "2026-12-11"),
}
for k, v in scope.items():
    print(f"ANN_SCOPE {k} n={v}")
print("ANN_SCOPE note: exit/holding window beyond 2026-12-09 has no complete daily bars; "
      "no new complete event-return window; announcement completeness after 2026-12-11 fetch 未核实")

print("LANDED full_daily_1210_1211_with_isST_amount=NO (repo v2 panel & local panel max 2026-12-08; "
      "daily_bs max 2026-12-09; data-3y 12-09..11 amount/isST/turnover nonempty=0, price-only PARTIAL)")
print("LANDED dec_announcements=YES_PARTIAL (notice 2026-12-07..2026-12-12, log total above; listable, not yet return-testable beyond above scope)")

# 6) independent spotcheck 648: extreme two bins weighted, yearly and by bin
txt = open(f"{W}/helper646_650/648_entry_gap_yearly/output.txt").read()
rows = []
for line in txt.splitlines():
    m = re.match(r"EXT_YEAR (\d{4}) n=(\d+) .*net_mean=([-+][\d.]+)%", line)
    if m:
        rows.append((int(m.group(2)), float(m.group(3))))
n = sum(a for a, _ in rows); wm = sum(a*b for a, b in rows)/n
print(f"SPOTCHECK648 yearly_weighted years={len(rows)} n_sum={n} weighted_net@0.5%={wm:+.3f}% ref=-2.437% diff_pp={wm-(-2.437):+.3f}")
bin_wm = (58*(-3.047) + 88*(-2.035)) / 146
print(f"SPOTCHECK648 by_bin (58*-3.047+88*-2.035)/146={bin_wm:+.3f}% ref=-2.437% diff_pp={bin_wm-(-2.437):+.3f}")
print("TRIALS 1 recheck (repo+4 local sources) + ann scope listing + 1 arithmetic spotcheck (648, 2 weightings), 0 parameter scan")
print("DONE")
