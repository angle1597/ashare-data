#!/usr/bin/env python3
"""2042 62-gate 2024-01 single-month event decomposition: closed-day fwd10
contribution (2037: -0.003161, ~46% of total diff -0.006855) and contemporaneous
EW path; judge event composition of that 46%. Frozen 2032/2037口径, no new
threshold, no scan, descriptive only.
Gate: lvl=cumprod(1+mret), mret=daily mean Rc over main&traded&~bad(|R|>0.25),
gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10=prod_{s+1..s+10}(1+mret)-1.
Sample s 2021-01-04..2026-11-10 with s+20 in panel (1417d, as 2032/2037).
Decompositions (exact accounting):
 (1) Jan closed contribution w*(mu-mu_open_all), w=19/602, split by spell
     segment in Jan, by spell-age bucket, by fwd5 vs days6-10 (log scale).
 (2) log-fwd10 calendar attribution: mean_s log(1+fwd10_s)=sum over calendar
     dates t of cov(t)*log(1+mret_t)/n_closed_Jan, cov=#Jan closed windows
     covering t -- shows overlapping windows recounting the same crash days.
 (3) EW path Dec2023-Feb2024 daily mret/gate/age + cum returns, trough.
Counterfactuals: leave-2024-01-out, leave-each-Jan-spell-out diffs.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,time,datetime as dt
import numpy as np,pandas as pd
from scipy import stats
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2032/2037 gate, no new threshold/scan, descriptive only")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
T,N=C.shape;di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0);Cf=C.copy()
for t in range(1,T):Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
bad=np.abs(R)>0.25;Rc=np.where(bad,0.,R)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret);ma20=pd.Series(lvl).rolling(20).mean().values
above=lvl>ma20
age=np.ones(T,dtype=int);spell=np.zeros(T,dtype=int)
for s in range(1,T):
    if above[s]==above[s-1]:age[s]=age[s-1]+1;spell[s]=spell[s-1]
    else:age[s]=1;spell[s]=spell[s-1]+1
def win(s,a,b):return np.prod(1+mret[s+a:s+b+1])-1
rows=[]
for s in range(di["2021-01-04"],di["2026-11-30"]+1):
    if s+20>=T or s-19<0:continue
    rows.append(dict(s=s,date=days[s],year=int(days[s][:4]),month=days[s][:7],
        open=bool(above[s]),prev_open=bool(above[s-1]),age=int(age[s]),spell=int(spell[s]),
        fwd5=win(s,1,5),f6_10=win(s,6,10),fwd10=win(s,1,10),fwd20=win(s,1,20)))
def vals(sel,f="fwd10"):return np.array([x[f] for x in rows if sel(x)],float)
vc,vo=vals(lambda x:not x['open']),vals(lambda x:x['open'])
D=vc.mean()-vo.mean();muO=vo.mean()
tt=stats.ttest_ind(vc,vo,equal_var=False)
print(f"SAMPLE signal_days={len(rows)} {rows[0]['date']}..{rows[-1]['date']} closed={len(vc)} open={len(vo)}")
print(f"HEADLINE fwd10 closed_mean={vc.mean():+.4f} open_mean={muO:+.4f} diff={D:+.6f} naive_t_overlap={tt.statistic:+.3f} p_naive={tt.pvalue:.4f}")
assert len(rows)==1417 and len(vc)==602 and len(vo)==815 and round(D,4)==-0.0069
print("RECONCILE_2032_2037 OK")
for lab,lo,hi in (("2021-23",2021,2023),("2024-26",2024,2026)):
    a=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and not x['open']);b=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and x['open'])
    print(f"SEG {lab} closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} open_mean={b.mean():+.4f} diff={a.mean()-b.mean():+.4f}")
for y in range(2021,2027):
    a=vals(lambda x,y=y:x['year']==y and not x['open']);b=vals(lambda x,y=y:x['year']==y and x['open'])
    print(f"YEAR {y} closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} open_mean={b.mean():+.4f} diff={a.mean()-b.mean():+.4f}")
wk={}
for x in rows:
    k=dt.date.fromisoformat(x['date']).isocalendar()[:2];wk.setdefault(k,[]).append(x['s'])
wret=np.array([np.prod(1+mret[v])-1 for v in wk.values()])
print(f"WEEKLY_EW n_weeks={len(wret)} mean={wret.mean():+.4f} med={np.median(wret):+.4f} t_vs0={stats.ttest_1samp(wret,0).statistic:+.3f} (descriptive)")

# ---- 2024-01 focus ----
jan=[x for x in rows if x['month']=="2024-01"]
jc=[x for x in jan if not x['open']];jo=[x for x in jan if x['open']]
vj=np.array([x['fwd10'] for x in jc]);vjo=np.array([x['fwd10'] for x in jo]) if jo else np.array([])
contrib=len(jc)/len(vc)*(vj.mean()-muO)
print(f"\n== 2024-01 SIGNAL DAYS == jan_days={len(jan)} closed={len(jc)} open={len(jo)} "
      f"closed_fwd10_mean={vj.mean():+.4f} med={np.median(vj):+.4f} min={vj.min():+.4f} max={vj.max():+.4f} pos={np.mean(vj>0):.3f} "
      + (f"open_fwd10_mean={vjo.mean():+.4f} med={np.median(vjo):+.4f} " if len(jo) else "open_fwd10=n/a(no open day) ")
      + f"contrib={contrib:+.6f} share_of_diff={contrib/D*100:+.1f}% w={len(jc)}/{len(vc)}={len(jc)/len(vc):.4f}")
assert len(jc)==19 and round(contrib,6)==-0.003161
print("RECONCILE_2037_jan_contrib OK (-0.003161)")
for f in ("fwd5","f6_10","fwd20"):
    v=np.array([x[f] for x in jc])
    print(f"JAN_CLOSED {f} mean={v.mean():+.4f} med={np.median(v):+.4f} pos={np.mean(v>0):.3f}")
# log split fwd5 vs 6-10
lg5=np.mean([np.log1p(x['fwd5']) for x in jc]);lg610=np.mean([np.log1p(x['f6_10']) for x in jc]);lg10=np.mean(np.log1p(vj))
print(f"JAN_LOG mean_log_fwd10={lg10:+.4f} mean_log_fwd5={lg5:+.4f} share5={lg5/lg10*100:+.1f}% mean_log_6_10={lg610:+.4f} share610={lg610/lg10*100:+.1f}% residual={lg5+lg610-lg10:+.2e}")
# per-day table
print("\n== JAN DAILY (signal day, gate, age, spell, fwd) ==")
for x in jan:
    print(f"DAY {x['date']} {'OPEN' if x['open'] else 'CLOSED'} age={x['age']} spell={x['spell']} "
          f"mret={mret[x['s']]:+.4f} lvl_over_ma20={lvl[x['s']]/ma20[x['s']]-1:+.4f} fwd5={x['fwd5']:+.4f} f6_10={x['f6_10']:+.4f} fwd10={x['fwd10']:+.4f} fwd20={x['fwd20']:+.4f}")
# spell segments intersecting Jan (full spell extent in panel)
print("\n== JAN SPELL SEGMENTS (closed spells touching Jan; full extent from panel) ==")
spell_contrib=0.0
for sp in sorted(set(x['spell'] for x in jc)):
    seg=[x for x in jc if x['spell']==sp];v=np.array([x['fwd10'] for x in seg])
    idx=np.where(spell==sp)[0];c=len(seg)/len(vc)*(v.mean()-muO);spell_contrib+=c
    print(f"SPELL id={sp} jan_segment={seg[0]['date']}..{seg[-1]['date']} jan_n={len(seg)} full_spell={days[idx[0]]}..{days[idx[-1]]} full_len={len(idx)} "
          f"age_at_jan_start={seg[0]['age']} fwd10_mean={v.mean():+.4f} med={np.median(v):+.4f} contrib={c:+.6f} share_of_diff={c/D*100:+.1f}% share_of_jan_contrib={c/contrib*100:+.1f}%")
print(f"SPELL_SUM contrib={spell_contrib:+.6f} jan_contrib={contrib:+.6f} residual={spell_contrib-contrib:+.2e}")
# close events in Jan
ce=[x for x in jan if x['prev_open'] and not x['open']];oe=[x for x in jan if not x['prev_open'] and x['open']]
print(f"JAN_EVENTS close_events={len(ce)} {[x['date'] for x in ce]} open_events={len(oe)} {[x['date'] for x in oe]}")
# age buckets within Jan closed
def age_bucket(a):return "age1" if a==1 else "age2-5" if a<=5 else "age6-10" if a<=10 else "age11+"
print("\n== JAN CLOSED BY AGE BUCKET ==")
age_contrib=0.0
for bk in ("age1","age2-5","age6-10","age11+"):
    seg=[x for x in jc if age_bucket(x['age'])==bk]
    if not seg:print(f"AGE {bk} n=0");continue
    v=np.array([x['fwd10'] for x in seg]);c=len(seg)/len(vc)*(v.mean()-muO);age_contrib+=c
    print(f"AGE {bk} n={len(seg)} dates={seg[0]['date']}..{seg[-1]['date']} fwd10_mean={v.mean():+.4f} med={np.median(v):+.4f} "
          f"contrib={c:+.6f} share_of_diff={c/D*100:+.1f}% share_of_jan_contrib={c/contrib*100:+.1f}%")
print(f"AGE_SUM contrib={age_contrib:+.6f} residual={age_contrib-contrib:+.2e}")
# horizon profile: mean mret at s+k
print("\n== JAN CLOSED HORIZON PROFILE mean mret[s+k] ==")
for k in range(1,21):
    v=np.array([mret[x['s']+k] for x in jc])
    print(f"HORIZON k={k} mean_mret={v.mean():+.4f} med={np.median(v):+.4f}")
# calendar attribution of mean log fwd10
print("\n== CALENDAR ATTRIBUTION mean log fwd10 (cov*logret/n) ==")
from collections import Counter
cov=Counter()
for x in jc:
    for t in range(x['s']+1,x['s']+11):cov[t]+=1
cal=[]
for t in sorted(cov):
    a=cov[t]*np.log1p(mret[t])/len(jc);cal.append((t,a))
    print(f"CAL {days[t]} cov={cov[t]}/{len(jc)} mret={mret[t]:+.4f} attrib={a:+.4f} share_of_meanlog={a/lg10*100:+.1f}%")
cal_sum=sum(a for _,a in cal)
print(f"CAL_SUM attrib={cal_sum:+.4f} mean_log_fwd10={lg10:+.4f} residual={cal_sum-lg10:+.2e} n_cal_days={len(cal)}")
worst=sorted(cal,key=lambda z:z[1])[:5]
print(f"CAL_WORST5 {[(days[t],round(a,4)) for t,a in worst]} sum_share={sum(a for _,a in worst)/lg10*100:+.1f}%")
print(f"CAL_NEG_DAYS n={sum(1 for t,_ in cal if mret[t]<0)}/{len(cal)} attrib_neg_sum={sum(a for t,a in cal if mret[t]<0):+.4f} attrib_pos_sum={sum(a for t,a in cal if mret[t]>=0):+.4f}")
# EW path Dec2023-Feb2024
print("\n== EW PATH 2023-12-01..2024-02-29 (lvl rel to 2023-11-30 close) ==")
base=di["2023-11-30"]
for t in range(di["2023-12-01"],di["2024-02-29"]+1):
    print(f"PATH {days[t]} mret={mret[t]:+.4f} lvl_rel={lvl[t]/lvl[base]:.4f} gate={'OPEN' if above[t] else 'CLOSED'} age={age[t]} lvl_over_ma20={lvl[t]/ma20[t]-1:+.4f}")
def cum(a,b):return np.prod(1+mret[di[a]:di[b]+1])-1
for lab,a,b in (("2023-12","2023-12-01","2023-12-29"),("2024-01","2024-01-02","2024-01-31"),
                ("2024-02","2024-02-01","2024-02-29"),("jan02_to_feb05_troughwin","2024-01-02","2024-02-05"),
                ("feb06_to_feb29","2024-02-06","2024-02-29"),("dec01_to_feb29","2023-12-01","2024-02-29")):
    print(f"CUM {lab} {a}..{b} ret={cum(a,b):+.4f} n_days={di[b]-di[a]+1}")
seg=np.arange(di["2024-01-02"],di["2024-02-29"]+1)
trough=seg[np.argmin(lvl[seg]/lvl[di["2023-12-29"]])]
print(f"TROUGH jan02_feb29 date={days[trough]} lvl_vs_dec29={lvl[trough]/lvl[di['2023-12-29']]-1:+.4f} "
      f"jan31_vs_dec29={lvl[di['2024-01-31']]/lvl[di['2023-12-29']]-1:+.4f} feb29_vs_dec29={lvl[di['2024-02-29']]/lvl[di['2023-12-29']]-1:+.4f} "
      f"feb29_vs_trough={lvl[di['2024-02-29']]/lvl[trough]-1:+.4f}")
# breadth within Jan (descriptive: share of main traded stocks down each day, Jan total)
print("\n== JAN BREADTH (main traded, Rc) ==")
for t in range(di["2024-01-02"],di["2024-01-31"]+1):
    sel=m[t];r=Rc[t,sel]
    print(f"BREADTH {days[t]} n={int(sel.sum())} down_share={np.mean(r<0):.3f} med_ret={np.median(r):+.4f} p10={np.quantile(r,0.1):+.4f} p90={np.quantile(r,0.9):+.4f}")
# counterfactuals
print("\n== COUNTERFACTUALS ==")
a=vals(lambda x:x['month']!="2024-01" and not x['open']);b=vals(lambda x:x['month']!="2024-01" and x['open'])
print(f"LO_JAN_OUT closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} diff={a.mean()-b.mean():+.4f} (2037: -0.0040)")
for sp in sorted(set(x['spell'] for x in jc)):
    a=vals(lambda x,sp=sp:not x['open'] and not(x['month']=="2024-01" and x['spell']==sp))
    print(f"LO_JAN_SPELL_OUT spell={sp} removed_n={sum(1 for x in jc if x['spell']==sp)} diff={a.mean()-muO:+.4f}")
vs=np.sort(vj)
for k in (1,3,5,10):
    rest=np.concatenate([np.sort(vc)[:0],vc])  # placeholder no-op
    # remove k worst Jan closed days from full closed set
    worst_dates=set(x['date'] for x in sorted(jc,key=lambda x:x['fwd10'])[:k])
    a=vals(lambda x,wd=worst_dates:not x['open'] and x['date'] not in wd)
    print(f"WORSTK_JAN_DIAG remove_worst_{k}_jan_closed diff={a.mean()-muO:+.4f} worst{k}_jan_mean={vs[:k].mean():+.4f} (mechanical diagnostic only)")
# rank of Jan among months by |contrib| and by closed mean (context, n>=5 as 2037)
months=sorted(set(x['month'] for x in rows));mc=[]
for mo in months:
    v=vals(lambda x,mo=mo:x['month']==mo and not x['open'])
    if len(v)>=1:mc.append((len(v)/len(vc)*(v.mean()-muO),mo,len(v),v.mean()))
mc_sorted=sorted(mc)
rank=[i for i,z in enumerate(mc_sorted) if z[1]=="2024-01"][0]+1
print(f"MONTH_CONTRIB_RANK jan_rank_most_negative={rank}/{len(mc_sorted)} next={[(z[1],round(z[0],6),z[2],round(z[3],4)) for z in mc_sorted[1:4]]} "
      f"jan_share_of_all_closed_days={len(jc)/len(vc)*100:.1f}%")
print("\n== CHECKS ==")
checks=[("reconcile_headline",len(rows)==1417 and round(D,4)==-0.0069),
 ("reconcile_jan_contrib",len(jc)==19 and round(contrib,6)==-0.003161),
 ("spell_split_exact",abs(spell_contrib-contrib)<1e-12),
 ("age_split_exact",abs(age_contrib-contrib)<1e-12),
 ("log_split_exact",abs(lg5+lg610-lg10)<1e-12),
 ("cal_attrib_exact",abs(cal_sum-lg10)<1e-12),
 ("jan_partition",len(jc)+len(jo)==len(jan))]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; overlapping fwd10 windows recount same calendar days (see CAL cov); "
      "no new threshold, no pass claim; paper only.")
