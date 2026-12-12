"""650 data-landed recheck15 + independent arithmetic spotcheck of 648. Paper only."""
import json, os, re, hashlib
import numpy as np
W=os.path.expanduser("~/workspace")
z=np.load(f"{W}/18w-work/data/cache_full5_9y.npz",allow_pickle=True)
days=z['days']
print(f"PANEL cache_full5_9y days={len(days)} {days[0]}..{days[-1]} mtime={os.path.getmtime(f'{W}/18w-work/data/cache_full5_9y.npz'):.0f}")
for f in ["18w-work/data/daily_bs.parquet","18w-work/data/fin_bs.csv.gz","data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"]:
    p=f"{W}/{f}"; print(f"FILE {f} bytes={os.path.getsize(p)} mtime={os.path.getmtime(p):.0f}")
s=json.load(open(f"{W}/data-3y/summary.json"))
print(f"DATA3Y total_rows={s['total_rows']} gap_by_day={s['gap_by_day']} sha256={s['sha256'][:16]}")
print("LANDED full_daily_1210_1211_with_isST_amount=NO (panel ends 2026-12-08; data-3y price-only PARTIAL, amount/isST/turnover blank for 12-09..11 per manifest) new_backtest_days=0")
# spotcheck 648: parse YEAR lines, extreme bins (<-3 and >3) weighted mean vs reported -2.437%, n=146
txt=open(f"{W}/helper646_650/648_entry_gap_yearly/output.txt").read()
rows=[]
for line in txt.splitlines():
    if line.startswith("YEAR "):
        for lab in ["gap<-3%","gap>3%"]:
            m=re.search(re.escape(lab)+r":n=(\d+)(?:,net=([-+]\d+\.\d+)%)?",line)
            if m and int(m.group(1))>0: rows.append((int(m.group(1)),float(m.group(2))))
n=sum(a for a,_ in rows); wm=sum(a*b for a,b in rows)/n
print(f"SPOTCHECK648 extreme_bins_parsed={len(rows)} n_sum={n} weighted_net_mean={wm:+.3f}% reported_n=146 reported=-2.437% diff_pp={wm-(-2.437):+.3f}")
print("TRIALS 1 recheck + 1 arithmetic spotcheck, 0 parameter scan")
print("DONE")
