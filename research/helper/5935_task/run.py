#!/usr/bin/env python3
"""5880 548 new top after deleting k1: 5875 engine verbatim, assert 5875, decompose n=3 new top a/i/b, then drop it too (n=2) interaction/both-sd contrast. Report only, no filter, formal_pass=0."""
import bisect, csv, datetime as dt, glob, gzip, hashlib, math, pathlib, time
from collections import defaultdict
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

t0=time.time()
W=pathlib.Path.home()/"workspace"; WORK=W/"18w-work"; DATA=WORK/"data"
ANN=str(W/"goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
CAP=10000.0
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2',flush=True)
d=np.load(DATA/'cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
bs=np.load(WORK/'bs_aligned_v2.npz',allow_pickle=False)
isST=bs['isST'].astype(bool); ISST=bs['isST'].astype(float)
assert list(bs['days'])==days and list(bs['syms'])==syms
print(f'v2 T={T} N={N} window 2021-01-04..2026-11-30',flush=True)
day_idx={x:i for i,x in enumerate(days)}; code_idx={}
for i,sym in enumerate(syms): code_idx.setdefault(sym[-6:],i)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
s=days.index('2021-01-04'); e=days.index('2026-11-30')

# ---- elig_base / amt20 / MCAP: 5765 verbatim calibers ----
main=np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sliding_window_view(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig_base=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
fin=defaultdict(list)
with gzip.open(DATA/'fin_bs.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        code=row['code'].replace('.','')
        try: ts=float(row['totalShare'])
        except Exception: continue
        if ts>0 and row['pubDate']: fin[code].append((row['pubDate'],ts))
for k in fin: fin[k].sort()
print(f'FIN codes_with_totalShare={len(fin)} syms={N} syms_without_fin={sum(1 for x in syms if x not in fin)}',flush=True)
TS=np.full((T,N),np.nan)
for i,x in enumerate(syms):
    rec=fin.get(x)
    if not rec: continue
    pubs=[r[0] for r in rec]; vals=[r[1] for r in rec]
    idx=np.searchsorted(np.array(pubs),np.array(days),side='right')-1
    ok=idx>=0; TS[ok,i]=np.array(vals)[idx[ok]]
MCAP=Cf*TS
print(f'MCAP elig_coverage={np.isfinite(MCAP[s:e][elig_base[s:e]]).mean():.4f} elig_mcap_med_yi={np.nanmedian(MCAP[s:e][elig_base[s:e]])/1e8:.1f}',flush=True)
_thr={}
def thr_q20(t):
    if t not in _thr:
        v=MCAP[t][elig_base[t]]; v=v[np.isfinite(v)]
        _thr[t]=float(np.percentile(v,20)) if len(v) else np.nan
    return _thr[t]

# ---- shared event build (548/4950 verbatim logic, hold=5) ----
_sell=np.isfinite(C)&(R>-0.095)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
    ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
    return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
def build(sig,hold=5):
    by={}; sk=dict(no_open=0,st_en=0,sealed=0,lot0=0,exit_void=0,lowprice=0)
    for t in range(s,e+1):
        if not sig[t].any(): continue
        en=t; ex_tgt=en+hold-1
        if ex_tgt>=T: continue
        sel=np.where(sig[t])[0]
        ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); lst=[]
        for i in sel:
            o=O[en,i]
            if not np.isfinite(o) or o<=0: sk['no_open']+=1; continue
            if isST[en,i]: sk['st_en']+=1; continue
            if Cf[t-1,i]<3: sk['lowprice']+=1; continue
            if o>=1.095*Cf[t-1,i]: sk['sealed']+=1; continue
            sh=int(CAP//(o*100))*100
            if sh<=0: sk['lot0']+=1; continue
            if not ok[i]: sk['exit_void']+=1; continue
            lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),sym=syms[i],
                            f=float(sh*o/CAP),r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t]),date=days[t]))
        if lst: by[t]=lst
    return by,sk
