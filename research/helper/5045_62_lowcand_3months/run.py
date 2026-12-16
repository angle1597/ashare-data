#!/usr/bin/env python3
"""5045: 62 low-crowding 2026 three-month (05/06/09) loss entry features (续5039).
A=2026-05/06/09 loss (24) vs B=2026 other-month loss (21), cand1-5, net_r_05<=0.
Describe cand / entry price (panel close) / hold path only. No filter, no threshold scan.
Panel: ~/workspace/18w-work/data/cache_full5_v2.npz (C close matrix)."""
import csv, statistics, collections, math, os, sys
from datetime import date
import numpy as np
LEDGER=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv")
PANEL=os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz")
if not os.path.exists(LEDGER): print("HOLD ledger missing"); sys.exit(1)
rows=[]
for r in csv.DictReader(open(LEDGER)):
    if r["status"]!="closed": continue
    r=dict(r); r["net"]=float(r["net_r_05"]); r["gross"]=float(r["gross_r"]); r["cand"]=int(r["cand_prev_day"])
    r["entry"]=date.fromisoformat(r["entry_date"]); r["ym"]=r["entry_date"][:7]
    rows.append(r)
rows.sort(key=lambda r:int(r["seq"]))
loss26=[r for r in rows if r["entry"].year==2026 and 1<=r["cand"]<=5 and r["net"]<=0]
A=[r for r in loss26 if r["ym"] in ("2026-05","2026-06","2026-09")]
B=[r for r in loss26 if r not in A]
# asserts vs 5039
assert len(loss26)==45, len(loss26)
assert len(A)==24 and len(B)==21, (len(A),len(B))
avg=statistics.mean([r["net"] for r in loss26]); assert abs(avg-(-0.069683))<5e-7, avg
for ym,n,a in [("2026-05",6,-0.093136),("2026-06",11,-0.073855),("2026-09",7,-0.074717)]:
    g=[r for r in A if r["ym"]==ym]; assert len(g)==n
    assert abs(statistics.mean([r["net"] for r in g])-a)<5e-7, ym
assert all(int(r["defer_days"])==0 for r in loss26)
assert len(set(r["code"] for r in loss26))==45
share=sum(r["net"] for r in A)/sum(r["net"] for r in loss26)
print(f"LEDGER {LEDGER} closed={len(rows)}")
print(f"ASSERT_OK loss45 A24 B21 avg_loss={avg:+.6f} A_loss_sum_share={share:.4f} defer_all0 codes_unique45")
# panel
if not os.path.exists(PANEL):
    print("HOLD_PANEL entry price/path unavailable"); panel=False
