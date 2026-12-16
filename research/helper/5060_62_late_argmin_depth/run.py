#!/usr/bin/env python3
"""5060: 62 late-bottom intensity by month, path-depth audit (续5055).
Question: 2026 A-months (May/Jun/Sep) late-bottom loss trades -- is the
concentration of intensity 'later' (argmin=d10 share) or 'deeper'
(full-path minimum depth), vs non-A months? Describe only, no filter.

Reuse 5055/5050 definitions exactly: seed0 ledger, box cand_prev_day 1-5,
loss net_r_05<=0, 2026 n=45 vs 2021-25 same-box loss n=202;
A = 2026-05/06/09 (n=24), B = other 2026 months (n=21);
path = panel close/entry close-1 d1..d10, argmin=int(np.argmin(path))+1
(first occurrence), late := argmin>=8, d10-bottom := argmin==10.
Depth := min(path) (full-path minimum gross return vs entry close);
also d5, d10=gross_r, late_pp=d10-d5, exit_above_min=d10-min(path).
Net = gross-0.005 (0.5% cost) in ledger. No threshold scan, no filter."""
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
    r["month"]=r["entry"].month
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
    r["path"]=path; r["d5"]=path[4]; r["d10"]=path[9]
    r["late_pp"]=r["d10"]-r["d5"]; r["depth"]=min(path)
    r["argmin"]=int(np.argmin(path))+1
    assert abs(r["depth"]-path[r["argmin"]-1])<1e-12
    maxdiff=max(maxdiff,abs(r["d10"]-r["gross"]))
print(f"PANEL_COVER loss247 miss={miss} exit_idx_diff_dist={dict(diffs)} max|path_d10-gross_r|={maxdiff:.2e}")
assert not miss and maxdiff<1e-5 and diffs=={10:247}
# 5055 anchors: A ge8 20/24=0.8333 eq10 13/24=0.5417 argmin_mean 8.5000; B 12/21=0.5714 7/21=0.3333 7.8095
for lab,rs,ge8n,eq10n,amean in [("A",A,20,13,8.5000),("B",B,12,7,7.8095),
                                 ("2026",G26,32,20,8.1778),("2021-25",G25,108,57,7.1337)]:
    ge8=sum(r["argmin"]>=8 for r in rs); eq10=sum(r["argmin"]==10 for r in rs)
    am=statistics.mean([r["argmin"] for r in rs])
    assert ge8==ge8n and eq10==eq10n and abs(am-amean)<5e-5,(lab,ge8,eq10,am)
print("ASSERT_5055_ANCHOR A ge8=20/24 eq10=13/24 argmin_mean=8.5000 B ge8=12/21 eq10=7/21 argmin_mean=7.8095 2026=32/45,20/45,8.1778 2021-25=108/202,57/202,7.1337 OK")

def f(x,nd=6): return f"{x:+.{nd}f}"
def q(rs,key,p):
    v=sorted(r[key] for r in rs); return float(np.percentile(v,p))
def dist(rs):
    c=collections.Counter(r["argmin"] for r in rs)
    return " ".join(f"d{k}={c.get(k,0)}" for k in range(1,11))
def desc(lab,rs):
    if not rs:
        print(f"GRP {lab} n=0"); return
    n=len(rs); am=[r["argmin"] for r in rs]
    ge8=sum(x>=8 for x in am); eq10=sum(x==10 for x in am)
    print(f"GRP {lab} n={n} avg_net={f(statistics.mean([r['net'] for r in rs]))} med_net={f(statistics.median([r['net'] for r in rs]))} "
          f"argmin_mean={statistics.mean(am):.4f} argmin_med={statistics.median(am):.1f} "
          f"ge8={ge8}/{n}={ge8/n:.4f} eq10={eq10}/{n}={eq10/n:.4f} "
          f"eq10_of_late={eq10}/{ge8}={eq10/ge8:.4f}" if ge8 else
          f"GRP {lab} n={n} avg_net={f(statistics.mean([r['net'] for r in rs]))} ge8=0 eq10=0")
    print(f"DEPTH {lab} depth_mean={f(statistics.mean([r['depth'] for r in rs]))} depth_med={f(statistics.median([r['depth'] for r in rs]))} "
          f"depth_p25={f(q(rs,'depth',25))} depth_p75={f(q(rs,'depth',75))} depth_worst={f(min(r['depth'] for r in rs))} "
          f"d5_mean={f(statistics.mean([r['d5'] for r in rs]))} d10_mean={f(statistics.mean([r['d10'] for r in rs]))} "
          f"late_pp_mean={f(statistics.mean([r['late_pp'] for r in rs]))} late_pp_med={f(statistics.median([r['late_pp'] for r in rs]))} "
          f"exit_above_min_mean={f(statistics.mean([r['d10']-r['depth'] for r in rs]))} "
          f"exit_above_min_med={f(statistics.median([r['d10']-r['depth'] for r in rs]))}")
    print(f"DIST {lab} {dist(rs)}")

