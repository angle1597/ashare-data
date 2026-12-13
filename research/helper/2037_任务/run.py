#!/usr/bin/env python3
"""2037 62-gate fwd10 weak-continuation robustness: yearly + close-event-window
decomposition of closed-minus-open fwd10 diff (-0.0069 in 2032), descriptive only.
Frozen 2032/2021口径 gate: lvl=cumprod(1+mret), mret=daily mean Rc over
main&traded&~bad, gate_open[s]=lvl[s]>MA20(lvl)[s]; fwd10=prod_{s+1..s+10}(1+mret)-1.
Sample s 2021-01-04..2026-11-30 with s+20 in panel (same 1417 days as 2032, so
fwd10/fwd20 both reconcile). Decompositions (exact accounting):
(1) yearly Bennet: total diff = sum_y wbar_y*(muC_y-muO_y) [within-year]
    + sum_y (wC_y-wO_y)*mubar_y [year-composition], w=share of state days.
(2) transition groups (close-event/stay-closed vs open-event/stay-open) and
    spell-age buckets (1 / 2-5 / 6-10 / 11+ days into current spell; age1 of a
    closed spell = close-event day): bucket contribution w_b*(mu_b-mu_open).
Concentration: leave-one-year/month/closed-spell-out diff ranges, worst
closed spell/month, stride-10 non-overlap anchors 0..9. No new threshold,
no MA scan, no strategy/pass claim. Overlapping fwd10 naive t labelled inflated.
Data ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz"""
import os,hashlib,time,datetime as dt
from collections import defaultdict
import numpy as np,pandas as pd
from scipy import stats
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2032 gate, no threshold scan, descriptive robustness only")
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
lvl=np.cumprod(1+mret);above=lvl>pd.Series(lvl).rolling(20).mean().values
# spell age/id over full panel (age1 = first day of current state)
age=np.ones(T,dtype=int);spell=np.zeros(T,dtype=int)
for s in range(1,T):
    if above[s]==above[s-1]:age[s]=age[s-1]+1;spell[s]=spell[s-1]
    else:age[s]=1;spell[s]=spell[s-1]+1
s0,e0=di["2021-01-04"],di["2026-11-30"]
idx=np.arange(s0,e0)
print(f"RECONCILE_2021 entry_days={len(idx)} gate_open={int(above[idx].sum())} gate_closed={int((~above[idx]).sum())} (2021: 1430/817/613)")
def win(s,a,b):return np.prod(1+mret[s+a:s+b+1])-1
rows=[]
for s in range(s0,e0+1):
    if s+20>=T or s-19<0:continue
    rows.append(dict(s=s,date=days[s],year=int(days[s][:4]),month=days[s][:7],
        open=bool(above[s]),prev_open=bool(above[s-1]),age=int(age[s]),spell=int(spell[s]),
        fwd5=win(s,1,5),f6_10=win(s,6,10),fwd10=win(s,1,10),fwd20=win(s,1,20)))
print(f"SAMPLE signal_days={len(rows)} {rows[0]['date']}..{rows[-1]['date']}")
def vals(sel,f="fwd10"):return np.array([x[f] for x in rows if sel(x)],float)
def diff_of(selC,selO,f="fwd10"):
    a,b=vals(selC,f),vals(selO,f);return a.mean()-b.mean(),a,b
D,vc,vo=diff_of(lambda x:not x['open'],lambda x:x['open'])
tt=stats.ttest_ind(vc,vo,equal_var=False)
print(f"\nHEADLINE fwd10 closed n={len(vc)} mean={vc.mean():+.4f} med={np.median(vc):+.4f} pos={np.mean(vc>0):.3f} "
      f"open n={len(vo)} mean={vo.mean():+.4f} med={np.median(vo):+.4f} pos={np.mean(vo>0):.3f} "
      f"diff_closed_minus_open={D:+.4f} naive_t_overlap={tt.statistic:+.3f} p_naive={tt.pvalue:.4f}")
for f in ("fwd5","f6_10","fwd20"):
    dd,a,b=diff_of(lambda x:not x['open'],lambda x:x['open'],f)
    print(f"SPLIT {f} closed_mean={a.mean():+.4f} open_mean={b.mean():+.4f} diff={dd:+.4f}")