def pos60_lowcold(sig,cf_pos=False):
    # 548: pos60 on C, lowcold[61:]=(pos60[60:-1]<=.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
    # 632(4950): pos60 on Cf, per-event pos60[t-1]<=.40 & Cf[t-1]/Cf[t-21]-1<=0, t>=61
    base=Cf if cf_pos else C
    pos60=np.full((T,N),np.nan)
    for j0 in range(0,N,512):
        w=sliding_window_view(base[:,j0:j0+512],60,axis=0)
        mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
        pos60[59:,j0:j0+512]=np.where(mx>mn,(base[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
    if cf_pos:
        out=np.zeros((T,N),bool)
        tt,ii=np.where(sig)
        for t,i in zip(tt,ii):
            if t>=61 and np.isfinite(pos60[t-1,i]) and pos60[t-1,i]<=0.40 and Cf[t-1,i]/Cf[t-21,i]-1<=0:
                out[t,i]=True
        return out
    lowcold=np.zeros((T,N),bool)
    lowcold[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
    return sig&lowcold

# ---- 548 signal (verbatim) ----
finpd=pd.read_csv(DATA/'fin_bs.csv.gz',dtype={'code':str})
finpd=finpd.dropna(subset=['epsTTM','pubDate','statDate'])
finpd['statDate']=pd.to_datetime(finpd.statDate); finpd['pubDate']=pd.to_datetime(finpd.pubDate)
finpd=finpd.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
finpd['eps_prev']=finpd.groupby('code').epsTTM.shift(1)
mm=finpd[(finpd.statDate.dt.month.isin([3,6,9]))&(finpd.epsTTM>0)&(finpd.eps_prev<0)]
mm=mm.sort_values('pubDate').drop_duplicates(subset=['code','statDate'],keep='first')
mm=mm.assign(code6=mm.code.str[-6:],pub=mm.pubDate.dt.strftime('%Y-%m-%d'))
allr=mm[['code6','pub']].rename(columns={'code6':'code','pub':'signal_date'}).sort_values(['code','signal_date'])
keep=[]; last={}
for c,sd in zip(allr.code,allr.signal_date):
    dd=dt.date.fromisoformat(sd)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd)); last[c]=dd
inc=np.zeros((T,N),bool)
for code,sd in keep:
    bi=bisect.bisect_right(days,sd)
    if bi<T and code in code_idx: inc[bi,code_idx[code]]=True
sig548=inc.copy(); sig548[:s]=False; sig548[e+1:]=False
n_before548=int(sig548.sum()); sig548=pos60_lowcold(sig548,cf_pos=False)
print(f'548 FUNNEL qturn_raw={len(allr)} dedup={len(keep)} signal_before_lowcold={n_before548} signal={int(sig548.sum())} signal_days={int((sig548.sum(1)>0).sum())}',flush=True)
by548,sk548=build(sig548)
print(f'548 buyable={sum(len(v) for v in by548.values())} days={len(by548)} skips={sk548}',flush=True)


# ---- constraints predicates (5765 calibers, en=entry day) ----
def keep_mcap(ev): return bool(np.isfinite(MCAP[ev['en'],ev['i']]) and MCAP[ev['en'],ev['i']]>thr_q20(ev['en']))
def keep_amt(ev,thr=5e7): return bool(100.0*amt20[ev['en']-1,ev['i']]>=thr)
def filt(by,pred):
    out={}
    for t,lst in by.items():
        k=[ev for ev in lst if pred(ev)]
        if k: out[t]=k
    return out
def pool_n(by): return sum(len(v) for v in by.values())

def basket(by,seed,cost=0.005,A_wan=None,r=None,slip_open=None):
    rng=np.random.default_rng(seed); taken=[]; free=-1; cap=1.0
    for t in sorted(by):
        if t<=free: continue
        lst=by[t]; tr=dict(lst[int(rng.integers(len(lst)))])
        gross=(1+tr['r'])/(1+slip_open)-1 if slip_open is not None else tr['r']
        frac=1.0
        if r is not None and A_wan:
            intended=A_wan*1e4*cap*tr['f']
            frac=min(1.0,r*100.0*AMT[tr['en'],tr['i']]/intended) if intended>0 else 0.0
        tr['frac']=frac; tr['fac']=1+tr['f']*frac*(gross-cost)
        taken.append(tr); free=tr['ex']; cap*=tr['fac']
    return cap,taken
def daily_dd(taken,cost,slip_open):
    # mark-to-market daily equity s..e: idle=cap, in-hold cap_before*(1+f*frac*((Cf/O_en)/(1+slip)-1-cost_mark0))
    # cost charged at exit only (fac at ex); intra-hold mark excludes cost, exit day = post-cost cap.
    eq=np.ones(e-s+1); cap=1.0; ti=0
    taken=sorted(taken,key=lambda x:x['en'])
    for t in range(s,e+1):
        while ti<len(taken) and taken[ti]['ex']<t:
            cap*=taken[ti]['fac']; ti+=1
        cur=cap
        if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
            tr=taken[ti]
            if t==tr['ex']: cur=cap*tr['fac']
            else:
                g=(Cf[t,tr['i']]/O[tr['en'],tr['i']])/(1+slip_open if slip_open else 1.0)-1
                cur=cap*(1+tr['f']*tr['frac']*g)
        eq[t-s]=cur
    return float(np.min(eq/np.maximum.accumulate(eq)-1)) if len(eq) else float('nan')
def stats(cand,label,by,cost=0.005,A_wan=None,r=None,slip_open=None,yearly=False):
    terms=[];dds=[];ntr=[];trunc=[];invf=[];runs=[]
    for sd in range(30):
        cap,tr=basket(by,sd,cost,A_wan,r,slip_open)
        terms.append(cap);runs.append(tr);ntr.append(len(tr));dds.append(daily_dd(tr,cost,slip_open))
        fr=np.array([x['frac'] for x in tr]) if tr else np.array([1.0])
        trunc.append(float(np.mean(fr<1-1e-12))); invf.append(float(np.mean(fr)))
    terms=np.array(terms); ms=int(np.argsort(terms)[15])
    wk={}
    for x in runs[ms]:
        y,w,_=dt.date.fromisoformat(x['date']).isocalendar()
        wk[(y,w)]=wk.get((y,w),0.0)+(math.log(x['fac']) if x['fac']>0 else 0.0)
    xv=np.array(list(wk.values()))
    wt=float(xv.mean()/(xv.std(ddof=1)/math.sqrt(len(xv)))) if len(xv)>2 and xv.std(ddof=1)>0 else float('nan')
    def segmed(mask):
        vals=[float(np.prod([x['fac'] for x in tr if mask(x['yr'])])) if any(mask(x['yr']) for x in tr) else np.nan for tr in runs]
        return float(np.nanmedian(vals)) if not all(np.isnan(vals)) else float('nan')
    seg1,seg2=segmed(lambda y:y<=2023),segmed(lambda y:y>=2024)
    print(f'STAT {cand} {label} pool_n={pool_n(by)} entry_days={len(by)} cost={cost:.4f} A_wan={A_wan} r={r} slip_open={slip_open} '
          f'term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} trades_med={np.median(ntr):.0f} '
          f'dd_med={np.median(dds):.4f} trunc_share_med={np.median(trunc):.4f} invested_frac_med={np.median(invf):.4f} '
          f'seg21-23={seg1:.4f} seg24-26={seg2:.4f} weeks={len(xv)} weekly_t={wt:.2f} median_seed={ms}',flush=True)
    if yearly:
        ys=[]
        for y in range(2021,2027):
            ys.append(f'{y}:{segmed(lambda yy,y=y:yy==y):.4f}')
        print(f'YEARLY {cand} {label} '+' '.join(ys),flush=True)
    return float(np.median(terms))


# ================= 5805: delete-cluster-A random control + delete-B comparison (5775 caliber) =================
# Head verbatim 5800 (SHA gate, v2 universe, 548 signal/build, joint caliber A100 r2, basket/stats).
# Variants from 5800: DelA = delOcc (2022-10-28 sz002045) + delete two-day cluster 8 pool events
# (2022-10-31 4 + 2022-11-01 4), pool_n=65, term_med@1% anchor 1.7724.
# DelB = delOcc + delete 2022-10-31 group 4 only, pool_n=69, term_med@1% anchor 2.0162.
# Random method IDENTICAL to 5775 (5772 template): per variant, 30 seed schedules from its own pool;
# arm Fixed (=5775 A) = median-seed schedule (by @1% terminal, argsort[15]) held fixed;
# arm Mixture (=5775 B, main) = each rep draws 1 of 30 schedules uniformly, then random picks.
# Same holdings/turnover: entry dates + trade count copied exactly from drawn schedule (1 stock at a
# time, sequential compounding); hold5 open buy, exit deferral same defer() may extend past next
# scheduled entry -- product compounding kept to hold turnover fixed, overlap counted/printed.
# Random fac identical formula: f=lot fraction at CAP=10000 open,
# frac=min(1,0.02*100*AMT[en,i]/(100*1e4*cap_run*f)), fac=1+f*frac*(r-cost), r=C[ex]/O[en]-1;
# open arm gross=(1+r)/1.005-1, cost 0.5%. Cap path simulated per cost (0.25/0.5/1% + open).
# Pools (entry day en), verbatim 5775: broad = main & open finite>0 & ~isST(PIT) & Cf[en-1]>=3 &
# open<1.095*Cf[en-1] (not sealed) & lot>=1 & exit defer ok (548 build buyable caliber).
# joint_elig = broad & elig_base[en] & MCAP[en]>q20(en) & 100*amt20[en-1]>=5e7.
# Both pools include variant candidates themselves; cross-day repeats allowed. 1000 reps/arm, fixed seeds.
# Percentile only, formal_pass=0; no filter, no threshold scan, no split-half pass claim.
from collections import Counter
OCC_DATE, OCC_SYM = '2022-10-28', 'sz002045'
CLUSTER_DATES = {'2022-10-31', '2022-11-01'}
by_m = filt(by548, keep_mcap); by_a = filt(by548, keep_amt)
by_j = filt(by548, lambda ev: keep_mcap(ev) and keep_amt(ev))
print(f'FUNNEL 548 stage0_base n={pool_n(by548)} entry_days={len(by548)}', flush=True)
print(f'FUNNEL 548 stage1_+mcap n={pool_n(by_m)} entry_days={len(by_m)}', flush=True)
print(f'FUNNEL 548 stage2_joint_+amt5000w n={pool_n(by_j)} entry_days={len(by_j)} keep_vs_base={pool_n(by_j)/pool_n(by548):.4f}', flush=True)
assert pool_n(by548) == 153 and pool_n(by_j) == 74 and len(by_j) == 45
a0 = stats('548', 'ANCHOR_base_cost0.5', by548, 0.005)
assert abs(a0 - 1.9259) < 5e-5, a0
print('ASSERT 548 baseline anchor 1.9259 reproduced OK', flush=True)
anchors = {}
for cost, anch in ((0.0025, 2.4452), (0.005, 2.3339), (0.01, 2.1157)):
    anchors[cost] = stats('548', f'JOINT_close_A100_r2_cost{cost:.4f}', by_j, cost, 100.0, 0.02, yearly=True)
    assert abs(anchors[cost] - anch) < 5e-5, (cost, anchors[cost], anch)
open_med = stats('548', 'JOINT_open_slip0.005+cost0.005_A100_r2', by_j, 0.005, 100.0, 0.02, slip_open=0.005)
assert abs(open_med - 2.1076) < 5e-5, open_med
print('ASSERT joint anchors 2.4452/2.3339/2.1157 open 2.1076 reproduce OK', flush=True)
cluster_evs = sorted([ev for lst in by_j.values() for ev in lst if ev['date'] in CLUSTER_DATES],
                     key=lambda x: (x['date'], x['sym']))
for ev in cluster_evs:
    print(f"CLUSTER_EV date={ev['date']} sym={ev['sym']} r_hold5={ev['r']:.6f} f={ev['f']:.4f} ex={days[ev['ex']]}", flush=True)
assert len(cluster_evs) == 8

def del_pool(by, pred):
    out = {t: [ev for ev in lst if not pred(ev)] for t, lst in by.items()}
    return {t: lst for t, lst in out.items() if lst}

by_del = del_pool(by_j, lambda ev: ev['date']==OCC_DATE and ev['sym']==OCC_SYM)
assert pool_n(by_del) == 73
VARIANTS = {
 'DelA_delOcc_cluster8': (del_pool(by_del, lambda ev: ev['date'] in CLUSTER_DATES), 65, 42,
                          {0.0025: 2.0476, 0.005: 1.9525, 0.01: 1.7724}, 1.7671),
 'DelB_delOcc_1031group4': (del_pool(by_del, lambda ev: ev['date']=='2022-10-31'), 69, 43,
                            {0.0025: 2.3417, 0.005: 2.2288, 0.01: 2.0162}, 2.0091),
}
variant_data = {}
for name, (by_v, exp_n, exp_days, exp_med, exp_open) in VARIANTS.items():
    print(f'FUNNEL {name} pool_n={pool_n(by_v)} entry_days={len(by_v)} removed_vs_joint={pool_n(by_j)-pool_n(by_v)}', flush=True)
    assert pool_n(by_v) == exp_n and len(by_v) == exp_days, (name, pool_n(by_v), len(by_v))
    meds = {}
    for cost in (0.0025, 0.005, 0.01):
        meds[cost] = stats('548', f'{name}_close_A100_r2_cost{cost:.4f}', by_v, cost, 100.0, 0.02, yearly=True)
        assert abs(meds[cost] - exp_med[cost]) < 5e-5, (name, cost, meds[cost], exp_med[cost])
    om = stats('548', f'{name}_open_slip0.005+cost0.005_A100_r2', by_v, 0.005, 100.0, 0.02, slip_open=0.005, yearly=True)
    assert abs(om - exp_open) < 5e-5, (name, om, exp_open)
    print(f'ASSERT {name} anchors ' + '/'.join(f'{exp_med[c]:.4f}' for c in (0.0025, 0.005, 0.01)) +
          f' open {exp_open:.4f} reproduce 5800 OK', flush=True)
    # 30 seed schedules (entry dates identical across costs: selection rng + free=ex only)
    scheds = {}; strat_terms = {c: {} for c in (0.0025, 0.005, 0.01)}; strat_open = {}
    for sd in range(30):
        cap10, tr10 = basket(by_v, sd, 0.01, 100.0, 0.02)
        scheds[sd] = tr10; strat_terms[0.01][sd] = cap10
        for c in (0.0025, 0.005):
            capc, trc = basket(by_v, sd, c, 100.0, 0.02)
            assert [x['en'] for x in trc] == [x['en'] for x in tr10]
            strat_terms[c][sd] = capc
        capo, _ = basket(by_v, sd, 0.005, 100.0, 0.02, slip_open=0.005)
        strat_open[sd] = capo
    med = {c: float(np.median(list(strat_terms[c].values()))) for c in strat_terms}
    ms = int(np.argsort([strat_terms[0.01][i] for i in range(30)])[15])
    tr_ms = scheds[ms]
    print(f"STRAT {name} close cost1.0 med30={med[0.01]:.4f} p10={np.percentile(list(strat_terms[0.01].values()),10):.4f} "
          f"p90={np.percentile(list(strat_terms[0.01].values()),90):.4f} median_seed={ms} median_seed_term={strat_terms[0.01][ms]:.4f}", flush=True)
    print(f"STRAT {name} cost0.25 med30={med[0.0025]:.4f} cost0.5 med30={med[0.005]:.4f} open_slip med30={float(np.median(list(strat_open.values()))):.4f}", flush=True)
    print(f"SCHED {name} median_seed={ms} trades={len(tr_ms)} entry_days={len(set(x['en'] for x in tr_ms))} "
          f"first_entry={days[min(x['en'] for x in tr_ms)]} last_entry={days[max(x['en'] for x in tr_ms)]}", flush=True)
    ntr = np.array([len(scheds[i]) for i in range(30)], float)
    print(f"HOLD_TURN {name} 30sched trades min={ntr.min():.0f} med={np.median(ntr):.0f} max={ntr.max():.0f} "
          f"entry_days_med={np.median([len(set(x['en'] for x in scheds[i])) for i in range(30)]):.0f}", flush=True)
    dh = np.zeros(e - s + 1, int)
    for x in tr_ms: dh[x['en']-s:x['ex']-s+1] += 1
    print(f"HOLD_TURN {name} median_sched daily_hold_mean={dh.mean():.3f} max={dh.max()} hold_ge1_share={(dh>=1).mean():.4f} "
          f"entries_per_year={len(tr_ms)/((e-s+1)/252):.1f}", flush=True)
    # random pools per entry day (union of this variant's schedule entry days), 5775 verbatim
    entry_days = sorted(set(x['en'] for sd in range(30) for x in scheds[sd]))
    pools = {'broad': {}, 'joint_elig': {}}
    for t in entry_days:
        ex_all, ok = defer(np.full(N, min(t + 4, T - 1), dtype=np.int32))
        broad = (main & np.isfinite(O[t]) & (O[t] > 0) & ~isST[t] & (Cf[t-1] >= 3)
                 & (O[t] < 1.095 * Cf[t-1]) & (O[t] <= CAP / 100.0) & ok)
        joint = broad & elig_base[t] & np.isfinite(MCAP[t]) & (MCAP[t] > thr_q20(t)) & (100.0 * amt20[t-1] >= 5e7)
        pools['broad'][t] = np.where(broad)[0]
        pools['joint_elig'][t] = np.where(joint)[0]
    for kind in pools:
        ps = [len(pools[kind][t]) for t in entry_days]
        print(f'POOL {name} {kind} entry_days={len(entry_days)} size_med={np.median(ps):.0f} min={min(ps)} max={max(ps)}', flush=True)
    variant_data[name] = dict(by=by_v, scheds=scheds, strat_terms=strat_terms, strat_open=strat_open,
                              med=med, ms=ms, tr_ms=tr_ms, pools=pools)

def run_random(tr, reps, seed, pool_by_day):
    """5775 verbatim: fixed entry-date schedule tr; one random pick per entry."""
    rng = np.random.default_rng(seed)
    picks = np.empty((reps, len(tr)), dtype=int)
    for c, x in enumerate(tr):
        pool = pool_by_day[x['en']]
        picks[:, c] = pool[rng.integers(0, len(pool), size=reps)]
    out = {}
    overlaps = np.zeros(reps, int)
    rr = np.empty_like(picks, dtype=float); ff = np.empty_like(picks, dtype=float); exx = np.empty_like(picks)
    for c, x in enumerate(tr):
        t = x['en']; ii = picks[:, c]
        ex_all, ok = defer(np.full(N, min(t + 4, T - 1), dtype=np.int32))
        ex = ex_all[ii]; exx[:, c] = ex
        o = O[t, ii]; rr[:, c] = C[ex, ii] / o - 1
        ff[:, c] = (np.floor(CAP / (o * 100.0)) * 100.0 * o) / CAP
        if c + 1 < len(tr):
            overlaps += (ex >= tr[c + 1]['en']).astype(int)
    for label, cost, slip in (('cost0.0025', 0.0025, None), ('cost0.005', 0.005, None),
                              ('cost0.01', 0.01, None), ('open_slip', 0.005, 0.005)):
        gross = (1 + rr) / (1 + slip) - 1 if slip is not None else rr
        cap = np.ones(reps)
        for c, x in enumerate(tr):
            t = x['en']; ii = picks[:, c]
            intended = 100.0 * 1e4 * cap * ff[:, c]
            frac = np.minimum(1.0, 0.02 * 100.0 * AMT[t, ii] / np.where(intended > 0, intended, np.inf))
            cap = cap * (1 + ff[:, c] * frac * (gross[:, c] - cost))
        out[label] = cap
    return out, overlaps

def pct_report(name, rand, strat):
    rand = np.asarray(rand, float)
    if np.isscalar(strat): n_ge = int((rand >= strat).sum()); ss = f"{strat:.4f}"
    else: n_ge = int((rand >= np.asarray(strat)).sum()); ss = "paired"
    n = len(rand); pctile = (n - n_ge) / n * 100; p_raw = n_ge / n; p_adj = (n_ge + 1) / (n + 1)
    se_pp = math.sqrt(p_adj * (1 - p_adj) / n) * 100
    from math import comb, log
    def cdf_le(k, n, p):
        if p <= 0: return 1.0
        if p >= 1: return 0.0 if k < n else 1.0
        ts = [log(comb(n, i)) + i * log(p) + (n - i) * log(1 - p) for i in range(k + 1)]; mx = max(ts)
        return math.exp(mx) * sum(math.exp(x - mx) for x in ts)
    if n_ge == 0: p_lo = 0.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(50):
            mid = (lo + hi) / 2
            if cdf_le(n_ge - 1, n, mid) > 0.975: lo = mid
            else: hi = mid
        p_lo = (lo + hi) / 2
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if cdf_le(n_ge, n, mid) > 0.025: lo = mid
        else: hi = mid
    p_hi = (lo + hi) / 2; half = n // 2
    if np.isscalar(strat): ph = [float((rand[:half] < strat).mean() * 100), float((rand[half:] < strat).mean() * 100)]
    else:
        st = np.asarray(strat); ph = [float((rand[:half] < st[:half]).mean() * 100), float((rand[half:] < st[half:]).mean() * 100)]
    print(f"PCT {name} strat={ss} rand_med={np.median(rand):.4f} p10={np.percentile(rand,10):.4f} p90={np.percentile(rand,90):.4f} "
          f"p99={np.percentile(rand,99):.4f} max={rand.max():.4f} n_ge={n_ge}/{n} pctile={pctile:.2f} p_raw={p_raw:.5f} "
          f"p_adj={p_adj:.5f} mc_se_pp={se_pp:.3f} cp95_p=[{p_lo:.5f},{p_hi:.5f}] pctile_halves={ph[0]:.2f}/{ph[1]:.2f}", flush=True)
    if not np.isscalar(strat):
        dlog = np.log(np.asarray(strat, float)) - np.log(rand)
        t_mc = float(dlog.mean() / (dlog.std(ddof=1) / math.sqrt(n))) if dlog.std(ddof=1) > 0 else float('nan')
        print(f"DIFF {name} paired_logdiff_strat_minus_rand mean={dlog.mean():.4f} sd={dlog.std(ddof=1):.4f} "
              f"t_mc_descriptive={t_mc:.2f} (MC reps arbitrary, not a significance t)", flush=True)
    return dict(n_ge=n_ge, pctile=pctile, p_adj=p_adj)



# ================= 5835: paired-percentile jump 94.40 -> 98.20 decomposition =================
# Question: 5830 Mixture broad paired percentile @1% jumped 94.40 (5805 DelA, 22 trades,
# n_ge=56/1000) -> 98.20 (trade-delete 2025-05-06, 21 trades, n_ge=18/1000). Decompose only:
# (i) paired definition + per-rep exceed transitions; (ii) strat 30-seed distribution before/after
# (lower-tail lift vs median/upper, IQR/p90-p10 narrowing); (iii) per-candidate / per-seed
# contribution (2025-05-06 candidates sh601162/sh603922/sz002208, 10 seeds each);
# (iv) accounting decomposition with an intermediate FROZEN random terminal: R0 = DelA random
# (22 cols), Rf = same random picks with the 2025-05-06 column deleted (21 cols, picks frozen,
# cap path recomputed), R1 = 5830 deleted-schedule random (21 cols; first 14 cols draw-identical
# to R0, last 7 cols redrawn because run_random draws column-by-column and the deleted column
# shifts the rng stream). S0/S1 = allocated seed's strat terminal before/after trade-delete.
# Cells n_ge(R in {R0,Rf,R1} x S in {S0,S1}) give path decompositions; the R1-Rf step is the
# MC-redraw component and must not be attributed to deleting the day. Same alloc seed 58050102
# and inner seeds 58051000+seed as 5805/5830, so reps are matched 1:1. No filter, no threshold
# scan, no pass claim, formal_pass=0.
vd = variant_data['DelA_delOcc_cluster8']
by_v, scheds, strat_terms, strat_open, med, ms, pools = (vd['by'], vd['scheds'], vd['strat_terms'],
    vd['strat_open'], vd['med'], vd['ms'], vd['pools'])
assert pool_n(by_v) == 65 and len(by_v) == 42 and ms == 21
assert abs(med[0.0025]-2.0476) < 5e-5 and abs(med[0.005]-1.9525) < 5e-5 and abs(med[0.01]-1.7724) < 5e-5
entry_tuples = {tuple(x['en'] for x in scheds[sd]) for sd in range(30)}
assert len(entry_tuples) == 1
taken_days = sorted(entry_tuples.pop())
DROP_DATE = '2025-05-06'; drop_en = day_idx[DROP_DATE]
assert len(taken_days) == 22 and drop_en in taken_days and len(by_v[drop_en]) == 3
drop_pos = taken_days.index(drop_en)  # 0-based column of deleted day in every schedule
print(f"ANCHOR DelA pool_n=65 taken_days=22 median_seed={ms} med30 cost0.25={med[0.0025]:.4f} "
      f"cost0.5={med[0.005]:.4f} cost1.0={med[0.01]:.4f} drop_date={DROP_DATE} drop_pos={drop_pos+1}/22 "
      f"kept_after_drop={22-drop_pos-1} first_entry={days[taken_days[0]]} last_entry={days[taken_days[-1]]}", flush=True)
from collections import Counter as _Counter
_picks = _Counter(x['sym'] for sd in range(30) for x in scheds[sd] if x['en'] == drop_en)
_cands = sorted(by_v[drop_en], key=lambda ev: ev['sym'])
_fac0 = []
for ev in _cands:
    _frac0 = min(1.0, 0.02*100.0*AMT[ev['en'], ev['i']]/(100.0*1e4*ev['f']))
    _fac0.append(1+ev['f']*_frac0*(ev['r']-0.01))
    print(f"CAND0506 sym={ev['sym']} r={ev['r']:+.4f} f={ev['f']:.4f} frac0={_frac0:.4f} fac0@1%={_fac0[-1]:.4f} picks_in_30seeds={_picks[ev['sym']]}", flush=True)
assert sorted(_picks.values()) == [10, 10, 10] and abs((max(_fac0)-min(_fac0))-0.1371) < 5e-5
print(f"DAY0506 cand_n=3 fac0@1%_min={min(_fac0):.4f} fac0@1%_max={max(_fac0):.4f} fac0@1%_range={max(_fac0)-min(_fac0):.4f} picks=10/10/10", flush=True)
print("ASSERT 5805/5815/5830 anchors reproduced OK (DelA med 2.0476/1.9525/1.7724, 2025-05-06 n=3 fac0 range 0.1371 picks 10/10/10)", flush=True)

def rebuild_taken(sd, drop, cost, slip_open=None):
    cap = 1.0; taken = []
    for x in scheds[sd]:
        if x['en'] == drop: continue
        gross = (1+x['r'])/(1+slip_open)-1 if slip_open is not None else x['r']
        intended = 100.0*1e4*cap*x['f']
        frac = min(1.0, 0.02*100.0*AMT[x['en'], x['i']]/intended) if intended > 0 else 0.0
        tr = dict(x); tr['frac'] = frac; tr['fac'] = 1+x['f']*frac*(gross-cost)
        taken.append(tr); cap *= tr['fac']
    return cap, taken
for cost in (0.0025, 0.005, 0.01):
    for sd in range(30):
        assert abs(rebuild_taken(sd, -1, cost)[0] - strat_terms[cost][sd]) < 1e-9, (cost, sd)
print("ASSERT trade-delete recompute with no drop reproduces all 30x3 strat_terms OK", flush=True)
scheds_del = {sd: [x for x in scheds[sd] if x['en'] != drop_en] for sd in range(30)}
del_terms = {c: {sd: rebuild_taken(sd, drop_en, c)[0] for sd in range(30)} for c in (0.0025, 0.005, 0.01)}
del_open = {sd: rebuild_taken(sd, drop_en, 0.005, slip_open=0.005)[0] for sd in range(30)}
del_med = {c: float(np.median(list(del_terms[c].values()))) for c in del_terms}
del_open_med = float(np.median(list(del_open.values())))
for c, anch in ((0.0025, 2.0240), (0.005, 1.9350), (0.01, 1.7616)):
    assert abs(del_med[c]-anch) < 5e-5, (c, del_med[c], anch)
assert abs(float(np.percentile(list(del_terms[0.01].values()), 10))-1.6349) < 5e-5
assert abs(float(np.percentile(list(del_terms[0.01].values()), 90))-1.8197) < 5e-5
ms_del = int(np.argsort([del_terms[0.01][i] for i in range(30)])[15])
print(f"DEL0506 trades=21 med30 cost0.25={del_med[0.0025]:.4f} cost0.5={del_med[0.005]:.4f} cost1.0={del_med[0.01]:.4f} "
      f"p10@1%={np.percentile(list(del_terms[0.01].values()),10):.4f} p90@1%={np.percentile(list(del_terms[0.01].values()),90):.4f} "
      f"open_slip_med30={del_open_med:.4f} median_seed_del={ms_del} delta_med@1%_vs_DelA={del_med[0.01]-med[0.01]:+.4f}", flush=True)
print("ASSERT 5815/5830 trade-delete anchors 2.0240/1.9350/1.7616 p10/p90@1% 1.6349/1.8197 reproduced OK", flush=True)
# deleted-schedule descriptive stats (dd/segments/yearly/weekly t), same formulas as 5830 DELSTATS
for cost in (0.0025, 0.005, 0.01):
    runs = [rebuild_taken(sd, drop_en, cost)[1] for sd in range(30)]
    terms = np.array([del_terms[cost][sd] for sd in range(30)])
    dds = np.array([daily_dd(tr, cost, None) for tr in runs])
    def segmed(mask, runs=runs):
        vals = [float(np.prod([x['fac'] for x in tr if mask(x['yr'])])) if any(mask(x['yr']) for x in tr) else np.nan for tr in runs]
        return float(np.nanmedian(vals))
    wk = {}
    for x in runs[ms_del]:
        y, w, _ = dt.date.fromisoformat(x['date']).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + (math.log(x['fac']) if x['fac'] > 0 else 0.0)
    xv = np.array(list(wk.values()))
    wt = float(xv.mean()/(xv.std(ddof=1)/math.sqrt(len(xv)))) if len(xv) > 2 and xv.std(ddof=1) > 0 else float('nan')
    ys = ' '.join(f"{y}:{segmed(lambda yy, y=y: yy == y):.4f}" for y in range(2021, 2027))
    print(f"DELSTATS cost={cost:.4f} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
          f"p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} "
          f"seg21-23={segmed(lambda y: y <= 2023):.4f} seg24-26={segmed(lambda y: y >= 2024):.4f} "
          f"weeks={len(xv)} weekly_t_median_seed_del={wt:.2f} yearly {ys}", flush=True)

# ---- matched Mixture broad reps with picks retained (identical draws to run_random) ----
def draw_picks(tr, reps, seed, pool_by_day):
    rng = np.random.default_rng(seed)
    picks = np.empty((reps, len(tr)), dtype=int)
    for c, x in enumerate(tr):
        pool = pool_by_day[x['en']]
        picks[:, c] = pool[rng.integers(0, len(pool), size=reps)]
    return picks
def term_from_picks(tr, picks, cost, slip_open=None, skip_col=-1):
    reps = picks.shape[0]; cap = np.ones(reps)
    for c, x in enumerate(tr):
        if c == skip_col: continue
        t = x['en']; ii = picks[:, c]
        ex_all, ok = defer(np.full(N, min(t + 4, T - 1), dtype=np.int32))
        ex = ex_all[ii]; o = O[t, ii]
        rr = C[ex, ii] / o - 1
        gross = (1 + rr) / (1 + slip_open) - 1 if slip_open is not None else rr
        ff = (np.floor(CAP / (o * 100.0)) * 100.0 * o) / CAP
        intended = 100.0 * 1e4 * cap * ff
        frac = np.minimum(1.0, 0.02 * 100.0 * AMT[t, ii] / np.where(intended > 0, intended, np.inf))
        cap = cap * (1 + ff * frac * (gross - cost))
    return cap
# sanity: term_from_picks == run_random on median deleted schedule, broad, same seed
_chk_picks = draw_picks(scheds_del[ms_del], 1000, 58050101, pools['broad'])
_chk_out, _ = run_random(scheds_del[ms_del], 1000, 58050101, pools['broad'])
assert np.allclose(term_from_picks(scheds_del[ms_del], _chk_picks, 0.01), _chk_out['cost0.01'], rtol=0, atol=1e-12)
print("ASSERT term_from_picks reproduces run_random terminals exactly (draw logic identical)", flush=True)

REPS = 1000
def mixture_matched(kind, alloc_seed, inner_off):
    """Returns alloc, and per-cost dict of R0 (22 cols), Rf (frozen delete), R1 (21 cols redrawn)."""
    alloc = np.random.default_rng(alloc_seed).integers(0, 30, size=REPS)
    out = {lab: {k: np.empty(REPS) for k in ('R0', 'Rf', 'R1')}
           for lab in ('cost0.0025', 'cost0.005', 'cost0.01', 'open_slip')}
    pick_diff_last7 = []
    for sd in range(30):
        pos = np.where(alloc == sd)[0]
        if len(pos) == 0: continue
        p0 = draw_picks(scheds[sd], len(pos), 58051000 + sd + inner_off, pools[kind])
        p1 = draw_picks(scheds_del[sd], len(pos), 58051000 + sd + inner_off, pools[kind])
        assert np.array_equal(p0[:, :drop_pos], p1[:, :drop_pos])  # pre-drop cols draw-identical
        pick_diff_last7.append((p0[:, drop_pos+1:] != p1[:, drop_pos:]).mean())
        for lab, cost, slip in (('cost0.0025', 0.0025, None), ('cost0.005', 0.005, None),
                                ('cost0.01', 0.01, None), ('open_slip', 0.005, 0.005)):
            out[lab]['R0'][pos] = term_from_picks(scheds[sd], p0, cost, slip)
            out[lab]['Rf'][pos] = term_from_picks(scheds[sd], p0, cost, slip, skip_col=drop_pos)
            out[lab]['R1'][pos] = term_from_picks(scheds_del[sd], p1, cost, slip)
    return alloc, out, float(np.mean(pick_diff_last7))

# ================= 5845: S/D seed-composition 2x2 factorial =================
# Question: 5840 changed alloc seed AND inner seed stream together (sets1-8: S mean -18.00
# sd 3.52, D mean -9.04 sd 1.80, M mean +1.29 sd 5.72, all vs set0 S=-17.00/D=-9.67/M=-11.33).
# Which seed source drives the S/D dispersion? Pre-specified 2x2 factorial, k=1..8, reusing the
# exact 5840 seed formulas so the both-changed cell reproduces 5840 sets1-8 bit-for-bit:
#   neither (set0): alloc=58050102, inner_off=0
#   A_k alloc-only: alloc=58401002+1000*(k-1), inner_off=0
#   I_k inner-only: alloc=58050102, inner_off=100000*k
#   B_k both:       alloc=58401002+1000*(k-1), inner_off=100000*k  (= 5840 set k, asserted)
# inner seed = 58051000+seed+inner_off. Everything else identical to 5840: same DelA pool/
# schedules, trade-delete 2025-05-06, broad random pool, REPS=1000, three-path S/D/M @1%.
# Per k factorial effects (for each of S/D/M/total): alloc main = ((A-0)+(B-I))/2,
# inner main = ((I-0)+(B-A))/2, interaction = B-A-I+0. Note alloc-only still changes per-seed
# rep counts, so inner draw sequences per strategy-seed are same-seed streams truncated/
# extended to the new counts (mixture_matched draws len(pos) per seed); inner-only keeps the
# alloc assignment (counts and rep->seed map) exactly at set0. Report only, no filter,
# no threshold scan, no pass claim, formal_pass=0.
print("DEF5845 2x2 factorial k=1..8: neither alloc=58050102 inner_off=0; "
      "A_k alloc-only alloc=58401002+1000*(k-1) inner_off=0; "
      "I_k inner-only alloc=58050102 inner_off=100000*k; "
      "B_k both alloc=58401002+1000*(k-1) inner_off=100000*k (=5840 setk, assert-reproduced); "
      "inner_seed=58051000+seed+inner_off; REPS=1000; decomposition @1% three-path average S/D/M as 5835/5840", flush=True)
STRAT0 = {'cost0.0025': strat_terms[0.0025], 'cost0.005': strat_terms[0.005],
          'cost0.01': strat_terms[0.01], 'open_slip': strat_open}
STRAT1 = {'cost0.0025': del_terms[0.0025], 'cost0.005': del_terms[0.005],
          'cost0.01': del_terms[0.01], 'open_slip': del_open}
PATHS = {'S_D_M': [('R0', 'S0'), ('R0', 'S1'), ('Rf', 'S1'), ('R1', 'S1')],
         'D_S_M': [('R0', 'S0'), ('Rf', 'S0'), ('Rf', 'S1'), ('R1', 'S1')],
         'D_M_S': [('R0', 'S0'), ('Rf', 'S0'), ('R1', 'S0'), ('R1', 'S1')]}
STEPNAME = {('R0', 'S0', 'R0', 'S1'): 'S', ('Rf', 'S0', 'Rf', 'S1'): 'S', ('R1', 'S0', 'R1', 'S1'): 'S',
            ('R0', 'S0', 'Rf', 'S0'): 'D', ('R0', 'S1', 'Rf', 'S1'): 'D',
            ('Rf', 'S1', 'R1', 'S1'): 'M', ('Rf', 'S0', 'R1', 'S0'): 'M'}

def decompose(alloc, mix):
    S0 = np.array([strat_terms[0.01][i] for i in alloc]); S1 = np.array([del_terms[0.01][i] for i in alloc])
    R0, Rf, R1 = mix['cost0.01']['R0'], mix['cost0.01']['Rf'], mix['cost0.01']['R1']
    E = {(rn, sn): (R >= S) for rn, R in (('R0', R0), ('Rf', Rf), ('R1', R1)) for sn, S in (('S0', S0), ('S1', S1))}
    cells = {k: int(v.sum()) for k, v in E.items()}
    marg = {'S': [], 'D': [], 'M': []}
    for pname, pcells in PATHS.items():
        ns = [cells[c] for c in pcells]
        for (c_a, c_b), na, nb in zip(zip(pcells, pcells[1:]), ns, ns[1:]):
            marg[STEPNAME[(c_a[0], c_a[1], c_b[0], c_b[1])]].append(nb - na)
    avg = {k: float(np.mean(v)) for k, v in marg.items()}
    tot = cells[('R1', 'S1')] - cells[('R0', 'S0')]
    assert abs(sum(avg.values()) - tot) < 1e-9
    mcomp = {'dlogS': np.log(S1) - np.log(S0),
             'minus_dlogR_frozen': -(np.log(Rf) - np.log(R0)),
             'minus_dlogR_redraw': -(np.log(R1) - np.log(Rf))}
    return dict(cells=cells, marg=marg, avg=avg, tot=tot,
                mcomp={k: (float(v.mean()), float(v.std(ddof=1))) for k, v in mcomp.items()},
                rand_med={rn: float(np.median(R)) for rn, R in (('R0', R0), ('Rf', Rf), ('R1', R1))},
                rand_p99={rn: float(np.percentile(R, 99)) for rn, R in (('R0', R0), ('Rf', Rf), ('R1', R1))})

CELLS = [('neither', 0, 58050102, 0)]
for k in range(1, 9):
    CELLS.append(('alloc_only', k, 58401002 + 1000 * (k - 1), 0))
    CELLS.append(('inner_only', k, 58050102, 100000 * k))
    CELLS.append(('both', k, 58401002 + 1000 * (k - 1), 100000 * k))
res = {}
for arm, k, alloc_seed, inner_off in CELLS:
    alloc, mix, pickdiff = mixture_matched('broad', alloc_seed, inner_off)
    counts = np.bincount(alloc, minlength=30)
    dec = decompose(alloc, mix)
    paired = {}
    for lab in ('cost0.0025', 'cost0.005', 'cost0.01', 'open_slip'):
        S0l = np.array([STRAT0[lab][i] for i in alloc]); S1l = np.array([STRAT1[lab][i] for i in alloc])
        paired[lab] = (int((mix[lab]['R0'] >= S0l).sum()), int((mix[lab]['R1'] >= S1l).sum()))
    res[(arm, k)] = dict(alloc_seed=alloc_seed, inner_off=inner_off, dec=dec, paired=paired)
    c, a, tot = dec['cells'], dec['avg'], dec['tot']
    print(f"CELL {arm} k={k} alloc_seed={alloc_seed} inner_off={inner_off} "
          f"alloc_counts_min={counts.min()} alloc_counts_med={np.median(counts):.0f} alloc_counts_max={counts.max()} "
          f"last7_pick_diff_share={pickdiff:.4f}", flush=True)
    print(f"CELL {arm} k={k} PAIRED3 " + ' '.join(
        f"{lab} n_ge {paired[lab][0]}->{paired[lab][1]} pctile {(1000-paired[lab][0])/10:.2f}->{(1000-paired[lab][1])/10:.2f}"
        for lab in ('cost0.0025', 'cost0.005', 'cost0.01', 'open_slip')), flush=True)
    print(f"CELL {arm} k={k} ATTRIB@1% n_ge {c[('R0','S0')]}->{c[('R1','S1')]} "
          f"cells R0/S0={c[('R0','S0')]} R0/S1={c[('R0','S1')]} Rf/S0={c[('Rf','S0')]} Rf/S1={c[('Rf','S1')]} "
          f"R1/S0={c[('R1','S0')]} R1/S1={c[('R1','S1')]} S={a['S']:+.2f} D={a['D']:+.2f} M={a['M']:+.2f} total={tot:+d} "
          f"shares S={a['S']/tot:.4f} D={a['D']/tot:.4f} M={a['M']/tot:.4f}", flush=True)
    print(f"CELL {arm} k={k} MARGIN dlogS mean={dec['mcomp']['dlogS'][0]:+.4f} sd={dec['mcomp']['dlogS'][1]:.4f} "
          f"minus_dlogR_frozen mean={dec['mcomp']['minus_dlogR_frozen'][0]:+.4f} sd={dec['mcomp']['minus_dlogR_frozen'][1]:.4f} "
          f"minus_dlogR_redraw mean={dec['mcomp']['minus_dlogR_redraw'][0]:+.4f} sd={dec['mcomp']['minus_dlogR_redraw'][1]:.4f} "
          f"rand_med@1% R0={dec['rand_med']['R0']:.4f} Rf={dec['rand_med']['Rf']:.4f} R1={dec['rand_med']['R1']:.4f} "
          f"rand_p99@1% R0={dec['rand_p99']['R0']:.4f} Rf={dec['rand_p99']['Rf']:.4f} R1={dec['rand_p99']['R1']:.4f}", flush=True)

# anchors: neither = 5835/set0 exact; both k = 5840 setk exact (S/D/M/total/n_ge from 5840 output)
d0 = res[('neither', 0)]['dec']
assert res[('neither', 0)]['paired'] == {'cost0.0025': (44, 13), 'cost0.005': (46, 14),
    'cost0.01': (56, 18), 'open_slip': (56, 18)}
assert d0['cells'] == {('R0', 'S0'): 56, ('R0', 'S1'): 35, ('Rf', 'S0'): 44,
    ('Rf', 'S1'): 30, ('R1', 'S0'): 34, ('R1', 'S1'): 18}
assert abs(d0['avg']['S'] + 17.00) < 1e-9 and abs(d0['avg']['D'] + 9.6666667) < 1e-6 \
    and abs(d0['avg']['M'] + 11.3333333) < 1e-6 and d0['tot'] == -38
print("ASSERT neither reproduces 5835/5840 set0 exactly: S=-17.00 D=-9.67 M=-11.33 total=-38 n_ge 56->18", flush=True)
EXP_BOTH = {1: (-12.00, -9.6666667, 8.6666667, -13, 34, 21), 2: (-19.6666667, -11.6666667, -5.6666667, -37, 51, 14),
            3: (-20.6666667, -7.3333333, 2.00, -26, 51, 25), 4: (-18.3333333, -6.00, 1.3333333, -23, 48, 25),
            5: (-15.00, -10.00, 2.00, -23, 50, 27), 6: (-21.3333333, -9.6666667, 8.00, -23, 52, 29),
            7: (-15.3333333, -8.00, -7.6666667, -31, 55, 24), 8: (-21.6666667, -10.00, 1.6666667, -30, 51, 21)}
for k, (es, ed, em, et, eb, ea) in EXP_BOTH.items():
    dec = res[('both', k)]['dec']
    assert abs(dec['avg']['S'] - es) < 1e-6 and abs(dec['avg']['D'] - ed) < 1e-6 \
        and abs(dec['avg']['M'] - em) < 1e-6 and dec['tot'] == et \
        and dec['cells'][('R0', 'S0')] == eb and dec['cells'][('R1', 'S1')] == ea, (k, dec['avg'], dec['tot'])
print("ASSERT both k=1..8 reproduce 5840 sets1-8 exactly (S/D/M/total/n_ge per set)", flush=True)
pct_report("5845_neither_Mixture_broad_cost0.01_vs_paired_before",
           mixture_matched('broad', 58050102, 0)[1]['cost0.01']['R0'],
           np.array([strat_terms[0.01][i] for i in np.random.default_rng(58050102).integers(0, 30, size=REPS)]))

def summ(label, vals):
    v = np.array(vals, float)
    print(f"SUMMARY {label} n={len(v)} mean={v.mean():+.2f} sd={v.std(ddof=1):.2f} median={np.median(v):+.2f} "
          f"min={v.min():+.2f} max={v.max():+.2f} range={v.max()-v.min():.2f} "
          f"n_negative={int((v<0).sum())}/{len(v)} n_positive={int((v>0).sum())}/{len(v)} n_zero={int((v==0).sum())}/{len(v)} "
          f"values=" + ','.join(f"{x:+.2f}" for x in v), flush=True)
    return v

def val(arm, k, comp):
    dec = res[(arm, k)]['dec']
    return float(dec['tot']) if comp == 'total' else dec['avg'][comp]

for arm in ('alloc_only', 'inner_only', 'both'):
    print(f"DISPERSION arm={arm} (k=1..8, level; neither S=-17.00 D=-9.67 M=-11.33 total=-38)", flush=True)
    for comp in ('S', 'D', 'M', 'total'):
        summ(f"{arm} {comp}", [val(arm, k, comp) for k in range(1, 9)])
    summ(f"{arm} n_ge_before@1%", [res[(arm, k)]['dec']['cells'][('R0', 'S0')] for k in range(1, 9)])
    summ(f"{arm} n_ge_after@1%", [res[(arm, k)]['dec']['cells'][('R1', 'S1')] for k in range(1, 9)])

# factorial effects per k: main effects + interaction, and single-source effects vs neither
for comp in ('S', 'D', 'M', 'total'):
    z = val('neither', 0, comp)
    a_eff = [val('alloc_only', k, comp) - z for k in range(1, 9)]
    i_eff = [val('inner_only', k, comp) - z for k in range(1, 9)]
    b_eff = [val('both', k, comp) - z for k in range(1, 9)]
    inter = [val('both', k, comp) - val('alloc_only', k, comp) - val('inner_only', k, comp) + z for k in range(1, 9)]
    a_main = [((val('alloc_only', k, comp) - z) + (val('both', k, comp) - val('inner_only', k, comp))) / 2 for k in range(1, 9)]
    i_main = [((val('inner_only', k, comp) - z) + (val('both', k, comp) - val('alloc_only', k, comp))) / 2 for k in range(1, 9)]
    print(f"FACTORIAL comp={comp} neither={z:+.2f}", flush=True)
    summ(f"{comp} alloc_only_effect_vs_neither", a_eff)
    summ(f"{comp} inner_only_effect_vs_neither", i_eff)
    summ(f"{comp} both_effect_vs_neither", b_eff)
    summ(f"{comp} alloc_main_effect", a_main)
    summ(f"{comp} inner_main_effect", i_main)
    summ(f"{comp} interaction_B-A-I+0", inter)
    sd_a, sd_i, sd_b = (float(np.std(x, ddof=1)) for x in (a_eff, i_eff, b_eff))
    sd_am, sd_im, sd_in = (float(np.std(x, ddof=1)) for x in (a_main, i_main, inter))
    print(f"SDRATIO comp={comp} sd_alloc_only={sd_a:.2f} sd_inner_only={sd_i:.2f} sd_both={sd_b:.2f} "
          f"sd_alloc_only/sd_both={sd_a/sd_b if sd_b else float('nan'):.3f} "
          f"sd_inner_only/sd_both={sd_i/sd_b if sd_b else float('nan'):.3f} "
          f"var_share_alloc_only={sd_a**2/(sd_a**2+sd_i**2) if sd_a+sd_i else float('nan'):.3f} "
          f"var_share_inner_only={sd_i**2/(sd_a**2+sd_i**2) if sd_a+sd_i else float('nan'):.3f} "
          f"sd_alloc_main={sd_am:.2f} sd_inner_main={sd_im:.2f} sd_interaction={sd_in:.2f}", flush=True)

# ================= 5850: D interaction per-k pairing composition =================
# D only. z=neither D; A/I/B per k; a=A-z, i=I-z, b=B-z, interaction=B-A-I+z=b-a-i.
# Descriptive labels only (pre-stated here, no filter/threshold): a/i sign same vs opposite;
# interaction sign opposite to additive sum (a+i) = offsetting, same = amplifying (a+i!=0 all k).
print("DEF5850 D interaction per k=1..8: z=neither, a=A-z, i=I-z, b=B-z, interaction=B-A-I+z=b-a-i; "
      "additive_pred=A+I-z; offsetting if sign(interaction)!=sign(a+i), amplifying if same; report only", flush=True)
zD=val('neither',0,'D')
rows=[]
for k in range(1,9):
    A,I,B=(val(x,k,'D') for x in ('alloc_only','inner_only','both'))
    a,i,b=A-zD,I-zD,B-zD; inter=B-A-I+zD; add=a+i
    am=((A-zD)+(B-I))/2; im=((I-zD)+(B-A))/2
    assert abs(b-(a+i+inter))<1e-9 and abs(am-(a+inter/2))<1e-9 and abs(im-(i+inter/2))<1e-9
    ai_sign='same' if a*i>0 else ('opposite' if a*i<0 else 'zero')
    kind='offsetting' if inter*add<0 else ('amplifying' if inter*add>0 else 'zero')
    rows.append(dict(k=k,A=A,I=I,B=B,a=a,i=i,b=b,inter=inter,add=add,am=am,im=im,ai=ai_sign,kind=kind))
    print(f"D5850 k={k} z={zD:+.2f} A={A:+.2f} I={I:+.2f} B={B:+.2f} a={a:+.2f} i={i:+.2f} b={b:+.2f} "
          f"additive_pred={A+I-zD:+.2f} a_plus_i={add:+.2f} interaction={inter:+.2f} alloc_main={am:+.2f} inner_main={im:+.2f} "
          f"ai_sign={ai_sign} interaction_vs_additive={kind} abs_inter={abs(inter):.2f} abs_b={abs(b):.2f} "
          f"abs_inter_over_abs_add={abs(inter)/abs(add) if add else float('nan'):.3f}", flush=True)
def arr(key): return np.array([r[key] for r in rows],float)
for key in ('A','I','B','a','i','b','add','inter','am','im'):
    summ(f"D5850 {key}", arr(key))
inter,a,i,b,add,am,im=(arr(x) for x in ('inter','a','i','b','add','am','im'))
print(f"D5850 SIGN interaction n_negative={int((inter<0).sum())}/8 n_positive={int((inter>0).sum())}/8 "
      f"neg_k={','.join(str(r['k']) for r in rows if r['inter']<0)} pos_k={','.join(str(r['k']) for r in rows if r['inter']>0)} "
      f"ai_same_k={','.join(str(r['k']) for r in rows if r['ai']=='same')} ai_opposite_k={','.join(str(r['k']) for r in rows if r['ai']=='opposite')} "
      f"offsetting_k={','.join(str(r['k']) for r in rows if r['kind']=='offsetting')} amplifying_k={','.join(str(r['k']) for r in rows if r['kind']=='amplifying')}", flush=True)
# cross-tab ai_sign x kind
for ai_s in ('same','opposite'):
    for kd in ('offsetting','amplifying'):
        ks=[r['k'] for r in rows if r['ai']==ai_s and r['kind']==kd]
        print(f"D5850 CROSSTAB ai_sign={ai_s} interaction_vs_additive={kd} n={len(ks)}/8 k={','.join(map(str,ks)) or 'none'}", flush=True)
def corr(x,y): return float(np.corrcoef(x,y)[0,1])
for nm,x,y in [('inter_vs_a',inter,a),('inter_vs_i',inter,i),('inter_vs_a_plus_i',inter,add),
               ('inter_vs_alloc_main',inter,am),('inter_vs_inner_main',inter,im),('inter_vs_b',inter,b),
               ('a_vs_i',a,i),('a_plus_i_vs_b',add,b),('alloc_main_vs_inner_main',am,im)]:
    print(f"D5850 CORR {nm} r={corr(x,y):+.3f} n=8 descriptive_only", flush=True)
# variance identity b=a+i+inter (sample var/cov, ddof=1)
def var(x): return float(np.var(x,ddof=1))
def cov(x,y): return float(np.cov(x,y,ddof=1)[0,1])
print(f"D5850 VARIDENT var_b={var(b):.4f} var_a={var(a):.4f} var_i={var(i):.4f} var_inter={var(inter):.4f} "
      f"2cov_ai={2*cov(a,i):+.4f} 2cov_a_inter={2*cov(a,inter):+.4f} 2cov_i_inter={2*cov(i,inter):+.4f} "
      f"sum_parts={var(a)+var(i)+var(inter)+2*cov(a,i)+2*cov(a,inter)+2*cov(i,inter):.4f} "
      f"sd_b={np.std(b,ddof=1):.2f} sd_a={np.std(a,ddof=1):.2f} sd_i={np.std(i,ddof=1):.2f} sd_inter={np.std(inter,ddof=1):.2f}", flush=True)
# interaction SS shares + leave-one-k-out
ss=float(((inter-inter.mean())**2).sum())
for r in rows:
    loo=np.delete(inter,r['k']-1)
    print(f"D5850 LOO drop_k={r['k']} inter={r['inter']:+.2f} ss_share={(r['inter']-inter.mean())**2/ss:.3f} "
          f"loo_mean={loo.mean():+.2f} loo_sd={loo.std(ddof=1):.2f} loo_n_negative={int((loo<0).sum())}/7", flush=True)
order=sorted(rows,key=lambda r:-abs(r['inter']))
print("D5850 RANK abs_inter_desc " + ' '.join(f"k{r['k']}:{r['inter']:+.2f}" for r in order), flush=True)
print(f"D5850 MAGNITUDE mean_abs_inter={np.abs(inter).mean():.2f} median_abs_inter={np.median(np.abs(inter)):.2f} "
      f"mean_abs_a={np.abs(a).mean():.2f} mean_abs_i={np.abs(i).mean():.2f} mean_abs_b={np.abs(b).mean():.2f} "
      f"mean_abs_add={np.abs(add).mean():.2f} sum_inter={inter.sum():+.2f} sum_a={a.sum():+.2f} sum_i={i.sum():+.2f} sum_b={b.sum():+.2f}", flush=True)
print("NOTE 5850 D interaction composition only; 8 groups, correlations/SS shares descriptive, no filter/threshold/pass claim; frozen unchanged")

# ================= 5855: D interaction composition after deleting k5 (n=7) =================
# Reuse rows/a/i/b/add/inter/am/im from D5850 above verbatim. First assert 5850 key numbers,
# then recompute every composition statistic on ks != 5 only. Descriptive, no filter/threshold.
assert abs(inter.mean()-(-2.33))<0.005 and abs(inter.std(ddof=1)-5.06)<0.005 and abs(np.median(inter)-(-2.83))<0.005
assert int((inter<0).sum())==5 and int((inter>0).sum())==3
_r5=[r for r in rows if r['k']==5][0]
assert abs(_r5['inter']-(-10.67))<0.005 and abs((_r5['inter']-inter.mean())**2/ss-0.387)<0.0005
assert abs(np.std(b,ddof=1)-1.80)<0.005 and abs(var(b)-3.2520)<0.00005
assert abs(var(a)-10.5635)<0.00005 and abs(var(i)-7.4425)<0.00005 and abs(var(inter)-25.6508)<0.00005
assert abs(2*cov(a,inter)-(-28.2857))<0.00005 and abs(2*cov(i,inter)-(-15.6190))<0.00005
print("ASSERT 5850 key numbers reproduced: inter mean=-2.33 sd=5.06 median=-2.83 neg=5/8 pos=3/8 k5_inter=-10.67 k5_ss_share=0.387 sd_b=1.80 var_b=3.2520 var_a=10.5635 var_i=7.4425 var_inter=25.6508 2cov_a_inter=-28.2857 2cov_i_inter=-15.6190", flush=True)
print("DEF5855 drop k5 only, keep k=1,2,3,4,6,7,8 (n=7); same z/a/i/b/interaction definitions as D5850; offsetting/amplifying same sign rule; report only, no filter", flush=True)
rows7=[r for r in rows if r['k']!=5]
assert [r['k'] for r in rows7]==[1,2,3,4,6,7,8]
for r in rows7:
    print(f"D5855 k={r['k']} z={zD:+.2f} A={r['A']:+.2f} I={r['I']:+.2f} B={r['B']:+.2f} a={r['a']:+.2f} i={r['i']:+.2f} b={r['b']:+.2f} "
          f"additive_pred={r['A']+r['I']-zD:+.2f} a_plus_i={r['add']:+.2f} interaction={r['inter']:+.2f} alloc_main={r['am']:+.2f} inner_main={r['im']:+.2f} "
          f"ai_sign={r['ai']} interaction_vs_additive={r['kind']} abs_inter={abs(r['inter']):.2f} abs_b={abs(r['b']):.2f} "
          f"abs_inter_over_abs_add={abs(r['inter'])/abs(r['add']) if r['add'] else float('nan'):.3f}", flush=True)
def arr7(key): return np.array([r[key] for r in rows7],float)
for key in ('A','I','B','a','i','b','add','inter','am','im'):
    summ(f"D5855_dropk5 {key}", arr7(key))
inter7,a7,i7,b7,add7,am7,im7=(arr7(x) for x in ('inter','a','i','b','add','am','im'))
# explicit mean/sd/median lines for a/i/b/add/inter (also in SUMMARY above, restated for report copying)
for nm,x in [('a',a7),('i',i7),('b',b7),('a_plus_i',add7),('inter',inter7),('alloc_main',am7),('inner_main',im7)]:
    print(f"D5855 STAT {nm} n=7 mean={x.mean():+.2f} sd={x.std(ddof=1):.2f} median={np.median(x):+.2f} min={x.min():+.2f} max={x.max():+.2f} range={x.max()-x.min():.2f} sum={x.sum():+.2f} mean_abs={np.abs(x).mean():.2f} median_abs={np.median(np.abs(x)):.2f}", flush=True)
print(f"D5855 SIGN interaction n_negative={int((inter7<0).sum())}/7 n_positive={int((inter7>0).sum())}/7 n_zero={int((inter7==0).sum())}/7 "
      f"neg_k={','.join(str(r['k']) for r in rows7 if r['inter']<0)} pos_k={','.join(str(r['k']) for r in rows7 if r['inter']>0)} "
      f"ai_same_k={','.join(str(r['k']) for r in rows7 if r['ai']=='same')} ai_opposite_k={','.join(str(r['k']) for r in rows7 if r['ai']=='opposite')} "
      f"offsetting_k={','.join(str(r['k']) for r in rows7 if r['kind']=='offsetting')} amplifying_k={','.join(str(r['k']) for r in rows7 if r['kind']=='amplifying')}", flush=True)
for ai_s in ('same','opposite'):
    for kd in ('offsetting','amplifying'):
        ks=[r['k'] for r in rows7 if r['ai']==ai_s and r['kind']==kd]
        print(f"D5855 CROSSTAB ai_sign={ai_s} interaction_vs_additive={kd} n={len(ks)}/7 k={','.join(map(str,ks)) or 'none'}", flush=True)
for nm,x,y in [('inter_vs_a',inter7,a7),('inter_vs_i',inter7,i7),('inter_vs_a_plus_i',inter7,add7),
               ('inter_vs_alloc_main',inter7,am7),('inter_vs_inner_main',inter7,im7),('inter_vs_b',inter7,b7),
               ('a_vs_i',a7,i7),('a_plus_i_vs_b',add7,b7),('alloc_main_vs_inner_main',am7,im7)]:
    print(f"D5855 CORR {nm} r={corr(x,y):+.3f} n=7 descriptive_only", flush=True)
# variance identity on n=7 + both-sd narrowing check var_b vs var_a/var_i (and vs full n=8)
_vb,_va,_vi,_vinter=var(b7),var(a7),var(i7),var(inter7)
_parts=_va+_vi+_vinter+2*cov(a7,i7)+2*cov(a7,inter7)+2*cov(i7,inter7)
assert abs(_vb-_parts)<1e-9
print(f"D5855 VARIDENT var_b={_vb:.4f} var_a={_va:.4f} var_i={_vi:.4f} var_inter={_vinter:.4f} "
      f"2cov_ai={2*cov(a7,i7):+.4f} 2cov_a_inter={2*cov(a7,inter7):+.4f} 2cov_i_inter={2*cov(i7,inter7):+.4f} "
      f"sum_parts={_parts:.4f} var_a_plus_var_i_plus_var_inter={_va+_vi+_vinter:.4f} "
      f"sd_b={np.std(b7,ddof=1):.2f} sd_a={np.std(a7,ddof=1):.2f} sd_i={np.std(i7,ddof=1):.2f} sd_inter={np.std(inter7,ddof=1):.2f} sd_add={np.std(add7,ddof=1):.2f}", flush=True)
print(f"D5855 NARROW sd_b={np.std(b7,ddof=1):.2f} sd_a={np.std(a7,ddof=1):.2f} sd_i={np.std(i7,ddof=1):.2f} "
      f"var_b_over_var_a={_vb/_va:.4f} var_b_over_var_i={_vb/_vi:.4f} sd_b_over_sd_a={np.std(b7,ddof=1)/np.std(a7,ddof=1):.3f} sd_b_over_sd_i={np.std(b7,ddof=1)/np.std(i7,ddof=1):.3f} "
      f"var_b_lt_var_a={int(_vb<_va)} var_b_lt_var_i={int(_vb<_vi)} "
      f"full8_sd_b=1.80 full8_sd_a=3.25 full8_sd_i=2.73 full8_var_b_over_var_a={var(b)/var(a):.4f} full8_var_b_over_var_i={var(b)/var(i):.4f}", flush=True)
# SS shares re-ranked within n=7 (denominator = SS around n=7 mean) + leave-one-out within n=7
ss7=float(((inter7-inter7.mean())**2).sum())
print(f"D5855 SS inter_ss_n7={ss7:.4f} inter_ss_full8={ss:.4f} ss_ratio_n7_over_full8={ss7/ss:.4f}", flush=True)
for r in rows7:
    loo=np.array([x['inter'] for x in rows7 if x['k']!=r['k']],float)
    print(f"D5855 LOO7 drop_k={r['k']} inter={r['inter']:+.2f} ss_share_n7={(r['inter']-inter7.mean())**2/ss7:.3f} "
          f"loo6_mean={loo.mean():+.2f} loo6_sd={loo.std(ddof=1):.2f} loo6_n_negative={int((loo<0).sum())}/6", flush=True)
order7=sorted(rows7,key=lambda r:-abs(r['inter']))
print("D5855 RANK abs_inter_desc_n7 " + ' '.join(f"k{r['k']}:{r['inter']:+.2f}" for r in order7), flush=True)
order7ss=sorted(rows7,key=lambda r:-((r['inter']-inter7.mean())**2))
print("D5855 RANK ss_share_n7_desc " + ' '.join(f"k{r['k']}:{(r['inter']-inter7.mean())**2/ss7:.3f}" for r in order7ss), flush=True)
print(f"D5855 MAGNITUDE mean_abs_inter={np.abs(inter7).mean():.2f} median_abs_inter={np.median(np.abs(inter7)):.2f} "
      f"mean_abs_a={np.abs(a7).mean():.2f} mean_abs_i={np.abs(i7).mean():.2f} mean_abs_b={np.abs(b7).mean():.2f} "
      f"mean_abs_add={np.abs(add7).mean():.2f} sum_inter={inter7.sum():+.2f} sum_a={a7.sum():+.2f} sum_i={i7.sum():+.2f} sum_b={b7.sum():+.2f} sum_add={add7.sum():+.2f}", flush=True)
# full-vs-dropk5 delta lines (descriptive accounting only)
for nm,x8,x7 in [('inter',inter,inter7),('a',a,a7),('i',i,i7),('b',b,b7),('add',add,add7)]:
    print(f"D5855 DELTA {nm} mean_full8={x8.mean():+.2f} mean_dropk5={x7.mean():+.2f} delta_mean={x7.mean()-x8.mean():+.2f} "
          f"sd_full8={x8.std(ddof=1):.2f} sd_dropk5={x7.std(ddof=1):.2f} delta_sd={x7.std(ddof=1)-x8.std(ddof=1):+.2f} "
          f"median_full8={np.median(x8):+.2f} median_dropk5={np.median(x7):+.2f}", flush=True)
print("NOTE 5855 drop-k5 composition only; 7 groups, correlations/SS shares descriptive, no filter/threshold/pass claim; frozen unchanged")



# ================= 5860: new top k8 after dropping k5, then drop k8 too (n=6) =================
# Reuse rows7/inter7/a7/i7/b7/add7/am7/im7/ss7 from D5855 above verbatim. First assert 5855
# key numbers, then (i) decompose k8 (SS share 0.264 within n=7) a/i/b composition:
# levels, deviations from n=7 means, SS shares per component, cross-product numerator shares
# for cov(a,inter)/cov(i,inter)/cov(a,i), ranks within n=7; (ii) drop k8 additionally
# (keep k=1,2,3,4,6,7, n=6) and recompute interaction + both-change (b/B) sd composition,
# contrasted with n=7 (drop k5) and full n=8. Descriptive only, no filter/threshold.
assert abs(inter7.mean()-(-1.14))<0.005 and abs(inter7.std(ddof=1)-4.09)<0.005 and abs(np.median(inter7)-(-2.33))<0.005
assert int((inter7<0).sum())==4 and int((inter7>0).sum())==3
_r8=[r for r in rows7 if r['k']==8][0]
assert abs(_r8['inter']-4.00)<0.005 and abs((_r8['inter']-inter7.mean())**2/ss7-0.264)<0.0005
assert abs(ss7-100.1905)<0.00005 and abs(np.std(b7,ddof=1)-1.90)<0.005
assert abs(np.std(a7,ddof=1)-2.83)<0.005 and abs(np.std(i7,ddof=1)-2.71)<0.005
assert abs(var(b7)-3.6190)<0.00005 and abs(var(a7)-8.0265)<0.00005 and abs(var(i7)-7.3704)<0.00005
assert abs(var(inter7)-16.6984)<0.00005 and abs(2*cov(a7,inter7)-(-17.9206))<0.00005
assert abs(2*cov(i7,inter7)-(-9.8889))<0.00005 and abs(2*cov(a7,i7)-(-0.6667))<0.00005
assert abs(var(b7)/var(a7)-0.4509)<0.00005 and abs(var(b7)/var(i7)-0.4910)<0.00005
print("ASSERT 5855 key numbers reproduced: inter7 mean=-1.14 sd=4.09 median=-2.33 neg=4/7 pos=3/7 k8_inter=+4.00 k8_ss_share_n7=0.264 ss7=100.1905 sd_b7=1.90 sd_a7=2.83 sd_i7=2.71 var_b7=3.6190 var_a7=8.0265 var_i7=7.3704 var_inter7=16.6984 2cov_a_inter7=-17.9206 2cov_i_inter7=-9.8889 2cov_ai7=-0.6667 var_b_over_var_a7=0.4509 var_b_over_var_i7=0.4910", flush=True)
print("DEF5860 after drop k5 (n=7) new top k8 by interaction SS share; decompose k8 a/i/b, then drop k8 too keep k=1,2,3,4,6,7 (n=6); same z/a/i/b/interaction definitions; offsetting/amplifying same sign rule; report only, no filter", flush=True)
# --- k8 composition within n=7 ---
r=_r8
print(f"D5860 K8 k=8 z={zD:+.2f} A={r['A']:+.2f} I={r['I']:+.2f} B={r['B']:+.2f} a={r['a']:+.2f} i={r['i']:+.2f} b={r['b']:+.2f} "
      f"additive_pred={r['A']+r['I']-zD:+.2f} a_plus_i={r['add']:+.2f} interaction={r['inter']:+.2f} alloc_main={r['am']:+.2f} inner_main={r['im']:+.2f} "
      f"ai_sign={r['ai']} interaction_vs_additive={r['kind']} abs_inter={abs(r['inter']):.2f} abs_b={abs(r['b']):.2f} "
      f"abs_inter_over_abs_add={abs(r['inter'])/abs(r['add']):.3f}", flush=True)
_comp7=[('A',arr7('A'),r['A']),('I',arr7('I'),r['I']),('B',arr7('B'),r['B']),('a',a7,r['a']),('i',i7,r['i']),
        ('b',b7,r['b']),('add',add7,r['add']),('inter',inter7,r['inter']),('alloc_main',am7,r['am']),('inner_main',im7,r['im'])]
for nm,x,x8 in _comp7:
    _ss=float(((x-x.mean())**2).sum()); _dev=x8-x.mean()
    _rank_asc=int((x<x8-1e-12).sum())+1; _rank_desc=int((x>x8+1e-12).sum())+1
    print(f"D5860 K8COMP {nm} k8={x8:+.2f} mean_n7={x.mean():+.2f} sd_n7={x.std(ddof=1):.2f} median_n7={np.median(x):+.2f} "
          f"dev_k8={_dev:+.2f} dev_over_sd={_dev/x.std(ddof=1):+.3f} ss_n7={_ss:.4f} ss_k8={_dev**2:.4f} ss_share_k8={_dev**2/_ss:.3f} "
          f"rank_asc={_rank_asc}/7 rank_desc={_rank_desc}/7 min_n7={x.min():+.2f} max_n7={x.max():+.2f} sum_n7={x.sum():+.2f}", flush=True)
for nm,x,y,x8,y8 in [('a_inter',a7,inter7,r['a'],r['inter']),('i_inter',i7,inter7,r['i'],r['inter']),
                     ('a_i',a7,i7,r['a'],r['i']),('add_inter',add7,inter7,r['add'],r['inter']),
                     ('a_b',a7,b7,r['a'],r['b']),('i_b',i7,b7,r['i'],r['b'])]:
    _num=float(((x-x.mean())*(y-y.mean())).sum()); _term=(x8-x.mean())*(y8-y.mean())
    print(f"D5860 K8COVPROD {nm} cov_n7={cov(x,y):+.4f} 2cov_n7={2*cov(x,y):+.4f} crossprod_sum={_num:+.4f} "
          f"k8_term={_term:+.4f} k8_share_of_crossprod_sum={_term/_num if _num else float('nan'):+.3f}", flush=True)
# identity check for k8: b = a+i+inter, and deviation identity dev_b = dev_a+dev_i+dev_inter
assert abs(r['b']-(r['a']+r['i']+r['inter']))<1e-9
assert abs((r['b']-b7.mean())-((r['a']-a7.mean())+(r['i']-i7.mean())+(r['inter']-inter7.mean())))<1e-9
print(f"D5860 K8IDENT b={r['b']:+.2f} a_plus_i={r['add']:+.2f} inter={r['inter']:+.2f} "
      f"dev_b={r['b']-b7.mean():+.2f} dev_a={r['a']-a7.mean():+.2f} dev_i={r['i']-i7.mean():+.2f} dev_inter={r['inter']-inter7.mean():+.2f} "
      f"dev_add={r['add']-add7.mean():+.2f}", flush=True)
# --- drop k8 additionally: n=6 ---
rows6=[x for x in rows7 if x['k']!=8]
assert [x['k'] for x in rows6]==[1,2,3,4,6,7]
for x in rows6:
    print(f"D5860 k={x['k']} z={zD:+.2f} A={x['A']:+.2f} I={x['I']:+.2f} B={x['B']:+.2f} a={x['a']:+.2f} i={x['i']:+.2f} b={x['b']:+.2f} "
          f"additive_pred={x['A']+x['I']-zD:+.2f} a_plus_i={x['add']:+.2f} interaction={x['inter']:+.2f} alloc_main={x['am']:+.2f} inner_main={x['im']:+.2f} "
          f"ai_sign={x['ai']} interaction_vs_additive={x['kind']} abs_inter={abs(x['inter']):.2f} abs_b={abs(x['b']):.2f} "
          f"abs_inter_over_abs_add={abs(x['inter'])/abs(x['add']) if x['add'] else float('nan'):.3f}", flush=True)
def arr6(key): return np.array([x[key] for x in rows6],float)
for key in ('A','I','B','a','i','b','add','inter','am','im'):
    summ(f"D5860_dropk5k8 {key}", arr6(key))
inter6,a6,i6,b6,add6,am6,im6=(arr6(x) for x in ('inter','a','i','b','add','am','im'))
for nm,x in [('a',a6),('i',i6),('b',b6),('a_plus_i',add6),('inter',inter6),('alloc_main',am6),('inner_main',im6)]:
    print(f"D5860 STAT {nm} n=6 mean={x.mean():+.2f} sd={x.std(ddof=1):.2f} median={np.median(x):+.2f} min={x.min():+.2f} max={x.max():+.2f} range={x.max()-x.min():.2f} sum={x.sum():+.2f} mean_abs={np.abs(x).mean():.2f} median_abs={np.median(np.abs(x)):.2f}", flush=True)
print(f"D5860 SIGN interaction n_negative={int((inter6<0).sum())}/6 n_positive={int((inter6>0).sum())}/6 n_zero={int((inter6==0).sum())}/6 "
      f"neg_k={','.join(str(x['k']) for x in rows6 if x['inter']<0)} pos_k={','.join(str(x['k']) for x in rows6 if x['inter']>0)} "
      f"ai_same_k={','.join(str(x['k']) for x in rows6 if x['ai']=='same')} ai_opposite_k={','.join(str(x['k']) for x in rows6 if x['ai']=='opposite')} "
      f"offsetting_k={','.join(str(x['k']) for x in rows6 if x['kind']=='offsetting')} amplifying_k={','.join(str(x['k']) for x in rows6 if x['kind']=='amplifying')}", flush=True)
for ai_s in ('same','opposite'):
    for kd in ('offsetting','amplifying'):
        ks=[x['k'] for x in rows6 if x['ai']==ai_s and x['kind']==kd]
        print(f"D5860 CROSSTAB ai_sign={ai_s} interaction_vs_additive={kd} n={len(ks)}/6 k={','.join(map(str,ks)) or 'none'}", flush=True)
for nm,x,y in [('inter_vs_a',inter6,a6),('inter_vs_i',inter6,i6),('inter_vs_a_plus_i',inter6,add6),
               ('inter_vs_alloc_main',inter6,am6),('inter_vs_inner_main',inter6,im6),('inter_vs_b',inter6,b6),
               ('a_vs_i',a6,i6),('a_plus_i_vs_b',add6,b6),('alloc_main_vs_inner_main',am6,im6)]:
    print(f"D5860 CORR {nm} r={corr(x,y):+.3f} n=6 descriptive_only", flush=True)
_vb6,_va6,_vi6,_vinter6=var(b6),var(a6),var(i6),var(inter6)
_parts6=_va6+_vi6+_vinter6+2*cov(a6,i6)+2*cov(a6,inter6)+2*cov(i6,inter6)
assert abs(_vb6-_parts6)<1e-9
print(f"D5860 VARIDENT var_b={_vb6:.4f} var_a={_va6:.4f} var_i={_vi6:.4f} var_inter={_vinter6:.4f} "
      f"2cov_ai={2*cov(a6,i6):+.4f} 2cov_a_inter={2*cov(a6,inter6):+.4f} 2cov_i_inter={2*cov(i6,inter6):+.4f} "
      f"sum_parts={_parts6:.4f} var_a_plus_var_i_plus_var_inter={_va6+_vi6+_vinter6:.4f} "
      f"sd_b={np.std(b6,ddof=1):.2f} sd_a={np.std(a6,ddof=1):.2f} sd_i={np.std(i6,ddof=1):.2f} sd_inter={np.std(inter6,ddof=1):.2f} sd_add={np.std(add6,ddof=1):.2f}", flush=True)
print(f"D5860 NARROW sd_b={np.std(b6,ddof=1):.2f} sd_a={np.std(a6,ddof=1):.2f} sd_i={np.std(i6,ddof=1):.2f} "
      f"var_b_over_var_a={_vb6/_va6:.4f} var_b_over_var_i={_vb6/_vi6:.4f} sd_b_over_sd_a={np.std(b6,ddof=1)/np.std(a6,ddof=1):.3f} sd_b_over_sd_i={np.std(b6,ddof=1)/np.std(i6,ddof=1):.3f} "
      f"var_b_lt_var_a={int(_vb6<_va6)} var_b_lt_var_i={int(_vb6<_vi6)} "
      f"n7_sd_b={np.std(b7,ddof=1):.2f} n7_sd_a={np.std(a7,ddof=1):.2f} n7_sd_i={np.std(i7,ddof=1):.2f} "
      f"n7_var_b_over_var_a={var(b7)/var(a7):.4f} n7_var_b_over_var_i={var(b7)/var(i7):.4f} "
      f"full8_sd_b=1.80 full8_sd_a=3.25 full8_sd_i=2.73 full8_var_b_over_var_a={var(b)/var(a):.4f} full8_var_b_over_var_i={var(b)/var(i):.4f}", flush=True)
ss6=float(((inter6-inter6.mean())**2).sum())
print(f"D5860 SS inter_ss_n6={ss6:.4f} inter_ss_n7={ss7:.4f} ss_ratio_n6_over_n7={ss6/ss7:.4f} inter_ss_full8={ss:.4f} ss_ratio_n6_over_full8={ss6/ss:.4f}", flush=True)
for x in rows6:
    loo=np.array([y['inter'] for y in rows6 if y['k']!=x['k']],float)
    print(f"D5860 LOO6 drop_k={x['k']} inter={x['inter']:+.2f} ss_share_n6={(x['inter']-inter6.mean())**2/ss6:.3f} "
          f"loo5_mean={loo.mean():+.2f} loo5_sd={loo.std(ddof=1):.2f} loo5_n_negative={int((loo<0).sum())}/5", flush=True)
order6=sorted(rows6,key=lambda x:-abs(x['inter']))
print("D5860 RANK abs_inter_desc_n6 " + ' '.join(f"k{x['k']}:{x['inter']:+.2f}" for x in order6), flush=True)
order6ss=sorted(rows6,key=lambda x:-((x['inter']-inter6.mean())**2))
print("D5860 RANK ss_share_n6_desc " + ' '.join(f"k{x['k']}:{(x['inter']-inter6.mean())**2/ss6:.3f}" for x in order6ss), flush=True)
print(f"D5860 MAGNITUDE mean_abs_inter={np.abs(inter6).mean():.2f} median_abs_inter={np.median(np.abs(inter6)):.2f} "
      f"mean_abs_a={np.abs(a6).mean():.2f} mean_abs_i={np.abs(i6).mean():.2f} mean_abs_b={np.abs(b6).mean():.2f} "
      f"mean_abs_add={np.abs(add6).mean():.2f} sum_inter={inter6.sum():+.2f} sum_a={a6.sum():+.2f} sum_i={i6.sum():+.2f} sum_b={b6.sum():+.2f} sum_add={add6.sum():+.2f}", flush=True)
for nm,x7,x6,x8 in [('inter',inter7,inter6,inter),('a',a7,a6,a),('i',i7,i6,i),('b',b7,b6,b),('add',add7,add6,add)]:
    print(f"D5860 DELTA {nm} mean_n7={x7.mean():+.2f} mean_n6={x6.mean():+.2f} delta_mean_n6_minus_n7={x6.mean()-x7.mean():+.2f} "
          f"sd_n7={x7.std(ddof=1):.2f} sd_n6={x6.std(ddof=1):.2f} delta_sd_n6_minus_n7={x6.std(ddof=1)-x7.std(ddof=1):+.2f} "
          f"median_n7={np.median(x7):+.2f} median_n6={np.median(x6):+.2f} "
          f"mean_full8={x8.mean():+.2f} sd_full8={x8.std(ddof=1):.2f} median_full8={np.median(x8):+.2f}", flush=True)
print("NOTE 5860 k8 composition + drop-k5k8 (n=6) only; 7/6 groups, correlations/SS shares/cross-product shares descriptive, no filter/threshold/pass claim; frozen unchanged")



# ================= 5865: new top k3 after dropping k5,k8, then drop k3 too (n=5) =================
# Reuse rows6/inter6/a6/i6/b6/add6/am6/im6/ss6 from D5860 above verbatim. First assert 5860
# key numbers, then (i) decompose k3 (SS share 0.314 within n=6, the new top) a/i/b
# composition: levels, deviations from n=6 means, SS shares per component, cross-product
# numerator shares for cov(a,inter)/cov(i,inter)/cov(a,i), ranks within n=6; (ii) drop k3
# additionally (keep k=1,2,4,6,7, n=5) and recompute interaction + both-change (b/B) sd
# composition, contrasted with n=6 (drop k5,k8), n=7 (drop k5) and full n=8.
# Descriptive only, no filter/threshold.
assert abs(inter6.mean()-(-2.00))<0.005 and abs(inter6.std(ddof=1)-3.72)<0.005 and abs(np.median(inter6)-(-2.83))<0.005
assert int((inter6<0).sum())==4 and int((inter6>0).sum())==2
_sh6={x['k']:(x['inter']-inter6.mean())**2/ss6 for x in rows6}
assert abs(_sh6[3]-0.314)<0.0005 and abs(_sh6[4]-0.271)<0.0005
assert abs(_sh6[6]-0.194)<0.0005 and abs(_sh6[7]-0.194)<0.0005
assert _sh6[3]==max(_sh6.values())
_r3=[x for x in rows6 if x['k']==3][0]
assert abs(_r3['inter']-2.67)<0.005
assert abs(ss6-69.3333)<0.00005 and abs(np.std(b6,ddof=1)-2.02)<0.005
assert abs(np.std(a6,ddof=1)-2.33)<0.005 and abs(np.std(i6,ddof=1)-2.81)<0.005
assert abs(var(b6)-4.0630)<0.00005 and abs(var(a6)-5.4407)<0.00005 and abs(var(i6)-7.9111)<0.00005
assert abs(var(inter6)-13.8667)<0.00005 and abs(2*cov(a6,inter6)-(-11.3333))<0.00005
assert abs(2*cov(i6,inter6)-(-7.0667))<0.00005 and abs(2*cov(a6,i6)-(-4.7556))<0.00005
assert abs(var(b6)/var(a6)-0.7468)<0.00005 and abs(var(b6)/var(i6)-0.5136)<0.00005
print("ASSERT 5860 key numbers reproduced: inter6 mean=-2.00 sd=3.72 median=-2.83 neg=4/6 pos=2/6 ss6=69.3333 ss_share_n6 k3=0.314 k4=0.271 k6=0.194 k7=0.194 k3_inter=+2.67 sd_b6=2.02 sd_a6=2.33 sd_i6=2.81 var_b6=4.0630 var_a6=5.4407 var_i6=7.9111 var_inter6=13.8667 2cov_a_inter6=-11.3333 2cov_i_inter6=-7.0667 2cov_ai6=-4.7556 var_b_over_var_a6=0.7468 var_b_over_var_i6=0.5136", flush=True)
print("DEF5865 after drop k5,k8 (n=6) new top k3 by interaction SS share; decompose k3 a/i/b, then drop k3 too keep k=1,2,4,6,7 (n=5); same z/a/i/b/interaction definitions; offsetting/amplifying same sign rule; report only, no filter", flush=True)
# --- k3 composition within n=6 ---
r3=_r3
print(f"D5865 K3 k=3 z={zD:+.2f} A={r3['A']:+.2f} I={r3['I']:+.2f} B={r3['B']:+.2f} a={r3['a']:+.2f} i={r3['i']:+.2f} b={r3['b']:+.2f} "
      f"additive_pred={r3['A']+r3['I']-zD:+.2f} a_plus_i={r3['add']:+.2f} interaction={r3['inter']:+.2f} alloc_main={r3['am']:+.2f} inner_main={r3['im']:+.2f} "
      f"ai_sign={r3['ai']} interaction_vs_additive={r3['kind']} abs_inter={abs(r3['inter']):.2f} abs_b={abs(r3['b']):.2f} "
      f"abs_inter_over_abs_add={abs(r3['inter'])/abs(r3['add']):.3f}", flush=True)
_comp6=[('A',arr6('A'),r3['A']),('I',arr6('I'),r3['I']),('B',arr6('B'),r3['B']),('a',a6,r3['a']),('i',i6,r3['i']),
        ('b',b6,r3['b']),('add',add6,r3['add']),('inter',inter6,r3['inter']),('alloc_main',am6,r3['am']),('inner_main',im6,r3['im'])]
for nm,x,x3 in _comp6:
    _ss=float(((x-x.mean())**2).sum()); _dev=x3-x.mean()
    _rank_asc=int((x<x3-1e-12).sum())+1; _rank_desc=int((x>x3+1e-12).sum())+1
    print(f"D5865 K3COMP {nm} k3={x3:+.2f} mean_n6={x.mean():+.2f} sd_n6={x.std(ddof=1):.2f} median_n6={np.median(x):+.2f} "
          f"dev_k3={_dev:+.2f} dev_over_sd={_dev/x.std(ddof=1):+.3f} ss_n6={_ss:.4f} ss_k3={_dev**2:.4f} ss_share_k3={_dev**2/_ss:.3f} "
          f"rank_asc={_rank_asc}/6 rank_desc={_rank_desc}/6 min_n6={x.min():+.2f} max_n6={x.max():+.2f} sum_n6={x.sum():+.2f}", flush=True)
for nm,x,y,x3,y3 in [('a_inter',a6,inter6,r3['a'],r3['inter']),('i_inter',i6,inter6,r3['i'],r3['inter']),
                     ('a_i',a6,i6,r3['a'],r3['i']),('add_inter',add6,inter6,r3['add'],r3['inter']),
                     ('a_b',a6,b6,r3['a'],r3['b']),('i_b',i6,b6,r3['i'],r3['b'])]:
    _num=float(((x-x.mean())*(y-y.mean())).sum()); _term=(x3-x.mean())*(y3-y.mean())
    print(f"D5865 K3COVPROD {nm} cov_n6={cov(x,y):+.4f} 2cov_n6={2*cov(x,y):+.4f} crossprod_sum={_num:+.4f} "
          f"k3_term={_term:+.4f} k3_share_of_crossprod_sum={_term/_num if _num else float('nan'):+.3f}", flush=True)
# identity check for k3: b = a+i+inter, and deviation identity dev_b = dev_a+dev_i+dev_inter
assert abs(r3['b']-(r3['a']+r3['i']+r3['inter']))<1e-9
assert abs((r3['b']-b6.mean())-((r3['a']-a6.mean())+(r3['i']-i6.mean())+(r3['inter']-inter6.mean())))<1e-9
print(f"D5865 K3IDENT b={r3['b']:+.2f} a_plus_i={r3['add']:+.2f} inter={r3['inter']:+.2f} "
      f"dev_b={r3['b']-b6.mean():+.2f} dev_a={r3['a']-a6.mean():+.2f} dev_i={r3['i']-i6.mean():+.2f} dev_inter={r3['inter']-inter6.mean():+.2f} "
      f"dev_add={r3['add']-add6.mean():+.2f}", flush=True)
# --- drop k3 additionally: n=5 ---
rows5=[x for x in rows6 if x['k']!=3]
assert [x['k'] for x in rows5]==[1,2,4,6,7]
for x in rows5:
    print(f"D5865 k={x['k']} z={zD:+.2f} A={x['A']:+.2f} I={x['I']:+.2f} B={x['B']:+.2f} a={x['a']:+.2f} i={x['i']:+.2f} b={x['b']:+.2f} "
          f"additive_pred={x['A']+x['I']-zD:+.2f} a_plus_i={x['add']:+.2f} interaction={x['inter']:+.2f} alloc_main={x['am']:+.2f} inner_main={x['im']:+.2f} "
          f"ai_sign={x['ai']} interaction_vs_additive={x['kind']} abs_inter={abs(x['inter']):.2f} abs_b={abs(x['b']):.2f} "
          f"abs_inter_over_abs_add={abs(x['inter'])/abs(x['add']) if x['add'] else float('nan'):.3f}", flush=True)
def arr5(key): return np.array([x[key] for x in rows5],float)
for key in ('A','I','B','a','i','b','add','inter','am','im'):
    summ(f"D5865_dropk5k8k3 {key}", arr5(key))
inter5,a5,i5,b5,add5,am5,im5=(arr5(x) for x in ('inter','a','i','b','add','am','im'))
for nm,x in [('a',a5),('i',i5),('b',b5),('a_plus_i',add5),('inter',inter5),('alloc_main',am5),('inner_main',im5)]:
    print(f"D5865 STAT {nm} n=5 mean={x.mean():+.2f} sd={x.std(ddof=1):.2f} median={np.median(x):+.2f} min={x.min():+.2f} max={x.max():+.2f} range={x.max()-x.min():.2f} sum={x.sum():+.2f} mean_abs={np.abs(x).mean():.2f} median_abs={np.median(np.abs(x)):.2f}", flush=True)
print(f"D5865 SIGN interaction n_negative={int((inter5<0).sum())}/5 n_positive={int((inter5>0).sum())}/5 n_zero={int((inter5==0).sum())}/5 "
      f"neg_k={','.join(str(x['k']) for x in rows5 if x['inter']<0)} pos_k={','.join(str(x['k']) for x in rows5 if x['inter']>0)} "
      f"ai_same_k={','.join(str(x['k']) for x in rows5 if x['ai']=='same')} ai_opposite_k={','.join(str(x['k']) for x in rows5 if x['ai']=='opposite')} "
      f"offsetting_k={','.join(str(x['k']) for x in rows5 if x['kind']=='offsetting')} amplifying_k={','.join(str(x['k']) for x in rows5 if x['kind']=='amplifying')}", flush=True)
for ai_s in ('same','opposite'):
    for kd in ('offsetting','amplifying'):
        ks=[x['k'] for x in rows5 if x['ai']==ai_s and x['kind']==kd]
        print(f"D5865 CROSSTAB ai_sign={ai_s} interaction_vs_additive={kd} n={len(ks)}/5 k={','.join(map(str,ks)) or 'none'}", flush=True)
for nm,x,y in [('inter_vs_a',inter5,a5),('inter_vs_i',inter5,i5),('inter_vs_a_plus_i',inter5,add5),
               ('inter_vs_alloc_main',inter5,am5),('inter_vs_inner_main',inter5,im5),('inter_vs_b',inter5,b5),
               ('a_vs_i',a5,i5),('a_plus_i_vs_b',add5,b5),('alloc_main_vs_inner_main',am5,im5)]:
    print(f"D5865 CORR {nm} r={corr(x,y):+.3f} n=5 descriptive_only", flush=True)
_vb5,_va5,_vi5,_vinter5=var(b5),var(a5),var(i5),var(inter5)
_parts5=_va5+_vi5+_vinter5+2*cov(a5,i5)+2*cov(a5,inter5)+2*cov(i5,inter5)
assert abs(_vb5-_parts5)<1e-9
print(f"D5865 VARIDENT var_b={_vb5:.4f} var_a={_va5:.4f} var_i={_vi5:.4f} var_inter={_vinter5:.4f} "
      f"2cov_ai={2*cov(a5,i5):+.4f} 2cov_a_inter={2*cov(a5,inter5):+.4f} 2cov_i_inter={2*cov(i5,inter5):+.4f} "
      f"sum_parts={_parts5:.4f} var_a_plus_var_i_plus_var_inter={_va5+_vi5+_vinter5:.4f} "
      f"sd_b={np.std(b5,ddof=1):.2f} sd_a={np.std(a5,ddof=1):.2f} sd_i={np.std(i5,ddof=1):.2f} sd_inter={np.std(inter5,ddof=1):.2f} sd_add={np.std(add5,ddof=1):.2f}", flush=True)
print(f"D5865 NARROW sd_b={np.std(b5,ddof=1):.2f} sd_a={np.std(a5,ddof=1):.2f} sd_i={np.std(i5,ddof=1):.2f} "
      f"var_b_over_var_a={_vb5/_va5:.4f} var_b_over_var_i={_vb5/_vi5:.4f} sd_b_over_sd_a={np.std(b5,ddof=1)/np.std(a5,ddof=1):.3f} sd_b_over_sd_i={np.std(b5,ddof=1)/np.std(i5,ddof=1):.3f} "
      f"var_b_lt_var_a={int(_vb5<_va5)} var_b_lt_var_i={int(_vb5<_vi5)} "
      f"n6_sd_b={np.std(b6,ddof=1):.2f} n6_sd_a={np.std(a6,ddof=1):.2f} n6_sd_i={np.std(i6,ddof=1):.2f} "
      f"n6_var_b_over_var_a={var(b6)/var(a6):.4f} n6_var_b_over_var_i={var(b6)/var(i6):.4f} "
      f"n7_sd_b={np.std(b7,ddof=1):.2f} n7_sd_a={np.std(a7,ddof=1):.2f} n7_sd_i={np.std(i7,ddof=1):.2f} "
      f"n7_var_b_over_var_a={var(b7)/var(a7):.4f} n7_var_b_over_var_i={var(b7)/var(i7):.4f} "
      f"full8_sd_b=1.80 full8_sd_a=3.25 full8_sd_i=2.73 full8_var_b_over_var_a={var(b)/var(a):.4f} full8_var_b_over_var_i={var(b)/var(i):.4f}", flush=True)
ss5=float(((inter5-inter5.mean())**2).sum())
print(f"D5865 SS inter_ss_n5={ss5:.4f} inter_ss_n6={ss6:.4f} ss_ratio_n5_over_n6={ss5/ss6:.4f} inter_ss_n7={ss7:.4f} ss_ratio_n5_over_n7={ss5/ss7:.4f} inter_ss_full8={ss:.4f} ss_ratio_n5_over_full8={ss5/ss:.4f}", flush=True)
for x in rows5:
    loo=np.array([y['inter'] for y in rows5 if y['k']!=x['k']],float)
    print(f"D5865 LOO5 drop_k={x['k']} inter={x['inter']:+.2f} ss_share_n5={(x['inter']-inter5.mean())**2/ss5:.3f} "
          f"loo4_mean={loo.mean():+.2f} loo4_sd={loo.std(ddof=1):.2f} loo4_n_negative={int((loo<0).sum())}/4", flush=True)
order5=sorted(rows5,key=lambda x:-abs(x['inter']))
print("D5865 RANK abs_inter_desc_n5 " + ' '.join(f"k{x['k']}:{x['inter']:+.2f}" for x in order5), flush=True)
order5ss=sorted(rows5,key=lambda x:-((x['inter']-inter5.mean())**2))
print("D5865 RANK ss_share_n5_desc " + ' '.join(f"k{x['k']}:{(x['inter']-inter5.mean())**2/ss5:.3f}" for x in order5ss), flush=True)
print(f"D5865 MAGNITUDE mean_abs_inter={np.abs(inter5).mean():.2f} median_abs_inter={np.median(np.abs(inter5)):.2f} "
      f"mean_abs_a={np.abs(a5).mean():.2f} mean_abs_i={np.abs(i5).mean():.2f} mean_abs_b={np.abs(b5).mean():.2f} "
      f"mean_abs_add={np.abs(add5).mean():.2f} sum_inter={inter5.sum():+.2f} sum_a={a5.sum():+.2f} sum_i={i5.sum():+.2f} sum_b={b5.sum():+.2f} sum_add={add5.sum():+.2f}", flush=True)
for nm,x6,x5,x7,x8 in [('inter',inter6,inter5,inter7,inter),('a',a6,a5,a7,a),('i',i6,i5,i7,i),('b',b6,b5,b7,b),('add',add6,add5,add7,add)]:
    print(f"D5865 DELTA {nm} mean_n6={x6.mean():+.2f} mean_n5={x5.mean():+.2f} delta_mean_n5_minus_n6={x5.mean()-x6.mean():+.2f} "
          f"sd_n6={x6.std(ddof=1):.2f} sd_n5={x5.std(ddof=1):.2f} delta_sd_n5_minus_n6={x5.std(ddof=1)-x6.std(ddof=1):+.2f} "
          f"median_n6={np.median(x6):+.2f} median_n5={np.median(x5):+.2f} "
          f"mean_n7={x7.mean():+.2f} sd_n7={x7.std(ddof=1):.2f} median_n7={np.median(x7):+.2f} "
          f"mean_full8={x8.mean():+.2f} sd_full8={x8.std(ddof=1):.2f} median_full8={np.median(x8):+.2f}", flush=True)
print("NOTE 5865 k3 composition + drop-k5k8k3 (n=5) only; 6/5 groups, correlations/SS shares/cross-product shares descriptive, no filter/threshold/pass claim; frozen unchanged")




# ================= 5870: new top k4 after dropping k5,k8,k3, then drop k4 too (n=4) =================
# Reuse rows5/inter5/a5/i5/b5/add5/am5/im5/ss5 from D5865 above verbatim. First assert 5865
# key numbers, then (i) decompose k4 (SS share 0.642 within n=5, the new top) a/i/b
# composition: levels, deviations from n=5 means, SS shares per component, cross-product
# numerator shares, ranks within n=5; (ii) drop k4 additionally (keep k=1,2,6,7, n=4)
# and recompute interaction + both-change (b/B) sd composition, contrasted with n=5,
# n=6, n=7 and full n=8. Descriptive only, no filter/threshold.
assert abs(inter5.mean()-(-2.93))<0.005 and abs(inter5.std(ddof=1)-3.29)<0.005 and abs(np.median(inter5)-(-3.33))<0.005
assert int((inter5<0).sum())==4 and int((inter5>0).sum())==1
_sh5={x['k']:(x['inter']-inter5.mean())**2/ss5 for x in rows5}
assert abs(_sh5[4]-0.642)<0.0005 and abs(_sh5[6]-0.173)<0.0005 and abs(_sh5[7]-0.173)<0.0005
assert abs(_sh5[1]-0.008)<0.0005 and abs(_sh5[2]-0.004)<0.0005
assert _sh5[4]==max(_sh5.values())
_r4=[x for x in rows5 if x['k']==4][0]
assert abs(_r4['inter']-2.33)<0.005
assert abs(ss5-43.2000)<0.00005 and abs(np.std(b5,ddof=1)-2.12)<0.005
assert abs(np.std(a5,ddof=1)-2.58)<0.005 and abs(np.std(i5,ddof=1)-2.26)<0.005
assert abs(var(b5)-4.5000)<0.00005 and abs(var(a5)-6.6444)<0.00005 and abs(var(i5)-5.0889)<0.00005
assert abs(var(inter5)-10.8000)<0.00005 and abs(2*cov(a5,inter5)-(-16.1889))<0.00005
assert abs(2*cov(i5,inter5)-2.3667)<0.00005 and abs(2*cov(a5,i5)-(-4.2111))<0.00005
assert abs(var(b5)/var(a5)-0.6773)<0.00005 and abs(var(b5)/var(i5)-0.8843)<0.00005
print("ASSERT 5865 key numbers reproduced: inter5 mean=-2.93 sd=3.29 median=-3.33 neg=4/5 pos=1/5 ss5=43.2000 ss_share_n5 k4=0.642 k6=0.173 k7=0.173 k1=0.008 k2=0.004 k4_inter=+2.33 sd_b5=2.12 sd_a5=2.58 sd_i5=2.26 var_b5=4.5000 var_a5=6.6444 var_i5=5.0889 var_inter5=10.8000 2cov_a_inter5=-16.1889 2cov_i_inter5=+2.3667 2cov_ai5=-4.2111 var_b_over_var_a5=0.6773 var_b_over_var_i5=0.8843", flush=True)
print("DEF5870 after drop k5,k8,k3 (n=5) new top k4 by interaction SS share; decompose k4 a/i/b, then drop k4 too keep k=1,2,6,7 (n=4); same z/a/i/b/interaction definitions; offsetting/amplifying same sign rule; report only, no filter", flush=True)
r4=_r4
print(f"D5870 K4 k=4 z={zD:+.2f} A={r4['A']:+.2f} I={r4['I']:+.2f} B={r4['B']:+.2f} a={r4['a']:+.2f} i={r4['i']:+.2f} b={r4['b']:+.2f} "
      f"additive_pred={r4['A']+r4['I']-zD:+.2f} a_plus_i={r4['add']:+.2f} interaction={r4['inter']:+.2f} alloc_main={r4['am']:+.2f} inner_main={r4['im']:+.2f} "
      f"ai_sign={r4['ai']} interaction_vs_additive={r4['kind']} abs_inter={abs(r4['inter']):.2f} abs_b={abs(r4['b']):.2f} "
      f"abs_inter_over_abs_add={abs(r4['inter'])/abs(r4['add']):.3f}", flush=True)
_comp5=[('A',arr5('A'),r4['A']),('I',arr5('I'),r4['I']),('B',arr5('B'),r4['B']),('a',a5,r4['a']),('i',i5,r4['i']),
        ('b',b5,r4['b']),('add',add5,r4['add']),('inter',inter5,r4['inter']),('alloc_main',am5,r4['am']),('inner_main',im5,r4['im'])]
for nm,x,x4 in _comp5:
    _ss=float(((x-x.mean())**2).sum()); _dev=x4-x.mean()
    _rank_asc=int((x<x4-1e-12).sum())+1; _rank_desc=int((x>x4+1e-12).sum())+1
    print(f"D5870 K4COMP {nm} k4={x4:+.2f} mean_n5={x.mean():+.2f} sd_n5={x.std(ddof=1):.2f} median_n5={np.median(x):+.2f} "
          f"dev_k4={_dev:+.2f} dev_over_sd={_dev/x.std(ddof=1):+.3f} ss_n5={_ss:.4f} ss_k4={_dev**2:.4f} ss_share_k4={_dev**2/_ss:.3f} "
          f"rank_asc={_rank_asc}/5 rank_desc={_rank_desc}/5 min_n5={x.min():+.2f} max_n5={x.max():+.2f} sum_n5={x.sum():+.2f}", flush=True)
for nm,x,y,x4,y4 in [('a_inter',a5,inter5,r4['a'],r4['inter']),('i_inter',i5,inter5,r4['i'],r4['inter']),
                     ('a_i',a5,i5,r4['a'],r4['i']),('add_inter',add5,inter5,r4['add'],r4['inter']),
                     ('a_b',a5,b5,r4['a'],r4['b']),('i_b',i5,b5,r4['i'],r4['b'])]:
    _num=float(((x-x.mean())*(y-y.mean())).sum()); _term=(x4-x.mean())*(y4-y.mean())
    print(f"D5870 K4COVPROD {nm} cov_n5={cov(x,y):+.4f} 2cov_n5={2*cov(x,y):+.4f} crossprod_sum={_num:+.4f} "
          f"k4_term={_term:+.4f} k4_share_of_crossprod_sum={_term/_num if _num else float('nan'):+.3f}", flush=True)
assert abs(r4['b']-(r4['a']+r4['i']+r4['inter']))<1e-9
assert abs((r4['b']-b5.mean())-((r4['a']-a5.mean())+(r4['i']-i5.mean())+(r4['inter']-inter5.mean())))<1e-9
print(f"D5870 K4IDENT b={r4['b']:+.2f} a_plus_i={r4['add']:+.2f} inter={r4['inter']:+.2f} "
      f"dev_b={r4['b']-b5.mean():+.2f} dev_a={r4['a']-a5.mean():+.2f} dev_i={r4['i']-i5.mean():+.2f} dev_inter={r4['inter']-inter5.mean():+.2f} "
      f"dev_add={r4['add']-add5.mean():+.2f}", flush=True)
rows4=[x for x in rows5 if x['k']!=4]
assert [x['k'] for x in rows4]==[1,2,6,7]
for x in rows4:
    print(f"D5870 k={x['k']} z={zD:+.2f} A={x['A']:+.2f} I={x['I']:+.2f} B={x['B']:+.2f} a={x['a']:+.2f} i={x['i']:+.2f} b={x['b']:+.2f} "
          f"additive_pred={x['A']+x['I']-zD:+.2f} a_plus_i={x['add']:+.2f} interaction={x['inter']:+.2f} alloc_main={x['am']:+.2f} inner_main={x['im']:+.2f} "
          f"ai_sign={x['ai']} interaction_vs_additive={x['kind']} abs_inter={abs(x['inter']):.2f} abs_b={abs(x['b']):.2f} "
          f"abs_inter_over_abs_add={abs(x['inter'])/abs(x['add']) if x['add'] else float('nan'):.3f}", flush=True)
def arr4(key): return np.array([x[key] for x in rows4],float)
for key in ('A','I','B','a','i','b','add','inter','am','im'):
    summ(f"D5870_dropk5k8k3k4 {key}", arr4(key))
inter4,a4,i4,b4,add4,am4,im4=(arr4(x) for x in ('inter','a','i','b','add','am','im'))
for nm,x in [('a',a4),('i',i4),('b',b4),('a_plus_i',add4),('inter',inter4),('alloc_main',am4),('inner_main',im4)]:
    print(f"D5870 STAT {nm} n=4 mean={x.mean():+.2f} sd={x.std(ddof=1):.2f} median={np.median(x):+.2f} min={x.min():+.2f} max={x.max():+.2f} range={x.max()-x.min():.2f} sum={x.sum():+.2f} mean_abs={np.abs(x).mean():.2f} median_abs={np.median(np.abs(x)):.2f}", flush=True)
print(f"D5870 SIGN interaction n_negative={int((inter4<0).sum())}/4 n_positive={int((inter4>0).sum())}/4 n_zero={int((inter4==0).sum())}/4 "
      f"neg_k={','.join(str(x['k']) for x in rows4 if x['inter']<0)} pos_k={','.join(str(x['k']) for x in rows4 if x['inter']>0) or 'none'} "
      f"ai_same_k={','.join(str(x['k']) for x in rows4 if x['ai']=='same')} ai_opposite_k={','.join(str(x['k']) for x in rows4 if x['ai']=='opposite')} "
      f"offsetting_k={','.join(str(x['k']) for x in rows4 if x['kind']=='offsetting')} amplifying_k={','.join(str(x['k']) for x in rows4 if x['kind']=='amplifying') or 'none'}", flush=True)
for ai_s in ('same','opposite'):
    for kd in ('offsetting','amplifying'):
        ks=[x['k'] for x in rows4 if x['ai']==ai_s and x['kind']==kd]
        print(f"D5870 CROSSTAB ai_sign={ai_s} interaction_vs_additive={kd} n={len(ks)}/4 k={','.join(map(str,ks)) or 'none'}", flush=True)
for nm,x,y in [('inter_vs_a',inter4,a4),('inter_vs_i',inter4,i4),('inter_vs_a_plus_i',inter4,add4),
               ('inter_vs_alloc_main',inter4,am4),('inter_vs_inner_main',inter4,im4),('inter_vs_b',inter4,b4),
               ('a_vs_i',a4,i4),('a_plus_i_vs_b',add4,b4),('alloc_main_vs_inner_main',am4,im4)]:
    print(f"D5870 CORR {nm} r={corr(x,y):+.3f} n=4 descriptive_only", flush=True)
_vb4,_va4,_vi4,_vinter4=var(b4),var(a4),var(i4),var(inter4)
_parts4=_va4+_vi4+_vinter4+2*cov(a4,i4)+2*cov(a4,inter4)+2*cov(i4,inter4)
assert abs(_vb4-_parts4)<1e-9
print(f"D5870 VARIDENT var_b={_vb4:.4f} var_a={_va4:.4f} var_i={_vi4:.4f} var_inter={_vinter4:.4f} "
      f"2cov_ai={2*cov(a4,i4):+.4f} 2cov_a_inter={2*cov(a4,inter4):+.4f} 2cov_i_inter={2*cov(i4,inter4):+.4f} "
      f"sum_parts={_parts4:.4f} var_a_plus_var_i_plus_var_inter={_va4+_vi4+_vinter4:.4f} "
      f"sd_b={np.std(b4,ddof=1):.2f} sd_a={np.std(a4,ddof=1):.2f} sd_i={np.std(i4,ddof=1):.2f} sd_inter={np.std(inter4,ddof=1):.2f} sd_add={np.std(add4,ddof=1):.2f}", flush=True)
print(f"D5870 NARROW sd_b={np.std(b4,ddof=1):.2f} sd_a={np.std(a4,ddof=1):.2f} sd_i={np.std(i4,ddof=1):.2f} "
      f"var_b_over_var_a={_vb4/_va4:.4f} var_b_over_var_i={_vb4/_vi4:.4f} sd_b_over_sd_a={np.std(b4,ddof=1)/np.std(a4,ddof=1):.3f} sd_b_over_sd_i={np.std(b4,ddof=1)/np.std(i4,ddof=1):.3f} "
      f"var_b_lt_var_a={int(_vb4<_va4)} var_b_lt_var_i={int(_vb4<_vi4)} "
      f"n5_sd_b={np.std(b5,ddof=1):.2f} n5_sd_a={np.std(a5,ddof=1):.2f} n5_sd_i={np.std(i5,ddof=1):.2f} "
      f"n5_var_b_over_var_a={var(b5)/var(a5):.4f} n5_var_b_over_var_i={var(b5)/var(i5):.4f} "
      f"n6_sd_b={np.std(b6,ddof=1):.2f} n6_sd_a={np.std(a6,ddof=1):.2f} n6_sd_i={np.std(i6,ddof=1):.2f} "
      f"n6_var_b_over_var_a={var(b6)/var(a6):.4f} n6_var_b_over_var_i={var(b6)/var(i6):.4f} "
      f"n7_sd_b={np.std(b7,ddof=1):.2f} n7_sd_a={np.std(a7,ddof=1):.2f} n7_sd_i={np.std(i7,ddof=1):.2f} "
      f"n7_var_b_over_var_a={var(b7)/var(a7):.4f} n7_var_b_over_var_i={var(b7)/var(i7):.4f} "
      f"full8_sd_b=1.80 full8_sd_a=3.25 full8_sd_i=2.73 full8_var_b_over_var_a={var(b)/var(a):.4f} full8_var_b_over_var_i={var(b)/var(i):.4f}", flush=True)
ss4=float(((inter4-inter4.mean())**2).sum())
print(f"D5870 SS inter_ss_n4={ss4:.4f} inter_ss_n5={ss5:.4f} ss_ratio_n4_over_n5={ss4/ss5:.4f} inter_ss_n6={ss6:.4f} ss_ratio_n4_over_n6={ss4/ss6:.4f} inter_ss_n7={ss7:.4f} ss_ratio_n4_over_n7={ss4/ss7:.4f} inter_ss_full8={ss:.4f} ss_ratio_n4_over_full8={ss4/ss:.4f}", flush=True)
for x in rows4:
    loo=np.array([y['inter'] for y in rows4 if y['k']!=x['k']],float)
    print(f"D5870 LOO4 drop_k={x['k']} inter={x['inter']:+.2f} ss_share_n4={(x['inter']-inter4.mean())**2/ss4:.3f} "
          f"loo3_mean={loo.mean():+.2f} loo3_sd={loo.std(ddof=1):.2f} loo3_n_negative={int((loo<0).sum())}/3", flush=True)
order4=sorted(rows4,key=lambda x:-abs(x['inter']))
print("D5870 RANK abs_inter_desc_n4 " + ' '.join(f"k{x['k']}:{x['inter']:+.2f}" for x in order4), flush=True)
order4ss=sorted(rows4,key=lambda x:-((x['inter']-inter4.mean())**2))
print("D5870 RANK ss_share_n4_desc " + ' '.join(f"k{x['k']}:{(x['inter']-inter4.mean())**2/ss4:.3f}" for x in order4ss), flush=True)
print(f"D5870 MAGNITUDE mean_abs_inter={np.abs(inter4).mean():.2f} median_abs_inter={np.median(np.abs(inter4)):.2f} "
      f"mean_abs_a={np.abs(a4).mean():.2f} mean_abs_i={np.abs(i4).mean():.2f} mean_abs_b={np.abs(b4).mean():.2f} "
      f"mean_abs_add={np.abs(add4).mean():.2f} sum_inter={inter4.sum():+.2f} sum_a={a4.sum():+.2f} sum_i={i4.sum():+.2f} sum_b={b4.sum():+.2f} sum_add={add4.sum():+.2f}", flush=True)
for nm,x5,x4,x6,x7,x8 in [('inter',inter5,inter4,inter6,inter7,inter),('a',a5,a4,a6,a7,a),('i',i5,i4,i6,i7,i),('b',b5,b4,b6,b7,b),('add',add5,add4,add6,add7,add)]:
    print(f"D5870 DELTA {nm} mean_n5={x5.mean():+.2f} mean_n4={x4.mean():+.2f} delta_mean_n4_minus_n5={x4.mean()-x5.mean():+.2f} "
          f"sd_n5={x5.std(ddof=1):.2f} sd_n4={x4.std(ddof=1):.2f} delta_sd_n4_minus_n5={x4.std(ddof=1)-x5.std(ddof=1):+.2f} "
          f"median_n5={np.median(x5):+.2f} median_n4={np.median(x4):+.2f} "
          f"mean_n6={x6.mean():+.2f} sd_n6={x6.std(ddof=1):.2f} median_n6={np.median(x6):+.2f} "
          f"mean_n7={x7.mean():+.2f} sd_n7={x7.std(ddof=1):.2f} median_n7={np.median(x7):+.2f} "
          f"mean_full8={x8.mean():+.2f} sd_full8={x8.std(ddof=1):.2f} median_full8={np.median(x8):+.2f}", flush=True)
print("NOTE 5870 k4 composition + drop-k5k8k3k4 (n=4) only; 5/4 groups, correlations/SS shares/cross-product shares descriptive, no filter/threshold/pass claim; frozen unchanged")




# ================= 5875: new top k1 after dropping k5,k8,k3,k4, then drop k1 too (n=3) =================
# Reuse rows4/inter4/a4/i4/b4/add4/am4/im4/ss4 from D5870 above verbatim. First assert 5870
# key numbers, then (i) decompose k1 (SS share 0.431 within n=4, the new top) a/i/b
# composition: levels, deviations from n=4 means, SS shares per component, cross-product
# numerator shares, ranks within n=4; (ii) drop k1 additionally (keep k=2,6,7, n=3)
# and recompute interaction + both-change (b/B) sd composition, contrasted with n=4,
# n=5, n=6, n=7 and full n=8. Descriptive only, no filter/threshold.
assert [x['k'] for x in rows4]==[1,2,6,7]
assert abs(inter4.mean()-(-4.25))<0.005 and abs(inter4.std(ddof=1)-1.69)<0.005 and abs(np.median(inter4)-(-4.50))<0.005
assert int((inter4<0).sum())==4 and int((inter4>0).sum())==0
_sh4={x['k']:(x['inter']-inter4.mean())**2/ss4 for x in rows4}
assert abs(_sh4[1]-0.431)<0.0005 and abs(_sh4[6]-0.235)<0.0005 and abs(_sh4[7]-0.235)<0.0005
assert abs(_sh4[2]-0.099)<0.0005
assert _sh4[1]==max(_sh4.values())
_r1=[x for x in rows4 if x['k']==1][0]
assert abs(_r1['inter']-(-2.33))<0.005
assert abs(ss4-8.5278)<0.00005 and abs(np.std(b4,ddof=1)-1.50)<0.005
assert abs(np.std(a4,ddof=1)-0.74)<0.005 and abs(np.std(i4,ddof=1)-2.18)<0.005
assert abs(var(b4)-2.2500)<0.00005 and abs(var(a4)-0.5463)<0.00005 and abs(var(i4)-4.7685)<0.00005
assert abs(var(inter4)-2.8426)<0.00005 and abs(2*cov(a4,inter4)-(-1.9815))<0.00005
assert abs(2*cov(i4,inter4)-(-6.5000))<0.00005 and abs(2*cov(a4,i4)-2.5741)<0.00005
assert abs(var(b4)/var(a4)-4.1186)<0.00005 and abs(var(b4)/var(i4)-0.4718)<0.00005
print("ASSERT 5870 key numbers reproduced: inter4 mean=-4.25 sd=1.69 median=-4.50 neg=4/4 pos=0/4 ss4=8.5278 ss_share_n4 k1=0.431 k6=0.235 k7=0.235 k2=0.099 k1_inter=-2.33 sd_b4=1.50 sd_a4=0.74 sd_i4=2.18 var_b4=2.2500 var_a4=0.5463 var_i4=4.7685 var_inter4=2.8426 2cov_a_inter4=-1.9815 2cov_i_inter4=-6.5000 2cov_ai4=+2.5741 var_b_over_var_a4=4.1186 var_b_over_var_i4=0.4718", flush=True)
print("DEF5875 after drop k5,k8,k3,k4 (n=4) new top k1 by interaction SS share; decompose k1 a/i/b, then drop k1 too keep k=2,6,7 (n=3); same z/a/i/b/interaction definitions; offsetting/amplifying same sign rule; report only, no filter", flush=True)
r1=_r1
print(f"D5875 K1 k=1 z={zD:+.2f} A={r1['A']:+.2f} I={r1['I']:+.2f} B={r1['B']:+.2f} a={r1['a']:+.2f} i={r1['i']:+.2f} b={r1['b']:+.2f} "
      f"additive_pred={r1['A']+r1['I']-zD:+.2f} a_plus_i={r1['add']:+.2f} interaction={r1['inter']:+.2f} alloc_main={r1['am']:+.2f} inner_main={r1['im']:+.2f} "
      f"ai_sign={r1['ai']} interaction_vs_additive={r1['kind']} abs_inter={abs(r1['inter']):.2f} abs_b={abs(r1['b']):.2f} "
      f"abs_inter_over_abs_add={abs(r1['inter'])/abs(r1['add']):.3f}", flush=True)
_comp4=[('A',arr4('A'),r1['A']),('I',arr4('I'),r1['I']),('B',arr4('B'),r1['B']),('a',a4,r1['a']),('i',i4,r1['i']),
        ('b',b4,r1['b']),('add',add4,r1['add']),('inter',inter4,r1['inter']),('alloc_main',am4,r1['am']),('inner_main',im4,r1['im'])]
for nm,x,x1 in _comp4:
    _ss=float(((x-x.mean())**2).sum()); _dev=x1-x.mean()
    _rank_asc=int((x<x1-1e-12).sum())+1; _rank_desc=int((x>x1+1e-12).sum())+1
    print(f"D5875 K1COMP {nm} k1={x1:+.2f} mean_n4={x.mean():+.2f} sd_n4={x.std(ddof=1):.2f} median_n4={np.median(x):+.2f} "
          f"dev_k1={_dev:+.2f} dev_over_sd={_dev/x.std(ddof=1):+.3f} ss_n4={_ss:.4f} ss_k1={_dev**2:.4f} ss_share_k1={_dev**2/_ss:.3f} "
          f"rank_asc={_rank_asc}/4 rank_desc={_rank_desc}/4 min_n4={x.min():+.2f} max_n4={x.max():+.2f} sum_n4={x.sum():+.2f}", flush=True)
for nm,x,y,x1,y1 in [('a_inter',a4,inter4,r1['a'],r1['inter']),('i_inter',i4,inter4,r1['i'],r1['inter']),
                     ('a_i',a4,i4,r1['a'],r1['i']),('add_inter',add4,inter4,r1['add'],r1['inter']),
                     ('a_b',a4,b4,r1['a'],r1['b']),('i_b',i4,b4,r1['i'],r1['b'])]:
    _num=float(((x-x.mean())*(y-y.mean())).sum()); _term=(x1-x.mean())*(y1-y.mean())
    print(f"D5875 K1COVPROD {nm} cov_n4={cov(x,y):+.4f} 2cov_n4={2*cov(x,y):+.4f} crossprod_sum={_num:+.4f} "
          f"k1_term={_term:+.4f} k1_share_of_crossprod_sum={_term/_num if _num else float('nan'):+.3f}", flush=True)
assert abs(r1['b']-(r1['a']+r1['i']+r1['inter']))<1e-9
assert abs((r1['b']-b4.mean())-((r1['a']-a4.mean())+(r1['i']-i4.mean())+(r1['inter']-inter4.mean())))<1e-9
print(f"D5875 K1IDENT b={r1['b']:+.2f} a_plus_i={r1['add']:+.2f} inter={r1['inter']:+.2f} "
      f"dev_b={r1['b']-b4.mean():+.2f} dev_a={r1['a']-a4.mean():+.2f} dev_i={r1['i']-i4.mean():+.2f} dev_inter={r1['inter']-inter4.mean():+.2f} "
      f"dev_add={r1['add']-add4.mean():+.2f}", flush=True)
rows3=[x for x in rows4 if x['k']!=1]
assert [x['k'] for x in rows3]==[2,6,7]
for x in rows3:
    print(f"D5875 k={x['k']} z={zD:+.2f} A={x['A']:+.2f} I={x['I']:+.2f} B={x['B']:+.2f} a={x['a']:+.2f} i={x['i']:+.2f} b={x['b']:+.2f} "
          f"additive_pred={x['A']+x['I']-zD:+.2f} a_plus_i={x['add']:+.2f} interaction={x['inter']:+.2f} alloc_main={x['am']:+.2f} inner_main={x['im']:+.2f} "
          f"ai_sign={x['ai']} interaction_vs_additive={x['kind']} abs_inter={abs(x['inter']):.2f} abs_b={abs(x['b']):.2f} "
          f"abs_inter_over_abs_add={abs(x['inter'])/abs(x['add']) if x['add'] else float('nan'):.3f}", flush=True)
def arr3(key): return np.array([x[key] for x in rows3],float)
for key in ('A','I','B','a','i','b','add','inter','am','im'):
    summ(f"D5875_dropk5k8k3k4k1 {key}", arr3(key))
inter3,a3,i3,b3,add3,am3,im3=(arr3(x) for x in ('inter','a','i','b','add','am','im'))
for nm,x in [('a',a3),('i',i3),('b',b3),('a_plus_i',add3),('inter',inter3),('alloc_main',am3),('inner_main',im3)]:
    print(f"D5875 STAT {nm} n=3 mean={x.mean():+.2f} sd={x.std(ddof=1):.2f} median={np.median(x):+.2f} min={x.min():+.2f} max={x.max():+.2f} range={x.max()-x.min():.2f} sum={x.sum():+.2f} mean_abs={np.abs(x).mean():.2f} median_abs={np.median(np.abs(x)):.2f}", flush=True)
print(f"D5875 SIGN interaction n_negative={int((inter3<0).sum())}/3 n_positive={int((inter3>0).sum())}/3 n_zero={int((inter3==0).sum())}/3 "
      f"neg_k={','.join(str(x['k']) for x in rows3 if x['inter']<0)} pos_k={','.join(str(x['k']) for x in rows3 if x['inter']>0) or 'none'} "
      f"ai_same_k={','.join(str(x['k']) for x in rows3 if x['ai']=='same')} ai_opposite_k={','.join(str(x['k']) for x in rows3 if x['ai']=='opposite')} "
      f"offsetting_k={','.join(str(x['k']) for x in rows3 if x['kind']=='offsetting')} amplifying_k={','.join(str(x['k']) for x in rows3 if x['kind']=='amplifying') or 'none'}", flush=True)
for ai_s in ('same','opposite'):
    for kd in ('offsetting','amplifying'):
        ks=[x['k'] for x in rows3 if x['ai']==ai_s and x['kind']==kd]
        print(f"D5875 CROSSTAB ai_sign={ai_s} interaction_vs_additive={kd} n={len(ks)}/3 k={','.join(map(str,ks)) or 'none'}", flush=True)
for nm,x,y in [('inter_vs_a',inter3,a3),('inter_vs_i',inter3,i3),('inter_vs_a_plus_i',inter3,add3),
               ('inter_vs_alloc_main',inter3,am3),('inter_vs_inner_main',inter3,im3),('inter_vs_b',inter3,b3),
               ('a_vs_i',a3,i3),('a_plus_i_vs_b',add3,b3),('alloc_main_vs_inner_main',am3,im3)]:
    print(f"D5875 CORR {nm} r={corr(x,y):+.3f} n=3 descriptive_only", flush=True)
_vb3,_va3,_vi3,_vinter3=var(b3),var(a3),var(i3),var(inter3)
_parts3=_va3+_vi3+_vinter3+2*cov(a3,i3)+2*cov(a3,inter3)+2*cov(i3,inter3)
assert abs(_vb3-_parts3)<1e-9
print(f"D5875 VARIDENT var_b={_vb3:.4f} var_a={_va3:.4f} var_i={_vi3:.4f} var_inter={_vinter3:.4f} "
      f"2cov_ai={2*cov(a3,i3):+.4f} 2cov_a_inter={2*cov(a3,inter3):+.4f} 2cov_i_inter={2*cov(i3,inter3):+.4f} "
      f"sum_parts={_parts3:.4f} var_a_plus_var_i_plus_var_inter={_va3+_vi3+_vinter3:.4f} "
      f"sd_b={np.std(b3,ddof=1):.2f} sd_a={np.std(a3,ddof=1):.2f} sd_i={np.std(i3,ddof=1):.2f} sd_inter={np.std(inter3,ddof=1):.2f} sd_add={np.std(add3,ddof=1):.2f}", flush=True)
print(f"D5875 NARROW sd_b={np.std(b3,ddof=1):.2f} sd_a={np.std(a3,ddof=1):.2f} sd_i={np.std(i3,ddof=1):.2f} "
      f"var_b_over_var_a={_vb3/_va3:.4f} var_b_over_var_i={_vb3/_vi3:.4f} sd_b_over_sd_a={np.std(b3,ddof=1)/np.std(a3,ddof=1):.3f} sd_b_over_sd_i={np.std(b3,ddof=1)/np.std(i3,ddof=1):.3f} "
      f"var_b_lt_var_a={int(_vb3<_va3)} var_b_lt_var_i={int(_vb3<_vi3)} "
      f"n4_sd_b={np.std(b4,ddof=1):.2f} n4_sd_a={np.std(a4,ddof=1):.2f} n4_sd_i={np.std(i4,ddof=1):.2f} "
      f"n4_var_b_over_var_a={var(b4)/var(a4):.4f} n4_var_b_over_var_i={var(b4)/var(i4):.4f} "
      f"n5_sd_b={np.std(b5,ddof=1):.2f} n5_sd_a={np.std(a5,ddof=1):.2f} n5_sd_i={np.std(i5,ddof=1):.2f} "
      f"n5_var_b_over_var_a={var(b5)/var(a5):.4f} n5_var_b_over_var_i={var(b5)/var(i5):.4f} "
      f"n6_sd_b={np.std(b6,ddof=1):.2f} n6_sd_a={np.std(a6,ddof=1):.2f} n6_sd_i={np.std(i6,ddof=1):.2f} "
      f"n6_var_b_over_var_a={var(b6)/var(a6):.4f} n6_var_b_over_var_i={var(b6)/var(i6):.4f} "
      f"n7_sd_b={np.std(b7,ddof=1):.2f} n7_sd_a={np.std(a7,ddof=1):.2f} n7_sd_i={np.std(i7,ddof=1):.2f} "
      f"n7_var_b_over_var_a={var(b7)/var(a7):.4f} n7_var_b_over_var_i={var(b7)/var(i7):.4f} "
      f"full8_sd_b=1.80 full8_sd_a=3.25 full8_sd_i=2.73 full8_var_b_over_var_a={var(b)/var(a):.4f} full8_var_b_over_var_i={var(b)/var(i):.4f}", flush=True)
ss3=float(((inter3-inter3.mean())**2).sum())
print(f"D5875 SS inter_ss_n3={ss3:.4f} inter_ss_n4={ss4:.4f} ss_ratio_n3_over_n4={ss3/ss4:.4f} inter_ss_n5={ss5:.4f} ss_ratio_n3_over_n5={ss3/ss5:.4f} inter_ss_n6={ss6:.4f} ss_ratio_n3_over_n6={ss3/ss6:.4f} inter_ss_n7={ss7:.4f} ss_ratio_n3_over_n7={ss3/ss7:.4f} inter_ss_full8={ss:.4f} ss_ratio_n3_over_full8={ss3/ss:.4f}", flush=True)
for x in rows3:
    loo=np.array([y['inter'] for y in rows3 if y['k']!=x['k']],float)
    print(f"D5875 LOO3 drop_k={x['k']} inter={x['inter']:+.2f} ss_share_n3={(x['inter']-inter3.mean())**2/ss3:.3f} "
          f"loo2_mean={loo.mean():+.2f} loo2_sd={loo.std(ddof=1):.2f} loo2_n_negative={int((loo<0).sum())}/2", flush=True)
order3=sorted(rows3,key=lambda x:-abs(x['inter']))
print("D5875 RANK abs_inter_desc_n3 " + ' '.join(f"k{x['k']}:{x['inter']:+.2f}" for x in order3), flush=True)
order3ss=sorted(rows3,key=lambda x:-((x['inter']-inter3.mean())**2))
print("D5875 RANK ss_share_n3_desc " + ' '.join(f"k{x['k']}:{(x['inter']-inter3.mean())**2/ss3:.3f}" for x in order3ss), flush=True)
print(f"D5875 MAGNITUDE mean_abs_inter={np.abs(inter3).mean():.2f} median_abs_inter={np.median(np.abs(inter3)):.2f} "
      f"mean_abs_a={np.abs(a3).mean():.2f} mean_abs_i={np.abs(i3).mean():.2f} mean_abs_b={np.abs(b3).mean():.2f} "
      f"mean_abs_add={np.abs(add3).mean():.2f} sum_inter={inter3.sum():+.2f} sum_a={a3.sum():+.2f} sum_i={i3.sum():+.2f} sum_b={b3.sum():+.2f} sum_add={add3.sum():+.2f}", flush=True)
for nm,x4,x3,x5,x6,x7,x8 in [('inter',inter4,inter3,inter5,inter6,inter7,inter),('a',a4,a3,a5,a6,a7,a),('i',i4,i3,i5,i6,i7,i),('b',b4,b3,b5,b6,b7,b),('add',add4,add3,add5,add6,add7,add)]:
    print(f"D5875 DELTA {nm} mean_n4={x4.mean():+.2f} mean_n3={x3.mean():+.2f} delta_mean_n3_minus_n4={x3.mean()-x4.mean():+.2f} "
          f"sd_n4={x4.std(ddof=1):.2f} sd_n3={x3.std(ddof=1):.2f} delta_sd_n3_minus_n4={x3.std(ddof=1)-x4.std(ddof=1):+.2f} "
          f"median_n4={np.median(x4):+.2f} median_n3={np.median(x3):+.2f} "
          f"mean_n5={x5.mean():+.2f} sd_n5={x5.std(ddof=1):.2f} median_n5={np.median(x5):+.2f} "
          f"mean_n6={x6.mean():+.2f} sd_n6={x6.std(ddof=1):.2f} median_n6={np.median(x6):+.2f} "
          f"mean_n7={x7.mean():+.2f} sd_n7={x7.std(ddof=1):.2f} median_n7={np.median(x7):+.2f} "
          f"mean_full8={x8.mean():+.2f} sd_full8={x8.std(ddof=1):.2f} median_full8={np.median(x8):+.2f}", flush=True)
print("NOTE 5875 k1 composition + drop-k5k8k3k4k1 (n=3) only; 4/3 groups, correlations/SS shares/cross-product shares descriptive, no filter/threshold/pass claim; frozen unchanged")


# ================= 5880: new top k2 within n=3, then drop k2 too (n=2) =================
# Reuse rows3/inter3/a3/i3/b3/add3/am3/im3/ss3 from D5875 above verbatim. First assert 5875
# key numbers, then (i) decompose k2 (SS share 0.667 within n=3, the new top) a/i/b
# composition: levels, deviations from n=3 means, SS shares per component, cross-product
# numerator shares, ranks within n=3; (ii) drop k2 additionally (keep k=6,7, n=2)
# and recompute interaction + both-change (b/B) sd composition, contrasted with n=3,
# n=4, n=5, n=6, n=7 and full n=8. n=2: interaction identical (-5.67,-5.67) so sd_inter=0
# and correlations involving inter are undefined (nan, printed as nan); other n=2 correlations
# are mechanically +/-1. LOO from n=2 leaves n=1 (sd undefined, nan). Descriptive only.
assert [x['k'] for x in rows3]==[2,6,7]
assert abs(inter3.mean()-(-4.89))<0.005 and abs(inter3.std(ddof=1)-1.35)<0.005 and abs(np.median(inter3)-(-5.67))<0.005
assert int((inter3<0).sum())==3 and int((inter3>0).sum())==0
_sh3={x['k']:(x['inter']-inter3.mean())**2/ss3 for x in rows3}
assert abs(_sh3[2]-0.667)<0.0005 and abs(_sh3[6]-0.167)<0.0005 and abs(_sh3[7]-0.167)<0.0005
assert _sh3[2]==max(_sh3.values())
_r2=[x for x in rows3 if x['k']==2][0]
assert abs(_r2['inter']-(-3.33))<0.005
assert abs(ss3-3.6296)<0.00005 and abs(np.std(b3,ddof=1)-1.84)<0.005
assert abs(np.std(a3,ddof=1)-0.88)<0.005 and abs(np.std(i3,ddof=1)-2.34)<0.005
assert abs(var(b3)-3.3704)<0.00005 and abs(var(a3)-0.7778)<0.00005 and abs(var(i3)-5.4815)<0.00005
assert abs(var(inter3)-1.8148)<0.00005 and abs(2*cov(a3,inter3)-(-2.3333))<0.00005
assert abs(2*cov(i3,inter3)-(-5.7037))<0.00005 and abs(2*cov(a3,i3)-3.3333)<0.00005
assert abs(var(b3)/var(a3)-4.3333)<0.00005 and abs(var(b3)/var(i3)-0.6149)<0.00005
print("ASSERT 5875 key numbers reproduced: inter3 mean=-4.89 sd=1.35 median=-5.67 neg=3/3 pos=0/3 ss3=3.6296 ss_share_n3 k2=0.667 k6=0.167 k7=0.167 k2_inter=-3.33 sd_b3=1.84 sd_a3=0.88 sd_i3=2.34 var_b3=3.3704 var_a3=0.7778 var_i3=5.4815 var_inter3=1.8148 2cov_a_inter3=-2.3333 2cov_i_inter3=-5.7037 2cov_ai3=+3.3333 var_b_over_var_a3=4.3333 var_b_over_var_i3=0.6149", flush=True)
print("DEF5880 after drop k5,k8,k3,k4,k1 (n=3) new top k2 by interaction SS share; decompose k2 a/i/b, then drop k2 too keep k=6,7 (n=2); same z/a/i/b/interaction definitions; offsetting/amplifying same sign rule; report only, no filter", flush=True)
r2=_r2
print(f"D5880 K2 k=2 z={zD:+.2f} A={r2['A']:+.2f} I={r2['I']:+.2f} B={r2['B']:+.2f} a={r2['a']:+.2f} i={r2['i']:+.2f} b={r2['b']:+.2f} "
      f"additive_pred={r2['A']+r2['I']-zD:+.2f} a_plus_i={r2['add']:+.2f} interaction={r2['inter']:+.2f} alloc_main={r2['am']:+.2f} inner_main={r2['im']:+.2f} "
      f"ai_sign={r2['ai']} interaction_vs_additive={r2['kind']} abs_inter={abs(r2['inter']):.2f} abs_b={abs(r2['b']):.2f} "
      f"abs_inter_over_abs_add={abs(r2['inter'])/abs(r2['add']):.3f}", flush=True)
_comp3=[('A',arr3('A'),r2['A']),('I',arr3('I'),r2['I']),('B',arr3('B'),r2['B']),('a',a3,r2['a']),('i',i3,r2['i']),
        ('b',b3,r2['b']),('add',add3,r2['add']),('inter',inter3,r2['inter']),('alloc_main',am3,r2['am']),('inner_main',im3,r2['im'])]
for nm,x,x2 in _comp3:
    _ss=float(((x-x.mean())**2).sum()); _dev=x2-x.mean()
    _rank_asc=int((x<x2-1e-12).sum())+1; _rank_desc=int((x>x2+1e-12).sum())+1
    print(f"D5880 K2COMP {nm} k2={x2:+.2f} mean_n3={x.mean():+.2f} sd_n3={x.std(ddof=1):.2f} median_n3={np.median(x):+.2f} "
          f"dev_k2={_dev:+.2f} dev_over_sd={_dev/x.std(ddof=1):+.3f} ss_n3={_ss:.4f} ss_k2={_dev**2:.4f} ss_share_k2={_dev**2/_ss:.3f} "
          f"rank_asc={_rank_asc}/3 rank_desc={_rank_desc}/3 min_n3={x.min():+.2f} max_n3={x.max():+.2f} sum_n3={x.sum():+.2f}", flush=True)
for nm,x,y,x2,y2 in [('a_inter',a3,inter3,r2['a'],r2['inter']),('i_inter',i3,inter3,r2['i'],r2['inter']),
                     ('a_i',a3,i3,r2['a'],r2['i']),('add_inter',add3,inter3,r2['add'],r2['inter']),
                     ('a_b',a3,b3,r2['a'],r2['b']),('i_b',i3,b3,r2['i'],r2['b'])]:
    _num=float(((x-x.mean())*(y-y.mean())).sum()); _term=(x2-x.mean())*(y2-y.mean())
    print(f"D5880 K2COVPROD {nm} cov_n3={cov(x,y):+.4f} 2cov_n3={2*cov(x,y):+.4f} crossprod_sum={_num:+.4f} "
          f"k2_term={_term:+.4f} k2_share_of_crossprod_sum={_term/_num if _num else float('nan'):+.3f}", flush=True)
assert abs(r2['b']-(r2['a']+r2['i']+r2['inter']))<1e-9
assert abs((r2['b']-b3.mean())-((r2['a']-a3.mean())+(r2['i']-i3.mean())+(r2['inter']-inter3.mean())))<1e-9
print(f"D5880 K2IDENT b={r2['b']:+.2f} a_plus_i={r2['add']:+.2f} inter={r2['inter']:+.2f} "
      f"dev_b={r2['b']-b3.mean():+.2f} dev_a={r2['a']-a3.mean():+.2f} dev_i={r2['i']-i3.mean():+.2f} dev_inter={r2['inter']-inter3.mean():+.2f} "
      f"dev_add={r2['add']-add3.mean():+.2f}", flush=True)
rows2=[x for x in rows3 if x['k']!=2]
assert [x['k'] for x in rows2]==[6,7]
for x in rows2:
    print(f"D5880 k={x['k']} z={zD:+.2f} A={x['A']:+.2f} I={x['I']:+.2f} B={x['B']:+.2f} a={x['a']:+.2f} i={x['i']:+.2f} b={x['b']:+.2f} "
          f"additive_pred={x['A']+x['I']-zD:+.2f} a_plus_i={x['add']:+.2f} interaction={x['inter']:+.2f} alloc_main={x['am']:+.2f} inner_main={x['im']:+.2f} "
          f"ai_sign={x['ai']} interaction_vs_additive={x['kind']} abs_inter={abs(x['inter']):.2f} abs_b={abs(x['b']):.2f} "
          f"abs_inter_over_abs_add={abs(x['inter'])/abs(x['add']) if x['add'] else float('nan'):.3f}", flush=True)
def arr2(key): return np.array([x[key] for x in rows2],float)
for key in ('A','I','B','a','i','b','add','inter','am','im'):
    summ(f"D5880_dropk5k8k3k4k1k2 {key}", arr2(key))
inter2,a2,i2,b2,add2,am2,im2=(arr2(x) for x in ('inter','a','i','b','add','am','im'))
for nm,x in [('a',a2),('i',i2),('b',b2),('a_plus_i',add2),('inter',inter2),('alloc_main',am2),('inner_main',im2)]:
    print(f"D5880 STAT {nm} n=2 mean={x.mean():+.2f} sd={x.std(ddof=1):.2f} median={np.median(x):+.2f} min={x.min():+.2f} max={x.max():+.2f} range={x.max()-x.min():.2f} sum={x.sum():+.2f} mean_abs={np.abs(x).mean():.2f} median_abs={np.median(np.abs(x)):.2f}", flush=True)
print(f"D5880 SIGN interaction n_negative={int((inter2<0).sum())}/2 n_positive={int((inter2>0).sum())}/2 n_zero={int((inter2==0).sum())}/2 "
      f"neg_k={','.join(str(x['k']) for x in rows2 if x['inter']<0)} pos_k={','.join(str(x['k']) for x in rows2 if x['inter']>0) or 'none'} "
      f"ai_same_k={','.join(str(x['k']) for x in rows2 if x['ai']=='same')} ai_opposite_k={','.join(str(x['k']) for x in rows2 if x['ai']=='opposite') or 'none'} "
      f"offsetting_k={','.join(str(x['k']) for x in rows2 if x['kind']=='offsetting')} amplifying_k={','.join(str(x['k']) for x in rows2 if x['kind']=='amplifying') or 'none'}", flush=True)
for ai_s in ('same','opposite'):
    for kd in ('offsetting','amplifying'):
        ks=[x['k'] for x in rows2 if x['ai']==ai_s and x['kind']==kd]
        print(f"D5880 CROSSTAB ai_sign={ai_s} interaction_vs_additive={kd} n={len(ks)}/2 k={','.join(map(str,ks)) or 'none'}", flush=True)
for nm,x,y in [('inter_vs_a',inter2,a2),('inter_vs_i',inter2,i2),('inter_vs_a_plus_i',inter2,add2),
               ('inter_vs_alloc_main',inter2,am2),('inter_vs_inner_main',inter2,im2),('inter_vs_b',inter2,b2),
               ('a_vs_i',a2,i2),('a_plus_i_vs_b',add2,b2),('alloc_main_vs_inner_main',am2,im2)]:
    _r=corr(x,y) if x.std(ddof=1)>1e-9 and y.std(ddof=1)>1e-9 else float('nan')
    print(f"D5880 CORR {nm} r={_r:+.3f} n=2 descriptive_only", flush=True)
_vb2,_va2,_vi2,_vinter2=var(b2),var(a2),var(i2),var(inter2)
_parts2=_va2+_vi2+_vinter2+2*cov(a2,i2)+2*cov(a2,inter2)+2*cov(i2,inter2)
assert abs(_vb2-_parts2)<1e-9
print(f"D5880 VARIDENT var_b={_vb2:.4f} var_a={_va2:.4f} var_i={_vi2:.4f} var_inter={_vinter2:.4f} "
      f"2cov_ai={2*cov(a2,i2):+.4f} 2cov_a_inter={2*cov(a2,inter2):+.4f} 2cov_i_inter={2*cov(i2,inter2):+.4f} "
      f"sum_parts={_parts2:.4f} var_a_plus_var_i_plus_var_inter={_va2+_vi2+_vinter2:.4f} "
      f"sd_b={np.std(b2,ddof=1):.2f} sd_a={np.std(a2,ddof=1):.2f} sd_i={np.std(i2,ddof=1):.2f} sd_inter={np.std(inter2,ddof=1):.2f} sd_add={np.std(add2,ddof=1):.2f}", flush=True)
print(f"D5880 NARROW sd_b={np.std(b2,ddof=1):.2f} sd_a={np.std(a2,ddof=1):.2f} sd_i={np.std(i2,ddof=1):.2f} "
      f"var_b_over_var_a={_vb2/_va2:.4f} var_b_over_var_i={_vb2/_vi2:.4f} sd_b_over_sd_a={np.std(b2,ddof=1)/np.std(a2,ddof=1):.3f} sd_b_over_sd_i={np.std(b2,ddof=1)/np.std(i2,ddof=1):.3f} "
      f"var_b_lt_var_a={int(_vb2<_va2)} var_b_lt_var_i={int(_vb2<_vi2)} "
      f"n3_sd_b={np.std(b3,ddof=1):.2f} n3_sd_a={np.std(a3,ddof=1):.2f} n3_sd_i={np.std(i3,ddof=1):.2f} "
      f"n3_var_b_over_var_a={var(b3)/var(a3):.4f} n3_var_b_over_var_i={var(b3)/var(i3):.4f} "
      f"n4_sd_b={np.std(b4,ddof=1):.2f} n4_sd_a={np.std(a4,ddof=1):.2f} n4_sd_i={np.std(i4,ddof=1):.2f} "
      f"n4_var_b_over_var_a={var(b4)/var(a4):.4f} n4_var_b_over_var_i={var(b4)/var(i4):.4f} "
      f"n5_sd_b={np.std(b5,ddof=1):.2f} n5_sd_a={np.std(a5,ddof=1):.2f} n5_sd_i={np.std(i5,ddof=1):.2f} "
      f"n5_var_b_over_var_a={var(b5)/var(a5):.4f} n5_var_b_over_var_i={var(b5)/var(i5):.4f} "
      f"n6_sd_b={np.std(b6,ddof=1):.2f} n6_sd_a={np.std(a6,ddof=1):.2f} n6_sd_i={np.std(i6,ddof=1):.2f} "
      f"n6_var_b_over_var_a={var(b6)/var(a6):.4f} n6_var_b_over_var_i={var(b6)/var(i6):.4f} "
      f"n7_sd_b={np.std(b7,ddof=1):.2f} n7_sd_a={np.std(a7,ddof=1):.2f} n7_sd_i={np.std(i7,ddof=1):.2f} "
      f"n7_var_b_over_var_a={var(b7)/var(a7):.4f} n7_var_b_over_var_i={var(b7)/var(i7):.4f} "
      f"full8_sd_b=1.80 full8_sd_a=3.25 full8_sd_i=2.73 full8_var_b_over_var_a={var(b)/var(a):.4f} full8_var_b_over_var_i={var(b)/var(i):.4f}", flush=True)
ss2=float(((inter2-inter2.mean())**2).sum())
print(f"D5880 SS inter_ss_n2={ss2:.4f} inter_ss_n3={ss3:.4f} ss_ratio_n2_over_n3={ss2/ss3:.4f} inter_ss_n4={ss4:.4f} ss_ratio_n2_over_n4={ss2/ss4:.4f} inter_ss_n5={ss5:.4f} ss_ratio_n2_over_n5={ss2/ss5:.4f} inter_ss_n6={ss6:.4f} ss_ratio_n2_over_n6={ss2/ss6:.4f} inter_ss_n7={ss7:.4f} ss_ratio_n2_over_n7={ss2/ss7:.4f} inter_ss_full8={ss:.4f} ss_ratio_n2_over_full8={ss2/ss:.4f}", flush=True)
for x in rows2:
    loo=np.array([y['inter'] for y in rows2 if y['k']!=x['k']],float)
    print(f"D5880 LOO2 drop_k={x['k']} inter={x['inter']:+.2f} ss_share_n2={float('nan'):.3f} "
          f"loo1_mean={loo.mean():+.2f} loo1_sd={float('nan'):.2f} loo1_n_negative={int((loo<0).sum())}/1", flush=True)
order2=sorted(rows2,key=lambda x:-abs(x['inter']))
print("D5880 RANK abs_inter_desc_n2 " + ' '.join(f"k{x['k']}:{x['inter']:+.2f}" for x in order2), flush=True)
print("D5880 RANK ss_share_n2_desc undefined_ss0 k6/k7_tied_inter=-5.67", flush=True)
print(f"D5880 MAGNITUDE mean_abs_inter={np.abs(inter2).mean():.2f} median_abs_inter={np.median(np.abs(inter2)):.2f} "
      f"mean_abs_a={np.abs(a2).mean():.2f} mean_abs_i={np.abs(i2).mean():.2f} mean_abs_b={np.abs(b2).mean():.2f} "
      f"mean_abs_add={np.abs(add2).mean():.2f} sum_inter={inter2.sum():+.2f} sum_a={a2.sum():+.2f} sum_i={i2.sum():+.2f} sum_b={b2.sum():+.2f} sum_add={add2.sum():+.2f}", flush=True)
for nm,x3,x2,x4,x5,x6,x7,x8 in [('inter',inter3,inter2,inter4,inter5,inter6,inter7,inter),('a',a3,a2,a4,a5,a6,a7,a),('i',i3,i2,i4,i5,i6,i7,i),('b',b3,b2,b4,b5,b6,b7,b),('add',add3,add2,add4,add5,add6,add7,add)]:
    print(f"D5880 DELTA {nm} mean_n3={x3.mean():+.2f} mean_n2={x2.mean():+.2f} delta_mean_n2_minus_n3={x2.mean()-x3.mean():+.2f} "
          f"sd_n3={x3.std(ddof=1):.2f} sd_n2={x2.std(ddof=1):.2f} delta_sd_n2_minus_n3={x2.std(ddof=1)-x3.std(ddof=1):+.2f} "
          f"median_n3={np.median(x3):+.2f} median_n2={np.median(x2):+.2f} "
          f"mean_n4={x4.mean():+.2f} sd_n4={x4.std(ddof=1):.2f} median_n4={np.median(x4):+.2f} "
          f"mean_n5={x5.mean():+.2f} sd_n5={x5.std(ddof=1):.2f} median_n5={np.median(x5):+.2f} "
          f"mean_n6={x6.mean():+.2f} sd_n6={x6.std(ddof=1):.2f} median_n6={np.median(x6):+.2f} "
          f"mean_n7={x7.mean():+.2f} sd_n7={x7.std(ddof=1):.2f} median_n7={np.median(x7):+.2f} "
          f"mean_full8={x8.mean():+.2f} sd_full8={x8.std(ddof=1):.2f} median_full8={np.median(x8):+.2f}", flush=True)
print("NOTE 5880 k2 composition + drop-k5k8k3k4k1k2 (n=2) only; 3/2 groups, correlations/SS shares/cross-product shares descriptive (n=2 inter sd=0, inter correlations undefined), no filter/threshold/pass claim; frozen unchanged")


print(f"BONF neither paired_after p_adj={(18+1)/1001:.5f} p_adj_x548={(18+1)/1001*548:.4f} bonf_capped=1.0000 "
      f"paired_before p_adj={(56+1)/1001:.5f} p_adj_x548={(56+1)/1001*548:.4f} bonf_capped=1.0000 (cumulative trials 548)", flush=True)
print("NOTE 5845/5850/5855/5860/5865/5870/5875/5880 seed-composition only; S/D/M are accounting components of an ex-post in-sample paired-percentile "
      "jump under matched MC reps, not causal effects and not evidence for any delete-day/select-day filter; "
      "alloc-only changes per-seed rep counts so inner streams are same-seed but re-truncated/extended; "
      "no filter proposed, no threshold scanned, frozen rules unchanged, mainboard equal-weight and rolling "
      "OOS not rerun, unverified; cumulative trials 548 unchanged, no new params")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5880')

# ================= 5885: leave-one chain endpoint summary 5850-5880 =================
# Source: verbatim reuse of 5880 engine above (cp 5880_task/run.py, this tail only).
# Chain: full8 -k5(n7) -k8(n6) -k3(n5) -k4(n4) -k1(n3) -k2(n2). Report only, no filter.
# Assert 5880 key numbers first (from 5880 output DELTA/NARROW/STAT lines).
assert [x['k'] for x in rows2]==[6,7]
assert abs(inter2.mean()-(-5.67))<0.005 and abs(inter2.std(ddof=1)-0.00)<0.005
assert abs(np.std(b2,ddof=1)-1.18)<0.005 and abs(np.std(a2,ddof=1)-0.24)<0.005 and abs(np.std(i2,ddof=1)-1.41)<0.005
assert abs(var(b2)/var(a2)-25.0000)<0.00005 and abs(var(b2)/var(i2)-0.6944)<0.00005
assert abs(inter3.mean()-(-4.89))<0.005 and abs(inter3.std(ddof=1)-1.35)<0.005
assert abs(inter.mean()-(-2.33))<0.005 and abs(inter.std(ddof=1)-5.06)<0.005
print("ASSERT5885 5880 key numbers reproduced: n2 k=6,7 inter_mean=-5.67 inter_sd=0.00 sd_b=1.18 sd_a=0.24 sd_i=1.41 var_b/var_a=25.0000 var_b/var_i=0.6944; n3 inter_mean=-4.89 sd=1.35; full8 inter_mean=-2.33 sd=5.06", flush=True)
_stages=[('full8','none',rows,inter,a,i,b,ss),('drop_k5','k5',rows7,inter7,a7,i7,b7,ss7),
 ('drop_k5k8','k5,k8',rows6,inter6,a6,i6,b6,ss6),('drop_k5k8k3','k5,k8,k3',rows5,inter5,a5,i5,b5,ss5),
 ('drop_k5k8k3k4','k5,k8,k3,k4',rows4,inter4,a4,i4,b4,ss4),
 ('drop_k5k8k3k4k1','k5,k8,k3,k4,k1',rows3,inter3,a3,i3,b3,ss3),
 ('drop_k5k8k3k4k1k2','k5,k8,k3,k4,k1,k2',rows2,inter2,a2,i2,b2,ss2)]
# expected chain from 5880 DELTA/NARROW (rounded 2dp / var-ratio 4dp)
_exp={8:(-2.33,5.06,-2.83,1.80,3.25,2.73,0.3079,0.4370),7:(-1.14,4.09,-2.33,1.90,2.83,2.71,0.4509,0.4910),
 6:(-2.00,3.72,-2.83,2.02,2.33,2.81,0.7468,0.5136),5:(-2.93,3.29,-3.33,2.12,2.58,2.26,0.6773,0.8843),
 4:(-4.25,1.69,-4.50,1.50,0.74,2.18,4.1186,0.4718),3:(-4.89,1.35,-5.67,1.84,0.88,2.34,4.3333,0.6149),
 2:(-5.67,0.00,-5.67,1.18,0.24,1.41,25.0000,0.6944)}
for _label,_del,_rows,_inter,_a,_i,_b,_ss in _stages:
    _n=len(_rows); _e=_exp[_n]
    assert abs(_inter.mean()-_e[0])<0.005 and abs(_inter.std(ddof=1)-_e[1])<0.005 and abs(np.median(_inter)-_e[2])<0.005
    assert abs(np.std(_b,ddof=1)-_e[3])<0.005 and abs(np.std(_a,ddof=1)-_e[4])<0.005 and abs(np.std(_i,ddof=1)-_e[5])<0.005
    assert abs(var(_b)/var(_a)-_e[6])<0.00005 and abs(var(_b)/var(_i)-_e[7])<0.00005
    _neg=int((_inter<0).sum()); _pos=int((_inter>0).sum())
    _off=sum(1 for x in _rows if x['kind']=='offsetting'); _amp=sum(1 for x in _rows if x['kind']=='amplifying')
    print(f"D5885 CHAIN stage={_label} deleted={_del} remain_k={','.join(str(x['k']) for x in _rows)} n={_n} "
          f"inter_mean={_inter.mean():+.2f} inter_sd={_inter.std(ddof=1):.2f} inter_median={np.median(_inter):+.2f} "
          f"inter_ss={_ss:.4f} neg={_neg}/{_n} pos={_pos}/{_n} offsetting={_off}/{_n} amplifying={_amp}/{_n} "
          f"sd_b_both={np.std(_b,ddof=1):.2f} sd_a_alloc_only={np.std(_a,ddof=1):.2f} sd_i_inner_only={np.std(_i,ddof=1):.2f} "
          f"var_b_over_var_a={var(_b)/var(_a):.4f} var_b_over_var_i={var(_b)/var(_i):.4f} "
          f"b_narrower_than_a={int(var(_b)<var(_a))} b_narrower_than_i={int(var(_b)<var(_i))} "
          f"b_mean={_b.mean():+.2f} a_mean={_a.mean():+.2f} i_mean={_i.mean():+.2f}", flush=True)
# endpoint degeneracy checks at n=2
assert inter2[0]==inter2[1] or abs(inter2[0]-inter2[1])<1e-9
assert ss2==0.0 or abs(ss2)<1e-12
print(f"D5885 ENDPOINT n=2 remain_k=6,7 inter_k6={rows2[0]['inter']:+.2f} inter_k7={rows2[1]['inter']:+.2f} "
      f"inter_sd=0.00 inter_ss={ss2:.4f} ss_share=undefined corr_inter=undefined_nan "
      f"loo1_mean_both=-5.67 loo1_sd=undefined neg=2/2 offsetting=2/2 "
      f"sd_b=1.18 sd_a=0.24 sd_i=1.41 var_b_over_var_a=25.0000 var_b_over_var_i=0.6944 "
      f"verdict=degenerate_endpoint_no_further_leave_one_information", flush=True)
print("D5885 TREND inter_mean full8=-2.33 n7=-1.14 n6=-2.00 n5=-2.93 n4=-4.25 n3=-4.89 n2=-5.67 monotonic_after_n7=1 inter_sd full8=5.06 n7=4.09 n6=3.72 n5=3.29 n4=1.69 n3=1.35 n2=0.00 monotonic_decreasing=1 sd_b full8=1.80 n7=1.90 n6=2.02 n5=2.12 n4=1.50 n3=1.84 n2=1.18 monotonic=0", flush=True)
print("D5885 NARROW_FLIP b_narrower_than_both full8=1 n7=1 n6=1 n5=1 n4=0 n3=0 n2=0 flip_stage=drop_k4_n4 b_narrower_than_i_all_stages=1 b_narrower_than_a_until_n5=1", flush=True)
print("NOTE 5885 chain summary only; ex-post in-sample MC accounting, deleted-k order is prior top-SS leave-one sequence not a filter; n=2 inter sd=0 makes SS shares/correlations/loo sd undefined; no filter/threshold/pass claim; frozen unchanged; cumulative trials 548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5885')

# ================= 5890: endpoint two-group composition + full-chain 3-arm sd verdict =================
# Source: verbatim reuse of 5885 engine above (cp 5885_task/run.py, this tail only).
# (i) n=2 endpoint k6/k7 per-group a/i/b/interaction composition; (ii) full leave-one
# chain both-change sd vs alloc-only sd vs inner-only sd three-arm contrast, endpoint
# verdict. No new sampling/params. Report only, no filter.
assert [x['k'] for x in rows2]==[6,7]
assert abs(inter2.mean()-(-5.67))<0.005 and abs(inter2.std(ddof=1)-0.00)<0.005 and abs(ss2-0.0000)<0.00005
assert abs(np.std(b2,ddof=1)-1.18)<0.005 and abs(np.std(a2,ddof=1)-0.24)<0.005 and abs(np.std(i2,ddof=1)-1.41)<0.005
assert abs(var(b2)/var(a2)-25.0000)<0.00005 and abs(var(b2)/var(i2)-0.6944)<0.00005
assert abs(a2.mean()-4.17)<0.005 and abs(i2.mean()-2.33)<0.005 and abs(b2.mean()-0.83)<0.005
assert abs(inter.mean()-(-2.33))<0.005 and abs(inter.std(ddof=1)-5.06)<0.005
assert abs(inter3.mean()-(-4.89))<0.005 and abs(inter3.std(ddof=1)-1.35)<0.005
print("ASSERT5890 5885 key numbers reproduced: n2 k=6,7 inter_mean=-5.67 inter_sd=0.00 inter_ss=0.0000 sd_b=1.18 sd_a=0.24 sd_i=1.41 var_b/var_a=25.0000 var_b/var_i=0.6944 a_mean=+4.17 i_mean=+2.33 b_mean=+0.83; n3 inter_mean=-4.89 sd=1.35; full8 inter_mean=-2.33 sd=5.06", flush=True)
print("DEF5890 endpoint n=2 k=6,7 per-group a/i/b/interaction (z=neither D, a=A-z, i=I-z, b=B-z, inter=b-a-i, add=a+i) + full-chain sd_b/sd_a/sd_i three-arm contrast; report only, no filter", flush=True)
for x in rows2:
    assert abs(x['b']-(x['a']+x['i']+x['inter']))<1e-9
    print(f"D5890 GROUP k={x['k']} z={zD:+.2f} A={x['A']:+.2f} I={x['I']:+.2f} B={x['B']:+.2f} "
          f"a={x['a']:+.2f} i={x['i']:+.2f} b={x['b']:+.2f} add_a_plus_i={x['add']:+.2f} inter={x['inter']:+.2f} "
          f"alloc_main={x['am']:+.2f} inner_main={x['im']:+.2f} ai_sign={x['ai']} kind={x['kind']} "
          f"abs_inter={abs(x['inter']):.2f} abs_add={abs(x['add']):.2f} abs_inter_over_abs_add={abs(x['inter'])/abs(x['add']):.3f} "
          f"cancel_share_of_add={-x['inter']/x['add']:.3f} b_over_add={x['b']/x['add']:+.3f}", flush=True)
_r6,_r7=rows2[0],rows2[1]
for _nm in ('A','I','B','a','i','b','add','inter','am','im'):
    print(f"D5890 DIFF {_nm} k6={_r6[_nm]:+.2f} k7={_r7[_nm]:+.2f} k7_minus_k6={_r7[_nm]-_r6[_nm]:+.2f} "
          f"mean_n2={(_r6[_nm]+_r7[_nm])/2:+.2f} sd_n2={np.std([_r6[_nm],_r7[_nm]],ddof=1):.2f} "
          f"var_n2={var(np.array([_r6[_nm],_r7[_nm]],float)):.4f}", flush=True)
assert abs((_r7['b']-_r6['b'])-((_r7['a']-_r6['a'])+(_r7['i']-_r6['i'])+(_r7['inter']-_r6['inter'])))<1e-9
print(f"D5890 DIFFIDENT db_k7_minus_k6={_r7['b']-_r6['b']:+.2f} da={_r7['a']-_r6['a']:+.2f} di={_r7['i']-_r6['i']:+.2f} "
      f"dinter={_r7['inter']-_r6['inter']:+.2f} da_plus_di_plus_dinter={(_r7['a']-_r6['a'])+(_r7['i']-_r6['i'])+(_r7['inter']-_r6['inter']):+.2f} "
      f"abs_db_over_abs_di={abs(_r7['b']-_r6['b'])/abs(_r7['i']-_r6['i']):.3f} abs_da_over_abs_di={abs(_r7['a']-_r6['a'])/abs(_r7['i']-_r6['i']):.3f}", flush=True)
_vb,_va,_vi,_vinter=var(b2),var(a2),var(i2),var(inter2)
_parts=_va+_vi+_vinter+2*cov(a2,i2)+2*cov(a2,inter2)+2*cov(i2,inter2)
assert abs(_vb-_parts)<1e-9 and abs(_vinter)<1e-12
print(f"D5890 ENDVAR var_b={_vb:.4f} var_a={_va:.4f} var_i={_vi:.4f} var_inter={_vinter:.4f} "
      f"2cov_ai={2*cov(a2,i2):+.4f} 2cov_a_inter={2*cov(a2,inter2):+.4f} 2cov_i_inter={2*cov(i2,inter2):+.4f} sum_parts={_parts:.4f} "
      f"sd_b={np.std(b2,ddof=1):.2f} sd_a={np.std(a2,ddof=1):.2f} sd_i={np.std(i2,ddof=1):.2f} sd_inter={np.std(inter2,ddof=1):.2f} sd_add={np.std(add2,ddof=1):.2f} "
      f"var_b_over_var_a={_vb/_va:.4f} var_b_over_var_i={_vb/_vi:.4f} sd_b_over_sd_a={np.std(b2,ddof=1)/np.std(a2,ddof=1):.3f} sd_b_over_sd_i={np.std(b2,ddof=1)/np.std(i2,ddof=1):.3f} "
      f"var_i_share_of_var_b={_vi/_vb:.3f} var_a_share_of_var_b={_va/_vb:.3f} 2cov_ai_share_of_var_b={2*cov(a2,i2)/_vb:+.3f}", flush=True)
# full-chain three-arm sd contrast (reuse _stages/_exp from D5885, re-assert each stage)
for _label,_del,_rows,_inter,_a,_i,_b,_ss in _stages:
    _n=len(_rows); _e=_exp[_n]
    assert abs(np.std(_b,ddof=1)-_e[3])<0.005 and abs(np.std(_a,ddof=1)-_e[4])<0.005 and abs(np.std(_i,ddof=1)-_e[5])<0.005
    assert abs(var(_b)/var(_a)-_e[6])<0.00005 and abs(var(_b)/var(_i)-_e[7])<0.00005
    _order='sd_b<sd_i<sd_a' if np.std(_b,ddof=1)<np.std(_i,ddof=1)<np.std(_a,ddof=1) else (
        'sd_b<sd_a<sd_i' if np.std(_b,ddof=1)<np.std(_a,ddof=1)<np.std(_i,ddof=1) else (
        'sd_a<sd_b<sd_i' if np.std(_a,ddof=1)<np.std(_b,ddof=1)<np.std(_i,ddof=1) else 'other'))
    print(f"D5890 CHAIN3ARM stage={_label} deleted={_del} remain_k={','.join(str(x['k']) for x in _rows)} n={_n} "
          f"sd_b_both={np.std(_b,ddof=1):.2f} sd_a_alloc_only={np.std(_a,ddof=1):.2f} sd_i_inner_only={np.std(_i,ddof=1):.2f} "
          f"var_b={var(_b):.4f} var_a={var(_a):.4f} var_i={var(_i):.4f} "
          f"var_b_over_var_a={var(_b)/var(_a):.4f} var_b_over_var_i={var(_b)/var(_i):.4f} "
          f"b_narrower_than_a={int(var(_b)<var(_a))} b_narrower_than_i={int(var(_b)<var(_i))} order={_order} "
          f"inter_mean={_inter.mean():+.2f} inter_sd={_inter.std(ddof=1):.2f}", flush=True)
print("D5890 VERDICT endpoint_n2 k6_a=+4.33_i=+1.33_b=+0.00_inter=-5.67 k7_a=+4.00_i=+3.33_b=+1.67_inter=-5.67 "
      "da=-0.33 di=+2.00 db=+1.67 dinter=+0.00 sd_b=1.18 sd_a=0.24 sd_i=1.41 var_b/var_a=25.0000 var_b/var_i=0.6944 "
      "b_narrower_than_i_all_chain=1 b_narrower_than_a_only_n_ge_5=1 flip_stage=drop_k4_n4 "
      "endpoint_b_sd_driven_by_i_diff_partly_offset_by_a_diff inter_constant_contributes_no_variance "
      "degenerate_endpoint_no_further_leave_one_information report_only_no_filter", flush=True)
print("NOTE 5890 endpoint two-group composition + full-chain three-arm sd contrast only; ex-post in-sample MC accounting, deleted-k order is prior top-SS leave-one sequence not a filter; n=2 inter sd=0 makes SS shares/correlations/loo sd undefined; no filter/threshold/pass claim; frozen unchanged; cumulative trials 548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5890')

# ================= 5895: offset-rate composition, endpoint vs full leave-one chain =================
# Source: verbatim reuse of 5890 engine above (cp 5890_task/run.py, this tail only).
# Definition (same as 5890 cancel_share_of_add): offset rate r = -inter/(a+i), add=a+i,
# inter=b-a-i. r>0 offsetting (inter opposite sign to add), r=1 exact cancel (b=0),
# 0<r<1 partial, r>1 over-offset (b flips sign vs add), r<0 amplifying (same sign).
# Also report abs ratio |inter|/|add| (5890 abs_inter_over_abs_add) which drops sign.
# Stage aggregates: mean/median/min/max of per-group r; pooled signed rate
# -sum(inter)/sum(add); gross rate sum|inter|/sum|add|. Report only, no filter.
assert [x['k'] for x in rows2]==[6,7]
_r={x['k']:-x['inter']/x['add'] for x in rows}
_absr={x['k']:abs(x['inter'])/abs(x['add']) for x in rows}
assert abs(_r[6]-1.000)<0.0005 and abs(_r[7]-0.773)<0.0005
assert abs(_r[3]-8.000)<0.0005 and abs(_r[4]-(-1.750))<0.0005 and abs(_r[2]-2.500)<0.0005
assert abs(_r[1]-1.000)<0.0005 and abs(_r[5]-1.032)<0.0005 and abs(_r[8]-0.923)<0.0005
print("ASSERT5895 5890 endpoint reproduced: k6 r=1.000 k7 r=0.773; chain anchors k1=1.000 k2=2.500 k3=8.000 k4=-1.750 k5=1.032 k8=0.923", flush=True)
print("DEF5895 r=-inter/(a+i) (5890 cancel_share_of_add); r>0 offset, r=1 exact, 0<r<1 partial, r>1 over-offset, r<0 amplify; absr=|inter|/|add|; pooled=-sum(inter)/sum(add); gross=sum|inter|/sum|add|; report only, no filter", flush=True)
def _cls(v):
    return 'amplify' if v<0 else ('exact' if abs(v-1)<1e-9 else ('partial' if v<1 else 'over'))
for x in rows:
    assert abs(x['b']-(x['add']+x['inter']))<1e-9
    assert abs(x['b']/x['add']-(1-_r[x['k']]))<1e-9
    print(f"D5895 GROUP k={x['k']} a={x['a']:+.2f} i={x['i']:+.2f} add={x['add']:+.2f} inter={x['inter']:+.2f} b={x['b']:+.2f} "
          f"r_offset={_r[x['k']]:+.3f} absr={_absr[x['k']]:.3f} class={_cls(_r[x['k']])} kind={x['kind']} "
          f"b_over_add={x['b']/x['add']:+.3f} in_endpoint={int(x['k'] in (6,7))}", flush=True)
_rank=sorted(rows,key=lambda x:-_r[x['k']])
print("D5895 RANK r_desc "+" ".join(f"k{x['k']}:{_r[x['k']]:+.3f}" for x in _rank), flush=True)
for _label,_del,_rows,_inter,_a,_i,_b,_ss in _stages:
    _n=len(_rows); _rs=np.array([_r[x['k']] for x in _rows],float)
    _adds=np.array([x['add'] for x in _rows],float); _ints=np.array([x['inter'] for x in _rows],float)
    _pooled=-_ints.sum()/_adds.sum(); _gross=np.abs(_ints).sum()/np.abs(_adds).sum()
    _cnt={c:sum(1 for v in _rs if _cls(v)==c) for c in ('amplify','partial','exact','over')}
    print(f"D5895 CHAIN stage={_label} deleted={_del} remain_k={','.join(str(x['k']) for x in _rows)} n={_n} "
          f"r_values={','.join(f'{v:+.3f}' for v in _rs)} r_mean={_rs.mean():+.4f} r_median={np.median(_rs):+.4f} "
          f"r_min={_rs.min():+.3f} r_max={_rs.max():+.3f} r_sd={_rs.std(ddof=1):.4f} "
          f"pooled={_pooled:+.4f} gross={_gross:.4f} sum_add={_adds.sum():+.2f} sum_inter={_ints.sum():+.2f} "
          f"amplify={_cnt['amplify']}/{_n} partial={_cnt['partial']}/{_n} exact={_cnt['exact']}/{_n} over={_cnt['over']}/{_n} "
          f"offset_pos={int((_rs>0).sum())}/{_n}", flush=True)
# endpoint vs chain reference points
_rall=np.array([_r[k] for k in range(1,9)],float); _rend=np.array([_r[6],_r[7]],float)
print(f"D5895 ENDPOINT k6_r={_r[6]:+.3f} k7_r={_r[7]:+.3f} mean={_rend.mean():+.4f} median={np.median(_rend):+.4f} "
      f"pooled={-sum(x['inter'] for x in rows2)/sum(x['add'] for x in rows2):+.4f} "
      f"gross={sum(abs(x['inter']) for x in rows2)/sum(abs(x['add']) for x in rows2):.4f} "
      f"full8_mean={_rall.mean():+.4f} full8_median={np.median(_rall):+.4f} "
      f"k7_rank_asc={int((_rall<_r[7]).sum())+1}/8 k6_tied_at_1.000_k={','.join(str(k) for k in range(1,9) if abs(_r[k]-1)<1e-9)} "
      f"endpoint_both_partial_or_exact=1 endpoint_over=0 endpoint_amplify=0", flush=True)
print("D5895 VERDICT endpoint k6=1.000_exact k7=0.773_partial_lowest_positive_in_chain; chain extremes are k3=8.000_small_denominator_add=-0.33 k2=2.500_over k4=-1.750_only_amplify; "
      "mean_r distorted by k3 until its deletion, median/pooled/gross steadier; endpoint not extreme-high, no over-offset/amplify left; report_only_no_filter", flush=True)
print("NOTE 5895 offset-rate composition only; ex-post in-sample MC accounting, deleted-k order is prior top-SS leave-one sequence not a filter; r undefined if add=0 (no such group; k3 add=-0.33 near-zero inflates r); no filter/threshold/pass claim; frozen unchanged; cumulative trials 548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5895')

# ================= 5900: k3 near-zero denominator composition of r=+8.000 =================
# Source: verbatim reuse of 5895 engine above (cp 5895_task/run.py, this tail only,
# appended after DONE 5895). Question: k3 r=-inter/add=+8.000 -- is it comparable
# to other groups' r, or a near-zero-denominator artefact? Analysis: exact a/i/b/
# add/inter composition of k3, denominator-perturbation sensitivity of r (holding
# inter fixed, pure arithmetic counterfactual), add->0+/- and sign flip, and
# denominator-magnitude / sensitivity contrast vs other k. No new sampling, no new
# parameters, no threshold scan, no filter proposed. Report only.
# First reproduce 5895 key numbers by assert.
_r95={x['k']:-x['inter']/x['add'] for x in rows}
for _k,_v in [(1,1.000),(2,2.500),(3,8.000),(4,-1.750),(5,1.032),(6,1.000),(7,0.773),(8,0.923)]:
    assert abs(_r95[_k]-_v)<0.0005, (_k,_r95[_k])
_rall95=np.array([_r95[k] for k in range(1,9)],float)
assert abs(_rall95.mean()-1.6848)<0.00005 and abs(np.median(_rall95)-1.0000)<0.00005
assert abs((_r95[6]+_r95[7])/2-0.8864)<0.00005
assert abs(-sum(x['inter'] for x in rows)/sum(x['add'] for x in rows)-0.7887)<0.00005
assert abs(sum(abs(x['inter']) for x in rows)/sum(abs(x['add']) for x in rows)-1.1111)<0.00005
print("ASSERT5900 5895 key numbers reproduced: r k1=+1.000 k2=+2.500 k3=+8.000 k4=-1.750 "
      "k5=+1.032 k6=+1.000 k7=+0.773 k8=+0.923 full8_mean=+1.6848 full8_median=+1.0000 "
      "endpoint_mean=+0.8864 pooled_full8=+0.7887 gross_full8=1.1111", flush=True)
print("DEF5900 r=-inter/add, add=a+i, inter=b-a-i (5895 def); sensitivity = arithmetic "
      "perturbation of add holding inter fixed (not re-simulation, no new sampling); "
      "also identity-consistent variant holding b fixed shown for contrast; "
      "report only, no filter, no threshold", flush=True)
_k3=[x for x in rows if x['k']==3][0]
# grid check: all a/i/add/inter/b are multiples of 1/3 (D-accounting grid)
for x in rows:
    for _f in ('a','i','add','inter','b'):
        assert abs(x[_f]*3-round(x[_f]*3))<1e-9, (x['k'],_f,x[_f])
assert abs(_k3['a']-10/3)<1e-9 and abs(_k3['i']-(-11/3))<1e-9
assert abs(_k3['add']-(-1/3))<1e-9 and abs(_k3['inter']-8/3)<1e-9 and abs(_k3['b']-7/3)<1e-9
assert abs(_k3['b']-(_k3['add']+_k3['inter']))<1e-9
_gross_ai=abs(_k3['a'])+abs(_k3['i'])
print(f"D5900 K3 z={zD:+.2f} A={_k3['A']:+.2f} I={_k3['I']:+.2f} B={_k3['B']:+.2f} "
      f"a={_k3['a']:+.4f}(+10/3) i={_k3['i']:+.4f}(-11/3) add={_k3['add']:+.4f}(-1/3) "
      f"inter={_k3['inter']:+.4f}(+8/3) b={_k3['b']:+.4f}(+7/3) r={_r95[3]:+.3f} "
      f"b_over_add={_k3['b']/_k3['add']:+.3f} additive_pred={_k3['A']+_k3['I']-zD:+.2f} "
      f"alloc_main={_k3['am']:+.2f} inner_main={_k3['im']:+.2f} ai_sign={_k3['ai']} kind={_k3['kind']}",
      flush=True)
print(f"D5900 K3CANCEL gross_abs_a_plus_abs_i={_gross_ai:.4f} abs_add={abs(_k3['add']):.4f} "
      f"net_over_gross={abs(_k3['add'])/_gross_ai:.4f} cancelled_share={1-abs(_k3['add'])/_gross_ai:.4f} "
      f"gross_over_net={_gross_ai/abs(_k3['add']):.2f} abs_i_minus_abs_a={abs(_k3['i'])-abs(_k3['a']):+.4f} "
      f"abs_i_over_abs_a={abs(_k3['i'])/abs(_k3['a']):.4f} a_over_abs_add={_k3['a']/abs(_k3['add']):+.2f} "
      f"i_over_abs_add={_k3['i']/abs(_k3['add']):+.2f} inter_over_abs_add={_k3['inter']/abs(_k3['add']):+.2f}",
      flush=True)
# numerator ordinariness: |inter| and |b| ranks among k=1..8
for _f in ('inter','b','a','i'):
    _ord=sorted(rows,key=lambda x:-abs(x[_f]))
    _rank=[x['k'] for x in _ord].index(3)+1
    print(f"D5900 NUMRANK {_f} k3_abs={abs(_k3[_f]):.4f} rank_desc={_rank}/8 "
          f"order="+" ".join(f"k{x['k']}:{abs(x[_f]):.2f}" for x in _ord), flush=True)
# denominator magnitude contrast, all k
_others=[x for x in rows if x['k']!=3]
_absadd_others=np.array([abs(x['add']) for x in _others],float)
for x in sorted(rows,key=lambda x:abs(x['add'])):
    _cr=abs(x['add'])/(abs(x['a'])+abs(x['i']))
    print(f"D5900 DENOM k={x['k']} a={x['a']:+.2f} i={x['i']:+.2f} add={x['add']:+.4f} "
          f"abs_add={abs(x['add']):.4f} abs_add_over_k3={abs(x['add'])/abs(_k3['add']):.2f} "
          f"inter={x['inter']:+.2f} r={_r95[x['k']]:+.3f} "
          f"net_over_gross_ai={_cr:.4f} dist_to_zero={abs(x['add']):.4f} "
          f"grid_steps_to_zero={abs(x['add'])*3:.0f}", flush=True)
print(f"D5900 DENOMSUM k3_abs_add={abs(_k3['add']):.4f} next_smallest_abs_add={_absadd_others.min():.4f} "
      f"(k2,k4) ratio_next_over_k3={_absadd_others.min()/abs(_k3['add']):.2f} "
      f"others_median_abs_add={np.median(_absadd_others):.4f} ratio_median_over_k3={np.median(_absadd_others)/abs(_k3['add']):.2f} "
      f"others_mean_abs_add={_absadd_others.mean():.4f} ratio_mean_over_k3={_absadd_others.mean()/abs(_k3['add']):.2f} "
      f"max_abs_add={_absadd_others.max():.4f}(k5) ratio_max_over_k3={_absadd_others.max()/abs(_k3['add']):.2f} "
      f"k3_net_over_gross={abs(_k3['add'])/_gross_ai:.4f} next_lowest_net_over_gross="
      f"{min(abs(x['add'])/(abs(x['a'])+abs(x['i'])) for x in _others):.4f}(k4)", flush=True)
# local sensitivity: dr/dadd = inter/add^2 ; elasticity (add/r)*dr/dadd = -1 identically
for x in sorted(rows,key=lambda x:-abs(x['inter']/x['add']**2)):
    _d=x['inter']/x['add']**2
    print(f"D5900 DERIV k={x['k']} dr_dadd={_d:+.4f} abs_dr_dadd={abs(_d):.4f} "
          f"abs_dr_dadd_over_k3={abs(_d)/abs(_k3['inter']/_k3['add']**2):.4f} "
          f"r_change_per_plus_0.01_add_approx={_d*0.01:+.4f}", flush=True)
assert abs(_k3['inter']/_k3['add']**2-24.0)<1e-9
# finite perturbations of add, inter held fixed; plus identity-consistent (b fixed)
def _cls5900(v):
    return 'amplify' if v<0 else ('exact' if abs(v-1)<1e-9 else ('partial' if v<1 else 'over'))
for _delta in (-1.0,-2/3,-1/3,-1/6,-0.01,0.0,0.01,1/6,1/3,2/3,1.0):
    _add2=_k3['add']+_delta
    if abs(_add2)<1e-12:
        print(f"D5900 PERTURB delta_add={_delta:+.4f} add_new={_add2:+.4f} r=undefined_div0 "
              f"left_limit=+inf right_limit=-inf class=undefined sign_flip_point=1", flush=True)
    else:
        _r2=-_k3['inter']/_add2
        _r_id=-(_k3['inter']-_delta)/_add2  # b fixed: inter' = inter-delta
        print(f"D5900 PERTURB delta_add={_delta:+.4f} add_new={_add2:+.4f} r={_r2:+.4f} "
              f"delta_r={_r2-_r95[3]:+.4f} class={_cls5900(_r2)} "
              f"r_identity_consistent_b_fixed={_r_id:+.4f}", flush=True)
# add -> 0 from both sides (inter fixed at +8/3)
for _eps in (1/6,0.01,0.001):
    print(f"D5900 NEARZERO eps={_eps:.4f} add=-eps r={-_k3['inter']/(-_eps):+.4f} "
          f"add=+eps r={-_k3['inter']/_eps:+.4f} abs_r={abs(_k3['inter']/_eps):.4f}", flush=True)
# same +/-1/6 and +/-0.01 perturbation applied to every k (inter fixed): r swing width
for _delta in (0.01,1/6,1/3):
    _parts=[]
    for x in rows:
        _lo=-x['inter']/(x['add']-_delta) if abs(x['add']-_delta)>1e-12 else float('inf')
        _hi=-x['inter']/(x['add']+_delta) if abs(x['add']+_delta)>1e-12 else float('inf')
        _parts.append(f"k{x['k']}:r{_r95[x['k']]:+.3f}->[{_lo:+.3f},{_hi:+.3f}]width={abs(_hi-_lo):.3f}")
    print(f"D5900 PERTURB_ALL delta_pm={_delta:.4f} "+" ".join(_parts), flush=True)
# equivalence: how large |add| (same sign, inter fixed) would k3 need for r to
# match other groups' r -- descriptive algebra, not a threshold/filter
for _k in (2,5,6,7):
    _add_needed=-_k3['inter']/_r95[_k]
    print(f"D5900 EQUIV match_r_of_k{_k}={_r95[_k]:+.3f} add_needed={_add_needed:+.4f} "
          f"delta_from_k3_add={_add_needed-_k3['add']:+.4f} "
          f"abs_add_needed_over_k3_abs_add={abs(_add_needed)/abs(_k3['add']):.2f}", flush=True)
print("D5900 VERDICT k3_r=+8.000_not_comparable: numerator ordinary "
      "(|inter|=2.67 rank 6/8 desc, |b|=2.33), denominator is residual of near-cancellation "
      "a=+3.33 vs i=-3.67 (net/gross=0.0476, 95.24% cancelled, gross/net=21.00), "
      "|add|=0.33 is 4.00x smaller than next-smallest (k2/k4 1.33), 13.00x below others-median, "
      "one 1/3 grid step from zero/sign-flip; dr/dadd=+24.00 (12.80x next-largest |dr/dadd| k2 1.88); "
      "add+1/6 -> r=+16.000, add-1/6 -> r=+5.333, add+1/3 -> undefined, add+2/3 -> r=-8.000 "
      "(class flips over->amplify); r=8 measures denominator smallness, not offset strength; "
      "report_only_no_filter", flush=True)
print("NOTE 5900 k3 near-zero-denominator composition + arithmetic perturbation sensitivity only; "
      "perturbations hold inter fixed (identity-consistent b-fixed variant also printed) and are "
      "not re-simulations or attainable-state claims (+/-0.01 is off the 1/3 D-grid, shown for "
      "continuity); ex-post in-sample MC accounting, not causal, not a delete/select filter; "
      "no filter/threshold/pass claim; frozen unchanged; cumulative trials 548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5900')

# ================= 5905: add net/gross full-chain contrast =================
# Source: verbatim reuse of 5900 engine above (cp 5900_task/run.py, this tail only,
# appended after DONE 5900). Question: 5900 k3 net/gross=|add|/(|a|+|i|)=0.0476
# vs every group k=1..8 net/gross and |add| grid-distance to zero (D grid step
# 1/3, grid_dist=|add|/(1/3)), sorted against k3; endpoint verdict = where
# k6/k7 sit in the full chain on these two measures. Definitions: add=a+i,
# gross=|a|+|i|, net_gross=|add|/gross, cancelled=1-net_gross, gross_net=
# gross/|add|. net_gross=1 iff a,i same sign (no zero a/i here); <1 iff
# opposite sign, then net_gross=||a|-|i||/(|a|+|i|). No new sampling, no new
# parameters, no threshold scan, no filter proposed. Report only.
# First reproduce 5900 key numbers by assert.
_r00={x['k']:-x['inter']/x['add'] for x in rows}
for _k,_v in [(1,1.000),(2,2.500),(3,8.000),(4,-1.750),(5,1.032),(6,1.000),(7,0.773),(8,0.923)]:
    assert abs(_r00[_k]-_v)<0.0005, (_k,_r00[_k])
_k3_05=[x for x in rows if x['k']==3][0]
assert abs(_k3_05['a']-10/3)<1e-9 and abs(_k3_05['i']-(-11/3))<1e-9
assert abs(_k3_05['add']-(-1/3))<1e-9 and abs(_k3_05['inter']-8/3)<1e-9
assert abs(abs(_k3_05['add'])/(abs(_k3_05['a'])+abs(_k3_05['i']))-0.0476)<0.00005
assert abs(_k3_05['inter']/_k3_05['add']**2-24.0)<1e-9
_absadd_others05=np.array([abs(x['add']) for x in rows if x['k']!=3],float)
assert abs(_absadd_others05.min()-4/3)<1e-9
assert abs(_absadd_others05.min()/abs(_k3_05['add'])-4.00)<1e-9
assert abs(np.median(_absadd_others05)/abs(_k3_05['add'])-13.00)<1e-9
assert abs(min(abs(x['add'])/(abs(x['a'])+abs(x['i'])) for x in rows if x['k']!=3)-0.2500)<0.00005
print("ASSERT5905 5900 key numbers reproduced: r k1=+1.000 k2=+2.500 k3=+8.000 k4=-1.750 "
      "k5=+1.032 k6=+1.000 k7=+0.773 k8=+0.923 k3 a=+10/3 i=-11/3 add=-1/3 inter=+8/3 "
      "k3_net_gross=0.0476 next_lowest_net_gross=0.2500(k4) dr_dadd_k3=+24.00 "
      "next_smallest_abs_add=1.3333 ratio_next_over_k3=4.00 ratio_others_median_over_k3=13.00",
      flush=True)
print("DEF5905 add=a+i gross=|a|+|i| net_gross=|add|/gross cancelled=1-net_gross "
      "gross_net=gross/|add| grid_dist_to_zero=|add|/(1/3)=|add|*3 (D grid step 1/3); "
      "net_gross=1 iff a,i same sign, <1 iff opposite; report only, no filter, no threshold",
      flush=True)
# per-group full chain k=1..8, exact fractions on the 1/3 grid
_ng={}
for x in rows:
    for _f in ('a','i','add','inter','b'):
        assert abs(x[_f]*3-round(x[_f]*3))<1e-9, (x['k'],_f,x[_f])
    assert abs(x['add']-(x['a']+x['i']))<1e-9
    _gross=abs(x['a'])+abs(x['i']); _ngv=abs(x['add'])/_gross; _ng[x['k']]=_ngv
    _grid=abs(x['add'])*3; _gross_steps=round(_gross*3)
    assert abs(_grid-round(_grid))<1e-9
    assert abs(_ngv-round(_grid)/_gross_steps)<1e-9
    _same=int((x['a']>0)==(x['i']>0))
    assert (_ngv==1.0)==bool(_same)
    _bal=min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i']))
    print(f"D5905 GROUP k={x['k']} a={x['a']:+.4f} i={x['i']:+.4f} add={x['add']:+.4f} "
          f"gross={_gross:.4f} abs_add={abs(x['add']):.4f} net_gross={_ngv:.4f} "
          f"net_gross_frac={int(round(_grid))}/{_gross_steps} cancelled={1-_ngv:.4f} "
          f"gross_net={_gross/abs(x['add']):.4f} grid_dist={_grid:.0f} "
          f"ai_same_sign={_same} balance_min_over_max={_bal:.4f} "
          f"inter={x['inter']:+.4f} r={_r00[x['k']]:+.3f} in_endpoint={int(x['k'] in (6,7))}",
          flush=True)
# sorted contrasts against k3: net_gross ascending, grid_dist ascending
_ng_k3=_ng[3]; _grid_k3=abs(_k3_05['add'])*3
_ord_ng=sorted(rows,key=lambda x:(_ng[x['k']],x['k']))
print("D5905 RANK net_gross_asc "+" ".join(
    f"k{x['k']}:{_ng[x['k']]:.4f}(x{_ng[x['k']]/_ng_k3:.2f}_vs_k3)" for x in _ord_ng), flush=True)
_ord_grid=sorted(rows,key=lambda x:(abs(x['add'])*3,x['k']))
print("D5905 RANK grid_dist_asc "+" ".join(
    f"k{x['k']}:{abs(x['add'])*3:.0f}(x{abs(x['add'])*3/_grid_k3:.2f}_vs_k3)" for x in _ord_grid),
    flush=True)
_ord_gross=sorted(rows,key=lambda x:(-(abs(x['a'])+abs(x['i'])),x['k']))
print("D5905 RANK gross_desc "+" ".join(
    f"k{x['k']}:{abs(x['a'])+abs(x['i']):.2f}" for x in _ord_gross), flush=True)
_ng_all=np.array([_ng[k] for k in range(1,9)],float)
_ng_oth=np.array([_ng[k] for k in range(1,9) if k!=3],float)
_grid_all=np.array([abs(x['add'])*3 for x in rows],float)
_grid_oth=np.array([abs(x['add'])*3 for x in rows if x['k']!=3],float)
print(f"D5905 SUM k3_net_gross={_ng_k3:.4f} next_lowest={_ng_oth.min():.4f}(k4) "
      f"ratio_next_over_k3={_ng_oth.min()/_ng_k3:.2f} others_median_net_gross={np.median(_ng_oth):.4f} "
      f"ratio_median_over_k3={np.median(_ng_oth)/_ng_k3:.2f} others_mean_net_gross={_ng_oth.mean():.4f} "
      f"full8_mean_net_gross={_ng_all.mean():.4f} full8_median_net_gross={np.median(_ng_all):.4f} "
      f"same_sign_net_gross_1_count={int((_ng_all==1.0).sum())}/8(k5,k6,k7,k8) "
      f"opposite_sign_count={int((_ng_all<1.0).sum())}/8(k1,k2,k3,k4) "
      f"pooled_sum_abs_add_over_sum_gross={sum(abs(x['add']) for x in rows)/sum(abs(x['a'])+abs(x['i']) for x in rows):.4f} "
      f"(99/145) k3_grid_dist={_grid_k3:.0f} next_smallest_grid={_grid_oth.min():.0f}(k2,k4) "
      f"ratio_next_grid_over_k3={_grid_oth.min()/_grid_k3:.2f} others_median_grid={np.median(_grid_oth):.0f} "
      f"ratio_median_grid_over_k3={np.median(_grid_oth)/_grid_k3:.2f} max_grid={_grid_oth.max():.0f}(k5) "
      f"ratio_max_grid_over_k3={_grid_oth.max()/_grid_k3:.2f}", flush=True)
# leave-one chain stages (prior top-SS deletion order, not a net/gross filter):
# stage aggregates of net_gross / grid_dist, endpoint n=2 last
for _label,_del,_rows,_inter,_a,_i,_b,_ss in _stages:
    _n=len(_rows); _ngs=np.array([_ng[x['k']] for x in _rows],float)
    _grids=np.array([abs(x['add'])*3 for x in _rows],float)
    _pool=sum(abs(x['add']) for x in _rows)/sum(abs(x['a'])+abs(x['i']) for x in _rows)
    print(f"D5905 CHAIN stage={_label} deleted={_del} remain_k={','.join(str(x['k']) for x in _rows)} n={_n} "
          f"net_gross_values={','.join(f'{v:.4f}' for v in _ngs)} mean={_ngs.mean():.4f} "
          f"median={np.median(_ngs):.4f} min={_ngs.min():.4f} max={_ngs.max():.4f} "
          f"pooled_sum_abs_add_over_sum_gross={_pool:.4f} "
          f"grid_dist_values={','.join(f'{v:.0f}' for v in _grids)} min_grid={_grids.min():.0f} "
          f"median_grid={np.median(_grids):.1f} net_gross_1_count={int((_ngs==1.0).sum())}/{_n}",
          flush=True)
# endpoint k6/k7 position in full chain
for _k in (6,7):
    _x=[x for x in rows if x['k']==_k][0]
    _rank_ng_asc=int((_ng_all<_ng[_k]).sum())+1
    _tie_ng=','.join(str(k) for k in range(1,9) if _ng[k]==_ng[_k])
    _rank_grid_asc=int((_grid_all<abs(_x['add'])*3).sum())+1
    _rank_grid_desc=int((_grid_all>abs(_x['add'])*3).sum())+1
    print(f"D5905 ENDPOINT k={_k} a={_x['a']:+.4f} i={_x['i']:+.4f} add={_x['add']:+.4f} "
          f"gross={abs(_x['a'])+abs(_x['i']):.4f} net_gross={_ng[_k]:.4f} cancelled=0.0000 "
          f"gross_net=1.0000 grid_dist={abs(_x['add'])*3:.0f} "
          f"net_gross_over_k3={_ng[_k]/_ng_k3:.2f} grid_over_k3={abs(_x['add'])*3/_grid_k3:.2f} "
          f"net_gross_rank_asc={_rank_ng_asc}/8 tied_at_1.0000_k={_tie_ng} "
          f"grid_rank_asc={_rank_grid_asc}/8 grid_rank_desc={_rank_grid_desc}/8 "
          f"r={_r00[_k]:+.3f} inter={_x['inter']:+.4f}", flush=True)
_ng_end=np.array([_ng[6],_ng[7]],float)
print(f"D5905 ENDPOINTSUM k6k7_mean_net_gross={_ng_end.mean():.4f} min={_ng_end.min():.4f} "
      f"pooled_sum_abs_add_over_sum_gross={sum(abs(x['add']) for x in rows2)/sum(abs(x['a'])+abs(x['i']) for x in rows2):.4f} "
      f"min_grid={min(abs(x['add'])*3 for x in rows2):.0f}(k6) max_grid={max(abs(x['add'])*3 for x in rows2):.0f}(k7) "
      f"full8_max_grid=31(k5) endpoint_both_same_sign=1 endpoint_both_net_gross_1=1 "
      f"endpoint_unique_max_net_gross=0 tied_with_k5_k8=1 endpoint_max_grid=0", flush=True)
print("D5905 VERDICT k3_isolated_low: net_gross k3=0.0476(1/21) rank1/8 asc, next k4=0.2500(5.25x), "
      "k2=0.3333(7.00x), k1=0.5385(11.31x), k5=k6=k7=k8=1.0000(21.00x, same-sign no cancellation); "
      "grid_dist k3=1, next k2=k4=4(4.00x), k1=7, k8=13, k6=17, k7=22, k5=31; "
      "endpoint k6/k7 both net_gross=1.0000 tied-max with k5/k8 (not unique), grid 17/22 "
      "(desc rank 3/8 and 2/8, below k5=31), add=gross so r denominator is main-effect scale "
      "unlike k3 residual; net_gross<1 exactly the opposite-sign groups k1-k4, ordering within "
      "them is magnitude balance (k3 balance 0.9091 closest to equal); descriptive position only, "
      "no threshold/filter inferred; report_only_no_filter", flush=True)
print("NOTE 5905 add net/gross + grid-distance full-chain contrast only; ex-post in-sample MC "
      "accounting, deleted-k order is prior top-SS leave-one sequence not a filter; "
      "net_gross/grid_dist are descriptive denominator diagnostics, no cut-off proposed; "
      "no filter/threshold/pass claim; frozen unchanged; cumulative trials 548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5905')

# ================= 5910: k5 grid_dist 31 composition =================
# Source: verbatim reuse of 5905 engine above (cp 5905_task/run.py, this tail
# only, appended after DONE 5905). Question: 5905 found |add| grid_dist max
# is k5=31 and net_gross=1.0000 for the same-sign groups k5/k6/k7/k8.
# Decompose k5 a/i/b (b=add+inter), a/i shares and balance, contrast each
# same-sign group, and account for why grid 31 is the full-chain maximum
# (same sign and both magnitudes large vs the other same-sign groups).
# Interaction cancellation rate = |inter|/|add| (=|r|, r=-inter/add);
# residual share = |b|/|add|. Descriptive only: no new sampling, no new
# parameters, no threshold scan, no filter proposed. Report only.
# First reproduce 5905 key numbers by assert.
_by10={x['k']:x for x in rows}
def _gross10(x): return abs(x['a'])+abs(x['i'])
def _ng10(x): return abs(x['add'])/_gross10(x)
def _grid10(x): return abs(x['add'])*3
def _r10(x): return -x['inter']/x['add']
_k5_10=_by10[5]
assert abs(_k5_10['a']-7.33)<0.005 and abs(_k5_10['a']-22/3)<1e-9
assert abs(_k5_10['i']-3.00)<1e-9
assert abs(_k5_10['add']-10.33)<0.005 and abs(_k5_10['add']-31/3)<1e-9
assert abs(_gross10(_k5_10)-10.33)<0.005 and abs(_gross10(_k5_10)-31/3)<1e-9
assert abs(_ng10(_k5_10)-1.0000)<1e-12
assert abs(_grid10(_k5_10)-31)<1e-9
assert abs(_k5_10['inter']-(-10.67))<0.005 and abs(_k5_10['inter']-(-32/3))<1e-9
assert abs(_r10(_k5_10)-1.032)<0.0005
for _k in (5,6,7,8):
    assert abs(_ng10(_by10[_k])-1.0000)<1e-12, _k
    assert (_by10[_k]['a']>0)==(_by10[_k]['i']>0), _k
assert abs(_grid10(_k5_10)-max(_grid10(x) for x in rows))<1e-9
print("ASSERT5910 5905 key numbers reproduced: k5 a=+7.33 i=+3.00 add=+10.33 "
      "gross=10.33 net_gross=1.0000 grid_dist=31 inter=-10.67 r=+1.032; "
      "same-sign k5/k6/k7/k8 net_gross all 1.0000; k5 grid_dist full-chain max",
      flush=True)
print("DEF5910 b=add+inter (=a+i+inter); a_share=|a|/gross i_share=|i|/gross "
      "balance=min(|a|,|i|)/max(|a|,|i|); grid steps: a_steps=|a|*3 i_steps=|i|*3 "
      "(same-sign grid_dist=a_steps+i_steps); inter_cancel_rate=|inter|/|add|=|r| "
      "residual_b_share=|b|/|add|; report only, no filter, no threshold", flush=True)
for x in rows:
    assert abs(x['b']-(x['add']+x['inter']))<1e-9, x['k']
    assert abs(x['add']-(x['a']+x['i']))<1e-9, x['k']
# k5 item-by-item composition
_x=_k5_10; _g=_gross10(_x)
print(f"D5910 K5 k=5 a={_x['a']:+.4f} i={_x['i']:+.4f} add={_x['add']:+.4f} "
      f"gross={_g:.4f} net_gross={_ng10(_x):.4f} grid_dist={_grid10(_x):.0f} "
      f"inter={_x['inter']:+.4f} r={_r10(_x):+.3f} b={_x['b']:+.4f} "
      f"a_steps={abs(_x['a'])*3:.0f} i_steps={abs(_x['i'])*3:.0f} "
      f"a_share={abs(_x['a'])/_g:.4f} i_share={abs(_x['i'])/_g:.4f} "
      f"balance_min_over_max={min(abs(_x['a']),abs(_x['i']))/max(abs(_x['a']),abs(_x['i'])):.4f} "
      f"abs_a_over_abs_i={abs(_x['a'])/abs(_x['i']):.4f} "
      f"inter_cancel_rate={abs(_x['inter'])/abs(_x['add']):.4f} "
      f"residual_b_share={abs(_x['b'])/abs(_x['add']):.4f} "
      f"inter_opposite_sign_to_add={int((_x['inter']>0)!=(_x['add']>0))} "
      f"b_same_sign_as_add={int((_x['b']>0)==(_x['add']>0))}", flush=True)
# same-sign group contrast k5/k6/k7/k8, item by item
for _k in (5,6,7,8):
    x=_by10[_k]; _g=_gross10(x)
    print(f"D5910 SAME k={_k} a={x['a']:+.4f} i={x['i']:+.4f} add={x['add']:+.4f} "
          f"gross={_g:.4f} net_gross={_ng10(x):.4f} grid_dist={_grid10(x):.0f} "
          f"inter={x['inter']:+.4f} r={_r10(x):+.3f} b={x['b']:+.4f} "
          f"a_steps={abs(x['a'])*3:.0f} i_steps={abs(x['i'])*3:.0f} "
          f"a_share={abs(x['a'])/_g:.4f} i_share={abs(x['i'])/_g:.4f} "
          f"balance_min_over_max={min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i'])):.4f} "
          f"abs_a_over_abs_i={abs(x['a'])/abs(x['i']):.4f} "
          f"inter_cancel_rate={abs(x['inter'])/abs(x['add']):.4f} "
          f"residual_b_share={abs(x['b'])/abs(x['add']):.4f} "
          f"grid_k5_over_this={_grid10(_k5_10)/_grid10(x):.4f} "
          f"grid_diff_k5_minus_this={_grid10(_k5_10)-_grid10(x):.0f} "
          f"abs_a_diff_k5_minus_this={abs(_k5_10['a'])-abs(x['a']):+.4f} "
          f"abs_i_diff_k5_minus_this={abs(_k5_10['i'])-abs(x['i']):+.4f} "
          f"abs_a_steps_diff={(abs(_k5_10['a'])-abs(x['a']))*3:+.0f} "
          f"abs_i_steps_diff={(abs(_k5_10['i'])-abs(x['i']))*3:+.0f}", flush=True)
# full-chain magnitude ranks: is k5 max because a, i, gross, inter are large?
for _label,_key in [('abs_a_desc',lambda x:abs(x['a'])),('abs_i_desc',lambda x:abs(x['i'])),
                    ('gross_desc',_gross10),('grid_desc',_grid10),
                    ('abs_inter_desc',lambda x:abs(x['inter']))]:
    _ord=sorted(rows,key=lambda x:(-_key(x),x['k']))
    print(f"D5910 RANK {_label} "+" ".join(f"k{x['k']}:{_key(x):.4f}" for x in _ord)
          +f" k5_rank={1+sum(1 for x in rows if _key(x)>_key(_k5_10))}/8", flush=True)
_same10=[_by10[k] for k in (5,6,7,8)]
for _label,_key in [('balance_same_sign_desc',
                     lambda x:min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i']))),
                    ('a_share_same_sign_desc',lambda x:abs(x['a'])/_gross10(x)),
                    ('inter_cancel_rate_same_sign_desc',
                     lambda x:abs(x['inter'])/abs(x['add'])),
                    ('residual_b_share_same_sign_desc',
                     lambda x:abs(x['b'])/abs(x['add']))]:
    _ord=sorted(_same10,key=lambda x:(-_key(x),x['k']))
    print(f"D5910 RANK {_label} "+" ".join(f"k{x['k']}:{_key(x):.4f}" for x in _ord)
          +f" k5_rank={1+sum(1 for x in _same10 if _key(x)>_key(_k5_10))}/4", flush=True)
# why 31 is max: step decomposition of the gap to each same-sign group,
# plus opposite-sign groups cannot reach it (cancellation, smaller gross)
_opp10=[x for x in rows if x['k'] in (1,2,3,4)]
print(f"D5910 WHY k5_grid=31=a_steps22+i_steps9 same_sign_so_add_eq_gross=1 "
      f"abs_a_full8_max={max(abs(x['a']) for x in rows):.4f}(k5) "
      f"abs_i_k5={abs(_k5_10['i']):.4f} abs_i_full8_max={max(abs(x['i']) for x in rows):.4f}(k3) "
      f"gross_full8_max={max(_gross10(x) for x in rows):.4f}(k5) "
      f"second_grid={sorted((_grid10(x) for x in rows),reverse=True)[1]:.0f}(k7) "
      f"gap_to_second_steps={_grid10(_k5_10)-sorted((_grid10(x) for x in rows),reverse=True)[1]:.0f} "
      f"opposite_sign_max_gross={max(_gross10(x) for x in _opp10):.4f}(k3) "
      f"opposite_sign_max_grid={max(_grid10(x) for x in _opp10):.0f}(k1) "
      f"same_sign_grid_values={','.join(f'{_grid10(x):.0f}' for x in _same10)} "
      f"k5_share_same_sign_grid_sum={_grid10(_k5_10)/sum(_grid10(x) for x in _same10):.4f}"
      f"({int(round(_grid10(_k5_10)))}/{int(round(sum(_grid10(x) for x in _same10)))}) "
      f"k5_share_full8_grid_sum={_grid10(_k5_10)/sum(_grid10(x) for x in rows):.4f}"
      f"({int(round(_grid10(_k5_10)))}/{int(round(sum(_grid10(x) for x in rows)))})", flush=True)
for _k in (7,6,8):
    x=_by10[_k]
    print(f"D5910 GAP k5_vs_k{_k} grid { _grid10(_k5_10):.0f}vs{_grid10(x):.0f} "
          f"ratio={_grid10(_k5_10)/_grid10(x):.4f} gap_steps={_grid10(_k5_10)-_grid10(x):.0f} "
          f"from_a_steps={(abs(_k5_10['a'])-abs(x['a']))*3:+.0f} "
          f"from_i_steps={(abs(_k5_10['i'])-abs(x['i']))*3:+.0f} "
          f"a {abs(_k5_10['a']):.4f}vs{abs(x['a']):.4f} i {abs(_k5_10['i']):.4f}vs{abs(x['i']):.4f} "
          f"balance_k5={min(abs(_k5_10['a']),abs(_k5_10['i']))/max(abs(_k5_10['a']),abs(_k5_10['i'])):.4f} "
          f"balance_k{_k}={min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i'])):.4f}",
          flush=True)
_bvals10=','.join('%+.4f'%x['b'] for x in _same10)
print(f"D5910 SUM same_sign_n=4 net_gross_all=1.0000 grid_mean={np.mean([_grid10(x) for x in _same10]):.4f} "
      f"grid_median={np.median([_grid10(x) for x in _same10]):.1f} "
      f"a_share_range={min(abs(x['a'])/_gross10(x) for x in _same10):.4f}-"
      f"{max(abs(x['a'])/_gross10(x) for x in _same10):.4f} "
      f"balance_range={min(min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i'])) for x in _same10):.4f}-"
      f"{max(min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i'])) for x in _same10):.4f} "
      f"inter_opposite_sign_to_add_count={sum(1 for x in _same10 if (x['inter']>0)!=(x['add']>0))}/4 "
      f"inter_cancel_rate_range={min(abs(x['inter'])/abs(x['add']) for x in _same10):.4f}-"
      f"{max(abs(x['inter'])/abs(x['add']) for x in _same10):.4f} "
      f"b_values={_bvals10} "
      f"abs_inter_k5_over_next={abs(_k5_10['inter'])/sorted((abs(x['inter']) for x in rows),reverse=True)[1]:.4f}",
      flush=True)
print("D5910 VERDICT k5_grid31_composition: a=+7.3333(22 steps, share 0.7097) + "
      "i=+3.0000(9 steps, share 0.2903), same sign so add=gross=+10.3333, net_gross=1.0000, "
      "grid=31 full-chain max; balance 0.4091 is only 3rd of 4 same-sign groups "
      "(k8 0.8571, k7 0.8333, k5 0.4091, k6 0.3077) so the max is scale, not balance: "
      "|a| is the full-chain max and |i| is large, vs k7 grid 22 (gap 9 steps = a +10, i -1), "
      "k6 grid 17 (gap 14 = a +9, i +5), k8 grid 13 (gap 18 = a +15, i +3); "
      "inter=-10.6667 cancels 1.0323 of add (r=+1.032, highest same-sign cancel rate), "
      "leaving b=-0.3333 (residual share 0.0323, opposite sign to add); "
      "descriptive composition only, no threshold/filter inferred; report_only_no_filter",
      flush=True)
print("NOTE 5910 k5 grid_dist 31 a/i/b composition + same-sign group contrast only; "
      "ex-post in-sample MC accounting, net_gross/grid_dist/shares are descriptive "
      "denominator diagnostics, no cut-off proposed; no filter/threshold/pass claim; "
      "frozen unchanged; cumulative trials 548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5910')


# ================= 5915: k5 interaction overshoot composition =================
# Source: verbatim reuse of 5910 engine above (cp 5910_task/run.py, this tail
# only, appended after DONE 5910). Question: 5910 found k5 inter cancel rate
# |inter|/|add| = 1.0323, overshoot = cancel-1 = +0.0323, b=-0.3333 reversed
# vs add. Contrast cancel rate / overshoot for all 8 groups in the chain and
# give the endpoint classification. Definitions: cancel=|inter|/|add| (=|r|,
# r=-inter/add); overshoot=cancel-1. For offsetting groups (inter opposite
# sign to add, r>0): overshoot>0 means over-offset, b reversed vs add;
# overshoot=0 exact, b=0; overshoot<0 partial, b same sign as add; and
# residual share |b|/|add| = |overshoot| identically. The amplifying group
# (inter same sign as add, r<0) is NOT an overshoot case: its cancel-1 is
# printed for arithmetic completeness only and classified separately.
# Descriptive only: no new sampling, no new parameters, no threshold scan,
# no filter proposed. Report only. First reproduce 5910 key numbers.
_by15={x['k']:x for x in rows}
def _cancel15(x): return abs(x['inter'])/abs(x['add'])
def _over15(x): return _cancel15(x)-1.0
def _r15(x): return -x['inter']/x['add']
def _kind15(x): return 'amplifying' if (x['inter']>0)==(x['add']>0) else 'offsetting'
def _class15(x):
    if _kind15(x)=='amplifying': return 'amplify'
    if abs(_over15(x))<1e-12: return 'exact'
    return 'over' if _over15(x)>0 else 'partial'
_k5_15=_by15[5]
assert abs(_k5_15['a']-22/3)<1e-9 and abs(_k5_15['i']-3.00)<1e-9
assert abs(_k5_15['add']-31/3)<1e-9 and abs(abs(_k5_15['add'])*3-31)<1e-9
assert abs(_k5_15['inter']-(-32/3))<1e-9 and abs(_k5_15['b']-(-1/3))<1e-9
assert abs(_cancel15(_k5_15)-1.0323)<0.00005 and abs(_cancel15(_k5_15)-32/31)<1e-12
assert abs(_over15(_k5_15)-0.0323)<0.00005 and abs(_over15(_k5_15)-1/31)<1e-12
assert abs(abs(_k5_15['b'])/abs(_k5_15['add'])-0.0323)<0.00005
assert abs(_r15(_k5_15)-1.032)<0.0005
for _k,_c in [(5,1.0323),(6,1.0000),(7,0.7727),(8,0.9231)]:
    assert abs(_cancel15(_by15[_k])-_c)<0.00005, _k
assert _cancel15(_k5_15)==max(_cancel15(_by15[k]) for k in (5,6,7,8))
for x in rows:
    assert abs(x['b']-(x['add']+x['inter']))<1e-9, x['k']
    if _kind15(x)=='offsetting':
        assert abs(abs(x['b'])/abs(x['add'])-abs(_over15(x)))<1e-12, x['k']
        assert abs(x['b']/x['add']-(1.0-_cancel15(x)))<1e-12, x['k']
print("ASSERT5915 5910 key numbers reproduced: k5 a=+7.3333 i=+3.0000 "
      "add=+10.3333 grid_dist=31 inter=-10.6667 b=-0.3333 r=+1.032 "
      "cancel=1.0323 overshoot=+0.0323 residual_b_share=0.0323; same-sign "
      "cancel k5=1.0323 k6=1.0000 k7=0.7727 k8=0.9231, k5 highest same-sign",
      flush=True)
print("DEF5915 cancel=|inter|/|add| (=|r|, r=-inter/add); overshoot=cancel-1; "
      "offsetting (inter opposite add): overshoot>0 over-offset b reversed, "
      "=0 exact b=0, <0 partial b same sign, residual |b|/|add|=|overshoot|; "
      "amplifying (inter same sign as add) classified separately, its "
      "cancel-1 is not an overshoot; excess_steps=|inter|*3-|add|*3; "
      "report only, no filter, no threshold", flush=True)
for x in rows:
    print(f"D5915 GROUP k={x['k']} a={x['a']:+.4f} i={x['i']:+.4f} "
          f"add={x['add']:+.4f} inter={x['inter']:+.4f} b={x['b']:+.4f} "
          f"r={_r15(x):+.3f} cancel={_cancel15(x):.4f} "
          f"overshoot={_over15(x):+.4f} abs_overshoot={abs(_over15(x)):.4f} "
          f"residual_b_share={abs(x['b'])/abs(x['add']):.4f} "
          f"b_over_add={x['b']/x['add']:+.4f} kind={_kind15(x)} "
          f"class={_class15(x)} add_steps={abs(x['add'])*3:.0f} "
          f"inter_steps={abs(x['inter'])*3:.0f} "
          f"excess_steps={abs(x['inter'])*3-abs(x['add'])*3:+.0f} "
          f"b_same_sign_as_add={int(x['b']!=0 and (x['b']>0)==(x['add']>0))} "
          f"in_endpoint={int(x['k'] in (6,7))}", flush=True)
_off15=[x for x in rows if _kind15(x)=='offsetting']
_over_g=[x for x in rows if _class15(x)=='over']
_exact_g=[x for x in rows if _class15(x)=='exact']
_part_g=[x for x in rows if _class15(x)=='partial']
_amp_g=[x for x in rows if _class15(x)=='amplify']
print(f"D5915 CLASS over_n={len(_over_g)}/8 over_k={','.join(str(x['k']) for x in _over_g)} "
      f"exact_n={len(_exact_g)}/8 exact_k={','.join(str(x['k']) for x in _exact_g)} "
      f"partial_n={len(_part_g)}/8 partial_k={','.join(str(x['k']) for x in _part_g)} "
      f"amplify_n={len(_amp_g)}/8 amplify_k={','.join(str(x['k']) for x in _amp_g)} "
      f"offsetting_n={len(_off15)}/8", flush=True)
for _label,_pool,_key,_rev in [
        ('cancel_desc_full8',rows,_cancel15,True),
        ('overshoot_desc_offsetting7',_off15,_over15,True),
        ('abs_overshoot_asc_offsetting7',_off15,lambda x:abs(_over15(x)),False),
        ('abs_overshoot_asc_nonzero_offsetting',
         [x for x in _off15 if abs(_over15(x))>1e-12],
         lambda x:abs(_over15(x)),False),
        ('residual_b_share_desc_full8',rows,
         lambda x:abs(x['b'])/abs(x['add']),True)]:
    _ord=sorted(_pool,key=lambda x:((-_key(x) if _rev else _key(x)),x['k']))
    _rank=1+sum(1 for x in _pool
                if (_key(x)>_key(_k5_15) if _rev else _key(x)<_key(_k5_15)))
    print(f"D5915 RANK {_label} "
          +" ".join(f"k{x['k']}:{_key(x):.4f}" for x in _ord)
          +f" k5_rank={_rank}/{len(_pool)}", flush=True)
# k5 focus: smallest positive overshoot, one excess grid step
_pos_over=sorted(_over_g,key=lambda x:_over15(x))
assert _pos_over[0]['k']==5
print(f"D5915 K5 cancel={_cancel15(_k5_15):.4f} overshoot={_over15(_k5_15):+.4f} "
      f"overshoot_frac=1/31 excess_steps={abs(_k5_15['inter'])*3-abs(_k5_15['add'])*3:+.0f} "
      f"(inter_steps 32 vs add_steps 31) b={_k5_15['b']:+.4f} "
      f"residual_b_share={abs(_k5_15['b'])/abs(_k5_15['add']):.4f} "
      f"smallest_positive_overshoot=1 "
      f"overshoot_over_k2={_over15(_k5_15)/_over15(_by15[2]):.4f} "
      f"k2_over_k5={_over15(_by15[2])/_over15(_k5_15):.4f} "
      f"overshoot_over_k3={_over15(_k5_15)/_over15(_by15[3]):.4f} "
      f"k3_over_k5={_over15(_by15[3])/_over15(_k5_15):.4f} "
      f"dist_to_exact_vs_k8={abs(_over15(_k5_15)):.4f}vs{abs(_over15(_by15[8])):.4f} "
      f"dist_to_exact_vs_k7={abs(_over15(_k5_15)):.4f}vs{abs(_over15(_by15[7])):.4f}",
      flush=True)
for _k in (3,2,4,1,6,8,7):
    x=_by15[_k]
    print(f"D5915 GAP k5_vs_k{_k} cancel {_cancel15(_k5_15):.4f}vs{_cancel15(x):.4f} "
          f"cancel_diff={_cancel15(_k5_15)-_cancel15(x):+.4f} "
          f"overshoot {_over15(_k5_15):+.4f}vs{_over15(x):+.4f} "
          f"class_k{_k}={_class15(x)} excess_steps_k5=+1 "
          f"excess_steps_k{_k}={abs(x['inter'])*3-abs(x['add'])*3:+.0f} "
          f"b_k5={_k5_15['b']:+.4f} b_k{_k}={x['b']:+.4f}", flush=True)
# leave-one endpoint k6/k7 contrast (endpoint = prior top-SS deletion residue)
_e6,_e7=_by15[6],_by15[7]
print(f"D5915 ENDPOINT k6_cancel={_cancel15(_e6):.4f} k6_overshoot={_over15(_e6):+.4f} "
      f"k6_class={_class15(_e6)} k7_cancel={_cancel15(_e7):.4f} "
      f"k7_overshoot={_over15(_e7):+.4f} k7_class={_class15(_e7)} "
      f"endpoint_over_n={sum(1 for x in (_e6,_e7) if _class15(x)=='over')}/2 "
      f"endpoint_mean_cancel={np.mean([_cancel15(_e6),_cancel15(_e7)]):.4f} "
      f"k5_in_endpoint=0 k5_overshoot_vs_endpoint_max="
      f"{_over15(_k5_15)-max(_over15(_e6),_over15(_e7)):+.4f}", flush=True)
print(f"D5915 SUM cancel_full8_mean={np.mean([_cancel15(x) for x in rows]):.4f} "
      f"cancel_full8_median={np.median([_cancel15(x) for x in rows]):.4f} "
      f"cancel_offsetting7_mean={np.mean([_cancel15(x) for x in _off15]):.4f} "
      f"cancel_offsetting7_median={np.median([_cancel15(x) for x in _off15]):.4f} "
      f"overshoot_offsetting7_range={min(_over15(x) for x in _off15):+.4f}.."
      f"{max(_over15(x) for x in _off15):+.4f} "
      f"positive_overshoot_values="
      f"{','.join('%+.4f'%_over15(x) for x in _pos_over)} "
      f"same_sign_cancel_range={min(_cancel15(_by15[k]) for k in (5,6,7,8)):.4f}-"
      f"{max(_cancel15(_by15[k]) for k in (5,6,7,8)):.4f}", flush=True)
print("D5915 VERDICT k5_overshoot_composition: cancel=1.0323 (32 inter steps "
      "vs 31 add steps), overshoot=+0.0323 = 1/31, exactly one excess grid "
      "step, b=-0.3333 reversed vs add, residual share 0.0323; full chain: "
      "over-offset k3 +7.0000 (cancel 8.0000, small add denominator), "
      "k2 +1.5000 (2.5000), k5 +0.0323 (1.0323) is the smallest positive "
      "overshoot (1/46.5 of k2, 1/217 of k3) and the closest non-exact "
      "offsetting group to exact; exact k1/k6 (1.0000, overshoot 0, b=0), "
      "partial k8 -0.0769 (0.9231) and k7 -0.2273 (0.7727), amplifying "
      "k4 alone (r=-1.750, cancel 1.7500 is not an overshoot); endpoint "
      "k6 exact / k7 partial contains no over-offset group, k5 is not in "
      "the endpoint; endpoint classification: k5 = marginal over-offset, "
      "one step past exact, not in the k2/k3 large-overshoot class; "
      "descriptive composition only, no threshold/filter inferred; "
      "report_only_no_filter", flush=True)
print("NOTE 5915 k5 interaction overshoot + full-chain cancel/overshoot "
      "contrast only; ex-post in-sample MC accounting, cancel/overshoot are "
      "descriptive denominator diagnostics, no cut-off proposed; no "
      "filter/threshold/pass claim; frozen unchanged; cumulative trials "
      "548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5915')


# ================= 5920: k8 one-step-short vs k5 one-step-over mirror =================
# Source: verbatim reuse of 5915 engine above (cp 5915_task/run.py, this tail
# only, appended after DONE 5915). Question: 5915 found k5 overshoot +0.0323
# (inter 32 steps vs add 31, excess +1) and k8 overshoot -0.0769 (inter 12
# vs add 13, excess -1). Mirror-contrast the two a/i/add/inter/b item by
# item: what is exactly mirrored, what is not. Definitions as 5915:
# cancel=|inter|/|add|, overshoot=cancel-1, excess_steps=|inter|*3-|add|*3
# (D grid 1/3), residual share=|b|/|add|=|overshoot| for offsetting groups.
# Descriptive only: no new sampling, no new parameters, no threshold scan,
# no filter proposed. Report only. First reproduce 5915 key numbers.
_by20={x['k']:x for x in rows}
def _cancel20(x): return abs(x['inter'])/abs(x['add'])
def _over20(x): return _cancel20(x)-1.0
def _r20(x): return -x['inter']/x['add']
def _excess20(x): return abs(x['inter'])*3-abs(x['add'])*3
def _gross20(x): return abs(x['a'])+abs(x['i'])
_k5_20,_k8_20=_by20[5],_by20[8]
# --- assert reproduce 5915 key numbers (k5 + full-chain classes) ---
assert abs(_k5_20['a']-22/3)<1e-9 and abs(_k5_20['i']-3.00)<1e-9
assert abs(_k5_20['add']-31/3)<1e-9 and abs(_k5_20['inter']-(-32/3))<1e-9
assert abs(_k5_20['b']-(-1/3))<1e-9 and abs(_cancel20(_k5_20)-32/31)<1e-12
assert abs(_over20(_k5_20)-1/31)<1e-12 and abs(_excess20(_k5_20)-1)<1e-9
for _k,_c,_o in [(1,1.0000,0.0000),(2,2.5000,1.5000),(3,8.0000,7.0000),
                 (5,1.0323,0.0323),(6,1.0000,0.0000),(7,0.7727,-0.2273),
                 (8,0.9231,-0.0769)]:
    assert abs(_cancel20(_by20[_k])-_c)<0.00005, _k
    assert abs(_over20(_by20[_k])-_o)<0.00005, _k
assert abs(_r20(_by20[4])-(-1.750))<0.0005  # k4 amplifying, not overshoot
# --- assert k8 mirror inputs as given ---
assert abs(_k8_20['a']-(-7/3))<1e-9 and abs(_k8_20['i']-(-2.00))<1e-9
assert abs(_k8_20['add']-(-13/3))<1e-9 and abs(_k8_20['inter']-4.00)<1e-9
assert abs(_k8_20['b']-(-1/3))<1e-9 and abs(_cancel20(_k8_20)-12/13)<1e-12
assert abs(_over20(_k8_20)-(-1/13))<1e-12 and abs(_excess20(_k8_20)-(-1))<1e-9
for x in (_k5_20,_k8_20):
    assert abs(x['b']-(x['add']+x['inter']))<1e-9
    assert (x['a']>0)==(x['i']>0)              # a,i same sign both
    assert (x['inter']>0)!=(x['add']>0)        # offsetting both
    assert abs(abs(x['add'])-_gross20(x))<1e-9  # |add|=gross both
    assert abs(abs(x['b'])/abs(x['add'])-abs(_over20(x)))<1e-12
print("ASSERT5920 5915 key numbers reproduced: k5 a=+7.3333 i=+3.0000 "
      "add=+10.3333 inter=-10.6667 b=-0.3333 cancel=1.0323 overshoot=+0.0323 "
      "excess_steps=+1; full-chain cancel/overshoot k1 1.0000/+0.0000 "
      "k2 2.5000/+1.5000 k3 8.0000/+7.0000 k5 1.0323/+0.0323 "
      "k6 1.0000/+0.0000 k7 0.7727/-0.2273 k8 0.9231/-0.0769, "
      "k4 r=-1.750 amplifying; k8 a=-2.3333 i=-2.0000 add=-4.3333 "
      "inter=+4.0000 b=-0.3333 cancel=0.9231 overshoot=-0.0769 excess_steps=-1",
      flush=True)
print("DEF5920 mirror pair k8 (one step short, excess -1) vs k5 (one step "
      "over, excess +1); cancel=|inter|/|add|, overshoot=cancel-1, "
      "steps=value*3 on D grid 1/3, shares=|a|/gross and |i|/gross with "
      "gross=|a|+|i|, balance=min(|a|,|i|)/max(|a|,|i|); item-by-item "
      "signed/magnitude/step/share contrast; report only, no filter, "
      "no threshold", flush=True)
for _lab,x in [('k8',_k8_20),('k5',_k5_20)]:
    _g=_gross20(x)
    print(f"D5920 GROUP {_lab} a={x['a']:+.4f} i={x['i']:+.4f} "
          f"add={x['add']:+.4f} inter={x['inter']:+.4f} b={x['b']:+.4f} "
          f"a_steps={x['a']*3:+.0f} i_steps={x['i']*3:+.0f} "
          f"add_steps={x['add']*3:+.0f} inter_steps={x['inter']*3:+.0f} "
          f"b_steps={x['b']*3:+.0f} abs_a_steps={abs(x['a'])*3:.0f} "
          f"abs_i_steps={abs(x['i'])*3:.0f} abs_add_steps={abs(x['add'])*3:.0f} "
          f"abs_inter_steps={abs(x['inter'])*3:.0f} "
          f"excess_steps={_excess20(x):+.0f} gross={_g:.4f} "
          f"abs_add_over_gross={abs(x['add'])/_g:.4f} "
          f"a_share={abs(x['a'])/_g:.4f} i_share={abs(x['i'])/_g:.4f} "
          f"balance={min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i'])):.4f} "
          f"abs_a_over_abs_i={abs(x['a'])/abs(x['i']):.4f} "
          f"r={_r20(x):+.4f} cancel={_cancel20(x):.4f} "
          f"overshoot={_over20(x):+.4f} residual_b_share={abs(x['b'])/abs(x['add']):.4f} "
          f"b_over_add={x['b']/x['add']:+.4f} "
          f"b_same_sign_as_add={int((x['b']>0)==(x['add']>0))} "
          f"a_i_same_sign={int((x['a']>0)==(x['i']>0))}", flush=True)
# item-by-item mirror table: signed diff, magnitude ratio/diff in steps
for _item in ('a','i','add','inter','b'):
    _v8,_v5=_k8_20[_item],_k5_20[_item]
    _ratio=(abs(_v5)/abs(_v8)) if _v8!=0 else float('nan')
    print(f"D5920 ITEM {_item} k8={_v8:+.4f} k5={_v5:+.4f} "
          f"signed_diff_k5_minus_k8={_v5-_v8:+.4f} "
          f"signed_diff_steps={(_v5-_v8)*3:+.0f} "
          f"abs_k8={abs(_v8):.4f} abs_k5={abs(_v5):.4f} "
          f"abs_diff_k5_minus_k8={abs(_v5)-abs(_v8):+.4f} "
          f"abs_diff_steps={(abs(_v5)-abs(_v8))*3:+.0f} "
          f"abs_ratio_k5_over_k8={_ratio:.4f} "
          f"same_sign={int((_v8>0)==(_v5>0))} "
          f"abs_equal={int(abs(abs(_v5)-abs(_v8))<1e-9)}", flush=True)
# exact-mirror checks vs broken-mirror checks
_abs_excess={x['k']:abs(_excess20(x)) for x in rows}
_one_step=[k for k,v in _abs_excess.items() if abs(v-1)<1e-9]
_same_b=[x['k'] for x in rows if abs(x['b']-(-1/3))<1e-9]
print(f"D5920 MIRROR exact: excess_steps k8=-1 k5=+1 abs_excess_both=1 "
      f"excess_sum={int(round(_excess20(_k8_20)+_excess20(_k5_20))):+d} "
      f"b_both=-0.3333 b_diff={_k5_20['b']-_k8_20['b']:+.4f} "
      f"abs_b_steps_both=1 a_i_same_sign_both=1 offsetting_both=1 "
      f"abs_add_eq_gross_both=1 residual_eq_abs_overshoot_both=1 "
      f"only_abs_excess_1_in_chain={','.join(str(k) for k in sorted(_one_step))} "
      f"(n={len(_one_step)}/8) only_b_eq_minus_one_step_in_chain="
      f"{','.join(str(k) for k in sorted(_same_b))} (n={len(_same_b)}/8)",
      flush=True)
# sign-flip test: negating k8 a/i/add/inter would flip b to +0.3333, not k5 b
_flip_b=-_k8_20['add']+(-_k8_20['inter'])
print(f"D5920 SIGNFLIP neg_k8 a={-_k8_20['a']:+.4f} i={-_k8_20['i']:+.4f} "
      f"add={-_k8_20['add']:+.4f} inter={-_k8_20['inter']:+.4f} "
      f"implied_b={_flip_b:+.4f} vs k5_b={_k5_20['b']:+.4f} "
      f"b_sign_matches_k5={int((_flip_b>0)==(_k5_20['b']>0))} "
      f"note=full sign flip breaks b; mirror is in excess step and b value, "
      f"not in a/i/add/inter magnitudes or overall sign symmetry", flush=True)
# relative (denominator) asymmetry: same 1 step, different add steps 13 vs 31
print(f"D5920 REL cancel k8={_cancel20(_k8_20):.4f}(12/13) "
      f"k5={_cancel20(_k5_20):.4f}(32/31) "
      f"overshoot k8={_over20(_k8_20):+.4f}(-1/13) k5={_over20(_k5_20):+.4f}(+1/31) "
      f"abs_overshoot_ratio_k8_over_k5={abs(_over20(_k8_20))/abs(_over20(_k5_20)):.4f} "
      f"(=31/13) overshoot_diff_k5_minus_k8={_over20(_k5_20)-_over20(_k8_20):+.4f} "
      f"(=44/403) overshoot_sum={_over20(_k5_20)+_over20(_k8_20):+.4f} "
      f"cancel_sum={_cancel20(_k5_20)+_cancel20(_k8_20):.4f} "
      f"cancel_mean={( _cancel20(_k5_20)+_cancel20(_k8_20))/2:.4f} "
      f"dist_to_exact k8={abs(_over20(_k8_20)):.4f} k5={abs(_over20(_k5_20)):.4f} "
      f"residual_share k8={abs(_k8_20['b'])/abs(_k8_20['add']):.4f} "
      f"k5={abs(_k5_20['b'])/abs(_k5_20['add']):.4f} "
      f"b_over_add k8={_k8_20['b']/_k8_20['add']:+.4f} "
      f"k5={_k5_20['b']/_k5_20['add']:+.4f}", flush=True)
# composition asymmetry: shares / balance / a-vs-i dominance
for _lab,x in [('k8',_k8_20),('k5',_k5_20)]:
    _g=_gross20(x)
    print(f"D5920 COMP {_lab} a_share={abs(x['a'])/_g:.4f} "
          f"i_share={abs(x['i'])/_g:.4f} "
          f"balance={min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i'])):.4f} "
          f"abs_a_over_abs_i={abs(x['a'])/abs(x['i']):.4f} "
          f"a_steps_share_of_add_steps={abs(x['a'])*3:.0f}/{abs(x['add'])*3:.0f} "
          f"i_steps_share_of_add_steps={abs(x['i'])*3:.0f}/{abs(x['add'])*3:.0f}",
          flush=True)
_g8,_g5=_gross20(_k8_20),_gross20(_k5_20)
print(f"D5920 COMP_DIFF a_share_diff_k5_minus_k8="
      f"{abs(_k5_20['a'])/_g5-abs(_k8_20['a'])/_g8:+.4f} "
      f"i_share_diff_k5_minus_k8={abs(_k5_20['i'])/_g5-abs(_k8_20['i'])/_g8:+.4f} "
      f"balance_diff_k5_minus_k8="
      f"{min(abs(_k5_20['a']),abs(_k5_20['i']))/max(abs(_k5_20['a']),abs(_k5_20['i']))-min(abs(_k8_20['a']),abs(_k8_20['i']))/max(abs(_k8_20['a']),abs(_k8_20['i'])):+.4f} "
      f"add_steps_gap={abs(_k5_20['add'])*3-abs(_k8_20['add'])*3:+.0f} "
      f"(from_a_steps={(abs(_k5_20['a'])-abs(_k8_20['a']))*3:+.0f} "
      f"from_i_steps={(abs(_k5_20['i'])-abs(_k8_20['i']))*3:+.0f}) "
      f"inter_steps_gap={abs(_k5_20['inter'])*3-abs(_k8_20['inter'])*3:+.0f}",
      flush=True)
# chain context: excess steps and b for all 8 (uniqueness of the pair)
print("D5920 CHAIN excess_steps "+" ".join(
      f"k{x['k']}:{_excess20(x):+.0f}" for x in rows)
      +" b "+" ".join(f"k{x['k']}:{x['b']:+.4f}" for x in rows)
      +f" abs_excess_asc="+"<".join(
          f"k{x['k']}:{abs(_excess20(x)):.0f}"
          for x in sorted(rows,key=lambda x:(abs(_excess20(x)),x['k']))),
      flush=True)
print("D5920 VERDICT k8_k5_mirror: exact mirror only in excess step "
      "(k8 -1: inter 12 vs add 13 steps, overshoot -0.0769=-1/13; "
      "k5 +1: inter 32 vs add 31, overshoot +0.0323=+1/31) and in b "
      "(both -0.3333, one step; the only |excess|=1 pair and only "
      "b=-0.3333 pair in the chain), plus shared structure (a,i same sign, "
      "|add|=gross, inter offsetting); not a magnitude/sign mirror: "
      "a -2.3333 vs +7.3333 (abs ratio 3.1429, +15 steps), "
      "i -2.0000 vs +3.0000 (1.5000, +3 steps), add -4.3333 vs +10.3333 "
      "(2.3846, +18 steps), inter +4.0000 vs -10.6667 (2.6667, +20 steps), "
      "a_share 0.5385 vs 0.7097, balance 0.8571 vs 0.4091; same b lands "
      "opposite relative to add (k8 b same sign as add, partial; k5 b "
      "reversed, over-offset) and negating k8 would imply b=+0.3333, so "
      "the mirror is one-step excess + identical residual, with relative "
      "overshoot 2.3846x larger on k8 purely from the smaller 13-step "
      "denominator; descriptive composition only, no threshold/filter "
      "inferred; report_only_no_filter", flush=True)
print("NOTE 5920 k8 one-step-short vs k5 one-step-over a/i/b mirror "
      "contrast only; ex-post in-sample MC accounting, cancel/overshoot/"
      "excess steps are descriptive denominator diagnostics, no cut-off "
      "proposed; no filter/threshold/pass claim; frozen unchanged; "
      "cumulative trials 548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5920')


# ================= 5925: a-share gap composition k8 0.5385 vs k5 0.7097 =====
# Source: verbatim reuse of 5920 engine above (cp 5920_task/run.py, this tail
# only, appended after DONE 5920). Question: decompose the a-share gap
# 0.7097-0.5385 (a steps 7->22, gross steps 13->31), its i-share mirror,
# balance gap, and rank k8/k5 within same-sign (a,i same sign) groups.
# Definitions as 5920: gross=|a|+|i|, a_share=|a|/gross, i_share=|i|/gross,
# balance=min(|a|,|i|)/max(|a|,|i|), steps=value*3 on D grid 1/3.
# Descriptive only: no new sampling, no new parameters, no threshold scan,
# no filter proposed. Report only. First reproduce 5920 key numbers.
import math as _math25
_by25={x['k']:x for x in rows}
def _gross25(x): return abs(x['a'])+abs(x['i'])
def _ash25(x): return abs(x['a'])/_gross25(x)
def _ish25(x): return abs(x['i'])/_gross25(x)
def _bal25(x): return min(abs(x['a']),abs(x['i']))/max(abs(x['a']),abs(x['i']))
def _steps25(v): return int(round(abs(v)*3))
_k5_25,_k8_25=_by25[5],_by25[8]
# --- assert reproduce 5920 key numbers (k8/k5 items + shares + full chain) ---
assert abs(_k8_25['a']-(-7/3))<1e-9 and abs(_k8_25['i']-(-2.00))<1e-9
assert abs(_k8_25['add']-(-13/3))<1e-9 and abs(_k8_25['inter']-4.00)<1e-9
assert abs(_k8_25['b']-(-1/3))<1e-9 and abs(_ash25(_k8_25)-7/13)<1e-12
assert abs(_k5_25['a']-22/3)<1e-9 and abs(_k5_25['i']-3.00)<1e-9
assert abs(_k5_25['add']-31/3)<1e-9 and abs(_k5_25['inter']-(-32/3))<1e-9
assert abs(_k5_25['b']-(-1/3))<1e-9 and abs(_ash25(_k5_25)-22/31)<1e-12
_chain25={1:(10/3,-1.00,7/3,-7/3,0.00),2:(8/3,-4/3,4/3,-10/3,-2.00),
          3:(10/3,-11/3,-1/3,8/3,7/3),4:(-2.00,10/3,4/3,7/3,11/3),
          5:(22/3,3.00,31/3,-32/3,-1/3),6:(13/3,4/3,17/3,-17/3,0.00),
          7:(4.00,10/3,22/3,-17/3,5/3),8:(-7/3,-2.00,-13/3,4.00,-1/3)}
for _k,(_a,_i,_ad,_it,_b) in _chain25.items():
    _x=_by25[_k]
    assert abs(_x['a']-_a)<1e-9 and abs(_x['i']-_i)<1e-9, _k
    assert abs(_x['add']-_ad)<1e-9 and abs(_x['inter']-_it)<1e-9, _k
    assert abs(_x['b']-_b)<1e-9, _k
print("ASSERT5925 5920 key numbers reproduced: k8 a=-2.3333 i=-2.0000 "
      "add=-4.3333 inter=+4.0000 b=-0.3333 a_share=0.5385; "
      "k5 a=+7.3333 i=+3.0000 add=+10.3333 inter=-10.6667 b=-0.3333 "
      "a_share=0.7097; full-chain a/i/add/inter/b k1..k8 asserted",
      flush=True)
print("DEF5925 a_share=|a|/gross, i_share=|i|/gross, gross=|a|+|i|, "
      "balance=min(|a|,|i|)/max(|a|,|i|), log_odds=ln(|a|/|i|); "
      "share gap decomposed three exact ways: (1) Shapley average of the "
      "two one-at-a-time counterfactual paths in steps, (2) log-odds "
      "ln(a-ratio)-ln(i-ratio), (3) excess over proportional gross scaling; "
      "naive numerator-only 22/13>1 is not a share and is shown only to be "
      "rejected; report only, no filter, no threshold", flush=True)
# --- step counts and headline shares ---
_A8,_I8,_A5,_I5=(_steps25(_k8_25['a']),_steps25(_k8_25['i']),
                 _steps25(_k5_25['a']),_steps25(_k5_25['i']))
_G8,_G5=_A8+_I8,_A5+_I5
assert (_A8,_I8,_G8,_A5,_I5,_G5)==(7,6,13,22,9,31)
for _lab,x in [('k8',_k8_25),('k5',_k5_25)]:
    print(f"D5925 GROUP {_lab} a={x['a']:+.4f} i={x['i']:+.4f} "
          f"add={x['add']:+.4f} inter={x['inter']:+.4f} b={x['b']:+.4f} "
          f"abs_a_steps={_steps25(x['a'])} abs_i_steps={_steps25(x['i'])} "
          f"gross_steps={_steps25(x['a'])+_steps25(x['i'])} "
          f"a_share={_ash25(x):.4f} i_share={_ish25(x):.4f} "
          f"balance={_bal25(x):.4f} abs_a_over_abs_i={abs(x['a'])/abs(x['i']):.4f} "
          f"log_odds={_math25.log(abs(x['a'])/abs(x['i'])):+.4f} "
          f"a_minus_i_steps={_steps25(x['a'])-_steps25(x['i']):+d} "
          f"norm_gap={(abs(x['a'])-abs(x['i']))/_gross25(x):+.4f}",
          flush=True)
_dash=_ash25(_k5_25)-_ash25(_k8_25)
assert abs(_dash-69/403)<1e-12
assert abs((_ish25(_k5_25)-_ish25(_k8_25))+69/403)<1e-12
assert abs((_bal25(_k5_25)-_bal25(_k8_25))-(-69/154))<1e-12
print(f"D5925 GAP a_share {_ash25(_k8_25):.4f}(7/13)->{_ash25(_k5_25):.4f}(22/31) "
      f"diff={_dash:+.4f}(=69/403) i_share {_ish25(_k8_25):.4f}(6/13)->"
      f"{_ish25(_k5_25):.4f}(9/31) diff={_ish25(_k5_25)-_ish25(_k8_25):+.4f}"
      f"(=-69/403, exact mirror) balance {_bal25(_k8_25):.4f}(6/7)->"
      f"{_bal25(_k5_25):.4f}(9/22) diff={_bal25(_k5_25)-_bal25(_k8_25):+.4f}"
      f"(=-69/154) abs_a_over_abs_i {abs(_k8_25['a'])/abs(_k8_25['i']):.4f}(7/6)->"
      f"{abs(_k5_25['a'])/abs(_k5_25['i']):.4f}(22/9) "
      f"diff={abs(_k5_25['a'])/abs(_k5_25['i'])-abs(_k8_25['a'])/abs(_k8_25['i']):+.4f}"
      f"(=23/18) ratio_of_ratios={(22/9)/(7/6):.4f}(=44/21)",
      flush=True)
# --- growth composition: who supplied the +18 gross steps ---
print(f"D5925 GROWTH a_steps 7->22 (+15, x{22/7:.4f}, +{(22/7-1)*100:.2f}%) "
      f"i_steps 6->9 (+3, x{9/6:.4f}, +{(9/6-1)*100:.2f}%) "
      f"gross_steps 13->31 (+18, x{31/13:.4f}, +{(31/13-1)*100:.2f}%) "
      f"incremental_mix a=15/18={15/18:.4f} i=3/18={3/18:.4f} "
      f"vs_base_shares a={7/13:.4f} i={6/13:.4f} "
      f"note=increment is a-heavy vs base, hence a_share rises",
      flush=True)
# --- (0) naive numerator/denominator counterfactuals: rejected ---
print(f"D5925 NAIVE numerator_only 22/13={22/13:.4f} (>1, not a share: "
      f"denominator must move with numerator since gross=a+i) "
      f"denominator_only 7/31={7/31:.4f} "
      f"naive_num_effect={22/13-7/13:+.4f} naive_den_effect={7/31-7/13:+.4f} "
      f"sum={22/13-7/13+7/31-7/13:+.4f} vs_actual_gap={_dash:+.4f} "
      f"verdict=not_additive_not_used", flush=True)
# --- (1) Shapley decomposition over the two counterfactual paths ---
_s00,_s10,_s01,_s11=7/13,22/28,7/16,22/31  # (A,I): (7,6)(22,6)(7,9)(22,9)
_a_first,_i_after_a=_s10-_s00,_s11-_s10
_i_first,_a_after_i=_s01-_s00,_s11-_s01
_shap_a=(_a_first+_a_after_i)/2
_shap_i=(_i_first+_i_after_a)/2
assert abs(_shap_a+_shap_i-_dash)<1e-12
assert abs(_shap_a-23445/90272)<1e-12 and abs(_shap_i-(-7989/90272))<1e-12
print(f"D5925 SHAPLEY counterfactuals s(7,6)={_s00:.4f} s(22,6)={_s10:.4f} "
      f"s(7,9)={_s01:.4f} s(22,9)={_s11:.4f} "
      f"path_A_first a_effect={_a_first:+.4f} then_i_effect={_i_after_a:+.4f} "
      f"path_I_first i_effect={_i_first:+.4f} then_a_effect={_a_after_i:+.4f} "
      f"shapley_a={_shap_a:+.4f} ({_shap_a/_dash*100:.1f}% of gap) "
      f"shapley_i={_shap_i:+.4f} ({_shap_i/_dash*100:.1f}% of gap) "
      f"sum={_shap_a+_shap_i:+.4f}=gap "
      f"i_share_shapley mirror: a={-_shap_a:+.4f} i={-_shap_i:+.4f}",
      flush=True)
# --- (2) log-odds decomposition ---
_lo8,_lo5=_math25.log(7/6),_math25.log(22/9)
_dlo=_lo5-_lo8
assert abs(_dlo-_math25.log(44/21))<1e-12
assert abs(_dlo-(_math25.log(22/7)-_math25.log(9/6)))<1e-12
print(f"D5925 LOGODDS ln(a/i) k8={_lo8:+.4f}(ln7/6) k5={_lo5:+.4f}(ln22/9) "
      f"diff={_dlo:+.4f}(=ln44/21) = ln_a_growth {_math25.log(22/7):+.4f}"
      f"(ln22/7, {_math25.log(22/7)/_dlo*100:.1f}% of net) "
      f"- ln_i_growth {_math25.log(9/6):.4f}(ln3/2, "
      f"{-_math25.log(9/6)/_dlo*100:.1f}% of net) "
      f"balance_is_reciprocal_both(a>i) ln_balance_diff={-_dlo:+.4f}",
      flush=True)
# --- (3) excess over proportional gross scaling ---
_prop_a,_prop_i=7*31/13,6*31/13
assert abs((22-_prop_a)/31-_dash)<1e-12 and abs((22-_prop_a)+(9-_prop_i))<1e-12
print(f"D5925 PROP proportional_scaling x31/13 would give "
      f"a_steps={_prop_a:.4f} i_steps={_prop_i:.4f} (shares unchanged "
      f"{7/13:.4f}/{6/13:.4f}); actual excess a={22-_prop_a:+.4f} steps "
      f"i={9-_prop_i:+.4f} steps; excess_a_over_gross31="
      f"{(22-_prop_a)/31:+.4f}=a_share_gap; "
      f"equal_growth_checks a_at_i_rate 10.5/(10.5+9)={10.5/19.5:.4f} "
      f"i_at_a_rate 22/(22+{6*22/7:.4f})={22/(22+6*22/7):.4f} "
      f"both=base_share", flush=True)
# --- same-sign groups: ranking对照 ---
_same=[x for x in rows if (x['a']>0)==(x['i']>0)]
_opp=[x for x in rows if (x['a']>0)!=(x['i']>0)]
assert [x['k'] for x in _same]==[5,6,7,8] and [x['k'] for x in _opp]==[1,2,3,4]
_ord=sorted(_same,key=lambda x:(-_ash25(x),x['k']))
_rank={x['k']:1+sum(1 for y in _same if _ash25(y)>_ash25(x)) for x in _same}
assert _rank[5]==2 and _rank[8]==4
for x in _ord:
    print(f"D5925 SAME_SIGN k={x['k']} a={x['a']:+.4f} i={x['i']:+.4f} "
          f"abs_a_steps={_steps25(x['a'])} abs_i_steps={_steps25(x['i'])} "
          f"gross_steps={_steps25(x['a'])+_steps25(x['i'])} "
          f"a_share={_ash25(x):.4f} i_share={_ish25(x):.4f} "
          f"balance={_bal25(x):.4f} abs_a_over_abs_i={abs(x['a'])/abs(x['i']):.4f} "
          f"a_share_rank_in_same_sign={_rank[x['k']]}/4", flush=True)
_gaps=[(_ord[j]['k'],_ord[j+1]['k'],_ash25(_ord[j])-_ash25(_ord[j+1]))
       for j in range(len(_ord)-1)]
assert abs(_ash25(_by25[7])-_ash25(_k8_25)-1/143)<1e-12
assert abs(_ash25(_by25[6])-_ash25(_k5_25)-29/527)<1e-12
print("D5925 SAME_SIGN_ORDER a_share_desc "
      +">".join(f"k{x['k']}:{_ash25(x):.4f}" for x in _ord)
      +" adjacent_gaps "+" ".join(f"k{u}-k{v}={g:+.4f}" for u,v,g in _gaps)
      +f" k5_rank=2/4 k8_rank=4/4 k7_minus_k8={_ash25(_by25[7])-_ash25(_k8_25):+.4f}"
      f"(=1/143) k6_minus_k5={_ash25(_by25[6])-_ash25(_k5_25):+.4f}(=29/527) "
      f"same_sign_a_share_range={_ash25(_ord[-1]):.4f}..{_ash25(_ord[0]):.4f} "
      f"gap_k5_k8_share_of_range={_dash/(_ash25(_ord[0])-_ash25(_ord[-1])):.4f}",
      flush=True)
# full-chain gross-share context (opposite-sign groups: share of gross only,
# |add| != gross there, not comparable as add composition)
_ord8=sorted(rows,key=lambda x:(-_ash25(x),x['k']))
_rank8={x['k']:1+sum(1 for y in rows if _ash25(y)>_ash25(x)) for x in rows}
print("D5925 CHAIN_GROSS_SHARE a_share_desc "
      +">".join(f"k{x['k']}:{_ash25(x):.4f}" for x in _ord8)
      +f" k5_rank_full8={_rank8[5]}/8 k8_rank_full8={_rank8[8]}/8 "
      f"opposite_sign_k=1,2,3,4 (gross share only, |add|!=gross)",
      flush=True)
print("D5925 VERDICT a_share_gap_composition: a_share 0.5385(7/13)->"
      "0.7097(22/31), gap +0.1712=69/403; i_share mirror -0.1712, "
      "balance 0.8571->0.4091 gap -0.4481=-69/154, a/i 1.1667->2.4444; "
      "growth a +15 steps (x3.1429) vs i +3 (x1.5000), incremental mix "
      "83.3% a vs 53.8% base; Shapley a +0.2597 (151.7% of gap) / "
      "i -0.0885 (-51.7%); log-odds diff +0.7397=ln(44/21) = ln(22/7) "
      "+1.1451 (154.8%) - ln(3/2) 0.4055 (-54.8%); naive 22/13=1.6923 "
      "is not a share, rejected; same-sign groups k5,k6,k7,k8 a_share "
      "order k6 0.7647>k5 0.7097>k7 0.5455>k8 0.5385, k5 rank 2/4, "
      "k8 rank 4/4 (lowest, only 0.0070=1/143 below k7); descriptive "
      "composition only, no threshold/filter inferred; "
      "report_only_no_filter", flush=True)
print("NOTE 5925 a-share gap composition + same-sign ranking only; "
      "ex-post in-sample MC accounting, shares/balance/log-odds are "
      "descriptive diagnostics, no cut-off proposed; no filter/threshold/"
      "pass claim; frozen unchanged; cumulative trials 548 unchanged, "
      "no new params")
print('formal_pass=0')
print('DONE 5925')

# ================= 5930: same-sign a-share order composition =================
# 5925 engine above rerun verbatim (real recompute, not parsed). This section
# takes its same-sign groups k5/k6/k7/k8, asserts the 5925 order
# k6 0.7647 > k5 0.7097 > k7 0.5455 > k8 0.5385, reports each group's a/i
# step composition, and decomposes every adjacent gap three exact ways
# (Shapley counterfactual paths / log-odds / excess over proportional gross
# scaling, same definitions as D5925). Report only, no filter, formal_pass=0.
import math as _math30
from fractions import Fraction as _F30
_by30={x['k']:x for x in rows}
def _steps30(v): return int(round(abs(v)*3))
def _ash30(x): return abs(x['a'])/(abs(x['a'])+abs(x['i']))
_same30=[x for x in rows if (x['a']>0)==(x['i']>0)]
assert [x['k'] for x in _same30]==[5,6,7,8]
_ord30=sorted(_same30,key=lambda x:(-_ash30(x),x['k']))
assert [x['k'] for x in _ord30]==[6,5,7,8]
_exp30={6:(13,4,17,13/17),5:(22,9,31,22/31),7:(12,10,22,12/22),8:(7,6,13,7/13)}
for _k,(_ea,_ei,_eg,_es) in _exp30.items():
    _x=_by30[_k]
    assert _steps30(_x['a'])==_ea and _steps30(_x['i'])==_ei, _k
    assert _ea+_ei==_eg and abs(_ash30(_x)-_es)<1e-12, _k
assert [f"{_ash30(_by30[k]):.4f}" for k in (6,5,7,8)]==['0.7647','0.7097','0.5455','0.5385']
print("ASSERT5930 5925 key numbers reproduced by real recompute: same-sign "
      "order k6 0.7647(13/17)>k5 0.7097(22/31)>k7 0.5455(12/22)>k8 0.5385(7/13); "
      "a/i steps k6=13/4 k5=22/9 k7=12/10 k8=7/6", flush=True)
print("DEF5930 a_share=|a|/gross, i_share=|i|/gross, gross=|a|+|i|, steps=value*3 "
      "on D grid 1/3, balance=min(|a|,|i|)/max(|a|,|i|), log_odds=ln(|a|/|i|); "
      "adjacent gap = higher-rank minus lower-rank group, decomposed by "
      "(1) Shapley average of two one-at-a-time counterfactual paths in steps, "
      "(2) log-odds ln(a-ratio)-ln(i-ratio), (3) excess a steps over proportional "
      "gross scaling from the lower group divided by higher gross; report only, "
      "no filter, no threshold", flush=True)
_tot_a30=sum(_steps30(x['a']) for x in _same30)
_tot_i30=sum(_steps30(x['i']) for x in _same30)
_tot_g30=_tot_a30+_tot_i30
assert (_tot_a30,_tot_i30,_tot_g30)==(54,29,83)
for _rank30,x in enumerate(_ord30,1):
    _a,_i=_steps30(x['a']),_steps30(x['i']); _g=_a+_i
    print(f"D5930 GROUP rank={_rank30}/4 k={x['k']} a={x['a']:+.4f} i={x['i']:+.4f} "
          f"add={x['add']:+.4f} inter={x['inter']:+.4f} b={x['b']:+.4f} "
          f"signs={'both_pos' if x['a']>0 else 'both_neg'} "
          f"abs_a_steps={_a} abs_i_steps={_i} gross_steps={_g} "
          f"a_share={_a/_g:.4f}({_a}/{_g}) i_share={_i/_g:.4f}({_i}/{_g}) "
          f"balance={min(_a,_i)/max(_a,_i):.4f}({min(_a,_i)}/{max(_a,_i)}) "
          f"abs_a_over_abs_i={_a/_i:.4f} log_odds={_math30.log(_a/_i):+.4f} "
          f"a_minus_i_steps={_a-_i:+d} norm_gap={(_a-_i)/_g:+.4f} "
          f"gross_share_of_same_sign83={_g/_tot_g30:.4f} "
          f"a_share_of_same_sign_a54={_a/_tot_a30:.4f} "
          f"i_share_of_same_sign_i29={_i/_tot_i30:.4f}", flush=True)
print("D5930 ORDER a_share_desc "
      +">".join(f"k{x['k']}:{_ash30(x):.4f}" for x in _ord30)
      +f" range={_ash30(_ord30[0])-_ash30(_ord30[-1]):.4f}(=50/221) "
      f"same_sign_totals a_steps={_tot_a30} i_steps={_tot_i30} gross_steps={_tot_g30} "
      f"pooled_a_share={_tot_a30/_tot_g30:.4f}(54/83)", flush=True)
_range30=_ash30(_ord30[0])-_ash30(_ord30[-1])
assert abs(_range30-50/221)<1e-12
_exp_gap30={(6,5):_F30(29,527),(5,7):_F30(56,341),(7,8):_F30(1,143)}
_gap_sum30=0.0
for _hi,_lo in zip(_ord30,_ord30[1:]):
    _A,_I=_steps30(_hi['a']),_steps30(_hi['i']); _GH=_A+_I
    _a,_i=_steps30(_lo['a']),_steps30(_lo['i']); _GL=_a+_i
    _gap=_A/_GH-_a/_GL; _gap_sum30+=_gap
    _frac=_F30(_A,_GH)-_F30(_a,_GL)
    assert _frac==_exp_gap30[(_hi['k'],_lo['k'])] and abs(_gap-float(_frac))<1e-12
    _bal_h,_bal_l=min(_A,_I)/max(_A,_I),min(_a,_i)/max(_a,_i)
    _bal_frac=_F30(min(_A,_I),max(_A,_I))-_F30(min(_a,_i),max(_a,_i))
    print(f"D5930 ADJ k{_hi['k']}-k{_lo['k']} a_share {_A/_GH:.4f}({_A}/{_GH})-"
          f"{_a/_GL:.4f}({_a}/{_GL}) gap={_gap:+.4f}(={_frac}) "
          f"share_of_range={_gap/_range30*100:.2f}% "
          f"a_steps {_a}->{_A} ({_A-_a:+d}, x{_A/_a:.4f}) "
          f"i_steps {_i}->{_I} ({_I-_i:+d}, x{_I/_i:.4f}) "
          f"gross_steps {_GL}->{_GH} ({_GH-_GL:+d}, x{_GH/_GL:.4f}) "
          f"i_share_gap={-_gap:+.4f} balance {_bal_l:.4f}->{_bal_h:.4f} "
          f"balance_diff={_bal_h-_bal_l:+.4f}(={_bal_frac})", flush=True)
    # (1) Shapley: lower (a,i) -> higher (A,I), two counterfactual paths
    _s00,_s10,_s01,_s11=_a/_GL,_A/(_A+_i),_a/(_a+_I),_A/_GH
    _shap_a=((_s10-_s00)+(_s11-_s01))/2
    _shap_i=((_s01-_s00)+(_s11-_s10))/2
    assert abs(_shap_a+_shap_i-_gap)<1e-12
    print(f"D5930 ADJ_SHAPLEY k{_hi['k']}-k{_lo['k']} counterfactuals "
          f"s({_a},{_i})={_s00:.4f} s({_A},{_i})={_s10:.4f} "
          f"s({_a},{_I})={_s01:.4f} s({_A},{_I})={_s11:.4f} "
          f"path_A_first a_effect={_s10-_s00:+.4f} then_i_effect={_s11-_s10:+.4f} "
          f"path_I_first i_effect={_s01-_s00:+.4f} then_a_effect={_s11-_s01:+.4f} "
          f"shapley_a={_shap_a:+.4f} ({_shap_a/_gap*100:.1f}% of gap) "
          f"shapley_i={_shap_i:+.4f} ({_shap_i/_gap*100:.1f}% of gap) "
          f"sum={_shap_a+_shap_i:+.4f}=gap", flush=True)
    # (2) log-odds
    _dlo=_math30.log(_A/_I)-_math30.log(_a/_i)
    _ln_a,_ln_i=_math30.log(_A/_a),_math30.log(_I/_i)
    assert abs(_dlo-(_ln_a-_ln_i))<1e-12
    _ror=_F30(_A,_I)/_F30(_a,_i)
    print(f"D5930 ADJ_LOGODDS k{_hi['k']}-k{_lo['k']} ln(a/i) "
          f"{_math30.log(_a/_i):+.4f}->{_math30.log(_A/_I):+.4f} diff={_dlo:+.4f} "
          f"(=ln{_ror}) = ln_a_ratio {_ln_a:+.4f} ({_ln_a/_dlo*100:.1f}% of net) "
          f"- ln_i_ratio {_ln_i:+.4f} ({-_ln_i/_dlo*100:.1f}% of net) "
          f"ratio_of_ratios={float(_ror):.4f}(={_ror})", flush=True)
    # (3) excess over proportional gross scaling from lower group
    _prop_a=_a*_GH/_GL; _prop_i=_i*_GH/_GL; _exc=_A-_prop_a
    assert abs(_exc/_GH-_gap)<1e-12 and abs(_exc+(_I-_prop_i))<1e-12
    print(f"D5930 ADJ_PROP k{_hi['k']}-k{_lo['k']} proportional_scaling "
          f"x{_GH}/{_GL}={_GH/_GL:.4f} from k{_lo['k']} would give "
          f"a_steps={_prop_a:.4f} i_steps={_prop_i:.4f} (a_share unchanged {_a/_GL:.4f}); "
          f"actual excess a={_exc:+.4f} steps i={_I-_prop_i:+.4f} steps; "
          f"excess_a_over_gross{_GH}={_exc/_GH:+.4f}=gap", flush=True)
assert abs(_gap_sum30-_range30)<1e-12
print(f"D5930 RANGE_CHECK adjacent_gaps_sum={_gap_sum30:.4f} range_k6_k8={_range30:.4f} "
      f"largest_adjacent=k5-k7 (+0.1642, 72.59% of range) "
      f"smallest_adjacent=k7-k8 (+0.0070, 3.09% of range) "
      f"note=order is one large mid gap plus two small gaps, not evenly spaced",
      flush=True)
# one-step sensitivity (descriptive fragility of the two small gaps)
for x in _ord30:
    _a,_i=_steps30(x['a']),_steps30(x['i']); _g=_a+_i; _s=_a/_g
    print(f"D5930 ONESTEP k={x['k']} a_share={_s:.4f} "
          f"a_plus1={(_a+1)/(_g+1):.4f}({(_a+1)/(_g+1)-_s:+.4f}) "
          f"i_plus1={_a/(_g+1):.4f}({_a/(_g+1)-_s:+.4f}) "
          f"a_minus1={(_a-1)/(_g-1):.4f}({(_a-1)/(_g-1)-_s:+.4f}) "
          f"i_minus1={_a/(_g-1):.4f}({_a/(_g-1)-_s:+.4f})", flush=True)
print("D5930 VERDICT same_sign_a_share_order_composition: "
      "k6 0.7647(13/4, gross17)>k5 0.7097(22/9, gross31)>k7 0.5455(12/10, gross22)>"
      "k8 0.5385(7/6, gross13, only both-negative group); adjacent gaps "
      "k6-k5 +0.0550(=29/527, 24.32% of range 0.2262) is an i-scarcity gap "
      "(a steps -9 but i steps -5 proportionally more: Shapley a -0.1001/i +0.1551, "
      "log-odds -0.5261/+0.8109), k5-k7 +0.1642(=56/341, 72.59% of range) is an "
      "a-abundance gap (a +10, i -1: Shapley a +0.1401/i +0.0241), k7-k8 "
      "+0.0070(=1/143, 3.09% of range) is near-cancellation (a +5 x1.7143 vs "
      "i +4 x1.6667: Shapley a +0.1309/i -0.1240); descriptive composition only, "
      "no threshold/filter inferred; report_only_no_filter", flush=True)
print("NOTE 5930 same-sign a-share order a/i composition + adjacent-gap "
      "decomposition only; ex-post in-sample MC accounting, shares/balance/"
      "log-odds/Shapley are descriptive diagnostics, no cut-off proposed; "
      "no filter/threshold/pass claim; frozen unchanged; cumulative trials "
      "548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5930')

# ================= 5935: three-gap Shapley sign composition =================
# 5930 engine above rerun verbatim (real recompute). This section asserts the
# 5930 key numbers, then for each adjacent gap (low -> high in a-share order)
# reports the actual Shapley_a / Shapley_i signs and the step thresholds at
# which each sign would flip under a frozen perturbation definition.
#
# FROZEN DEFINITION (report only, no filter, no threshold scanning as a rule):
#   s(x,y)=x/(x+y) in absolute steps (value*3 on the D grid).
#   Segment: low (a,i) -> high (A,I); gap=s(A,I)-s(a,i).
#   Shapley_a=0.5*[(s(A,i)-s(a,i))+(s(A,I)-s(a,I))]
#   Shapley_i=0.5*[(s(a,I)-s(a,i))+(s(A,I)-s(A,i))]; sum=gap.
#   Primary perturbation: move ONLY the high endpoint's one dimension
#   (A or I) by integer steps, low endpoint and the other high dimension
#   fixed, perturbed step count >=1. Direction is toward the low value,
#   then beyond it. "Zero threshold" = steps to reach Shapley=0 exactly;
#   "strict flip" = steps to first reach the opposite strict sign
#   (zero itself is not a flip). Cross-channel: perturb the OTHER high
#   dimension and ask whether this Shapley sign can flip at all.
#   Analytic fact checked by brute force below: for positive steps,
#   sign(Shapley_a)=sign(A-a) and sign(Shapley_i)=-sign(I-i), because
#   s is strictly increasing in x and strictly decreasing in y; hence the
#   own-dimension zero is at equality with the low value, strict flip is
#   one step beyond, and the cross dimension can never flip the sign
#   (it only rescales magnitude). No new sampling/params; formal_pass=0.
from fractions import Fraction as _F35
def _s35(x,y): return _F35(x,x+y)
def _shap35(a,i,A,I):
    sa=(_s35(A,i)-_s35(a,i)+_s35(A,I)-_s35(a,I))/2
    si=(_s35(a,I)-_s35(a,i)+_s35(A,I)-_s35(A,i))/2
    return sa,si
def _sgn35(v): return (v>0)-(v<0)
_by35={x['k']:x for x in rows}
def _steps35(v): return int(round(abs(v)*3))
_same35=[x for x in rows if (x['a']>0)==(x['i']>0)]
assert [x['k'] for x in _same35]==[5,6,7,8]
_ord35=sorted(_same35,key=lambda x:(-abs(x['a'])/(abs(x['a'])+abs(x['i'])),x['k']))
assert [x['k'] for x in _ord35]==[6,5,7,8]
_exp35={6:(13,4),5:(22,9),7:(12,10),8:(7,6)}
for _k,(_ea,_ei) in _exp35.items():
    assert _steps35(_by35[_k]['a'])==_ea and _steps35(_by35[_k]['i'])==_ei, _k
# segments low->high in a-share order, with 5930 gap/Shapley anchors (4dp)
_segs35=[(5,6,'0.0550','-0.1001','+0.1551'),
         (7,5,'0.1642','+0.1401','+0.0241'),
         (8,7,'0.0070','+0.1309','-0.1240')]
_segdata35=[]
for _lo_k,_hi_k,_g4,_sa4,_si4 in _segs35:
    _a,_i=_exp35[_lo_k]; _A,_I=_exp35[_hi_k]
    _gap=_s35(_A,_I)-_s35(_a,_i); _sa,_si=_shap35(_a,_i,_A,_I)
    assert _sa+_si==_gap
    assert f"{float(_gap):.4f}"==_g4, (_lo_k,_hi_k,_gap)
    assert f"{float(_sa):+.4f}"==_sa4 and f"{float(_si):+.4f}"==_si4, (_lo_k,_hi_k,_sa,_si)
    assert _sgn35(_sa)==_sgn35(_A-_a) and _sgn35(_si)==-_sgn35(_I-_i)
    _segdata35.append((_lo_k,_hi_k,_a,_i,_A,_I,_gap,_sa,_si))
print("ASSERT5935 5930 key numbers reproduced by real recompute: order "
      "k6 0.7647(13/4)>k5 0.7097(22/9)>k7 0.5455(12/10)>k8 0.5385(7/6); "
      "gaps k6-k5 +0.0550 k5-k7 +0.1642 k7-k8 +0.0070; Shapley a/i "
      "k6-k5 -0.1001/+0.1551, k5-k7 +0.1401/+0.0241, k7-k8 +0.1309/-0.1240",
      flush=True)
print("DEF5935 segment low(a,i)->high(A,I) in abs steps; s(x,y)=x/(x+y); "
      "Shapley_a=0.5[(s(A,i)-s(a,i))+(s(A,I)-s(a,I))], "
      "Shapley_i=0.5[(s(a,I)-s(a,i))+(s(A,I)-s(A,i))]; primary perturbation "
      "moves only high A or only high I by integer steps (low and other high "
      "dim fixed, perturbed>=1) toward then beyond the low value; "
      "zero_threshold=steps to Shapley=0, strict_flip=steps to opposite "
      "strict sign (zero is not a flip); cross-channel perturbs the other "
      "high dim; report only, no filter/threshold rule", flush=True)
print("FORMULA5935 for positive steps sign(Shapley_a)=sign(A-a), "
      "sign(Shapley_i)=-sign(I-i) (s strictly inc in x, dec in y); "
      "own-dim zero at A=a resp. I=i, strict flip one step beyond, i.e. "
      "zero_threshold=|delta|, strict_flip=|delta|+1; cross-dim perturbation "
      "cannot flip either sign at any positive step count (magnitude only); "
      "verified by brute force per segment below", flush=True)
for _lo_k,_hi_k,_a,_i,_A,_I,_gap,_sa,_si in _segdata35:
    _da,_di=_A-_a,_I-_i
    print(f"D5935 SEG k{_hi_k}-k{_lo_k} low=({_a},{_i}) high=({_A},{_I}) "
          f"delta_a={_da:+d} delta_i={_di:+d} gap={float(_gap):+.4f}(={_gap}) "
          f"shapley_a={float(_sa):+.4f}(={_sa}, sign={'+' if _sa>0 else '-'}) "
          f"shapley_i={float(_si):+.4f}(={_si}, sign={'+' if _si>0 else '-'}) "
          f"sign_pair=({'+' if _sa>0 else '-'},{'+' if _si>0 else '-'}) "
          f"shapley_a_pct_of_gap={float(_sa/_gap)*100:.1f}% "
          f"shapley_i_pct_of_gap={float(_si/_gap)*100:.1f}%", flush=True)
    # own-channel brute force: move high dim toward/beyond low value
    for _chan,_cur,_target,_base,_which in (
            ('A->Shapley_a',_A,_a,_sa,0),('I->Shapley_i',_I,_i,_si,1)):
        _step=1 if _target>_cur else -1
        _zero_at=_flip_at=None; _zero_val=_flip_val=None; _flip_shap=None
        for _n in range(1,200):
            _v=_cur+_step*_n
            if _v<1: break
            _sa2,_si2=_shap35(_a,_i,_v,_I) if _which==0 else _shap35(_a,_i,_A,_v)
            _cur_shap=_sa2 if _which==0 else _si2
            if _cur_shap==0 and _zero_at is None:
                _zero_at,_zero_val=_n,_v
            if _sgn35(_cur_shap)==-_sgn35(_base):
                _flip_at,_flip_val,_flip_shap=_n,_v,_cur_shap; break
        _delta=_cur-_target
        assert _zero_at==abs(_delta) and _zero_val==_target, (_chan,_zero_at)
        assert _flip_at==abs(_delta)+1 and _flip_val==_target+_step, (_chan,_flip_at)
        print(f"D5935 OWN k{_hi_k}-k{_lo_k} {_chan} high {_cur}->{_target} "
              f"(delta={_delta:+d}) direction={'increase' if _step>0 else 'decrease'} "
              f"zero_threshold_steps={_zero_at} (at {_zero_val}, Shapley=0) "
              f"strict_flip_steps={_flip_at} (at {_flip_val}, "
              f"Shapley={float(_flip_shap):+.4f}) "
              f"zero_as_pct_of_high={_zero_at/_cur*100:.1f}% "
              f"flip_as_pct_of_high={_flip_at/_cur*100:.1f}% "
              f"flip_as_pct_of_high_gross={_flip_at/(_A+_I)*100:.1f}%", flush=True)
    # cross-channel brute force scan 1..500 (check of analytic no-flip)
    for _chan,_which,_base in (('I->Shapley_a',0,_sa),('A->Shapley_i',1,_si)):
        _signs=set()
        for _v in range(1,501):
            _sa2,_si2=_shap35(_a,_i,_A,_v) if _which==0 else _shap35(_a,_i,_v,_I)
            _signs.add(_sgn35(_sa2 if _which==0 else _si2))
        assert _signs=={_sgn35(_base)}, (_chan,_signs)
        print(f"D5935 CROSS k{_hi_k}-k{_lo_k} {_chan} scan perturbed=1..500 "
              f"sign_always={'+' if _base>0 else '-'} flip_threshold=none "
              f"(no positive integer step count flips; magnitude only)",
              flush=True)
    # low-endpoint symmetry check: move low dim toward/beyond high value
    for _chan,_cur,_target,_base,_which in (
            ('a->Shapley_a',_a,_A,_sa,0),('i->Shapley_i',_i,_I,_si,1)):
        _step=1 if _target>_cur else -1
        _zero_at=_flip_at=None
        for _n in range(1,200):
            _v=_cur+_step*_n
            if _v<1: break
            _sa2,_si2=_shap35(_v,_i,_A,_I) if _which==0 else _shap35(_a,_v,_A,_I)
            _cur_shap=_sa2 if _which==0 else _si2
            if _cur_shap==0 and _zero_at is None: _zero_at=_n
            if _sgn35(_cur_shap)==-_sgn35(_base): _flip_at=_n; break
        assert _zero_at==abs(_target-_cur) and _flip_at==abs(_target-_cur)+1
        print(f"D5935 LO_CHECK k{_hi_k}-k{_lo_k} {_chan} low {_cur}->{_target} "
              f"zero_threshold_steps={_zero_at} strict_flip_steps={_flip_at} "
              f"(same counts as high-endpoint perturbation)", flush=True)
# composition summary across the three segments
_pairs=[('+' if s[7]>0 else '-', '+' if s[8]>0 else '-') for s in _segdata35]
assert _pairs==[('-','+'),('+','+'),('+','-')]
_flips=[(abs(s[4]-s[2])+1, abs(s[5]-s[3])+1) for s in _segdata35]
assert _flips==[(10,6),(11,2),(6,5)]
print("D5935 COMPOSITION sign_pairs k6-k5=(-,+) k5-k7=(+,+) k7-k8=(+,-); "
      "no (-,-) segment (sum=gap>0 forbids it); strict_flip_steps (a,i) "
      "k6-k5=(10,6) k5-k7=(11,2) k7-k8=(6,5); smallest flip distance is "
      "k5-k7 Shapley_i 2 steps (I 9->11, delta_i=-1) despite the largest "
      "gap +0.1642; largest is k5-k7 Shapley_a 11 steps (A 22->11); "
      "near-cancellation k7-k8 (gap +0.0070) still needs 6/5 steps because "
      "delta_a=+5/delta_i=+4 are large and offsetting; flip distance is set "
      "by |delta| of the own dimension, not by gap size", flush=True)
print("D5935 VERDICT three-gap Shapley signs are own-delta signs: "
      "k6-k5 (-0.1001/+0.1551) flip 10/6 steps, k5-k7 (+0.1401/+0.0241) "
      "flip 11/2 steps, k7-k8 (+0.1309/-0.1240) flip 6/5 steps "
      "(zero thresholds one step less: 9/5, 10/1, 5/4); cross-dimension "
      "perturbation never flips either sign; descriptive composition only, "
      "no threshold/filter inferred; report_only_no_filter", flush=True)
print("NOTE 5935 three-gap Shapley sign composition + sign-flip step "
      "thresholds only; ex-post in-sample MC accounting, Shapley signs and "
      "flip distances are descriptive diagnostics, no cut-off proposed; "
      "no filter/threshold/pass claim; frozen unchanged; cumulative trials "
      "548 unchanged, no new params")
print('formal_pass=0')
print('DONE 5935')
