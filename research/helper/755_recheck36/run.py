# 755 data-landed recheck36 + independent spot-check of 752/754 premise arithmetic (from 747/749); descriptive only
import hashlib, os, gzip, csv, collections, math
sources=[("panel9y","/home/hatch/workspace/18w-work/data/cache_full5_9y.npz","840f6d2f053aa328fdd2838d7b8adc2e88f3dc45d116a59dc11b21c7c79f0942"),
("daily_bs","/home/hatch/workspace/18w-work/data/daily_bs.parquet","4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc"),
("data3y","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz","a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69"),
("ann202612","/home/hatch/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet","17da4cd8be086ce23676ab88e569cf1b3547f2aa40c2d149ebfcd0faa89dfe6e")]
for name,path,exp in sources:
    if os.path.exists(path):
        h=hashlib.sha256(open(path,'rb').read()).hexdigest(); print(f"MANIFEST755 {name} bytes={os.path.getsize(path)} sha256={h} same_as_750={h==exp}")
    else:
        print(f"MANIFEST755 {name} MISSING path={path} 未核实")
path="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
cnt=collections.Counter(); non=collections.Counter()
if os.path.exists(path):
    with gzip.open(path,'rt',newline='') as f:
        r=csv.DictReader(f); print(f"DATA3Y755 columns={r.fieldnames}")
        for row in r:
            d=row.get('date') or ''
            if d>='2026-12-08':
                cnt[d]+=1
                for k in ('amount','isST','turnover','close'):
                    if k in row and row[k] not in ('',None): non[(d,k)]+=1
    for d in sorted(cnt):
        print(f"DATA3Y755 {d} rows={cnt[d]} nonempty_amount={non[(d,'amount')]} isST={non[(d,'isST')]} turnover={non[(d,'turnover')]} close={non[(d,'close')]}")
landed = non[('2026-12-10','isST')]>0 and non[('2026-12-11','isST')]>0 and non[('2026-12-10','amount')]>0
print(f"LANDED755 full_daily_1210_1211_with_isST_amount={'YES' if landed else 'NO'}")
print("EM59_755 notice=2026-12-07 rows=59 codes=38 (750 anchor) window_notice+10trading_weekdayproj=2026-12-21 holiday未核实 modal_complete_days=1/10 NOT_FULL=59 (unchanged if sources same_as_750)")
# SPOT752: 747 areas in grid cells (1 cell=0.0001); area/threshold_pp^2 self-similarity + truncation at 10pp
cells={0.5:0.0792,1:0.3187,2:1.2779,3:2.9000,5:8.2586,10:26.4255}
for t,c in cells.items():
    area=c*0.0001; print(f"SPOT752 t={t}pp area={area:.6f} area_over_t2={area/t**2:.6f} equiv_side={math.sqrt(area):.6f}")
print(f"SPOT752 ratio_10pp_to_5pp_const={(26.4255*0.0001/100)/(8.2586*0.0001/25):.4f} (truncation drop, 752 premise 0.000026 vs 0.000032)")
# SPOT754: 749 denominator-effect multiple first step = actual ratio / median-denom counterfactual
actual=0.5468/0.0237; counter=1+0.5231/1.4856
print(f"SPOT754 actual={actual:.3f} counter={counter:.3f} denom_effect={actual/counter:.3f}x (754 premise 17.063x) rounded_inputs={23.072/1.352:.3f}x")
print("TRIALS755 1 recheck (4 sources sha vs 750) + em59 progress + spot-check 752/754 premise, 0 parameter scan")
print("NOTE755 if not landed, no rerun fabricated; 751-754 reports not yet in TODO as done at pull time, spot-check uses 747/749 pushed numbers; holiday calendar未核实; descriptive only, paper only, no candidate.")
print("DONE755")
