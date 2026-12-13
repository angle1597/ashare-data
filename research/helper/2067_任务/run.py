#!/usr/bin/env python3
"""2067 spell156 W45 daily decomposition vs W44 hedge days.
W45 contrib approx -0.000466 = 56.3% of spell156 -0.000827 (2062); daily fwd10/contrib,
descriptive only, no new threshold. Same caliber as 2062/2057/2052.
Frozen 2032 gate / 2047 age / 2052 spell caliber reused verbatim:
 age0based=age2042-1; age11+ = age0>=11 = 2042 age>=12.
 Gate: lvl=cumprod(1+mret), mret=daily mean Rc over main&traded&~bad(|R|>0.25),
 gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10=prod_{s+1..s+10}(1+mret)-1.
 Sample s 2021-01-04..2026-11-10 (1417d, closed602/open815).
 Contrib cell=(n_cell/602)*(mean_cell-mu_open_all).
 Week = ISO calendar week of signal date, as 2057; boundary weeks partial.
 EW path: lvl normalised to close of day before first deep signal (=1).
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
print("\n== RECONCILE 2052/2057 ANCHORS ==")
fmt("DEEP2026_TOTAL",c26)
segs={}
for sp in (146,152,156):
    xs=[x for x in deep if x['spell']==sp];segs[sp]=xs
    fmt(f"SPELL{sp}_DEEP {xs[0]['date']}..{xs[-1]['date']} age0={xs[0]['age0']}..{xs[-1]['age0']}",cell(xs),
        extra=f"share_of_deep2026={cell(xs)['contrib']/c26['contrib']*100:+.1f}%")
jun152=[x for x in segs[152] if x['month']=="2026-06"]
fmt(f"SPELL152_JUNE_REF {jun152[0]['date']}..{jun152[-1]['date']}",cell(jun152),
    extra=f"share_of_spell152={cell(jun152)['contrib']/cell(segs[152])['contrib']*100:+.1f}%")


# ---- 2067 focus: spell156 W45 daily vs W44 hedge days ----
xs156=segs[156]; c156=cell(xs156)
def iso(x): return dt.date.fromisoformat(x['date']).isocalendar()[1]
w44=[x for x in xs156 if iso(x)==44]; w45=[x for x in xs156 if iso(x)==45]
c44,c45=cell(w44),cell(w45)
base_s=xs156[0]['s']-1
print(f"\n== SPELL156 WEEKS RECONCILE (2062 anchors) ==")
for tag,xs in (("W43",[x for x in xs156 if iso(x)==43]),("W44",w44),("W45",w45),("W46",[x for x in xs156 if iso(x)==46])):
    c=cell(xs); fmt(f"WEEK {tag} {xs[0]['date']}..{xs[-1]['date']}",c,
        extra=f"share_of_spell156={c['contrib']/c156['contrib']*100:+.1f}% neg_days={sum(1 for x in xs if x['fwd10']<0)}/{len(xs)}")

def daily(tag,xs):
    c=cell(xs); contribs=[(x['fwd10']-muO)/NC for x in xs]
    print(f"\n== {tag} DAILY DECOMPOSITION contrib_day=(fwd10-mu_open)/602 ==")
    cum=0.0
    for i,(x,cd) in enumerate(zip(xs,contribs)):
        cum+=cd; s=x['s']
        rest=[y for y in xs if y is not x]; cr=cell(rest)
        print(f"DAY {tag} {x['date']} dow={dt.date.fromisoformat(x['date']).strftime('%a')} age0={x['age0']} "
              f"mret_signal={mret[s]:+.4f} lvl_norm={lvl[s]/lvl[base_s]:.4f} gap_vs_ma20={lvl[s]/ma20[s]-1:+.4f} "
              f"fwd10={x['fwd10']:+.4f} fwd10_window={days[s+1]}..{days[s+10]} "
              f"contrib_day={cd:+.6f} share_of_week={cd/c['contrib']*100:+.1f}% share_of_spell156={cd/c156['contrib']*100:+.1f}% "
              f"share_of_total_diff={cd/D*100:+.1f}% cum_share_of_week_chron={cum/c['contrib']*100:+.1f}% "
              f"leave_day_out_rest_mean={cr['mean']:+.4f} rest_contrib={cr['contrib']:+.6f} rest_share_of_week={cr['contrib']/c['contrib']*100:+.1f}%")
    # concentration in week's own sign direction + absolute
    srt=sorted(contribs,reverse=(c['contrib']>0))
    for k in (1,2,3):
        print(f"CONC {tag} top{k}_same_sign_contrib={sum(srt[:k]):+.6f} share_of_week={sum(srt[:k])/c['contrib']*100:+.1f}% share_of_spell156={sum(srt[:k])/c156['contrib']*100:+.1f}%")
    ash=[abs(v)/sum(abs(v) for v in contribs) for v in contribs]
    hhi=sum(v*v for v in ash)
    print(f"CONC {tag} abs_contrib_shares_sorted_desc={[round(v,4) for v in sorted(ash,reverse=True)]} HHI_abs={hhi:.4f} eff_n_abs={1/hhi:.2f} (equal5_HHI=0.2000)")
    print(f"SHAPE {tag} n_neg={sum(1 for x in xs if x['fwd10']<0)}/{len(xs)} n_pos={sum(1 for x in xs if x['fwd10']>0)}/{len(xs)} "
          f"fwd10_strictly_decreasing={all(xs[i]['fwd10']>xs[i+1]['fwd10'] for i in range(len(xs)-1))} "
          f"fwd10_strictly_increasing={all(xs[i]['fwd10']<xs[i+1]['fwd10'] for i in range(len(xs)-1))} "
          f"first_fwd10={xs[0]['fwd10']:+.4f} last_fwd10={xs[-1]['fwd10']:+.4f} range={max(x['fwd10'] for x in xs)-min(x['fwd10'] for x in xs):.4f} "
          f"mean={c['mean']:+.4f} med={c['med']:+.4f} contrib={c['contrib']:+.6f}")
    covered=set()
    for x in xs: covered.update(range(x['s']+1,x['s']+11))
    print(f"COVERAGE {tag} distinct_outcome_days={len(covered)} {days[min(covered)]}..{days[max(covered)]} sum_window_days={10*len(xs)} overlap_factor={10*len(xs)/len(covered):.2f}")
    return contribs,covered
cd44,cov44=daily("W44",w44)
cd45,cov45=daily("W45",w45)

print("\n== PAIRED WEEKDAY W45 minus W44 (descriptive pairing Mon-Fri) ==")
for a,b in zip(w44,w45):
    print(f"PAIR dow={dt.date.fromisoformat(b['date']).strftime('%a')} W44 {a['date']} fwd10={a['fwd10']:+.4f} contrib={(a['fwd10']-muO)/NC:+.6f} | "
          f"W45 {b['date']} fwd10={b['fwd10']:+.4f} contrib={(b['fwd10']-muO)/NC:+.6f} | fwd10_diff={b['fwd10']-a['fwd10']:+.4f} contrib_diff={(b['fwd10']-a['fwd10'])/NC:+.6f}")
print(f"PAIR_SUM contrib_W44={c44['contrib']:+.6f} contrib_W45={c45['contrib']:+.6f} sum={c44['contrib']+c45['contrib']:+.6f} "
      f"W44_offsets_W45_pct={-c44['contrib']/c45['contrib']*100:.1f}% mean_fwd10_diff={c45['mean']-c44['mean']:+.4f}")

print("\n== OUTCOME CALENDAR: how many W44/W45 fwd10 windows include each day ==")
lo=min(min(cov44),min(cov45)); hi=max(max(cov44),max(cov45))
for s in range(lo,hi+1):
    n44=sum(1 for x in w44 if x['s']<s<=x['s']+10); n45=sum(1 for x in w45 if x['s']<s<=x['s']+10)
    print(f"OUTDAY {days[s]} dow={dt.date.fromisoformat(days[s]).strftime('%a')} mret={mret[s]:+.4f} lvl_norm_vs_2026-10-16={lvl[s]/lvl[base_s]:.4f} in_W44_windows={n44}/5 in_W45_windows={n45}/5")
print(f"OUTCOME_OVERLAP W44_days={len(cov44)} W45_days={len(cov45)} intersection={len(cov44&cov45)} union={len(cov44|cov45)}")

print("\n== CHECKS ==")
checks=[("reconcile_headline",len(rows)==1417 and NC==602 and len(vo)==815 and round(D,6)==-0.006855),
 ("anchor_spell156",c156['n']==16 and round(c156['mean'],4)==-0.0249 and round(c156['contrib'],6)==-0.000827),
 ("anchor_W45",c45['n']==5 and round(c45['mean'],4)==-0.0499 and round(c45['contrib'],6)==-0.000466 and round(c45['contrib']/c156['contrib']*100,1)==56.3),
 ("anchor_W44",c44['n']==5 and round(c44['mean'],4)==0.0164 and round(c44['contrib'],6)==0.000085),
 ("daily_sum_W45",abs(sum(cd45)-c45['contrib'])<1e-12),
 ("daily_sum_W44",abs(sum(cd44)-c44['contrib'])<1e-12),
 ("weeks_partition_spell156",sum(cell([x for x in xs156 if iso(x)==w])['n'] for w in (43,44,45,46))==16 and abs(sum(cell([x for x in xs156 if iso(x)==w])['contrib'] for w in (43,44,45,46))-c156['contrib'])<1e-12),
 ("W45_all5_neg_strictly_decreasing",all(x['fwd10']<0 for x in w45) and all(w45[i]['fwd10']>w45[i+1]['fwd10'] for i in range(4))),
 ("W44_4pos1neg",sum(1 for x in w44 if x['fwd10']>0)==4 and sum(1 for x in w44 if x['fwd10']<0)==1),
 ("segs_deep_closed",all(x['age0']>=11 and not x['open'] for x in w44+w45))]
for n,ok in checks: print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; overlapping fwd10 windows recount same calendar days, daily shares are accounting not independent evidence; "
      "contrib vs full-sample open mean; week=ISO week of signal date; no new threshold, no pass claim; paper only.")
