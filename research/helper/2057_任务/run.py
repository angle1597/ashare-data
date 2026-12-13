#!/usr/bin/env python3
"""2057 spell152 June negative weekly decomposition.
2026-06 deep segment (spell152, age11+ 0-based) n=18 contrib approx -0.001032:
weekly fwd10 + EW path, single-week vs whole-month judgement, descriptive only,
no new threshold.
Frozen 2032 gate / 2047 age / 2052 spell口径 reused verbatim:
 age0based=age2042-1; age11+ = age0>=11 = 2042 age>=12.
 Gate: lvl=cumprod(1+mret), mret=daily mean Rc over main&traded&~bad(|R|>0.25),
 gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10=prod_{s+1..s+10}(1+mret)-1.
 Sample s 2021-01-04..2026-11-10 (1417d, closed602/open815, as 2047/2052).
 Contrib cell=(n_cell/602)*(mean_cell-mu_open_all).
 Week = ISO calendar week (Mon-Sun) of signal date, as 2052 weekly grouping;
 month-boundary weeks are partial (only June deep signal days counted).
 EW path: lvl normalised to close of day before first June deep signal (=1).
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,time,datetime as dt
import numpy as np,pandas as pd
from scipy import stats
from collections import defaultdict
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2032 gate / 2047 age0based / 2052 spell, no new threshold/scan, descriptive only")
print("AGE_MAP age0based=age2042-1; age11+_0based=age2042>=12 (2047口径)")
print("WEEK_DEF ISO calendar week of signal date; partial at month boundary; fwd10 window extends past signal week/month")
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
        open=bool(above[s]),age2042=int(age[s]),age0=int(age[s]-1),spell=int(spell[s]),
        fwd10=win(s,1,10)))
def vals(sel):return np.array([x['fwd10'] for x in rows if sel(x)],float)
vc,vo=vals(lambda x:not x['open']),vals(lambda x:x['open'])
D=vc.mean()-vo.mean();muO=vo.mean();NC=len(vc)
tt=stats.ttest_ind(vc,vo,equal_var=False)
print(f"SAMPLE signal_days={len(rows)} {rows[0]['date']}..{rows[-1]['date']} closed={NC} open={len(vo)}")
print(f"HEADLINE fwd10 closed_mean={vc.mean():+.4f} open_mean={muO:+.4f} diff={D:+.6f} naive_t_overlap={tt.statistic:+.3f}")
for lab,lo,hi in (("2021-23",2021,2023),("2024-26",2024,2026)):
    a=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and not x['open']);b=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and x['open'])
    print(f"SEG {lab} closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} open_mean={b.mean():+.4f} diff={a.mean()-b.mean():+.4f}")
for y in range(2021,2027):
    a=vals(lambda x,y=y:x['year']==y and not x['open']);b=vals(lambda x,y=y:x['year']==y and x['open'])
    print(f"YEAR_DIFF {y} closed_n={len(a)} open_n={len(b)} diff={a.mean()-b.mean():+.4f}")
wk={}
for x in rows:
    k=dt.date.fromisoformat(x['date']).isocalendar()[:2];wk.setdefault(k,[]).append(x['s'])
wret=np.array([np.prod(1+mret[v])-1 for v in wk.values()])
print(f"WEEKLY_EW n_weeks={len(wret)} mean={wret.mean():+.4f} med={np.median(wret):+.4f} t_vs0={stats.ttest_1samp(wret,0).statistic:+.3f} (descriptive)")

def cell(sel_rows):
    v=np.array([x['fwd10'] for x in sel_rows],float)
    if len(v)==0:return dict(n=0,mean=np.nan,med=np.nan,contrib=0.0,spells=0,pos=np.nan,mn=np.nan,mx=np.nan)
    return dict(n=len(v),mean=v.mean(),med=np.median(v),mn=v.min(),mx=v.max(),
                contrib=len(v)/NC*(v.mean()-muO),
                spells=len(set(x['spell'] for x in sel_rows)),pos=np.mean(v>0))
def fmt(tag,c,extra=""):
    print(f"{tag} n={c['n']} spells={c['spells']} fwd10_mean={c['mean']:+.4f} med={c['med']:+.4f} "
          f"min={c['mn']:+.4f} max={c['mx']:+.4f} pos={c['pos']:.3f} diff_vs_open_all={c['mean']-muO:+.4f} "
          f"contrib={c['contrib']:+.6f} share_of_diff={c['contrib']/D*100:+.1f}% {extra}")

closed=[x for x in rows if not x['open']]
deep=[x for x in closed if x['age0']>=11]
deep26=[x for x in deep if x['year']==2026]
c26=cell(deep26)
print("\n== RECONCILE 2052 ==")
fmt("DEEP2026_TOTAL",c26)
sp152=[x for x in deep if x['spell']==152]
c152=cell(sp152)
fmt(f"SPELL152_DEEP {sp152[0]['date']}..{sp152[-1]['date']} age0={sp152[0]['age0']}..{sp152[-1]['age0']}",c152,
    extra=f"share_of_deep2026={c152['contrib']/c26['contrib']*100:+.1f}%")
jun=[x for x in sp152 if x['month']=="2026-06"]
jul=[x for x in sp152 if x['month']=="2026-07"]
cj,cjul=cell(jun),cell(jul)
fmt(f"SPELL152_JUNE {jun[0]['date']}..{jun[-1]['date']} age0={jun[0]['age0']}..{jun[-1]['age0']}",cj,
    extra=f"share_of_spell152={cj['contrib']/c152['contrib']*100:+.1f}% share_of_deep2026={cj['contrib']/c26['contrib']*100:+.1f}%")
fmt(f"SPELL152_JULY {jul[0]['date']}..{jul[-1]['date']}",cjul,
    extra=f"share_of_spell152={cjul['contrib']/c152['contrib']*100:+.1f}%")
print("NOTE TODO wrote June contrib -0.001032; script reproduction below is authoritative")

print("\n== JUNE DEEP DAILY (signal day, EW path) ==")
base_s=jun[0]['s']-1
print(f"EW_BASE date={days[base_s]} lvl_norm=1.0000 (day before first June deep signal)")
for x in jun:
    s=x['s']
    print(f"DAY {x['date']} dow={dt.date.fromisoformat(x['date']).strftime('%a')} iso_week={dt.date.fromisoformat(x['date']).isocalendar()[1]} "
          f"age0={x['age0']} mret={mret[s]:+.4f} lvl_norm={lvl[s]/lvl[base_s]:.4f} gap_vs_ma20={lvl[s]/ma20[s]-1:+.4f} fwd10={x['fwd10']:+.4f} "
          f"fwd10_end={days[s+10]}")
# EW path through end of last June signal's fwd10 window
end_s=jun[-1]['s']+10
print(f"EW_PATH_SPAN {days[base_s]}..{days[end_s]} lvl_norm_end={lvl[end_s]/lvl[base_s]:.4f} cum_ret={lvl[end_s]/lvl[base_s]-1:+.4f} "
      f"min_lvl_norm={lvl[base_s:end_s+1].min()/lvl[base_s]:.4f} min_date={days[base_s+int(np.argmin(lvl[base_s:end_s+1]))]} "
      f"max_lvl_norm={lvl[base_s:end_s+1].max()/lvl[base_s]:.4f} max_date={days[base_s+int(np.argmax(lvl[base_s:end_s+1]))]}")
print(f"EW_JUNE_SIGNAL_SPAN {jun[0]['date']}..{jun[-1]['date']} cum_ret_from_base_to_last_signal={lvl[jun[-1]['s']]/lvl[base_s]-1:+.4f} "
      f"cum_ret_signal_days_only={np.prod([1+mret[x['s']] for x in jun])-1:+.4f}")

print("\n== JUNE DEEP BY ISO WEEK ==")
bywk=defaultdict(list)
for x in jun:bywk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x)
wk_rows=[]
for k in sorted(bywk):
    xs=bywk[k];c=cell(xs);wk_rows.append((k,xs,c))
    ew_week=np.prod([1+mret[x['s']] for x in xs])-1
    fmt(f"WEEK iso={k[0]}-W{k[1]:02d} {xs[0]['date']}..{xs[-1]['date']} age0={xs[0]['age0']}..{xs[-1]['age0']}",c,
        extra=f"share_of_june={c['contrib']/cj['contrib']*100:+.1f}% share_of_spell152={c['contrib']/c152['contrib']*100:+.1f}% "
              f"share_of_deep2026={c['contrib']/c26['contrib']*100:+.1f}% ew_ret_signal_days={ew_week:+.4f} "
              f"lvl_norm_first={lvl[xs[0]['s']]/lvl[base_s]:.4f} lvl_norm_last={lvl[xs[-1]['s']]/lvl[base_s]:.4f} "
              f"lvl_norm_min={min(lvl[x['s']] for x in xs)/lvl[base_s]:.4f} lvl_norm_max={max(lvl[x['s']] for x in xs)/lvl[base_s]:.4f} "
              f"fwd10_end_range={days[xs[0]['s']+10]}..{days[xs[-1]['s']+10]}")
wk_n=sum(c['n'] for _,_,c in wk_rows);wk_sum=sum(c['contrib'] for _,_,c in wk_rows)
print(f"WEEK_SUM n_weeks={len(wk_rows)} n={wk_n} contrib={wk_sum:+.6f} residual_vs_june={wk_sum-cj['contrib']:+.2e}")
neg=[(k,c) for k,_,c in wk_rows if c['contrib']<0];pos=[(k,c) for k,_,c in wk_rows if c['contrib']>0]
print(f"WEEK_SIGNS n_neg_weeks={len(neg)}/{len(wk_rows)} neg_contrib_sum={sum(c['contrib'] for _,c in neg):+.6f} "
      f"pos_contrib_sum={sum(c['contrib'] for _,c in pos):+.6f} "
      f"max_single_week_share_of_june_abs={max(abs(c['contrib']) for _,_,c in wk_rows)/abs(cj['contrib'])*100:.1f}% "
      f"top2_neg_share_of_june={sum(sorted([c['contrib'] for _,_,c in wk_rows])[:2])/cj['contrib']*100:+.1f}%")
# leave-one-week-out (descriptive concentration, not a rule)
for k,xs,c in wk_rows:
    rest=[x for x in jun if x not in xs];cr=cell(rest)
    print(f"LEAVE_ONE_WEEK_OUT drop_iso={k[0]}-W{k[1]:02d} rest_n={cr['n']} rest_mean={cr['mean']:+.4f} rest_contrib={cr['contrib']:+.6f} "
          f"rest_share_of_june_contrib={cr['contrib']/cj['contrib']*100:+.1f}%")
# chronological halves of the 18 signal days (descriptive split, no threshold)
h=len(jun)//2
for lab,xs in (("FIRST9",jun[:h]),("LAST9",jun[h:])):
    c=cell(xs)
    fmt(f"HALF_{lab} {xs[0]['date']}..{xs[-1]['date']}",c,extra=f"share_of_june={c['contrib']/cj['contrib']*100:+.1f}%")
# day-level concentration
worst=min(jun,key=lambda x:x['fwd10']);best=max(jun,key=lambda x:x['fwd10'])
print(f"DAY_EXTREMES worst {worst['date']} fwd10={worst['fwd10']:+.4f} best {best['date']} fwd10={best['fwd10']:+.4f} "
      f"n_neg_days={sum(1 for x in jun if x['fwd10']<0)}/{len(jun)} n_pos_days={sum(1 for x in jun if x['fwd10']>0)}/{len(jun)}")
# forward-window overlap note: distinct calendar days covered by fwd10 windows
covered=set()
for x in jun:covered.update(range(x['s']+1,x['s']+11))
print(f"FWD10_COVERAGE distinct_calendar_trading_days={len(covered)} {days[min(covered)]}..{days[max(covered)]} "
      f"sum_window_days={10*len(jun)} overlap_factor={10*len(jun)/len(covered):.2f}")

print("\n== CHECKS ==")
checks=[("reconcile_headline",len(rows)==1417 and NC==602 and len(vo)==815 and round(D,6)==-0.006855),
 ("reconcile_deep2026",c26['n']==62 and c26['spells']==3 and round(c26['contrib'],6)==-0.001559),
 ("reconcile_spell152",c152['n']==40 and round(c152['mean'],4)==-0.0094 and round(c152['contrib'],6)==-0.001033),
 ("reconcile_june",cj['n']==18 and round(cj['mean'],4)==-0.0283 and round(cj['contrib'],6)==-0.001032),
 ("reconcile_july",cjul['n']==22 and round(cjul['contrib'],6)==-0.000001),
 ("june_plus_july_eq_spell152",abs(cj['contrib']+cjul['contrib']-c152['contrib'])<1e-12 and cj['n']+cjul['n']==c152['n']),
 ("week_partition_n",wk_n==18),
 ("week_contrib_exact",abs(wk_sum-cj['contrib'])<1e-12),
 ("june_all_spell152_deep_closed",all(x['spell']==152 and x['age0']>=11 and not x['open'] and x['month']=="2026-06" for x in jun))]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; overlapping fwd10 windows recount same calendar days; "
      "contrib accounting vs full-sample open mean; week=ISO week of signal date (partial at month boundary); "
      "fwd10 outcomes realise after signal week, late-June windows extend into July; no new threshold, no pass claim; paper only.")
