#!/usr/bin/env python3
"""2032 62-gate loss-avoidance timing test (descriptive, no new threshold).
Frozen 2021口径 gate: main-board equal-weight level lvl=cumprod(1+mret),
mret = daily mean Rc over main&traded&~bad (|R|<=0.25, bad Rc=0), gate_open[s]=lvl[s]>MA20(lvl)[s].
Classification is ex-ante knowable at close of signal day s (62 entry day t=s uses same close).
Forward EW return fwd20 = prod_{s+1..s+20}(1+mret)-1; backward back20=prod_{s-19..s}(1+mret)-1
(includes signal day, the window the gate mechanically summarises); windows: back20 = s-19..s (20d incl signal day),
fwd splits 1-5/6-10/11-20, also fwd10, fwd5.
Groups: gate_open vs gate_closed (all days), and transitions close-event (open s-1 -> closed s),
open-event, stay_open, stay_closed. Sample s in 2021-01-04..2026-11-30 with s+20<=panel end
and s-19>=0. Overlapping fwd windows: naive Welch t labelled inflated; stride-20
non-overlapping subsample (anchor first sample day) reported as check. No MA-window scan,
no threshold, no strategy/pass claim. Costs n/a (index-level EW, no trades).
Data ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (isST not in mret, as 2021)."""
import os,hashlib,math,time,datetime as dt
import numpy as np,pandas as pd
from scipy import stats
t0=time.time();W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("MANIFEST trials=0 frozen 2021 gate, no threshold scan, descriptive timing only")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]];syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool);T,N=C.shape;di={x:i for i,x in enumerate(days)}
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0);Cf=C.copy()
for t in range(1,T):Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C);R[1:]=Cf[1:]/Cf[:-1]-1;R[~np.isfinite(R)]=0;R[0]=0
bad=np.abs(R)>0.25;Rc=np.where(bad,0.,R)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret);above=lvl>pd.Series(lvl).rolling(20).mean().values
print(f"FUNNEL gate_days_allpanel={int(above.sum())}/{T} mret_mean={mret.mean():.6f}")
# reconcile 2021: entry days 2021-01-04..2026-11-30 excl final mark day? 2021 AUDIT entry_days=1430 gate_open=817
s0,e0=di["2021-01-04"],di["2026-11-30"]
idx=np.arange(s0,e0)  # 2021 core excludes e0
print(f"RECONCILE_2021 entry_days={len(idx)} gate_open={int(above[idx].sum())} gate_closed={int((~above[idx]).sum())} (2021: 1430/817/613)")
assert len(idx)==1430 and int(above[idx].sum())==817
def win(s,a,b): # prod s+a..s+b inclusive
    return np.prod(1+mret[s+a:s+b+1])-1
rows=[]
for s in range(s0,e0+1):
    if s+20>=T or s-19<0:continue
    rows.append(dict(s=s,date=days[s],open=bool(above[s]),prev_open=bool(above[s-1]),
        back20=win(s,-19,0),back5=win(s,-4,0),day0=mret[s],
        fwd5=win(s,1,5),fwd10=win(s,1,10),fwd20=win(s,1,20),
        f6_10=win(s,6,10),f11_20=win(s,11,20),fwd1=mret[s+1]))
print(f"SAMPLE signal_days={len(rows)} {rows[0]['date']}..{rows[-1]['date']} (s+20 within panel; last fwd ends {days[rows[-1]['s']+20]})")
def grp(name,sel):
    r=[x for x in rows if sel(x)]
    if not r:print(f"GRP {name} n=0");return r
    out=[f"GRP {name} n={len(r)} share={len(r)/len(rows):.4f}"]
    for f in ("back20","back5","day0","fwd1","fwd5","fwd10","fwd20","f6_10","f11_20"):
        v=np.array([x[f] for x in r])
        out.append(f"{f}_mean={v.mean():+.4f} {f}_med={np.median(v):+.4f} {f}_pos={np.mean(v>0):.3f}")
    print(" ".join(out));return r
print("\n== GATE STATE (all signal days) ==")
go=grp("gate_open",lambda x:x['open']);gc=grp("gate_closed",lambda x:not x['open']);ga=grp("all",lambda x:True)
print("\n== TRANSITIONS (event day s, state known at close s) ==")
ce=grp("close_event_open_to_closed",lambda x:x['prev_open'] and not x['open'])
oe=grp("open_event_closed_to_open",lambda x:(not x['prev_open']) and x['open'])
so=grp("stay_open",lambda x:x['prev_open'] and x['open'])
sc=grp("stay_closed",lambda x:(not x['prev_open']) and (not x['open']))
def diff(a,b,la,lb):
    for f in ("back20","fwd5","fwd10","fwd20","f11_20"):
        va=np.array([x[f] for x in a]);vb=np.array([x[f] for x in b])
        tt=stats.ttest_ind(va,vb,equal_var=False)
        print(f"DIFF {la}_minus_{lb} {f} mean_diff={va.mean()-vb.mean():+.4f} med_diff={np.median(va)-np.median(vb):+.4f} welch_t_naive_overlap={tt.statistic:+.3f} p_naive={tt.pvalue:.4f} n={len(va)}/{len(vb)}")
