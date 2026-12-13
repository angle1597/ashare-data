#!/usr/bin/env python3
"""2047 62-gate closed-age layered fwd10 full-period table by year.
Title buckets age0/1-5/6-10/11+. AGE MAPPING (explicit, not silent):
 2042 age is 1-based: age1=close-event day, then 2-5/6-10/11+.
 This item uses 0-based age0 = 2042_age-1, so age0=close-event day
 (=2042 age1), 1-5 (=2042 age2-6), 6-10 (=2042 age7-11), 11+ (=2042 age12+).
 Boundaries therefore shift by one day vs 2042 buckets. To reconcile, this
 script ALSO prints the exact 2042 buckets (age1/2-5/6-10/11+) full-sample,
 by year, and for 2024-01, and checks 2024-01 age11+ (2042) n=9 mean=-0.1121
 contrib=-0.001769 share=+25.8% of diff / +56.0% of Jan contrib.
Question: is deep-segment (age11+) contribution unique to 2024?
Frozen 2032 gate, no new threshold, no scan, descriptive only.
Gate: lvl=cumprod(1+mret), mret=daily mean Rc over main&traded&~bad(|R|>0.25),
gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10=prod_{s+1..s+10}(1+mret)-1.
Sample s 2021-01-04..2026-11-10 with s+20 in panel (1417d, as 2032/2037/2042).
Contribution (2037/2042 accounting): cell contrib=(n_cell/602)*(mean_cell-mu_open_all);
sum over all closed cells = diff D. Also diff_vs_open_same_year for context.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,time,datetime as dt
import numpy as np,pandas as pd
from scipy import stats
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2032 gate, no new threshold/scan, descriptive only")
print("AGE_MAP age0based=age2042-1; age0=event_day(=2042age1); 1-5=2042age2-6; 6-10=2042age7-11; 11+=2042age12+")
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
age=np.ones(T,dtype=int);spell=np.zeros(T,dtype=int)  # age here = 2042 1-based
for s in range(1,T):
    if above[s]==above[s-1]:age[s]=age[s-1]+1;spell[s]=spell[s-1]
    else:age[s]=1;spell[s]=spell[s-1]+1
def win(s,a,b):return np.prod(1+mret[s+a:s+b+1])-1
def bk0(a2042):  # title buckets, 0-based
    a=a2042-1
    return "age0" if a==0 else "age1-5" if a<=5 else "age6-10" if a<=10 else "age11+"
def bk42(a2042):  # 2042 buckets
    return "age1" if a2042==1 else "age2-5" if a2042<=5 else "age6-10" if a2042<=10 else "age11+"
rows=[]
for s in range(di["2021-01-04"],di["2026-11-30"]+1):
    if s+20>=T or s-19<0:continue
    rows.append(dict(s=s,date=days[s],year=int(days[s][:4]),month=days[s][:7],
        open=bool(above[s]),age2042=int(age[s]),age0=int(age[s]-1),spell=int(spell[s]),
        bk0=bk0(int(age[s])),bk42=bk42(int(age[s])),fwd10=win(s,1,10)))
def vals(sel):return np.array([x['fwd10'] for x in rows if sel(x)],float)
vc,vo=vals(lambda x:not x['open']),vals(lambda x:x['open'])
D=vc.mean()-vo.mean();muO=vo.mean();NC=len(vc)
tt=stats.ttest_ind(vc,vo,equal_var=False)
print(f"SAMPLE signal_days={len(rows)} {rows[0]['date']}..{rows[-1]['date']} closed={NC} open={len(vo)}")
print(f"HEADLINE fwd10 closed_mean={vc.mean():+.4f} open_mean={muO:+.4f} diff={D:+.6f} naive_t_overlap={tt.statistic:+.3f} p_naive={tt.pvalue:.4f}")
assert len(rows)==1417 and NC==602 and len(vo)==815 and round(D,6)==-0.006855
print("RECONCILE_2032_2037_2042 OK (1417/815/602 diff=-0.006855)")
jan_c=[x for x in rows if x['month']=="2024-01" and not x['open']]
vj=np.array([x['fwd10'] for x in jan_c]);jan_contrib=len(jan_c)/NC*(vj.mean()-muO)
print(f"RECONCILE_2024_01 closed_n={len(jan_c)} mean={vj.mean():+.4f} contrib={jan_contrib:+.6f} share_of_diff={jan_contrib/D*100:+.1f}%")
assert len(jan_c)==19 and round(jan_contrib,6)==-0.003161
for lab,lo,hi in (("2021-23",2021,2023),("2024-26",2024,2026)):
    a=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and not x['open']);b=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and x['open'])
    print(f"SEG {lab} closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} open_mean={b.mean():+.4f} diff={a.mean()-b.mean():+.4f}")
wk={}
for x in rows:
    k=dt.date.fromisoformat(x['date']).isocalendar()[:2];wk.setdefault(k,[]).append(x['s'])
wret=np.array([np.prod(1+mret[v])-1 for v in wk.values()])
print(f"WEEKLY_EW n_weeks={len(wret)} mean={wret.mean():+.4f} med={np.median(wret):+.4f} t_vs0={stats.ttest_1samp(wret,0).statistic:+.3f} (descriptive)")

def cell(sel_rows):
    v=np.array([x['fwd10'] for x in sel_rows],float)
    if len(v)==0:return dict(n=0,mean=np.nan,med=np.nan,contrib=0.0,spells=0,pos=np.nan)
    return dict(n=len(v),mean=v.mean(),med=np.median(v),
                contrib=len(v)/NC*(v.mean()-muO),
                spells=len(set(x['spell'] for x in sel_rows)),pos=np.mean(v>0))
def fmt(tag,c,extra=""):
    if c['n']==0:print(f"{tag} n=0 contrib=+0.000000 share_of_diff=+0.0% {extra}");return
    print(f"{tag} n={c['n']} spells={c['spells']} fwd10_mean={c['mean']:+.4f} med={c['med']:+.4f} pos={c['pos']:.3f} "
          f"diff_vs_open_all={c['mean']-muO:+.4f} contrib={c['contrib']:+.6f} share_of_diff={c['contrib']/D*100:+.1f}% {extra}")

BK0=("age0","age1-5","age6-10","age11+");BK42=("age1","age2-5","age6-10","age11+")
closed=[x for x in rows if not x['open']]
print("\n== FULL SAMPLE BY TITLE BUCKET (0-based) ==")
tot0=0.0
for bk in BK0:
    c=cell([x for x in closed if x['bk0']==bk]);tot0+=c['contrib'];fmt(f"FULL0 {bk}",c)
print(f"FULL0_SUM contrib={tot0:+.6f} diff={D:+.6f} residual={tot0-D:+.2e}")
print("\n== FULL SAMPLE BY 2042 BUCKET (1-based, reconcile) ==")
tot42=0.0
for bk in BK42:
    c=cell([x for x in closed if x['bk42']==bk]);tot42+=c['contrib'];fmt(f"FULL42 {bk}",c)
print(f"FULL42_SUM contrib={tot42:+.6f} residual={tot42-D:+.2e}")

print("\n== YEAR x TITLE BUCKET (0-based): n/mean/contrib; diff_vs_open_same_year in extra ==")
year_tot={}
for y in range(2021,2027):
    yo=vals(lambda x,y=y:x['year']==y and x['open']);yc=[x for x in closed if x['year']==y]
    print(f"YEARHEAD {y} closed_n={len(yc)} open_n={len(yo)} open_mean={yo.mean():+.4f} closed_mean={np.mean([x['fwd10'] for x in yc]):+.4f} "
          f"year_diff={np.mean([x['fwd10'] for x in yc])-yo.mean():+.4f}")
    s=0.0
    for bk in BK0:
        c=cell([x for x in yc if x['bk0']==bk]);s+=c['contrib']
        fmt(f"YEAR0 {y} {bk}",c,extra=(f"diff_vs_open_{y}={c['mean']-yo.mean():+.4f}" if c['n'] else ""))
    year_tot[y]=s
    print(f"YEAR0_SUM {y} contrib={s:+.6f} share_of_diff={s/D*100:+.1f}%")
print(f"YEAR0_GRAND_SUM contrib={sum(year_tot.values()):+.6f} residual={sum(year_tot.values())-D:+.2e}")

print("\n== YEAR x 2042 BUCKET (1-based, reconcile) ==")
for y in range(2021,2027):
    yo=vals(lambda x,y=y:x['year']==y and x['open']);yc=[x for x in closed if x['year']==y];s=0.0
    for bk in BK42:
        c=cell([x for x in yc if x['bk42']==bk]);s+=c['contrib']
        fmt(f"YEAR42 {y} {bk}",c,extra=(f"diff_vs_open_{y}={c['mean']-yo.mean():+.4f}" if c['n'] else ""))
    print(f"YEAR42_SUM {y} contrib={s:+.6f} share_of_diff={s/D*100:+.1f}%")

print("\n== SEGMENT x TITLE BUCKET ==")
for lab,lo,hi in (("2021-23",2021,2023),("2024-26",2024,2026),("ex2024",0,0),("2024only",2024,2024)):
    sel=[x for x in closed if (x['year']!=2024 if lab=="ex2024" else lo<=x['year']<=hi)]
    for bk in BK0:
        fmt(f"SEG0 {lab} {bk}",cell([x for x in sel if x['bk0']==bk]))

print("\n== DEEP SEGMENT age11+ (0-based =2042age12+) FOCUS ==")
deep=[x for x in closed if x['bk0']=="age11+"]
fmt("DEEP_ALL",cell(deep))
for y in range(2021,2027):
    fmt(f"DEEP_YEAR {y}",cell([x for x in deep if x['year']==y]))
fmt("DEEP_2024_exJan",cell([x for x in deep if x['year']==2024 and x['month']!="2024-01"]))
fmt("DEEP_2024_JanOnly",cell([x for x in deep if x['month']=="2024-01"]))
fmt("DEEP_ex2024",cell([x for x in deep if x['year']!=2024]))
fmt("DEEP_ex2024Jan_allYears",cell([x for x in deep if x['month']!="2024-01"]))
# deep spells: per spell segment contribution (days in sample), ranked
from collections import defaultdict
byspell=defaultdict(list)
for x in deep:byspell[x['spell']].append(x)
sp_rows=[]
for sp,xs in byspell.items():
    c=cell(xs);sp_rows.append((c['contrib'],sp,xs[0]['date'],xs[-1]['date'],c['n'],c['mean']))
sp_rows.sort()
print(f"DEEP_SPELLS n_spells={len(sp_rows)} total_deep_days={len(deep)}")
for contrib,sp,a,b,n,mean in sp_rows:
    print(f"DEEP_SPELL spell={sp} deep_segment={a}..{b} n={n} fwd10_mean={mean:+.4f} contrib={contrib:+.6f} share_of_diff={contrib/D*100:+.1f}%")
# year concentration of deep contrib (only negative-contrib years share etc, raw numbers)
deep_by_year={y:cell([x for x in deep if x['year']==y])['contrib'] for y in range(2021,2027)}
print("DEEP_CONTRIB_BY_YEAR "+" ".join(f"{y}={deep_by_year[y]:+.6f}" for y in deep_by_year))
neg_years=[y for y in deep_by_year if deep_by_year[y]<0]
print(f"DEEP_NEG_YEARS {neg_years} n_neg={len(neg_years)}/6 deep_total_contrib={cell(deep)['contrib']:+.6f} "
      f"(share-of-deep-total not printed: denominator near zero)")

print("\n== 2024-01 RECONCILE BOTH BUCKETINGS ==")
for bk in BK0:
    c=cell([x for x in jan_c if x['bk0']==bk])
    fmt(f"JAN0 {bk}",c,extra=(f"share_of_jan_contrib={c['contrib']/jan_contrib*100:+.1f}%" if c['n'] else ""))
for bk in BK42:
    c=cell([x for x in jan_c if x['bk42']==bk])
    fmt(f"JAN42 {bk}",c,extra=(f"share_of_jan_contrib={c['contrib']/jan_contrib*100:+.1f}%" if c['n'] else ""))
jan42deep=cell([x for x in jan_c if x['bk42']=="age11+"])
assert jan42deep['n']==9 and round(jan42deep['mean'],4)==-0.1121 and round(jan42deep['contrib'],6)==-0.001769
print("RECONCILE_2042_JAN_age11plus OK (n=9 mean=-0.1121 contrib=-0.001769)")

print("\n== CHECKS ==")
checks=[("reconcile_headline",len(rows)==1417 and NC==602 and round(D,6)==-0.006855),
 ("reconcile_jan_contrib",len(jan_c)==19 and round(jan_contrib,6)==-0.003161),
 ("reconcile_2042_jan_age11plus",jan42deep['n']==9 and round(jan42deep['contrib'],6)==-0.001769),
 ("full0_split_exact",abs(tot0-D)<1e-12),
 ("full42_split_exact",abs(tot42-D)<1e-12),
 ("year0_split_exact",abs(sum(year_tot.values())-D)<1e-12),
 ("closed_partition_bk0",sum(1 for x in closed if x['bk0'] in BK0)==NC),
 ("age_map_event_day",all((x['age0']==0)==(x['age2042']==1) for x in rows))]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; overlapping fwd10 windows recount same calendar days; "
      "contrib is accounting vs full-sample open mean; no new threshold, no pass claim; paper only.")
