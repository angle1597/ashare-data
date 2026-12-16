#!/usr/bin/env python3
"""5050: 62 low-crowding (cand1-5) loss late-half path audit (续5045/5039).
2026 loss 45 vs 2021-25 same-box loss 202. Describe only, no filter/threshold scan.
Path from panel cache_full5_v2.npz close rel. entry close, d1..d10 (d10=gross_r).
late_pp = d10-d5 (pp of entry price); share_late = late_pp/d10 on gross<0 subset;
agg_share = sum(late_pp)/sum(d10). Net = gross-0.005 (0.5% cost) in ledger."""
import csv, statistics, collections, math, os, sys
from datetime import date
import numpy as np
LEDGER=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv")
PANEL=os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz")
if not os.path.exists(LEDGER): print("HOLD ledger missing"); sys.exit(1)
if not os.path.exists(PANEL): print("HOLD panel missing, daily path unavailable"); sys.exit(1)
rows=[]
for r in csv.DictReader(open(LEDGER)):
    if r["status"]!="closed": continue
    r=dict(r); r["net"]=float(r["net_r_05"]); r["gross"]=float(r["gross_r"])
    r["cand"]=int(r["cand_prev_day"]); r["entry"]=date.fromisoformat(r["entry_date"]); r["ym"]=r["entry_date"][:7]
    rows.append(r)
