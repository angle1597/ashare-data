#!/usr/bin/env python3
"""2072 spell156 fwd10 window-replacement decomposition, W45 vs W44.
Reuse 2067 frozen caliber verbatim (2032 gate / 2047 age0based / 2052 spell):
 mret=daily mean Rc over main&traded&~bad(|R|>0.25); lvl=cumprod(1+mret);
 gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10(s)=prod_{s+1..s+10}(1+mret)-1.
 Sample s 2021-01-04..2026-11-10 (1417d, closed602/open815).
Exact replacement identity for consecutive signal days s -> s+1:
 A=prod_{s+2..s+10}(1+mret)  (9 shared core days)
 fwd10(s+1)-fwd10(s) = A*mret[s+11] - A*mret[s+1]
                      = enter_contrib + leave_contrib   (exact, resid~1e-16)
Log form: dlog1p = log1p(mret[s+11]) - log1p(mret[s+1]) (exact).
Descriptive only, trials=0, no new threshold/scan, no pass claim.
Panels: cache_full5_v2.npz + bs_aligned_v2.npz as 2067 (task-named
daily_bs.parquet hashed in MANIFEST; parquet<->npz relation unverified)."""
import os,hashlib,time,datetime as dt
import numpy as np,pandas as pd
from scipy import stats
from collections import Counter
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/data/daily_bs.parquet"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2032 gate / 2047 age0based / 2052 spell / 2067 W44-W45, no new threshold/scan, descriptive only")
print("IDENTITY fwd10(s+1)-fwd10(s)=A*mret[s+11]-A*mret[s+1], A=prod_{s+2..s+10}(1+mret); enter=A*m_in, leave=-A*m_out")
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
    rows.append(dict(s=s,date=days[s],year=int(days[s][:4]),open=bool(above[s]),
        age0=int(age[s]-1),spell=int(spell[s]),fwd10=win(s,1,10)))
def vals(sel):return np.array([x['fwd10'] for x in rows if sel(x)],float)
vc,vo=vals(lambda x:not x['open']),vals(lambda x:x['open'])
D=vc.mean()-vo.mean();muO=vo.mean();NC=len(vc)
tt=stats.ttest_ind(vc,vo,equal_var=False)
print(f"SAMPLE signal_days={len(rows)} {rows[0]['date']}..{rows[-1]['date']} closed={NC} open={len(vo)}")
print(f"HEADLINE fwd10 closed_mean={vc.mean():+.4f} open_mean={muO:+.4f} diff={D:+.6f} naive_t_overlap={tt.statistic:+.3f}")
for lab,lo,hi in (("2021-23",2021,2023),("2024-26",2024,2026)):
    a=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and not x['open']);b=vals(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and x['open'])
    print(f"SEG {lab} closed_n={len(a)} open_n={len(b)} diff={a.mean()-b.mean():+.4f}")
for y in range(2021,2027):
    a=vals(lambda x,y=y:x['year']==y and not x['open']);b=vals(lambda x,y=y:x['year']==y and x['open'])
    print(f"YEAR_DIFF {y} closed_n={len(a)} open_n={len(b)} diff={a.mean()-b.mean():+.4f}")
wk={}
for x in rows:
    k=dt.date.fromisoformat(x['date']).isocalendar()[:2];wk.setdefault(k,[]).append(x['s'])
wret=np.array([np.prod(1+mret[v])-1 for v in wk.values()])
print(f"WEEKLY_EW n_weeks={len(wret)} mean={wret.mean():+.4f} med={np.median(wret):+.4f} t_vs0={stats.ttest_1samp(wret,0).statistic:+.3f} (descriptive)")

def cell(xs):
    v=np.array([x['fwd10'] for x in xs],float)
    return dict(n=len(v),mean=v.mean(),med=np.median(v),contrib=len(v)/NC*(v.mean()-muO))
