# 785 data-landed recheck38 + spot-check 776-780 premise (781-784 not local/parallel); descriptive only
import hashlib, os, gzip, csv, collections
sources=[("panel9y","/home/hatch/workspace/18w-work/data/cache_full5_9y.npz","840f6d2f053aa328fdd2838d7b8adc2e88f3dc45d116a59dc11b21c7c79f0942"),
("daily_bs","/home/hatch/workspace/18w-work/data/daily_bs.parquet","4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc"),
("data3y","/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz","a248d3793764ea10b564ad09bda83da7833f4885aed96b09c1dbb7b95c000a69"),
("ann202612","/home/hatch/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet","17da4cd8be086ce23676ab88e569cf1b3547f2aa40c2d149ebfcd0faa89dfe6e"),
("cache_v2_vs779","/home/hatch/workspace/18w-work/data/cache_full5_v2.npz","d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605")]
same={}
for name,path,exp in sources:
    if os.path.exists(path):
        h=hashlib.sha256(open(path,'rb').read()).hexdigest(); same[name]=(h==exp)
        print(f"MANIFEST785 {name} bytes={os.path.getsize(path)} sha256={h} same_as_760={h==exp}")
    else:
        same[name]=False; print(f"MANIFEST785 {name} MISSING path={path} 未核实")
path="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
cnt=collections.Counter(); non=collections.Counter()
if os.path.exists(path):
    with gzip.open(path,'rt',newline='') as f:
        r=csv.DictReader(f); print(f"DATA3Y785 columns={r.fieldnames}")
        for row in r:
            d=row.get('date') or ''
            if d>='2026-12-08':
                cnt[d]+=1
                for k in ('amount','isST','turnover','close','volume'):
                    if k in row and row[k] not in ('',None): non[(d,k)]+=1
    for d in sorted(cnt):
        print(f"DATA3Y785 {d} rows={cnt[d]} nonempty_amount={non[(d,'amount')]} isST={non[(d,'isST')]} turnover={non[(d,'turnover')]} close={non[(d,'close')]} volume={non[(d,'volume')]}")
landed = non[('2026-12-10','isST')]>0 and non[('2026-12-11','isST')]>0 and non[('2026-12-10','amount')]>0 and non[('2026-12-11','amount')]>0
print(f"LANDED785 full_daily_1210_1211_with_isST_amount={'YES' if landed else 'NO'} all5_same={all(same.values())}")
print("EM59_785 notice=2026-12-07 rows=59 codes=38 (760 anchor) modal_complete_days=1/10 NOT_FULL=59/59 earliest_full_weekdayproj=2026-12-21 holiday未核实 (unchanged if sources same)")
# SPOT776: effect=obs-perm_mean, Bonferroni 0.05/8
for label,obs,perm,eff in [("ctrl_post_A",-0.0028,0.0022,-0.0049),("ctrl_post_B",-0.0028,0.0033,-0.0061),("earn_post_A",-0.0033,-0.0058,0.0025),("earn_post_B",-0.0033,0.0039,-0.0072)]:
    print(f"SPOT776 {label} obs-perm={obs-perm:.4f} vs776_effect={eff:.4f} diff={obs-perm-eff:.4f} (rounding)")
print(f"SPOT776 bonferroni_8={0.05/8:.5f} (776 0.00625) cost_shift_ctrl_post_net05={-0.0028-0.005:.4f} earn={-0.0033-0.005:.4f} (776 -0.0078/-0.0083)")
# SPOT777: PRE=LU+NONLU counts and weighted event mean
print(f"SPOT777 pool 717+7201={717+7201} (777 PRE7918) events 647+6921={647+6921} (777 7568) LUshare={717/7918:.4f} (777 0.0906)")
w=(647*-0.0283+6921*-0.0184)/7568
print(f"SPOT777 weighted_net_mean={w:.4f} vs777_PRE=-0.0193 diff={w+0.0193:.4f} LU-NONLU={-0.0283+0.0184:.4f} (777 -0.0099) NONLU-PRE={-0.0184+0.0193:.4f} (777 +0.0008, rounding)")
# SPOT779: percentile/p arithmetic
print(f"SPOT779 p_cold={(1+7)/1001:.5f} (779 0.00799) pct_cold={(1000-7)/1000*100:.2f} approx vs779 99.30 (ties未核实) p_w4={(1+0)/1001:.5f} (779 0.00100) diff_w4={3.7996-0.6173:.4f} (779 3.1824 rounding) diff_cold={2.5349-1.1646:.4f} (779 1.3703)")
print("TRIALS785 1 recheck (5 sources sha vs 760/779) + em59 progress + spot-check 776/777/779 premise, 0 parameter scan")
print("NOTE785 if not landed, no rerun fabricated; 781-784 not in local out (parallel assumed, 未核实) so spot-check 776-780 premise; holiday calendar未核实; descriptive only, paper only, no candidate.")
print("DONE785")
