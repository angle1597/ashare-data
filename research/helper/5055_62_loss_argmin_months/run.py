#!/usr/bin/env python3
"""5055: 62 low-crowding (cand1-5) 2026 loss argmin timing by entry month (续5050).
Reuse 5050 definitions exactly: seed0 ledger, box cand_prev_day 1-5, loss net_r_05<=0,
2026 n=45 vs 2021-25 same-box loss n=202; path = panel close/entry close-1 d1..d10,
argmin = int(np.argmin(path))+1 (first occurrence of holding-period minimum, d1..d10).
Late bottom := argmin>=8 (and argmin==10 separately), as in 5050. Describe only,
no filter / no month exclusion rule. Net = gross-0.005 (0.5% cost) in ledger."""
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
    r["late_pp"]=r["d10"]-r["d5"]
    r["argmin"]=int(np.argmin(path))+1
    maxdiff=max(maxdiff,abs(r["d10"]-r["gross"]))
print(f"PANEL_COVER loss247 miss={miss} exit_idx_diff_dist={dict(diffs)} max|path_d10-gross_r|={maxdiff:.2e}")
assert not miss and maxdiff<1e-5 and diffs=={10:247}
# 5050 anchor recheck
for lab,rs,ge8,eq10,amean in [("2026",G26,0.7111,0.4444,8.1778),("2021-25",G25,0.5347,0.2822,7.1337)]:
    g8=sum(r["argmin"]>=8 for r in rs)/len(rs); e10=sum(r["argmin"]==10 for r in rs)/len(rs)
    am=statistics.mean([r["argmin"] for r in rs])
    assert abs(g8-ge8)<5e-5 and abs(e10-eq10)<5e-5 and abs(am-amean)<5e-5,(lab,g8,e10,am)
print("ASSERT_5050_ANCHOR argmin_ge8/eq10/mean 2026=0.7111/0.4444/8.1778 2021-25=0.5347/0.2822/7.1337 OK")

def f(x,nd=6): return f"{x:+.{nd}f}"
def dist(rs):
    c=collections.Counter(r["argmin"] for r in rs)
    return " ".join(f"d{k}={c.get(k,0)}" for k in range(1,11))
def desc(lab,rs):
    if not rs:
        print(f"GRP {lab} n=0"); return
    n=len(rs); am=[r["argmin"] for r in rs]
    ge8=sum(x>=8 for x in am); eq10=sum(x==10 for x in am); le5=sum(x<=5 for x in am)
    print(f"GRP {lab} n={n} avg_net={f(statistics.mean([r['net'] for r in rs]))} "
          f"argmin_mean={statistics.mean(am):.4f} argmin_med={statistics.median(am):.1f} "
          f"argmin_ge8={ge8}/{n}={ge8/n:.4f} argmin_eq10={eq10}/{n}={eq10/n:.4f} argmin_le5={le5}/{n}={le5/n:.4f} "
          f"avg_late_pp={f(statistics.mean([r['late_pp'] for r in rs]))} "
          f"exit_above_min_mean={f(statistics.mean([r['d10']-min(r['path']) for r in rs]))}")
    print(f"DIST {lab} {dist(rs)}")

print("\n-- overall --")
desc("2026_loss45",G26); desc("2021-25_loss202",G25)
desc("2026A_05/06/09",A); desc("2026B_other",B)

print("\n-- 2026 by entry month vs 2021-25 same calendar month (same box loss) --")
for m in range(1,13):
    g26=[r for r in G26 if r["month"]==m]
    g25=[r for r in G25 if r["month"]==m]
    desc(f"M{m:02d}_2026",g26)
    desc(f"M{m:02d}_2021-25samecal",g25)
    if g26 and g25:
        d_ge8=sum(r["argmin"]>=8 for r in g26)/len(g26)-sum(r["argmin"]>=8 for r in g25)/len(g25)
        d_eq10=sum(r["argmin"]==10 for r in g26)/len(g26)-sum(r["argmin"]==10 for r in g25)/len(g25)
        d_mean=statistics.mean([r["argmin"] for r in g26])-statistics.mean([r["argmin"] for r in g25])
        print(f"DIFF M{m:02d} 2026_minus_2125samecal argmin_ge8={d_ge8:+.4f} argmin_eq10={d_eq10:+.4f} argmin_mean={d_mean:+.4f}")