closed=[x for x in rows if not x['open']]
deep=[x for x in closed if x['age0']>=11]
xs156=[x for x in deep if x['spell']==156];c156=cell(xs156)
def iso(x):return dt.date.fromisoformat(x['date']).isocalendar()[1]
w44=[x for x in xs156 if iso(x)==44];w45=[x for x in xs156 if iso(x)==45]
c44,c45=cell(w44),cell(w45)
print(f"\nANCHOR spell156 {xs156[0]['date']}..{xs156[-1]['date']} n={c156['n']} mean={c156['mean']:+.4f} contrib={c156['contrib']:+.6f}")
for tag,xs,c in (("W44",w44,c44),("W45",w45,c45)):
    print(f"ANCHOR {tag} {xs[0]['date']}..{xs[-1]['date']} n={c['n']} mean={c['mean']:+.4f} med={c['med']:+.4f} contrib={c['contrib']:+.6f} share_of_spell156={c['contrib']/c156['contrib']*100:+.1f}% fwd10={[round(x['fwd10'],4) for x in xs]}")

def transitions(tag,xs):
    """xs consecutive signal days; exact enter/leave split per step."""
    print(f"\n== {tag} TRANSITIONS (signal s->s+1; out=s+1 leaves, in=s+11 enters; 9/10 core days shared) ==")
    steps=[]
    for a,b in zip(xs,xs[1:]):
        s=a['s'];assert b['s']==s+1,(a,b)
        A=float(np.prod(1+mret[s+2:s+11]))
        leave=-A*mret[s+1];enter=A*mret[s+11];tot=enter+leave
        dlt=b['fwd10']-a['fwd10']
        steps.append(dict(a=a,b=b,A=A,leave=leave,enter=enter,tot=tot))
        print(f"STEP {tag} {a['date']}->{b['date']} fwd10 {a['fwd10']:+.4f}->{b['fwd10']:+.4f} delta={dlt:+.4f} | "
              f"out {days[s+1]} mret={mret[s+1]:+.4f} leave_contrib={leave:+.4f} | "
              f"in {days[s+11]} mret={mret[s+11]:+.4f} enter_contrib={enter:+.4f} | A_core9={A:.4f} resid={tot-dlt:.2e} | "
              f"log_delta={np.log1p(b['fwd10'])-np.log1p(a['fwd10']):+.4f} log_leave={-np.log1p(mret[s+1]):+.4f} log_enter={np.log1p(mret[s+11]):+.4f}")
    grad=xs[-1]['fwd10']-xs[0]['fwd10']
    L=sum(x['leave'] for x in steps);E=sum(x['enter'] for x in steps)
    Lp=sum(x['leave'] for x in steps if x['leave']>0);Ln=sum(x['leave'] for x in steps if x['leave']<0)
    Ep=sum(x['enter'] for x in steps if x['enter']>0);En=sum(x['enter'] for x in steps if x['enter']<0)
    print(f"GRADIENT {tag} first={xs[0]['fwd10']:+.4f} last={xs[-1]['fwd10']:+.4f} delta={grad:+.4f} steps={len(steps)} "
          f"leave_net={L:+.4f} share_of_delta={L/grad*100:+.1f}% enter_net={E:+.4f} share_of_delta={E/grad*100:+.1f}% "
          f"identity_resid={L+E-grad:.2e}")
    print(f"GROSS {tag} leave_pos={Lp:+.4f} leave_neg={Ln:+.4f} enter_pos={Ep:+.4f} enter_neg={En:+.4f} "
          f"gross_abs={abs(Lp)+abs(Ln)+abs(Ep)+abs(En):.4f} net_over_gross={abs(grad)/(abs(Lp)+abs(Ln)+abs(Ep)+abs(En))*100:.1f}%")
    # counterfactual accounting (descriptive): zero one side
    print(f"COUNTERFACT {tag} if_enter_mret_zero_gradient={L:+.4f} ({L/grad*100:+.1f}% of actual) "
          f"if_leave_retained_gradient={E:+.4f} ({E/grad*100:+.1f}% of actual) fixed_window_gradient=+0.0000 (same 10d for all signals)")
    # overlap structure
    sets=[set(range(x['s']+1,x['s']+11)) for x in xs]
    print(f"OVERLAP {tag} adjacent_shared=9/10 jaccard={9/11:.3f} first_last_shared={len(sets[0]&sets[-1])}/10 "
          f"distinct_outcome_days={len(set().union(*sets))} window_days={10*len(xs)} overlap_factor={10*len(xs)/len(set().union(*sets)):.2f}")
    return steps,grad,L,E
