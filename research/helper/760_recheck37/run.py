# 760 data-landed recheck37 + independent spot-check of 751/753 premise arithmetic; descriptive only
# Note: 756-759 in parallel at pull time, so spot-check 751-754 premise instead (751/753, not 752/754 done in 755)
import hashlib, os, gzip, csv, collections
sources=[("panel9y","/home/hatch/workspace/18w-work/data/cache_full5_9y.npz","840f6d2f053aa328fdd2838d7b8adc2e88f3dc45d116a59dc11b21c7c79f0942"),
("daily_bs","/home/hatch/workspace/18w-work/data/daily_bs.parquet","4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc"),
("data3y","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz","a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69"),
("ann202612","/home/hatch/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet","17da4cd8be086ce23676ab88e569cf1b3547f2aa40c2d149ebfcd0faa89dfe6e")]
same={}
for name,path,exp in sources:
    if os.path.exists(path):
        h=hashlib.sha256(open(path,'rb').read()).hexdigest(); same[name]=(h==exp)
        print(f"MANIFEST760 {name} bytes={os.path.getsize(path)} sha256={h} same_as_755={h==exp}")
    else:
        same[name]=False; print(f"MANIFEST760 {name} MISSING path={path} 未核实")
path="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
cnt=collections.Counter(); non=collections.Counter()
if os.path.exists(path):
    with gzip.open(path,'rt',newline='') as f:
        r=csv.DictReader(f); print(f"DATA3Y760 columns={r.fieldnames}")
        for row in r:
            d=row.get('date') or ''
            if d>='2026-12-08':
                cnt[d]+=1
                for k in ('amount','isST','turnover','close'):
                    if k in row and row[k] not in ('',None): non[(d,k)]+=1
    for d in sorted(cnt):
        print(f"DATA3Y760 {d} rows={cnt[d]} nonempty_amount={non[(d,'amount')]} isST={non[(d,'isST')]} turnover={non[(d,'turnover')]} close={non[(d,'close')]}")
landed = non[('2026-12-10','isST')]>0 and non[('2026-12-11','isST')]>0 and non[('2026-12-10','amount')]>0 and non[('2026-12-11','amount')]>0
print(f"LANDED760 full_daily_1210_1211_with_isST_amount={'YES' if landed else 'NO'} all4_same_as_755={all(same.values())}")
print("EM59_760 notice=2026-12-07 rows=59 codes=38 (755 anchor) window_notice+10trading_weekdayproj=2026-12-21 holiday未核实 modal_complete_days=1/10 NOT_FULL=59/59 (unchanged if sources same_as_755)")
# SPOT751 premise: gaps/shares/ratio from 751 anchors bench/net event vs day-equal
be,ne,bd,nd=94.6,3.4,90.2,13.0
print(f"SPOT751 gap_ev={be-ne:.1f}pp gap_day={bd-nd:.1f}pp widening={(be-ne)-(bd-nd):.1f}pp bench_lift={be-bd:.1f}pp net_change={ne-nd:.1f}pp check={be-bd-(ne-nd):.1f}pp")
print(f"SPOT751 bench_side={(be-bd)/14.0*100:.1f}% net_side={-(ne-nd)/14.0*100:.1f}% ratio_ev={be/ne:.1f}x ratio_day={bd/nd:.1f}x inflation={(be/ne)/(bd/nd):.2f}x (751 premise 68.6/31.4, 27.8/6.9, 4.01x; rounded-input ratio_ev={be/ne:.2f})")
# SPOT753 premise: n=2 bench tickets, LOO excess and flip weight
deep,shallow,full_excess=-7.925,-1.888,-0.069
bench=(deep+shallow)/2; spread=abs(deep-shallow)
print(f"SPOT753 bench_mean={bench:.3f}pp (753 -4.906, rounding) spread={spread:.3f}pp half={spread/2:.3f}pp swing_over_abs={spread/2/abs(full_excess):.1f}x")
print(f"SPOT753 loo_drop_deep_excess={full_excess-(shallow-bench):.3f}pp loo_drop_shallow_excess={full_excess-(deep-bench):.3f}pp (753 -3.087/+2.950)")
w=(-4.975-shallow)/(deep-shallow)
print(f"SPOT753 zero_bench=-4.975pp gap={abs(-4.975-bench):.3f}pp weight_deep_at_zero={w:.4f} shift={(w-0.5)*100:.2f}pp (753 0.5114/+1.14pp)")
print("TRIALS760 1 recheck (4 sources sha vs 755) + em59 progress + spot-check 751/753 premise, 0 parameter scan")
print("NOTE760 if not landed, no rerun fabricated; 756-759 parallel so spot-check 751-754 premise (751/753); holiday calendar未核实; descriptive only, paper only, no candidate.")
print("DONE760")