print("\n-- concentration: each 2026 month share of n / of late(argmin>=8) / of argmin==10 --")
tot_ge8=sum(r["argmin"]>=8 for r in G26); tot_eq10=sum(r["argmin"]==10 for r in G26)
for m in range(1,13):
    g=[r for r in G26 if r["month"]==m]
    if not g: print(f"CONC M{m:02d} n=0"); continue
    ge8=sum(r["argmin"]>=8 for r in g); eq10=sum(r["argmin"]==10 for r in g)
    print(f"CONC M{m:02d} n={len(g)} share_n={len(g)/45:.4f} ge8={ge8} share_ge8={ge8/tot_ge8:.4f} "
          f"eq10={eq10} share_eq10={eq10/tot_eq10:.4f} ge8_rate={ge8/len(g):.4f} eq10_rate={eq10/len(g):.4f}")
months_present=sorted(set(r["month"] for r in G26))
print(f"MONTHS_PRESENT_2026 {months_present} count={len(months_present)} months_with_ge8_rate_gt_2125overall0.5347="
      f"{[m for m in months_present if sum(r['argmin']>=8 for r in G26 if r['month']==m)/max(1,sum(1 for r in G26 if r['month']==m))>0.5347]}")
print(f"MONTHS_ge8_majority {[m for m in months_present if sum(r['argmin']>=8 for r in G26 if r['month']==m)*2>sum(1 for r in G26 if r['month']==m)]}")
print(f"MONTHS_eq10_any {[m for m in months_present if any(r['argmin']==10 for r in G26 if r['month']==m)]}")

print("\n-- halves / quarters 2026 (entry month) --")
for lab,ms in [("H1_01-06",range(1,7)),("H2_07-12",range(7,13)),
               ("Q1_01-03",range(1,4)),("Q2_04-06",range(4,7)),("Q3_07-09",range(7,10)),("Q4_10-12",range(10,13))]:
    desc(f"2026_{lab}",[r for r in G26 if r["month"] in ms])
    desc(f"2021-25samecal_{lab}",[r for r in G25 if r["month"] in ms])

print("\n-- leave-one-month-out 2026 (concentration check, descriptive) --")
for m in months_present:
    g=[r for r in G26 if r["month"]!=m]
    ge8=sum(r["argmin"]>=8 for r in g); eq10=sum(r["argmin"]==10 for r in g)
    print(f"LOMO drop_M{m:02d} n={len(g)} argmin_mean={statistics.mean([r['argmin'] for r in g]):.4f} "
          f"ge8={ge8}/{len(g)}={ge8/len(g):.4f} eq10={eq10}/{len(g)}={eq10/len(g):.4f} avg_net={f(statistics.mean([r['net'] for r in g]))}")
# drop A months together (=B) and drop top-2 ge8-contributing months
by_ge8=sorted(months_present,key=lambda m:-sum(r["argmin"]>=8 for r in G26 if r["month"]==m))
print(f"TOP_GE8_MONTHS order={by_ge8}")
for k in (1,2,3):
    drop=set(by_ge8[:k]); g=[r for r in G26 if r["month"] not in drop]
    ge8=sum(r["argmin"]>=8 for r in g); eq10=sum(r["argmin"]==10 for r in g)
    print(f"DROP_TOP{k}_GE8_MONTHS {sorted(drop)} n={len(g)} argmin_mean={statistics.mean([r['argmin'] for r in g]):.4f} "
          f"ge8={ge8}/{len(g)}={ge8/len(g):.4f} eq10={eq10}/{len(g)}={eq10/len(g):.4f}")

print("\n-- by entry year argmin (same box loss, context) --")
for y in range(2021,2027):
    desc(f"YEAR{y}",[r for r in box_loss if r["entry"].year==y])

print("\n-- 2026 45 loss trades by entry month, argmin (audit list) --")
for r in sorted(G26,key=lambda r:(r["entry_date"],r["code"])):
    print(f"TRADE {r['entry_date']} {r['code']} cand={r['cand']} argmin=d{r['argmin']} net={r['net']:+.4f} d5={r['d5']:+.4f} d10={r['d10']:+.4f}")

print("\nP2_REF along 5050/5045/5039/5017 NOT recomputed: closed913+open3 weeks262 entry2021-03-31..2026-11-16 window2021-01-04..2026-11-30 cost_term_med 3.5975/2.7307/1.5725 p10p90 2.1614/3.7849 maxdd30med-0.2797 seed0-0.3266 seg21-23 n457 +0.72% win49.5% wt+0.69 seg24-26 n456 +1.18% win50.2% wt+1.30 yearly2026 -0.96%/38.9%/-1.29 box2026 n74 net_mean-0.010149 win0.3919 box2125 n447 net_mean+0.014890 win0.5481")
print("formal_pass=0")
