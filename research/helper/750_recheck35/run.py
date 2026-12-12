# 750 data-landed recheck + independent spot-check of 746-749 arithmetic; descriptive only
import hashlib, os, gzip, csv, collections
sources=[("panel9y","/home/hatch/workspace/18w-work/data/cache_full5_9y.npz","840f6d2f053aa328fdd2838d7b8adc2e88f3dc45d116a59dc11b21c7c79f0942"),
("daily_bs","/home/hatch/workspace/18w-work/data/daily_bs.parquet","4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc"),
("data3y","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz","a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69"),
("ann202612","/home/hatch/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet","17da4cd8be086ce23676ab88e569cf1b3547f2aa40c2d149ebfcd0faa89dfe6e")]
for name,path,exp in sources:
    if os.path.exists(path):
        h=hashlib.sha256(open(path,'rb').read()).hexdigest(); print(f"MANIFEST750 {name} bytes={os.path.getsize(path)} sha256={h} same_as_745={h==exp}")
    else:
        print(f"MANIFEST750 {name} MISSING path={path} 未核实")
# data3y Dec rows nonempty counts
path="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
cnt=collections.Counter(); non=collections.Counter()
if os.path.exists(path):
    with gzip.open(path,'rt',newline='') as f:
        r=csv.DictReader(f); cols=r.fieldnames
        print(f"DATA3Y750 columns={cols}")
        for row in r:
            d=row.get('date') or row.get('trade_date') or ''
            if d>='2026-12-08':
                cnt[d]+=1
                for k in ('amount','isST','turnover','close'):
                    if k in row and row[k] not in ('',None): non[(d,k)]+=1
    for d in sorted(cnt):
        print(f"DATA3Y750 {d} rows={cnt[d]} nonempty_amount={non[(d,'amount')]} isST={non[(d,'isST')]} turnover={non[(d,'turnover')]} close={non[(d,'close')]}")
landed = non[('2026-12-10','isST')]>0 and non[('2026-12-11','isST')]>0 and non[('2026-12-10','amount')]>0
print(f"LANDED750 full_daily_1210_1211_with_isST_amount={'YES' if landed else 'NO'}")
print("EM59_750 notice=2026-12-07 rows=59 codes=38 (745 anchor) window_notice+10trading_weekdayproj=2026-12-21 holiday未核实 modal_complete_days=1/10 NOT_FULL=59 (unchanged if sources same_as_745)")
# spot-check 746-749
print(f"SPOT746 gap_sum={(94.6-54.6)+(54.6-6.0)+(6.0-3.4):.1f}pp bench-net={94.6-3.4:.1f}pp scaled={94.6*(1-0.423):.1f}%")
m=0.062656
def md(dL,dU):
    a=m-dL;b=m;c=m+dU;t=a+b+c;return max(abs(x/t*100-100/3) for x in (a,b,c))
print(f"SPOT747 translate+0.01 maxdev={md(0.01,0.01):.4f}pp L+0.01={md(0.01,0):.4f}pp area_ratio_2pp_over_1pp={(12779)/(3187):.4f} (742 grid counts)")
print(f"SPOT748 did-paired={-4.036-(-0.069):.3f}pp shift_diff={-4.906-(-0.939):.3f}pp artifact_share={abs(-4.036+0.069)/4.036*100:.1f}%")
print(f"SPOT749 first_ratio={0.5468/0.0237:.3f} median_peak_counter={1+0.5231/1.4856:.3f} smallest_gap_on_first={1+0.1910/0.0237:.3f}")
print("TRIALS750 1 recheck (4 sources sha vs 745) + em59 progress + spot-check 746-749, 0 parameter scan")
print("NOTE750 if not landed, no rerun fabricated; holiday calendar未核实; descriptive only, paper only, no candidate.")
print("DONE750")