s44,g44,L44,E44=transitions("W44",w44)
s45,g45,L45,E45=transitions("W45",w45)
# bridge W44 last -> W45 first (consecutive trading days) and full 10-signal chain
sb,gB,LB,EB=transitions("BRIDGE_W44last_to_W45first",[w44[-1],w45[0]])
sAll,gAll,LAll,EAll=transitions("W44W45_CHAIN10",w44+w45)

# calendar-day log contributions to each week's mean log1p(fwd10): weight=count/5
def cal(tag,xs):
    cnt=Counter()
    for x in xs:cnt.update(range(x['s']+1,x['s']+11))
    ml=np.mean([np.log1p(x['fwd10']) for x in xs])
    print(f"\n== {tag} CALENDAR LOG CONTRIB to mean_log1p_fwd10={ml:+.4f} (weight=windows_containing/5) ==")
    pos=neg=0.0
    for t in sorted(cnt):
        c=cnt[t]/5*np.log1p(mret[t]);pos+=max(c,0);neg+=min(c,0)
        print(f"CAL {tag} {days[t]} in_windows={cnt[t]}/5 mret={mret[t]:+.4f} contrib_meanlog={c:+.4f}")
    print(f"CAL_SUM {tag} pos={pos:+.4f} neg={neg:+.4f} net={pos+neg:+.4f} resid={pos+neg-ml:.2e}")
    return cnt,ml
cnt44,ml44=cal("W44",w44);cnt45,ml45=cal("W45",w45)
print(f"\nMEAN_DIFF W45-W44 fwd10_mean={c45['mean']-c44['mean']:+.4f} meanlog_diff={ml45-ml44:+.4f}")
alld=sorted(set(cnt44)|set(cnt45))
for t in alld:
    dlt=(cnt45.get(t,0)-cnt44.get(t,0))/5*np.log1p(mret[t])
    print(f"CALDIFF {days[t]} mret={mret[t]:+.4f} w44={cnt44.get(t,0)}/5 w45={cnt45.get(t,0)}/5 contrib_to_meanlog_diff={dlt:+.4f}")

print("\n== CHECKS ==")
checks=[("reconcile_headline",len(rows)==1417 and NC==602 and len(vo)==815 and round(D,6)==-0.006855),
 ("anchor_spell156",c156['n']==16 and round(c156['mean'],4)==-0.0249 and round(c156['contrib'],6)==-0.000827),
 ("anchor_W45",c45['n']==5 and round(c45['mean'],4)==-0.0499 and round(c45['contrib'],6)==-0.000466),
 ("anchor_W44",c44['n']==5 and round(c44['mean'],4)==0.0164 and round(c44['contrib'],6)==0.000085),
 ("identity_W45",abs(L45+E45-g45)<1e-12 and round(g45,4)==-0.1011),
 ("identity_W44",abs(L44+E44-g44)<1e-12),
 ("identity_chain",abs(LAll+EAll-gAll)<1e-12),
 ("consecutive_W44W45",all((w44+w45)[i+1]['s']==(w44+w45)[i]['s']+1 for i in range(9))),
 ("W45_all5_neg_strictly_decreasing",all(x['fwd10']<0 for x in w45) and all(w45[i]['fwd10']>w45[i+1]['fwd10'] for i in range(4)))]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE gradient across consecutive signal days is 100% window replacement by identity (9/10 days shared); "
      "enter/leave split shows which side drives it. Overlapping windows are not independent evidence. "
      "EW index-level gross, no costs/trades; no new threshold, no pass claim; paper only.")