rows.sort(key=lambda r:int(r["seq"]))
box_loss=[r for r in rows if 1<=r["cand"]<=5 and r["net"]<=0]
G26=[r for r in box_loss if r["entry"].year==2026]
G25=[r for r in box_loss if r["entry"].year<=2025]
A=[r for r in G26 if r["ym"] in ("2026-05","2026-06","2026-09")]
B=[r for r in G26 if r not in A]
assert len(rows)==913 and len(G26)==45 and len(G25)==202 and len(A)==24 and len(B)==21
assert abs(statistics.mean([r["net"] for r in G26])-(-0.069683))<5e-7
assert abs(statistics.mean([r["net"] for r in G25])-(-0.052852))<5e-7
assert all(int(r["defer_days"])==0 and int(r["hold_days"])==10 for r in G26+G25)
print(f"LEDGER {LEDGER} closed={len(rows)}")
print(f"ASSERT_OK loss2026=45 avg_net={statistics.mean([r['net'] for r in G26]):+.6f} loss2125=202 avg_net={statistics.mean([r['net'] for r in G25]):+.6f} A24 B21 hold10_defer0_all247")
z=np.load(PANEL,allow_pickle=True); C=z["C"]; days=list(z["days"]); syms=list(z["syms"])
didx={d:i for i,d in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
print(f"PANEL {PANEL} days={days[0]}..{days[-1]} ndays={len(days)} nsyms={len(syms)} Cshape={C.shape}")
miss=[]; maxdiff=0.0; diffs=collections.Counter()
for r in G26+G25:
    if r["code"] not in sidx or r["entry_date"] not in didx or r["exit_date"] not in didx:
        miss.append((r["code"],r["entry_date"])); continue
    ei,si,xi=didx[r["entry_date"]],sidx[r["code"]],didx[r["exit_date"]]; diffs[xi-ei]+=1
    px=float(C[ei,si]); path=[float(C[ei+k,si])/px-1 for k in range(1,11)]
    assert not math.isnan(px) and not any(math.isnan(x) for x in path), r["code"]
    r["entry_px"]=px; r["path"]=path; r["d5"]=path[4]; r["d10"]=path[9]
    r["late_pp"]=r["d10"]-r["d5"]; r["late_ret"]=(1+r["d10"])/(1+r["d5"])-1
    r["share"]=r["late_pp"]/r["d10"] if r["d10"]<0 else None
    r["argmin"]=int(np.argmin(path))+1
    maxdiff=max(maxdiff,abs(r["d10"]-r["gross"]))
print(f"PANEL_COVER loss247 miss={miss} exit_idx_diff_dist={dict(diffs)} max|path_d10-gross_r|={maxdiff:.2e} gross_ge0_2026={sum(r['gross']>=0 for r in G26)} gross_ge0_2125={sum(r['gross']>=0 for r in G25)} net_minus_gross=-0.005000")
assert not miss and maxdiff<1e-5 and diffs=={10:247}
def f(x,nd=6): return f"{x:+.{nd}f}"
def q(xs,p):
    xs=sorted(xs); h=(len(xs)-1)*p; lo=int(math.floor(h)); hi=min(lo+1,len(xs)-1)
    return xs[lo]+(h-lo)*(xs[hi]-xs[lo])
def frac(rs,pred): return sum(1 for r in rs if pred(r))/len(rs) if rs else float("nan")
def desc(lab,rs,path=True):
    net=[r["net"] for r in rs]; d5=[r["d5"] for r in rs]; d10=[r["d10"] for r in rs]
    late=[r["late_pp"] for r in rs]; lret=[r["late_ret"] for r in rs]
    sh=[r["share"] for r in rs if r["share"] is not None]
    neg=[r for r in rs if r["d10"]<0]
    print(f"\nGRP {lab} n={len(rs)} avg_net={f(statistics.mean(net))} med_net={f(statistics.median(net))} avg_d10gross={f(statistics.mean(d10))} med_d10={f(statistics.median(d10))}")
    print(f"HALF {lab} avg_d5={f(statistics.mean(d5))} med_d5={f(statistics.median(d5))} avg_late_pp={f(statistics.mean(late))} med_late_pp={f(statistics.median(late))} p25_late={f(q(late,.25))} p75_late={f(q(late,.75))} avg_late_ret={f(statistics.mean(lret))} med_late_ret={f(statistics.median(lret))}")
    print(f"SHARE {lab} agg_share_all={sum(late)/sum(d10):.4f} agg_share_grossneg={sum(r['late_pp'] for r in neg)/sum(r['d10'] for r in neg):.4f} n_grossneg={len(sh)} share_mean={statistics.mean(sh):.4f} share_med={statistics.median(sh):.4f} share_p25={q(sh,.25):.4f} share_p75={q(sh,.75):.4f}")
    print(f"SHAREBUCKET {lab} share_lt0={frac(neg,lambda r:r['share']<0):.4f} share_0_0.5={frac(neg,lambda r:0<=r['share']<0.5):.4f} share_0.5_1={frac(neg,lambda r:0.5<=r['share']<=1):.4f} share_gt1={frac(neg,lambda r:r['share']>1):.4f} share_gt0.5={frac(neg,lambda r:r['share']>0.5):.4f}")
    print(f"SHAPE {lab} late_neg={frac(rs,lambda r:r['late_pp']<0):.4f} d5_ge0={frac(rs,lambda r:r['d5']>=0):.4f} d5neg_and_late_neg={frac(rs,lambda r:r['d5']<0 and r['late_pp']<0):.4f} accel_late_worse_than_first={frac(rs,lambda r:r['late_pp']<r['d5']):.4f} argmin_ge8={frac(rs,lambda r:r['argmin']>=8):.4f} argmin_eq10={frac(rs,lambda r:r['argmin']==10):.4f} argmin_mean={statistics.mean([r['argmin'] for r in rs]):.4f} exit_above_min_mean={f(statistics.mean([r['d10']-min(r['path']) for r in rs]))} perday_first={f(statistics.mean(d5)/5)} perday_late={f(statistics.mean(late)/5)}")
    if path:
        print(f"PATHMEAN {lab} "+" ".join(f"d{k+1}={f(statistics.mean([r['path'][k] for r in rs]))}" for k in range(10)))
        print(f"PATHMED {lab} "+" ".join(f"d{k+1}={f(statistics.median([r['path'][k] for r in rs]))}" for k in range(10)))
desc("2026_loss45",G26); desc("2021-25_loss202",G25)
desc("2026A_05/06/09",A,path=False); desc("2026B_other",B,path=False)
print("\n-- by entry year (same box loss) --")
for y in range(2021,2027):
    g=[r for r in box_loss if r["entry"].year==y]
    if g: desc(f"YEAR{y}",g,path=False)
print("\n-- depth strata by gross d10: 2026 vs 2021-25 --")
buckets=[("gt-0.03",lambda x:x>-0.03),("-0.06_-0.03",lambda x:-0.06<x<=-0.03),
         ("-0.10_-0.06",lambda x:-0.10<x<=-0.06),("le-0.10",lambda x:x<=-0.10)]
for blab,pred in buckets:
    for glab,rs in [("2026",G26),("2021-25",G25)]:
        g=[r for r in rs if pred(r["d10"])]
        if not g: print(f"DEPTH {blab} {glab} n=0"); continue
        neg=[r for r in g if r["d10"]<0]; sh=[r["share"] for r in neg]
        print(f"DEPTH {blab} {glab} n={len(g)} share_of_grp={len(g)/len(rs):.4f} avg_d10={f(statistics.mean([r['d10'] for r in g]))} avg_d5={f(statistics.mean([r['d5'] for r in g]))} avg_late_pp={f(statistics.mean([r['late_pp'] for r in g]))} med_late_pp={f(statistics.median([r['late_pp'] for r in g]))} agg_share={sum(r['late_pp'] for r in g)/sum(r['d10'] for r in g):.4f} share_med_grossneg={statistics.median(sh):.4f} late_neg={frac(g,lambda r:r['late_pp']<0):.4f} d5_ge0={frac(g,lambda r:r['d5']>=0):.4f}")
print("\n-- d5-state strata --")
for blab,pred in [("d5_ge0",lambda r:r["d5"]>=0),("d5_-0.03_0",lambda r:-0.03<r["d5"]<0),("d5_le-0.03",lambda r:r["d5"]<=-0.03)]:
    for glab,rs in [("2026",G26),("2021-25",G25)]:
        g=[r for r in rs if pred(r)]
        if not g: print(f"D5STATE {blab} {glab} n=0"); continue
        print(f"D5STATE {blab} {glab} n={len(g)} share_of_grp={len(g)/len(rs):.4f} avg_d5={f(statistics.mean([r['d5'] for r in g]))} avg_late_pp={f(statistics.mean([r['late_pp'] for r in g]))} med_late_pp={f(statistics.median([r['late_pp'] for r in g]))} avg_d10={f(statistics.mean([r['d10'] for r in g]))} late_neg={frac(g,lambda r:r['late_pp']<0):.4f}")
print("\n-- share extremes (gross<0; share>1 means d5>=0 then fell, share<0 means late recovery) --")
for glab,rs in [("2026",G26),("2021-25",G25)]:
    neg=sorted([r for r in rs if r["share"] is not None],key=lambda r:r["share"])
    for tag,sel in [("lo",neg[:3]),("hi",neg[-3:][::-1])]:
        for r in sel:
            print(f"EXT {glab} {tag} {r['code']} {r['entry_date']} cand={r['cand']} net={r['net']:+.4f} d5={r['d5']:+.4f} d10={r['d10']:+.4f} late_pp={r['late_pp']:+.4f} share={r['share']:.4f} argmin=d{r['argmin']}")
print("\nP2_REF along 5045/5039/5017 NOT recomputed: closed913+open3 weeks262 entry2021-03-31..2026-11-16 window2021-01-04..2026-11-30 cost_term_med 3.5975/2.7307/1.5725 p10p90 2.1614/3.7849 maxdd30med-0.2797 seed0-0.3266 seg21-23 n457 +0.72% win49.5% wt+0.69 seg24-26 n456 +1.18% win50.2% wt+1.30 yearly2026 -0.96%/38.9%/-1.29 box2026 n74 net_mean-0.010149 win0.3919 box2125 n447 net_mean+0.014890 win0.5481")
print("formal_pass=0")