else:
    z=np.load(PANEL,allow_pickle=True); C=z["C"]; days=list(z["days"]); syms=list(z["syms"])
    didx={d:i for i,d in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
    print(f"PANEL {PANEL} days={days[0]}..{days[-1]} ndays={len(days)} nsyms={len(syms)} Cshape={C.shape}")
    panel=True; maxdiff=0.0; miss=[]
    for r in loss26:
        if r["code"] not in sidx or r["entry_date"] not in didx or r["exit_date"] not in didx:
            miss.append(r["code"]); continue
        ei,si=didx[r["entry_date"]],sidx[r["code"]]; xi=didx[r["exit_date"]]
        r["entry_px"]=float(C[ei,si]); r["exit_idx_diff"]=xi-ei
        path=[float(C[ei+k,si])/r["entry_px"]-1 for k in range(1,11)]
        r["path"]=path
        maxdiff=max(maxdiff,abs(path[-1]-r["gross"]))
    print(f"PANEL_COVER loss45 miss={miss} exit_idx_diff_dist={dict(collections.Counter(r.get('exit_idx_diff') for r in loss26))} max|path_d10-gross_r|={maxdiff:.2e}")
    assert not miss and maxdiff<1e-5
def fmt(x,nd=6): return f"{x:+.{nd}f}"
def q(xs,p):
    xs=sorted(xs); h=(len(xs)-1)*p; lo=int(math.floor(h)); hi=min(lo+1,len(xs)-1)
    return xs[lo]+(h-lo)*(xs[hi]-xs[lo])
def desc(lab,rs):
    net=[r["net"] for r in rs]
    print(f"\nGRP {lab} n={len(rs)} avg_loss={fmt(statistics.mean(net))} med_loss={fmt(statistics.median(net))} p25={fmt(q(net,.25))} p75={fmt(q(net,.75))} min={fmt(min(net))} loss_sum={fmt(sum(net),4)}")
    cand=[r["cand"] for r in rs]; cd=collections.Counter(cand)
    print(f"CAND {lab} mean={statistics.mean(cand):.4f} median={statistics.median(cand):.1f} dist="+" ".join(f"{k}:{cd.get(k,0)}({cd.get(k,0)/len(rs):.4f})" for k in range(1,6)))
    if panel:
        px=[r["entry_px"] for r in rs]
        print(f"ENTRY_PX {lab} mean={statistics.mean(px):.4f} median={statistics.median(px):.4f} p25={q(px,.25):.4f} p75={q(px,.75):.4f} min={min(px):.4f} max={max(px):.4f} lt10={sum(p<10 for p in px)/len(px):.4f} 10_20={sum(10<=p<20 for p in px)/len(px):.4f} ge20={sum(p>=20 for p in px)/len(px):.4f} ge30={sum(p>=30 for p in px)/len(px):.4f}")
        for k in range(10):
            col=[r["path"][k] for r in rs]
            print(f"PATH {lab} d{k+1} mean={fmt(statistics.mean(col))} median={fmt(statistics.median(col))} p25={fmt(q(col,.25))} p75={fmt(q(col,.75))} frac_neg={sum(x<0 for x in col)/len(col):.4f}")
        mins=[min(r["path"]) for r in rs]; argmins=[int(np.argmin(r["path"]))+1 for r in rs]
        maxs=[max(r["path"]) for r in rs]
        print(f"PATHMIN {lab} min_close_rel mean={fmt(statistics.mean(mins))} median={fmt(statistics.median(mins))} argmin_dist={dict(sorted(collections.Counter(argmins).items()))} argmin_mean={statistics.mean(argmins):.4f} argmin_median={statistics.median(argmins):.1f} argmin_le3={sum(a<=3 for a in argmins)/len(rs):.4f} argmin_ge8={sum(a>=8 for a in argmins)/len(rs):.4f} argmin_eq10={sum(a==10 for a in argmins)/len(rs):.4f}")
        print(f"PATHMAX {lab} max_close_rel mean={fmt(statistics.mean(maxs))} median={fmt(statistics.median(maxs))} ever_pos_share={sum(m>0 for m in maxs)/len(rs):.4f} ever_ge5pct={sum(m>=0.05 for m in maxs)/len(rs):.4f} d1_neg_share={sum(r['path'][0]<0 for r in rs)/len(rs):.4f} d5_neg_share={sum(r['path'][4]<0 for r in rs)/len(rs):.4f}")
        # monotonic-ish: close below entry all 10d; recovery from min to exit
        print(f"PATHSHAPE {lab} all10_neg_share={sum(all(x<0 for x in r['path']) for r in rs)/len(rs):.4f} exit_above_min_mean={fmt(statistics.mean([r['path'][-1]-min(r['path']) for r in rs]))} first_half_d1_5_mean_of_means={fmt(statistics.mean([statistics.mean(r['path'][:5]) for r in rs]))} second_half_d6_10={fmt(statistics.mean([statistics.mean(r['path'][5:]) for r in rs]))}")
desc("A_2026-05/06/09",A); desc("B_2026_other",B); desc("ALL45",loss26)
print("\n-- per month A --")
for ym in ("2026-05","2026-06","2026-09"):
    g=[r for r in A if r["ym"]==ym]
    px=[r["entry_px"] for r in g] if panel else []
    print(f"MON {ym} n={len(g)} avg_loss={fmt(statistics.mean([r['net'] for r in g]))} cand_mean={statistics.mean([r['cand'] for r in g]):.4f} cand_dist={dict(sorted(collections.Counter(r['cand'] for r in g).items()))} entry_px_median={statistics.median(px):.4f} entry_px_mean={statistics.mean(px):.4f} path_d1_med={fmt(statistics.median([r['path'][0] for r in g]))} path_d5_med={fmt(statistics.median([r['path'][4] for r in g]))} path_d10_med={fmt(statistics.median([r['path'][9] for r in g]))} min_med={fmt(statistics.median([min(r['path']) for r in g]))} argmin_med={statistics.median([int(np.argmin(r['path']))+1 for r in g]):.1f}")
print("\n-- B months --")
for ym in sorted(set(r["ym"] for r in B)):
    g=[r for r in B if r["ym"]==ym]
    print(f"MONB {ym} n={len(g)} avg_loss={fmt(statistics.mean([r['net'] for r in g]))} cand_mean={statistics.mean([r['cand'] for r in g]):.4f}")
print("\n-- detail A then B (code entry cand entry_px net path_d1/d5/d10 min@argmin) --")
for lab,rs in [("A",A),("B",B)]:
    for r in sorted(rs,key=lambda r:r["net"]):
        print(f"DET {lab} {r['code']} {r['entry_date']} cand={r['cand']} px={r['entry_px']:.3f} net={r['net']:+.4f} d1={r['path'][0]:+.4f} d5={r['path'][4]:+.4f} d10={r['path'][9]:+.4f} min={min(r['path']):+.4f}@d{int(np.argmin(r['path']))+1}")
print("\nP2_REF along 5039/5034/5017 NOT recomputed: closed913+open3 weeks262 entry2021-03-31..2026-11-16 window2021-01-04..2026-11-30 cost_term_med 3.5975/2.7307/1.5725 p10p90 2.1614/3.7849 maxdd30med-0.2797 seed0-0.3266 seg21-23 n457 +0.72% win49.5% wt+0.69 seg24-26 n456 +1.18% win50.2% wt+1.30 yearly2026 -0.96%/38.9%/-1.29 box2026 n74 net_mean-0.010149 win0.3919")
print("formal_pass=0")