late=lambda rs:[r for r in rs if r["argmin"]>=8]
nonlate=lambda rs:[r for r in rs if r["argmin"]<8]
d10b=lambda rs:[r for r in rs if r["argmin"]==10]
d89=lambda rs:[r for r in rs if r["argmin"] in (8,9)]

print("\n-- main: A (2026-05/06/09) vs B (other 2026 months), all loss / late / non-late --")
for lab,rs in [("A_all",A),("B_all",B),("A_late_ge8",late(A)),("B_late_ge8",late(B)),
               ("A_nonlate_lt8",nonlate(A)),("B_nonlate_lt8",nonlate(B)),
               ("A_d10",d10b(A)),("B_d10",d10b(B)),("A_d8d9",d89(A)),("B_d8d9",d89(B)),
               ("2026_late_ge8",late(G26)),("2021-25_late_ge8",late(G25)),
               ("2021-25_all",G25),("2021-25_d10",d10b(G25))]:
    desc(lab,rs)

print("\n-- diffs A minus B (descriptive, no t: conditional-on-loss subsets, n small) --")
for lab,ra,rb in [("all",A,B),("late_ge8",late(A),late(B)),("d10",d10b(A),d10b(B)),("d8d9",d89(A),d89(B))]:
    print(f"DIFF A-B {lab} nA={len(ra)} nB={len(rb)} "
          f"argmin_mean={statistics.mean([r['argmin'] for r in ra])-statistics.mean([r['argmin'] for r in rb]):+.4f} "
          f"eq10_share={sum(r['argmin']==10 for r in ra)/len(ra)-sum(r['argmin']==10 for r in rb)/len(rb):+.4f} "
          f"depth_mean={statistics.mean([r['depth'] for r in ra])-statistics.mean([r['depth'] for r in rb]):+.6f} "
          f"depth_med={statistics.median([r['depth'] for r in ra])-statistics.median([r['depth'] for r in rb]):+.6f} "
          f"d5_mean={statistics.mean([r['d5'] for r in ra])-statistics.mean([r['d5'] for r in rb]):+.6f} "
          f"d10_mean={statistics.mean([r['d10'] for r in ra])-statistics.mean([r['d10'] for r in rb]):+.6f} "
          f"late_pp_mean={statistics.mean([r['late_pp'] for r in ra])-statistics.mean([r['late_pp'] for r in rb]):+.6f} "
          f"avg_net={statistics.mean([r['net'] for r in ra])-statistics.mean([r['net'] for r in rb]):+.6f}")
# eq10 share within late, the headline timing contrast
print(f"EQ10_OF_LATE A={sum(r['argmin']==10 for r in A)}/{len(late(A))}={sum(r['argmin']==10 for r in A)/len(late(A)):.4f} "
      f"B={sum(r['argmin']==10 for r in B)}/{len(late(B))}={sum(r['argmin']==10 for r in B)/len(late(B)):.4f} "
      f"diff={sum(r['argmin']==10 for r in A)/len(late(A))-sum(r['argmin']==10 for r in B)/len(late(B)):+.4f} "
      f"2021-25late={sum(r['argmin']==10 for r in G25)}/{len(late(G25))}={sum(r['argmin']==10 for r in G25)/len(late(G25)):.4f}")

print("\n-- per A month (all loss and late subset) vs B --")
for m in (5,6,9):
    g=[r for r in A if r["month"]==m]
    desc(f"M{m:02d}_all",g); desc(f"M{m:02d}_late_ge8",late(g))