assert round(D,4)==-0.0069 and len(rows)==1417 and len(vo)==815 and len(vc)==602
print("RECONCILE_2032_fwd10_diff OK")
# (1) yearly
print("\n== YEARLY fwd10 + Bennet decomposition of total diff ==")
within_tot=comp_tot=0.0;loyo={}
for y in range(2021,2027):
    a=vals(lambda x,y=y:x['year']==y and not x['open']);b=vals(lambda x,y=y:x['year']==y and x['open'])
    wC,wO=len(a)/len(vc),len(b)/len(vo)
    within=(wC+wO)/2*(a.mean()-b.mean());comp=(wC-wO)*(a.mean()+b.mean())/2
    within_tot+=within;comp_tot+=comp
    ty=stats.ttest_ind(a,b,equal_var=False)
    dd,_,_=diff_of(lambda x,y=y:x['year']!=y and not x['open'],lambda x,y=y:x['year']!=y and x['open'])
    loyo[y]=dd
    print(f"YEAR {y} closed_n={len(a)} closed_mean={a.mean():+.4f} closed_med={np.median(a):+.4f} "
          f"open_n={len(b)} open_mean={b.mean():+.4f} open_med={np.median(b):+.4f} diff={a.mean()-b.mean():+.4f} "
          f"naive_t={ty.statistic:+.3f} wC={wC:.4f} wO={wO:.4f} within_contrib={within:+.6f} within_share={within/D*100:+.1f}% "
          f"comp_contrib={comp:+.6f} leave_year_out_diff={dd:+.4f}")
print(f"YEARLY_SUM within_year={within_tot:+.6f} share={within_tot/D*100:+.1f}% year_composition={comp_tot:+.6f} "
      f"share={comp_tot/D*100:+.1f}% total={within_tot+comp_tot:+.6f} diff={D:+.6f} residual={within_tot+comp_tot-D:+.2e}")
print(f"LOYO range min={min(loyo.values()):+.4f} max={max(loyo.values()):+.4f} sign_flips={sum(1 for v in loyo.values() if v>0)}/6")
for lab,lo,hi in (("2021-23",2021,2023),("2024-26",2024,2026)):
    dd,a,b=diff_of(lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and not x['open'],
                   lambda x,lo=lo,hi=hi:lo<=x['year']<=hi and x['open'])
    print(f"SEG {lab} closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} open_mean={b.mean():+.4f} diff={dd:+.4f}")
# (2) transitions + spell age
print("\n== TRANSITION GROUPS fwd10 (contrib vs all-open mean, closed side; open side shown) ==")
muO=vo.mean();muC=vc.mean()
groups=[("close_event",lambda x:x['prev_open'] and not x['open']),
        ("stay_closed",lambda x:(not x['prev_open']) and (not x['open'])),
        ("open_event",lambda x:(not x['prev_open']) and x['open']),
        ("stay_open",lambda x:x['prev_open'] and x['open'])]
contrib_sum=0.0
for name,sel in groups:
    v=vals(sel);is_closed=name in ("close_event","stay_closed")
    w=len(v)/(len(vc) if is_closed else len(vo))
    contrib=w*(v.mean()-muO) if is_closed else -w*(v.mean()-muC)
    if is_closed:contrib_sum+=contrib
    print(f"GRP {name} n={len(v)} share_of_state={w:.4f} fwd10_mean={v.mean():+.4f} fwd10_med={np.median(v):+.4f} "
          f"pos={np.mean(v>0):.3f} contrib_to_diff_closedside={contrib:+.6f} share={contrib/D*100:+.1f}%")
print(f"TRANSITION_SUM closed_side_contrib={contrib_sum:+.6f} diff={D:+.6f} residual={contrib_sum-D:+.2e}")
for lab,selC,selO in (("stay_closed_vs_stay_open",lambda x:(not x['prev_open']) and (not x['open']),lambda x:x['prev_open'] and x['open']),
                      ("excl_close_event",lambda x:(not x['prev_open']) and (not x['open']),lambda x:x['open']),
                      ("excl_open_event",lambda x:not x['open'],lambda x:x['prev_open'] and x['open']),
                      ("close_event_vs_open_event",lambda x:x['prev_open'] and not x['open'],lambda x:(not x['prev_open']) and x['open'])):
    dd,a,b=diff_of(selC,selO)
    print(f"ALT {lab} closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} open_mean={b.mean():+.4f} diff={dd:+.4f}")
def age_bucket(a):return "age1" if a==1 else "age2-5" if a<=5 else "age6-10" if a<=10 else "age11+"
print("\n== SPELL-AGE BUCKETS fwd10 (age1 closed = close-event day; contrib vs all-open) ==")
age_contrib=0.0
for state,is_open in (("closed",False),("open",True)):
    for bk in ("age1","age2-5","age6-10","age11+"):
        v=vals(lambda x,bk=bk,is_open=is_open:x['open']==is_open and age_bucket(x['age'])==bk)
        if len(v)==0:continue
        w=len(v)/(len(vo) if is_open else len(vc))
        contrib=w*(v.mean()-muO) if not is_open else float('nan')
        if not is_open:age_contrib+=contrib
        print(f"AGE {state} {bk} n={len(v)} share_of_state={w:.4f} fwd10_mean={v.mean():+.4f} fwd10_med={np.median(v):+.4f} "
              f"pos={np.mean(v>0):.3f} contrib_to_diff={contrib:+.6f} share={(contrib/D*100 if not is_open else float('nan')):+.1f}%")
