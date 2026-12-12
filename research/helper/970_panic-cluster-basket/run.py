#!/usr/bin/env python3
"""970 panic cluster-month vs sparse-month basket composition, descriptive only.
Reuses helper965/942 basket-A exactly: dn=main&traded&~ISST&(R<=-0.095)&~bad
count>=50, t in [2021-01-04,2026-12-11); basket main&traded[t]&~ISST[t]&Cf>=3
&nhist>=120&traded[t+1]&finite O[t+1]&O[t+1]<Cf[t]*1.095, EW entry t+1 open
exit t+5 close. Per event extend: nb=basket size, dn=limit-down-ish count
(same count def), gross/net05. 2026 cluster months = >=3 events/month
(1/7/10/11, ex post, trials=1, no rule); sparse = rest. Exec layer =
sequential non-overlap subset. 2021-25 same >=3 year-month split for context.
Assertions align to 965. Paper only, offline."""
import os, datetime as dt
from collections import Counter
import numpy as np
from scipy import stats
H=os.path.expanduser("~/workspace/helper942")
d=np.load(f"{H}/cache_full5_v3_ext.npz"); O,C,V=(d[k].astype(float) for k in "OCV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
ISST=np.load(f"{H}/bs_aligned_v3_ext.npz")["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); nhist=np.cumsum(traded,0)
S=days.index("2021-01-04"); e=days.index("2026-12-11"); COSTS=(0.0025,0.005,0.01)
dn=np.sum(main&traded&~ISST&(R<=-0.095)&~bad,axis=1)
events=[]
for t in range(S,e):
    if dn[t]<50: continue
    en,x=t+1,t+5
    rec=dict(t=t,date=days[t],dn=int(dn[t]),en=days[en] if en<T else None,
             exit=days[x] if x<=e else None,nb=None,gross=None)
    if x<=e:
        idx=np.where(main&traded[t]&~ISST[t]&(Cf[t]>=3)&(nhist[t]>=120)
                     &traded[en]&np.isfinite(O[en])&(O[en]<Cf[t]*1.095))[0]
        if len(idx)>=50:
            rec["nb"]=int(len(idx)); rec["gross"]=float(np.nanmean(C[x,idx]/O[en,idx]-1))
    events.append(rec)
free,exec_dates=S,[]
for rec in events:
    en,x=rec["t"]+1,rec["t"]+5
    if en<free or x>e or rec["gross"] is None: continue
    exec_dates.append(rec["date"]); free=x+1
for rec in events: rec["exec"]=rec["date"] in exec_dates

# month counts / cluster flags
ym_count=Counter(r["date"][:7] for r in events)
for r in events: r["cluster"]=ym_count[r["date"][:7]]>=3
ev26=[r for r in events if r["date"][:4]=="2026"]
old=[r for r in events if r["date"][:4]<="2025"]
cl=[r for r in ev26 if r["cluster"]]; sp=[r for r in ev26 if not r["cluster"]]
def netmean(recs):
    g=[r["gross"]-0.005 for r in recs if r["gross"] is not None]
    return float(np.mean(g)) if g else float("nan")
# assertions vs 965
assert len(events)==79 and len(ev26)==27, (len(events),len(ev26))
assert sorted({r["date"][5:7] for r in cl})==["01","07","10","11"]
assert len(cl)==19 and len(sp)==8
assert f"{netmean(cl):.4f}"=="0.0024" and f"{netmean(sp):.4f}"=="0.0093"
cle=[r for r in cl if r["exec"]]; spe=[r for r in sp if r["exec"]]
assert len(cle)==10 and len(spe)==7
assert f"{netmean(cle):.4f}"=="0.0003" and f"{netmean(spe):.4f}"=="0.0070"
print("ASSERT965 ok events79 ev26=27 cluster19 sparse8 netmean 0.0024/0.0093 exec10/7 0.0003/0.0070")

def dist(label,recs):
    """nb/dn/gross/net05 distribution: n, mean, median, min, max (+win for net)."""
    out={}
    for key,vals,fmt in [
        ("nb",[r["nb"] for r in recs if r["nb"] is not None],".1f"),
        ("dn",[r["dn"] for r in recs],".1f"),
        ("gross",[r["gross"] for r in recs if r["gross"] is not None],".4f"),
        ("net05",[r["gross"]-0.005 for r in recs if r["gross"] is not None],".4f")]:
        a=np.array(vals,dtype=float); out[key]=a
        if len(a)==0:
            print(f"DIST {label} {key} n=0"); continue
        extra=f" win={(a>0).mean():.4f}" if key=="net05" else ""
        print(f"DIST {label} {key} n={len(a)} mean={a.mean():{fmt}} med={np.median(a):{fmt}} "
              f"min={a.min():{fmt}} max={a.max():{fmt}} range={a.max()-a.min():{fmt}}{extra}")
    # dn as share of basket (where both present)
    sh=np.array([r["dn"]/r["nb"] for r in recs if r["nb"]],dtype=float)
    if len(sh):
        print(f"DIST {label} dn_over_nb n={len(sh)} mean={sh.mean():.4f} med={np.median(sh):.4f} min={sh.min():.4f} max={sh.max():.4f}")
    return out

print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} window={days[S]}..{days[e]}")
print(f"EVENTS total={len(events)} indep_iso_weeks={len({dt.date.fromisoformat(r['date']).isocalendar()[:2] for r in events})} "
      f"with_ret={sum(r['gross'] is not None for r in events)} executed_seq={len(exec_dates)} ev26={len(ev26)} exec26={sum(r['exec'] for r in ev26)}")
# headline groups 2026
for label,recs in [("2026_all",ev26),("2026_cluster_ge3",cl),("2026_sparse_lt3",sp),
                   ("2026_exec_all",[r for r in ev26 if r["exec"]]),
                   ("2026_exec_cluster",cle),("2026_exec_sparse",spe),
                   ("2026_skipped_cluster",[r for r in cl if not r["exec"]]),
                   ("2026_skipped_sparse",[r for r in sp if not r["exec"]])]:
    print(f"GROUP {label} n_events={len(recs)}")
    dist(label,recs)
# cluster-minus-sparse diffs (means/medians), event + exec
for tag,a,b in [("event",cl,sp),("exec",cle,spe)]:
    for key,f in [("nb",lambda r:r["nb"]),("dn",lambda r:r["dn"]),
                  ("gross",lambda r:r["gross"]),("net05",lambda r:None if r["gross"] is None else r["gross"]-0.005)]:
        va=np.array([f(r) for r in a if f(r) is not None],float)
        vb=np.array([f(r) for r in b if f(r) is not None],float)
        fmt=".1f" if key in("nb","dn") else ".4f"
        print(f"DIFF2026 {tag} {key} cluster_minus_sparse mean_diff={va.mean()-vb.mean():{fmt}} med_diff={np.median(va)-np.median(vb):{fmt}}")
# per-month 2026
for mo in range(1,13):
    recs=[r for r in ev26 if r["date"][5:7]==f"{mo:02d}"]
    ex=[r for r in recs if r["exec"]]
    def s(vals,fmt):
        a=np.array(vals,float)
        return f"mean={a.mean():{fmt}} med={np.median(a):{fmt}} min={a.min():{fmt}} max={a.max():{fmt}}" if len(a) else "NA"
    print(f"MONTH 2026-{mo:02d} cluster={int(len(recs)>=3)} n={len(recs)} n_exec={len(ex)} "
          f"nb[{s([r['nb'] for r in recs if r['nb'] is not None],'.1f')}] "
          f"dn[{s([r['dn'] for r in recs],'.1f')}] "
          f"gross[{s([r['gross'] for r in recs if r['gross'] is not None],'.4f')}] "
          f"net05[{s([r['gross']-0.005 for r in recs if r['gross'] is not None],'.4f')}] "
          f"exec_net05[{s([r['gross']-0.005 for r in ex if r['gross'] is not None],'.4f')}] "
          f"exec_nb[{s([r['nb'] for r in ex if r['nb'] is not None],'.1f')}] "
          f"exec_dn[{s([r['dn'] for r in ex],'.1f')}]")
# 2021-25 context, same >=3 year-month split
ocl=[r for r in old if r["cluster"]]; osp=[r for r in old if not r["cluster"]]
print(f"OLD months_ge3_yearmonths={sum(1 for k,v in ym_count.items() if k[:4]<='2025' and v>=3)} "
      f"cluster_events={len(ocl)} sparse_events={len(osp)}")
for label,recs in [("2021-25_all",old),("2021-25_cluster_ge3",ocl),("2021-25_sparse_lt3",osp),
                   ("2021-25_exec_all",[r for r in old if r["exec"]]),
                   ("2021-25_exec_cluster",[r for r in ocl if r["exec"]]),
                   ("2021-25_exec_sparse",[r for r in osp if r["exec"]]),
                   ("all79",events),("executed_seq",[r for r in events if r["exec"]])]:
    print(f"GROUP {label} n_events={len(recs)}")
    dist(label,recs)
for tag,a,b in [("event",ocl,osp),("exec",[r for r in ocl if r["exec"]],[r for r in osp if r["exec"]])]:
    for key,f in [("nb",lambda r:r["nb"]),("dn",lambda r:r["dn"]),
                  ("gross",lambda r:r["gross"]),("net05",lambda r:None if r["gross"] is None else r["gross"]-0.005)]:
        va=np.array([f(r) for r in a if f(r) is not None],float)
        vb=np.array([f(r) for r in b if f(r) is not None],float)
        fmt=".1f" if key in("nb","dn") else ".4f"
        print(f"DIFF2021-25 {tag} {key} cluster_minus_sparse mean_diff={va.mean()-vb.mean():{fmt}} med_diff={np.median(va)-np.median(vb):{fmt}}")
# per-event 2026 table
print("EV26 date cluster dn nb dn_over_nb gross net05 exec")
for r in ev26:
    print(f"EV26 {r['date']} cluster={int(r['cluster'])} dn={r['dn']} nb={r['nb']} "
          f"dn_over_nb={r['dn']/r['nb']:.4f} gross={r['gross']:.4f} net05={r['gross']-0.005:.4f} exec={int(r['exec'])}")
# P2 executed-layer reconciliation (965 verbatim)
ex=[r for r in events if r["exec"]]
for c in COSTS:
    eq,curve,ui=1.0,np.ones(e-S+1),0
    exits=[(r["t"]+5,r["gross"]) for r in ex]
    for t in range(S,e+1):
        while ui<len(exits) and exits[ui][0]==t: eq*=1+exits[ui][1]-c; ui+=1
        curve[t-S]=eq
    mdd=float((curve/np.maximum.accumulate(curve)-1).min())
    print(f"EXEC cost={c} term={curve[-1]:.4f} mdd={mdd:.4f} n={len(ex)}")
    if c==0.005: curve05=curve
dd=np.array(days[S:e+1])
seg1=curve05[[i for i,x in enumerate(dd) if x<="2023-12-31"][-1]]
print(f"SEG05 2021-23={seg1:.4f} 2024-26_ratio={curve05[-1]/seg1:.4f}")
yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dd])[0]
    yr[y]=round(float(curve05[idx[-1]]/(curve05[max(idx[0]-1,0)] if y>2021 else 1.0)),4)
print(f"YEARLY05_exec_curve={yr}")
print("YEAR_EVENTS "+" ".join(f"{y}={sum(r['date'][:4]==str(y) for r in events)}" for y in range(2021,2027)))
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
bl=np.concatenate([[1.0],np.cumprod(1+mret[S+1:e+1])])
print(f"BENCH term={bl[-1]:.4f} mdd={float((bl/np.maximum.accumulate(bl)-1).min()):.4f}")
def wk(v):
    lr=np.diff(np.log(np.maximum(v,1e-12))); out={}
    for i,ds in enumerate(dd[1:]):
        k=dt.date.fromisoformat(ds).isocalendar()[:2]; out[k]=out.get(k,0)+lr[i]
    return out
a,b=wk(curve05),wk(bl); keys=sorted(set(a)&set(b))
av=np.array([a[k] for k in keys]); df_=np.array([a[k]-b[k] for k in keys])
print(f"WEEKLY n={len(keys)} t_self={stats.ttest_1samp(av,0).statistic:.3f} t_vs_bench={stats.ttest_1samp(df_,0).statistic:.3f}")
print("TRIALS=1 ex-post cluster grouping descriptive only, no rule/filter/search")
print("DONE")
