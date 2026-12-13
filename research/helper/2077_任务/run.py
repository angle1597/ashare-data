#!/usr/bin/env python3
"""2077 spell156 W45 gradient: entering down-days composition vs exiting days.
Descriptive only, no new threshold/scan/pass claim. Caliber verbatim 2062/2067:
 mret=daily mean Rc over main&traded&~bad(|R|>0.25); lvl=cumprod(1+mret);
 gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10=prod_{s+1..s+10}(1+mret)-1;
 age0based=age2042-1; spell156 deep age0>=11; week=ISO week of signal date.
Step identity (2072): s->s+1 drops day s+1 (exit), adds day s+11 (enter):
 1+f'=(1+f)*(1+m_enter)/(1+m_exit)
 Delta=f'-f=(1+f)*(m_enter-m_exit)/(1+m_exit)
 enter_part=(1+f)*m_enter/(1+m_exit); exit_part=-(1+f)*m_exit/(1+m_exit)
 enter_part+exit_part=Delta exactly (to float). Raw m_enter sum != enter_part sum.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os,hashlib,time,datetime as dt
import numpy as np,pandas as pd
from scipy import stats
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2032 gate / 2047 age0based / 2052 spell, no new threshold/scan, descriptive only")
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
def win(s):return np.prod(1+mret[s+1:s+11])-1
rows=[]
for s in range(di["2021-01-04"],di["2026-11-30"]+1):
    if s+20>=T or s-19<0:continue
    rows.append(dict(s=s,date=days[s],year=int(days[s][:4]),open=bool(above[s]),
        age0=int(age[s]-1),spell=int(spell[s]),fwd10=win(s)))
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

def cell(xs):
    v=np.array([x['fwd10'] for x in xs],float)
    return dict(n=len(v),mean=v.mean(),med=np.median(v),contrib=len(v)/NC*(v.mean()-muO))
def iso(x):return dt.date.fromisoformat(x['date']).isocalendar()[1]
xs156=[x for x in rows if not x['open'] and x['age0']>=11 and x['spell']==156]
c156=cell(xs156);w44=[x for x in xs156 if iso(x)==44];w45=[x for x in xs156 if iso(x)==45]
c44,c45=cell(w44),cell(w45)
print(f"\nSPELL156 n={c156['n']} {xs156[0]['date']}..{xs156[-1]['date']} fwd10_mean={c156['mean']:+.4f} contrib={c156['contrib']:+.6f} share_of_diff={c156['contrib']/D*100:+.1f}%")
for tag,xs,c in (("W44",w44,c44),("W45",w45,c45)):
    print(f"WEEK {tag} n={c['n']} {xs[0]['date']}..{xs[-1]['date']} fwd10_mean={c['mean']:+.4f} contrib={c['contrib']:+.6f} share_of_spell156={c['contrib']/c156['contrib']*100:+.1f}% neg={sum(1 for x in xs if x['fwd10']<0)}/{c['n']}")
    for x in xs:
        print(f"  SIG {tag} {x['date']} age0={x['age0']} fwd10={x['fwd10']:+.4f} window={days[x['s']+1]}..{days[x['s']+10]} contrib_day={(x['fwd10']-muO)/NC:+.6f}")

def decompose(tag,xs):
    """4 sliding steps first->last signal day; returns dict of sums."""
    print(f"\n== {tag} SLIDING-WINDOW DECOMPOSITION first_fwd10={xs[0]['fwd10']:+.4f} last_fwd10={xs[-1]['fwd10']:+.4f} Delta={xs[-1]['fwd10']-xs[0]['fwd10']:+.4f} ==")
    steps=[]; Delta_all=xs[-1]['fwd10']-xs[0]['fwd10']
    for a,b in zip(xs,xs[1:]):
        assert b['s']==a['s']+1
        s=a['s']; ex, en = s+1, s+11  # exit day index, enter day index
        me, mn = mret[ex], mret[en]; f=a['fwd10']
        ep=(1+f)*mn/(1+me); xp=-(1+f)*me/(1+me); dl=b['fwd10']-a['fwd10']
        steps.append(dict(a=a,b=b,ex=ex,en=en,me=me,mn=mn,ep=ep,xp=xp,dl=dl))
        print(f"STEP {tag} {a['date']}->{b['date']} fwd10 {f:+.4f}->{b['fwd10']:+.4f} Delta_step={dl:+.4f} | "
              f"EXIT {days[ex]} mret={me:+.4f} exit_part={xp:+.4f} | ENTER {days[en]} mret={mn:+.4f} enter_part={ep:+.4f} | "
              f"enter_share_of_step={ep/dl*100:+.1f}% exit_share_of_step={xp/dl*100:+.1f}% enter_share_of_Delta={ep/Delta_all*100:+.1f}% exit_share_of_Delta={xp/Delta_all*100:+.1f}% resid={ep+xp-dl:+.2e}")
    Delta=xs[-1]['fwd10']-xs[0]['fwd10']
    ep_sum=sum(x['ep'] for x in steps); xp_sum=sum(x['xp'] for x in steps)
    mn_sum=sum(x['mn'] for x in steps); me_sum=sum(x['me'] for x in steps)
    print(f"SUM {tag} Delta={Delta:+.4f} enter_part_sum={ep_sum:+.4f} ({ep_sum/Delta*100:+.1f}% of Delta) "
          f"exit_part_sum={xp_sum:+.4f} ({xp_sum/Delta*100:+.1f}% of Delta) resid={ep_sum+xp_sum-Delta:+.2e}")
    print(f"RAW {tag} enter_mret_sum={mn_sum:+.4f} enter_mret_prod={np.prod([1+x['mn'] for x in steps])-1:+.4f} "
          f"exit_mret_sum={me_sum:+.4f} exit_mret_prod={np.prod([1+x['me'] for x in steps])-1:+.4f} "
          f"enter_signs_neg={sum(1 for x in steps if x['mn']<0)}/{len(steps)} exit_signs_neg={sum(1 for x in steps if x['me']<0)}/{len(steps)} "
          f"exit_signs_pos={sum(1 for x in steps if x['me']>0)}/{len(steps)}")
    # concentration of enter_part in its own sign direction (abs shares)
    for kind,key,tot in (("ENTER",'ep',ep_sum),("EXIT",'xp',xp_sum)):
        parts=[x[key] for x in steps]
        srt=sorted(parts,key=abs,reverse=True)
        ash=[abs(v)/sum(abs(v) for v in parts) for v in parts];hhi=sum(v*v for v in ash)
        print(f"CONC {tag} {kind} parts={[f'{v:+.4f}' for v in parts]} abs_shares_sorted_desc={[round(v,4) for v in sorted(ash,reverse=True)]} "
              f"HHI_abs={hhi:.4f} eff_n_abs={1/hhi:.2f} (equal4_HHI=0.2500) "
              f"max1_part={srt[0]:+.4f} max1_share_of_{kind.lower()}_sum={srt[0]/tot*100:+.1f}% max1_share_of_Delta={srt[0]/Delta*100:+.1f}% "
              f"top2_sum={sum(srt[:2]):+.4f} top2_share_of_{kind.lower()}_sum={sum(srt[:2])/tot*100:+.1f}% top2_share_of_Delta={sum(srt[:2])/Delta*100:+.1f}% "
              f"top3_share_of_{kind.lower()}_sum={sum(srt[:3])/tot*100:+.1f}%")
        # chronological cumulative share of enter sum
        cum=0.0
        for x in steps:
            cum+=x[key]
            print(f"  CUM {tag} {kind} through_{days[x['en'] if kind=='ENTER' else x['ex']]} cum_part={cum:+.4f} cum_share_of_{kind.lower()}_sum={cum/tot*100:+.1f}% cum_share_of_Delta={cum/Delta*100:+.1f}%")
    # leave-one-enter-day-out (accounting: remaining enter_part)
    for x in steps:
        rest=ep_sum-x['ep']
        print(f"  LEAVE_ENTER_OUT {tag} drop_{days[x['en']]} enter_part={x['ep']:+.4f} rest_enter_part={rest:+.4f} rest_share_of_enter_sum={rest/ep_sum*100:+.1f}%")
    for kind,key in (("ENTER_RAW",'mn'),("EXIT_RAW",'me')):
        v=[x[key] for x in steps];srt=sorted(v,key=abs,reverse=True)
        print(f"RAW_CONC {tag} {kind} sum={sum(v):+.4f} max1={srt[0]:+.4f} max1_abs_share={abs(srt[0])/sum(abs(t) for t in v)*100:.1f}% "
              f"top2_abs_share={sum(abs(t) for t in srt[:2])/sum(abs(t) for t in v)*100:.1f}% signs={[ '+' if t>0 else '-' for t in v]}")
    reb=[x for x in steps if x['me']>0];dn=[x for x in steps if x['me']<0]
    print(f"EXIT_SPLIT {tag} rebound_exit_days={[days[x['ex']] for x in reb]} exit_part_sum={sum(x['xp'] for x in reb):+.4f} "
          f"({sum(x['xp'] for x in reb)/Delta*100:+.1f}% of Delta) | down_exit_days={[days[x['ex']] for x in dn]} "
          f"exit_part_sum={sum(x['xp'] for x in dn):+.4f} ({sum(x['xp'] for x in dn)/Delta*100:+.1f}% of Delta)")
    covered=set()
    for x in xs:covered.update(range(x['s']+1,x['s']+11))
    print(f"COVERAGE {tag} distinct_outcome_days={len(covered)} sum_window_days={10*len(xs)} overlap_factor={10*len(xs)/len(covered):.2f} "
          f"common_core_days={len(set.intersection(*[set(range(x['s']+1,x['s']+11)) for x in xs]))} "
          f"core={days[min(set.intersection(*[set(range(x['s']+1,x['s']+11)) for x in xs]))]}..{days[max(set.intersection(*[set(range(x['s']+1,x['s']+11)) for x in xs]))]}")
    return dict(steps=steps,Delta=Delta,ep=ep_sum,xp=xp_sum,mn=mn_sum,me=me_sum)

r45=decompose("W45",w45)
r44=decompose("W44",w44)  # mirror contrast (2072)

print("\n== CHECKS ==")
checks=[
 ("reconcile_headline_2067",len(rows)==1417 and NC==602 and len(vo)==815 and round(D,6)==-0.006855),
 ("anchor_spell156_2062",c156['n']==16 and round(c156['mean'],4)==-0.0249 and round(c156['contrib'],6)==-0.000827),
 ("anchor_W45_2062_2067",c45['n']==5 and round(c45['mean'],4)==-0.0499 and round(c45['contrib'],6)==-0.000466 and round(c45['contrib']/c156['contrib']*100,1)==56.3),
 ("anchor_W44_2062_2067",c44['n']==5 and round(c44['mean'],4)==0.0164 and round(c44['contrib'],6)==0.000085),
 ("anchor_W45_5neg_decreasing_maxday39.8_top2_71.0_2067",
   all(x['fwd10']<0 for x in w45) and all(w45[i]['fwd10']>w45[i+1]['fwd10'] for i in range(4))
   and round(max(abs((x['fwd10']-muO)/NC) for x in w45)/abs(c45['contrib'])*100,1)==39.8
   and round(sum(sorted([abs((x['fwd10']-muO)/NC) for x in w45],reverse=True)[:2])/abs(c45['contrib'])*100,1)==71.0),
 ("anchor_Delta_W45_-0.1011_2072",round(r45['Delta'],4)==-0.1011),
 ("anchor_enter_part_-0.0818_80.9pct_2072",round(r45['ep'],4)==-0.0818 and round(r45['ep']/r45['Delta']*100,1)==80.9),
 ("anchor_exit_part_19.1pct_2072",round(r45['xp']/r45['Delta']*100,1)==19.1 and round(r45['xp'],4)==-0.0194),
 ("identity_W45_enter_plus_exit_eq_Delta",abs(r45['ep']+r45['xp']-r45['Delta'])<1e-12),
 ("identity_W44_enter_plus_exit_eq_Delta",abs(r44['ep']+r44['xp']-r44['Delta'])<1e-12),
 ("step_identity_each_W45_W44",all(abs(x['ep']+x['xp']-x['dl'])<1e-12 for x in r45['steps']+r44['steps'])),
 ("enter_days_W45_all4_neg",all(x['mn']<0 for x in r45['steps'])),
]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS_TOTAL {sum(ok for _,ok in checks)}/{len(checks)} PASS")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; enter_part is Delta-accounting weight (1+fwd_prev)/(1+m_exit) times raw m_enter, "
      "not raw mret sum; overlapping fwd10 windows recount same calendar days, shares are accounting not independent evidence; "
      "no new threshold, no pass claim; paper only.")