print("\n== DIFFS (naive t: overlapping windows, inflated, descriptive only) ==")
diff(gc,go,"closed","open");diff(ce,oe,"close_event","open_event");diff(ce,so,"close_event","stay_open");diff(sc,so,"stay_closed","stay_open")
print("\n== NON-OVERLAP CHECK stride20 anchor=first sample day ==")
sub=rows[::20]
for name,sel in (("gate_open",lambda x:x['open']),("gate_closed",lambda x:not x['open'])):
    r=[x for x in sub if sel(x)];v=np.array([x['fwd20'] for x in r]);b=np.array([x['back20'] for x in r])
    print(f"NONOVERLAP {name} n={len(r)} fwd20_mean={v.mean():+.4f} fwd20_med={np.median(v):+.4f} fwd20_pos={np.mean(v>0):.3f} back20_mean={b.mean():+.4f}")
va=np.array([x['fwd20'] for x in sub if not x['open']]);vb=np.array([x['fwd20'] for x in sub if x['open']])
tt=stats.ttest_ind(va,vb,equal_var=False)
print(f"NONOVERLAP closed_minus_open fwd20 mean_diff={va.mean()-vb.mean():+.4f} welch_t={tt.statistic:+.3f} p={tt.pvalue:.4f} n={len(va)}/{len(vb)}")
print("\n== YEARLY gate state fwd20/back20 ==")
for y in range(2021,2027):
    for name,sel in (("open",lambda x:x['open']),("closed",lambda x:not x['open'])):
        r=[x for x in rows if x['date'].startswith(str(y)) and sel(x)]
        if r:
            v=np.array([x['fwd20'] for x in r]);b=np.array([x['back20'] for x in r])
            print(f"YEAR {y} {name} n={len(r)} fwd20_mean={v.mean():+.4f} fwd20_med={np.median(v):+.4f} back20_mean={b.mean():+.4f}")
print("\n== SEGMENTS ==")
for lab,lo,hi in (("2021-23","2021-01-04","2023-12-31"),("2024-26","2024-01-01","2026-11-30")):
    for name,sel in (("open",lambda x:x['open']),("closed",lambda x:not x['open'])):
        r=[x for x in rows if lo<=x['date']<=hi and sel(x)]
        v=np.array([x['fwd20'] for x in r]);b=np.array([x['back20'] for x in r])
        print(f"SEG {lab} {name} n={len(r)} fwd20_mean={v.mean():+.4f} fwd20_med={np.median(v):+.4f} fwd20_pos={np.mean(v>0):.3f} back20_mean={b.mean():+.4f}")
print("\n== GATE SPELL LENGTHS (sample window) ==")
spells=[];cur=above[s0];ln=1
for s in range(s0+1,e0+1):
    if above[s]==cur:ln+=1
    else:spells.append((bool(cur),ln));cur=above[s];ln=1
spells.append((bool(cur),ln))
for st in (True,False):
    v=np.array([l for o,l in spells if o==st])
    print(f"SPELL {'open' if st else 'closed'} n_spells={len(v)} med_len={np.median(v):.1f} mean_len={v.mean():.1f} max_len={v.max()}")
print(f"TRANSITIONS close_events={len(ce)} open_events={len(oe)}")
# weekly t analogue: calendar-week EW return by gate state at week start? report simple weekly EW stats
wk={}
for s in range(s0,e0+1):
    k=dt.date.fromisoformat(days[s]).isocalendar()[:2];wk.setdefault(k,[]).append(s)
wret=np.array([np.prod(1+mret[v])-1 for v in wk.values()])
print(f"WEEKLY_EW n_weeks={len(wret)} mean={wret.mean():+.4f} med={np.median(wret):+.4f} t_vs0={stats.ttest_1samp(wret,0).statistic:+.3f} (descriptive, not strategy)")
print("\n== CHECKS ==")
checks=[("reconcile_2021_gate",len(idx)==1430 and int(above[idx].sum())==817),
 ("groups_partition",len(go)+len(gc)==len(rows)),
 ("transitions_partition",len(ce)+len(oe)+len(so)+len(sc)==len(rows)),
 ("fwd20_eq_fwd10_x_f11_20",all(abs((1+x['fwd20'])-(1+x['fwd10'])*(1+x['f11_20']))<1e-12 for x in rows)),
 ("sample_fwd_within_panel",rows[-1]['s']+20<T)]
for n,ok in checks:print(f"CHECK {n} {'PASS' if ok else 'FAIL'}")
assert all(ok for _,ok in checks)
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE EW index-level gross, no costs/trades; gate known at close s, fwd starts s+1 (no lookahead); overlapping windows naive t inflated; paper only, no pass claim.")