print("\n-- mean path by day d1..d10 (gross vs entry close) --")
for lab,rs in [("A_all",A),("B_all",B),("A_late",late(A)),("B_late",late(B)),("2021-25_late",late(G25))]:
    mp=[statistics.mean([r["path"][k] for r in rs]) for k in range(10)]
    print(f"PATHMEAN {lab} n={len(rs)} "+" ".join(f"d{k+1}={mp[k]:+.4f}" for k in range(10)))
for lab,ra,rb in [("A_all-B_all",A,B),("A_late-B_late",late(A),late(B))]:
    dp=[statistics.mean([r["path"][k] for r in ra])-statistics.mean([r["path"][k] for r in rb]) for k in range(10)]
    print(f"PATHDIFF {lab} "+" ".join(f"d{k+1}={dp[k]:+.4f}" for k in range(10)))

print("\n-- decomposition: A-B avg_net gap by late/non-late composition (descriptive accounting) --")
# avg_net = w_late*avg_net_late + w_nonlate*avg_net_nonlate within each group
for lab,rs in [("A",A),("B",B)]:
    wl=len(late(rs))/len(rs)
    print(f"DECOMP {lab} w_late={wl:.4f} avg_net_late={f(statistics.mean([r['net'] for r in late(rs)]))} "
          f"avg_net_nonlate={f(statistics.mean([r['net'] for r in nonlate(rs)]))} "
          f"check={f(wl*statistics.mean([r['net'] for r in late(rs)])+(1-wl)*statistics.mean([r['net'] for r in nonlate(rs)]))} "
          f"avg_net={f(statistics.mean([r['net'] for r in rs]))}")
# counterfactual accounting (not a filter/backtest): A late share with B within-cell means, and vice versa
wA=len(late(A))/len(A); wB=len(late(B))/len(B)
cf1=wA*statistics.mean([r['net'] for r in late(B)])+(1-wA)*statistics.mean([r['net'] for r in nonlate(B)])
cf2=wB*statistics.mean([r['net'] for r in late(A)])+(1-wB)*statistics.mean([r['net'] for r in nonlate(A)])
print(f"DECOMP_CF A_lateshare_x_Bcellmeans={f(cf1)} (B actual {f(statistics.mean([r['net'] for r in B]))}, A actual {f(statistics.mean([r['net'] for r in A]))}) "
      f"B_lateshare_x_Acellmeans={f(cf2)}")

print("\n-- leave-one-out range: A_late vs B_late depth_mean / eq10_of_late (fragility, descriptive) --")
for lab,rs in [("A_late",late(A)),("B_late",late(B))]:
    dm=[statistics.mean([x['depth'] for x in rs if x is not r]) for r in rs]
    e10=[sum(x['argmin']==10 for x in rs if x is not r)/(len(rs)-1) for r in rs]
    print(f"LOO {lab} n={len(rs)} depth_mean_range=[{min(dm):+.6f},{max(dm):+.6f}] eq10_of_late_range=[{min(e10):.4f},{max(e10):.4f}]")

print("\n-- audit list: 2026 A/B loss trades, late first --")
for r in sorted(G26,key=lambda r:("A" if r in A else "B",-r["argmin"],r["entry_date"],r["code"])):
    print(f"TRADE {'A' if r in A else 'B'} {r['entry_date']} {r['code']} cand={r['cand']} argmin=d{r['argmin']} "
          f"depth={r['depth']:+.4f} d5={r['d5']:+.4f} d10={r['d10']:+.4f} net={r['net']:+.4f}")

print("\nP2_REF along 5055/5050/5045/5039/5017 NOT recomputed: closed913+open3 weeks262 entry2021-03-31..2026-11-16 window2021-01-04..2026-11-30 cost_term_med 3.5975/2.7307/1.5725 p10p90 2.1614/3.7849 maxdd30med-0.2797 seed0-0.3266 seg21-23 n457 +0.72% win49.5% wt+0.69 seg24-26 n456 +1.18% win50.2% wt+1.30 yearly2026 -0.96%/38.9%/-1.29 box2026 n74 net_mean-0.010149 win0.3919 box2125 n447 net_mean+0.014890 win0.5481")
print("formal_pass=0")