print(f"AGE_SUM closed_contrib={age_contrib:+.6f} diff={D:+.6f} residual={age_contrib-D:+.2e}")
# concentration jackknives
print("\n== CONCENTRATION jackknife ==")
closed_spells=sorted(set(x['spell'] for x in rows if not x['open']))
lo_spell=[]
for sp in closed_spells:
    dd,_,_=diff_of(lambda x,sp=sp:(not x['open']) and x['spell']!=sp,lambda x:x['open']);lo_spell.append((dd,sp))
lo_spell.sort()
print(f"LO_CLOSED_SPELL_OUT n_spells={len(closed_spells)} diff_min={lo_spell[0][0]:+.4f} diff_max={lo_spell[-1][0]:+.4f} "
      f"sign_flips={sum(1 for v,_ in lo_spell if v>0)}/{len(lo_spell)}")
months=sorted(set(x['month'] for x in rows));lo_month=[]
for mo in months:
    a=vals(lambda x,mo=mo:x['month']!=mo and not x['open']);b=vals(lambda x,mo=mo:x['month']!=mo and x['open'])
    if len(a) and len(b):lo_month.append((a.mean()-b.mean(),mo))
lo_month.sort()
print(f"LO_MONTH_OUT n_months={len(lo_month)} diff_min={lo_month[0][0]:+.4f} ({lo_month[0][1]}) diff_max={lo_month[-1][0]:+.4f} ({lo_month[-1][1]}) "
      f"sign_flips={sum(1 for v,_ in lo_month if v>0)}/{len(lo_month)}")
# worst closed spell / month by mean fwd10 (descriptive identification only)
sp_stats=[]
for sp in closed_spells:
    r=[x for x in rows if not x['open'] and x['spell']==sp];v=np.array([x['fwd10'] for x in r])
    sp_stats.append((v.mean(),len(v),r[0]['date'],r[-1]['date']))
sp_stats.sort()
for mean,n,d1,d2 in sp_stats[:3]:
    print(f"WORST_CLOSED_SPELL {d1}..{d2} n={n} fwd10_mean={mean:+.4f} contrib_w_x_mean_minus_open={n/len(vc)*(mean-muO):+.6f}")
mo_stats=[]
for mo in months:
    v=vals(lambda x,mo=mo:x['month']==mo and not x['open'])
    if len(v)>=5:mo_stats.append((v.mean(),len(v),mo))
mo_stats.sort()
for mean,n,mo in mo_stats[:3]:
    print(f"WORST_CLOSED_MONTH {mo} closed_n={n} fwd10_mean={mean:+.4f} contrib={n/len(vc)*(mean-muO):+.6f}")
# worst-k closed days diagnostic (mechanical, labelled)
vs=np.sort(vc)
for k in (10,20):
    rest=vs[k:]
    print(f"WORSTK_DIAG remove_worst_{k}_closed_days diff={rest.mean()-muO:+.4f} worst{k}_mean={vs[:k].mean():+.4f} (mechanical diagnostic only)")
# non-overlap stride10 anchors
print("\n== NON-OVERLAP stride10 anchors 0..9 (fwd10 windows just touch) ==")
anchor_diffs=[]
for a0 in range(10):
    sub=rows[a0::10]
    a=np.array([x['fwd10'] for x in sub if not x['open']]);b=np.array([x['fwd10'] for x in sub if x['open']])
    anchor_diffs.append(a.mean()-b.mean())
    print(f"ANCHOR {a0} closed_n={len(a)} closed_mean={a.mean():+.4f} open_n={len(b)} open_mean={b.mean():+.4f} diff={a.mean()-b.mean():+.4f}")
ad=np.array(anchor_diffs)
print(f"ANCHOR_SUM med={np.median(ad):+.4f} min={ad.min():+.4f} max={ad.max():+.4f} negative={int((ad<0).sum())}/10")
# weekly analogue for P2
wk={}
for x in rows:
    k=dt.date.fromisoformat(x['date']).isocalendar()[:2];wk.setdefault(k,[]).append(x['s'])
wret=np.array([np.prod(1+mret[v])-1 for v in wk.values()])
print(f"WEEKLY_EW n_weeks={len(wret)} mean={wret.mean():+.4f} med={np.median(wret):+.4f} t_vs0={stats.ttest_1samp(wret,0).statistic:+.3f} (descriptive)")
print("\n== CHECKS ==")
checks=[("reconcile_2032_fwd10",round(D,4)==-0.0069 and len(rows)==1417),
 ("yearly_bennet_exact",abs(within_tot+comp_tot-D)<1e-12),
 ("transition_contrib_exact",abs(contrib_sum-D)<1e-12),
 ("age_contrib_exact",abs(age_contrib-D)<1e-12),
 ("groups_partition",sum(len(vals(sel)) for _,sel in groups)==len(rows)),
 ("fwd10_eq_fwd5_x_f6_10",all(abs((1+x['fwd10'])-(1+x['fwd5'])*(1+x['f6_10']))<1e-12 for x in rows))]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; overlapping fwd10 naive t inflated; jackknife/anchors descriptive; "
      "no new threshold, no pass claim; paper only.")
