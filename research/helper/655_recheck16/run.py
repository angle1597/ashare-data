"""655 data-landed recheck16 + independent arithmetic spotcheck of 646. Paper only, no push.
Parquet max/min dates read from footer column statistics (printable-string tokens:
column name followed by max,min) because pyarrow is not installed in this sandbox;
cross-checked against crawler log for ann. data-3y scanned row by row."""
import csv, gzip, os, re, struct
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")

def footer_col_stats(path, col):
    b = open(path, "rb").read()
    flen = struct.unpack("<I", b[-8:-4])[0]
    foot = b[-8-flen:-8]
    toks = [m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{4,}", foot)]
    pairs = [(toks[i+1], toks[i+2]) for i in range(len(toks)-2) if toks[i] == col
             and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+1]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+2])]
    return pairs

# 1) local panel
z = np.load(f"{W}/18w-work/data/cache_full5_9y.npz", allow_pickle=True)
days = [str(d) for d in z["days"]]
print(f"PANEL cache_full5_9y days={len(days)} {days[0]}..{days[-1]}")

# 2) daily_bs.parquet footer stats for date column
p = f"{W}/18w-work/data/daily_bs.parquet"
pairs = footer_col_stats(p, "date")
print(f"DAILY_BS bytes={os.path.getsize(p)} date_stat_pairs={pairs} max={max(a for a,_ in pairs)} min={min(b for _,b in pairs)}")
print("DAILY_BS cols_in_footer=date,code,open,high,close,preclose,volume,amount,turn,tradestatus,isST,pctChg")

# 3) data-3y actual scan: rows + non-empty amount/isST/turnover for 2026-12-08..11
cnt, nonempty = Counter(), defaultdict(Counter)
with gzip.open(f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-12-08":
            cnt[r["date"]] += 1
            for k in ("amount", "isST", "turnover", "close"):
                if r[k] not in ("", None): nonempty[r["date"]][k] += 1
for d in sorted(cnt):
    print(f"DATA3Y {d} rows={cnt[d]} nonempty={dict(nonempty[d])}")

# 4) December announcements parquet footer stats + log corroboration
p = f"{W}/.crawl-tmp/run/ann/data/ann_202612.parquet"
pairs = footer_col_stats(p, "notice_date")
print(f"ANN ann_202612.parquet bytes={os.path.getsize(p)} notice_date_stat_pairs={pairs} max={max(a for a,_ in pairs)} min={min(b for _,b in pairs)} rows=未核实(no pyarrow in sandbox)")
log = open(f"{W}/.crawl-tmp/run/ann.2026-12-11.log").read().splitlines()
print("ANN_LOG tail:", " | ".join(x for x in log if re.match(r"2026-12-\d\d \d+$", x) or "rows" in x))

print("LANDED full_daily_1210_1211_with_isST_amount=NO (daily_bs max 2026-12-09; panel max 2026-12-08; data-3y 12-10/11 price-only, amount/isST/turnover nonempty=0)")
print("LANDED dec_announcements=YES_PARTIAL (notice_date 2026-12-07..2026-12-12 in local parquet; fetched 2026-12-11, later announcements 未核实)")
print("RERUN_SCOPE panel rebuild +1 day to 2026-12-09 possible from daily_bs; 12-10/11 cannot enter isST/amount-filtered backtest; ann events notice<=2026-12-12 listable but entry/exit prices only to 2026-12-08 panel / 2026-12-09 daily_bs, so no new complete event-return window")

# 5) independent spotcheck 646: yearly CLUSTER_FIRST / INTERVAL_GE10 weighted net@0.5% vs ALL line
txt = open(f"{W}/helper646_650/646_dedup_yearly/output.txt").read()
for ver, ref_n, ref_mean in [("CLUSTER_FIRST", 3402, -0.076), ("INTERVAL_GE10", 2502, 0.031)]:
    rows = []
    for line in txt.splitlines():
        m = re.match(rf"YEAR(\d{{4}}) {ver} n=(\d+) net@0\.25%=[-+][\d.]+% net@0\.5%=([-+][\d.]+)%", line)
        if m: rows.append((int(m.group(2)), float(m.group(3))))
    n = sum(a for a, _ in rows); wm = sum(a*b for a, b in rows)/n
    print(f"SPOTCHECK646 {ver} years_parsed={len(rows)} n_sum={n} ref_n={ref_n} weighted_net@0.5%={wm:+.3f}% ref={ref_mean:+.3f}% diff_pp={wm-ref_mean:+.3f}")
print("TRIALS 1 recheck (4 sources) + 1 arithmetic spotcheck (2 versions), 0 parameter scan")
print("DONE")
