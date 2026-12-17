#!/usr/bin/env python3
"""5810 548 DelA paired-percentile composition: why Mixture broad@1% paired 94.40 (56/1000) vs vs-med30 97.00 (30/1000). Reuses 5805 head verbatim (data/caliber/seeds); exact accounting decomposition only, no filter, formal_pass=0."""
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


# ================= 5810: paired 94.40 vs vs-med30 97.00 decomposition (DelA Mixture broad @1%) =================
# Head above is 5805 verbatim through run_random() (SHA gate, v2 universe, 548/DelA/DelB pools,
# 30 schedules/variant, broad/joint_elig pools, run_random). Below only re-runs the exact 5805
# DelA Mixture broad arm (alloc seed 58050102, inner seeds 58051000+sd, 1000 reps) and does
# exact accounting on the SAME random draws: vs-med30 and paired differ only in the threshold
# (constant med30 vs drawn schedule's own terminal), so the random same-day picks contribute
# identically to both and cannot explain the gap; the gap is threshold (schedule-terminal)
# dispersion. That dispersion is then split, vs median-seed schedule, into (i) same-entry-day
# substitute picks and (ii) entry-date-set differences (occupancy/deferral), via exact log sums.
vd = variant_data['DelA_delOcc_cluster8']
scheds, strat_terms, strat_open, med, ms, pools = (vd['scheds'], vd['strat_terms'], vd['strat_open'],
                                                  vd['med'], vd['ms'], vd['pools'])
REPS = 1000
alloc = np.random.default_rng(58050102).integers(0, 30, size=REPS)
tb = {k: np.empty(REPS) for k in ('cost0.0025', 'cost0.005', 'cost0.01', 'open_slip')}
for sd in range(30):
    pos = np.where(alloc == sd)[0]
    if len(pos) == 0:
        continue
    o, _ov = run_random(scheds[sd], len(pos), 58051000 + sd, pools['broad'])
    for k in tb:
        tb[k][pos] = o[k]
rand = tb['cost0.01']
med30 = med[0.01]
paired = np.array([strat_terms[0.01][i] for i in alloc])
ge_med = rand >= med30
ge_pair = rand >= paired
n_med, n_pair = int(ge_med.sum()), int(ge_pair.sum())
print(f"REPRO DelA Mixture_broad cost0.01 reps={REPS} alloc_seed=58050102 inner_seed=58051000+sd "
      f"med30={med30:.6f} median_seed={ms} median_seed_term={strat_terms[0.01][ms]:.6f} "
      f"rand_med={np.median(rand):.4f} n_ge_med30={n_med} pctile_vs_med30={(REPS-n_med)/REPS*100:.2f} "
      f"n_ge_paired={n_pair} pctile_paired={(REPS-n_pair)/REPS*100:.2f} gap_reps={n_pair-n_med} "
      f"gap_pp={(n_pair-n_med)/REPS*100:.2f}", flush=True)
assert n_med == 30 and n_pair == 56 and abs(med30 - 1.7724) < 5e-5 and abs(np.median(rand) - 1.1171) < 5e-5
for label, arr, thr_med, thr_pair in (
        ('cost0.0025', tb['cost0.0025'], med[0.0025], np.array([strat_terms[0.0025][i] for i in alloc])),
        ('cost0.005', tb['cost0.005'], med[0.005], np.array([strat_terms[0.005][i] for i in alloc])),
        ('open_slip', tb['open_slip'], float(np.median(list(strat_open.values()))),
         np.array([strat_open[i] for i in alloc]))):
    a, b = int((arr >= thr_med).sum()), int((arr >= thr_pair).sum())
    print(f"COSTSENS {label} n_ge_med30={a} pctile_vs_med30={(REPS-a)/10:.2f} n_ge_paired={b} "
          f"pctile_paired={(REPS-b)/10:.2f} gap_reps={b-a}", flush=True)

both = int((ge_med & ge_pair).sum()); only_pair = int((~ge_med & ge_pair).sum())
only_med = int((ge_med & ~ge_pair).sum()); neither = int((~ge_med & ~ge_pair).sum())
print(f"CELLS both_ge={both} only_paired_ge={only_pair} only_med30_ge={only_med} neither={neither} "
      f"check_sum={both+only_pair+only_med+neither} net_gap={only_pair-only_med}", flush=True)
assert both + only_pair + only_med + neither == REPS and only_pair - only_med == n_pair - n_med
# Logical necessity check: only_paired reps must sit in [paired, med30) => paired<med30; vice versa.
assert bool((paired[~ge_med & ge_pair] < med30).all()) and bool((paired[ge_med & ~ge_pair] > med30).all())
for nm, m in (('only_paired', ~ge_med & ge_pair), ('only_med30', ge_med & ~ge_pair), ('both', ge_med & ge_pair)):
    if m.sum():
        print(f"CELLDETAIL {nm} n={int(m.sum())} schedules_involved={len(set(alloc[m].tolist()))} "
              f"paired_term_med={np.median(paired[m]):.4f} paired_term_min={paired[m].min():.4f} "
              f"paired_term_max={paired[m].max():.4f} rand_med={np.median(rand[m]):.4f} "
              f"rand_min={rand[m].min():.4f} rand_max={rand[m].max():.4f} "
              f"gap_to_med30_med={np.median(np.abs(paired[m]-med30)):.4f}", flush=True)

# ---- per-schedule accounting (seed order), then concentration ----
rows = []
for sd in range(30):
    m = alloc == sd
    r = dict(sd=sd, alloc=int(m.sum()), strat=strat_terms[0.01][sd],
             ge_med=int(ge_med[m].sum()), ge_pair=int(ge_pair[m].sum()),
             only_pair=int((~ge_med & ge_pair)[m].sum()), only_med=int((ge_med & ~ge_pair)[m].sum()),
             rand_med=float(np.median(rand[m])) if m.sum() else float('nan'))
    r['net'] = r['ge_pair'] - r['ge_med']
    rows.append(r)
    print(f"PERSD sd={sd} alloc={r['alloc']} strat={r['strat']:.4f} strat_minus_med30={r['strat']-med30:+.4f} "
          f"log_strat_over_med30={math.log(r['strat']/med30):+.4f} rand_med={r['rand_med']:.4f} "
          f"ge_med30={r['ge_med']} ge_paired={r['ge_pair']} only_paired={r['only_pair']} "
          f"only_med30={r['only_med']} net={r['net']:+d}", flush=True)
assert sum(r['net'] for r in rows) == n_pair - n_med
for nm, sel in (('strat_below_med30', [r for r in rows if r['strat'] < med30]),
                ('strat_above_med30', [r for r in rows if r['strat'] > med30])):
    print(f"GROUP {nm} schedules={len(sel)} alloc_reps={sum(r['alloc'] for r in sel)} "
          f"strat_med={np.median([r['strat'] for r in sel]):.4f} strat_min={min(r['strat'] for r in sel):.4f} "
          f"strat_max={max(r['strat'] for r in sel):.4f} ge_med30={sum(r['ge_med'] for r in sel)} "
          f"ge_paired={sum(r['ge_pair'] for r in sel)} net={sum(r['net'] for r in sel):+d}", flush=True)
srt = sorted(rows, key=lambda r: -r['net'])
print("CONC net_contributors_desc " + " ".join(f"sd{r['sd']}:{r['net']:+d}(strat{r['strat']:.4f},alloc{r['alloc']})"
                                               for r in srt if r['net'] != 0), flush=True)
pos_net = sum(r['net'] for r in rows if r['net'] > 0); neg_net = sum(r['net'] for r in rows if r['net'] < 0)
print(f"CONC positive_net_sum={pos_net:+d} from {sum(1 for r in rows if r['net']>0)} schedules; "
      f"negative_net_sum={neg_net:+d} from {sum(1 for r in rows if r['net']<0)} schedules; "
      f"zero_net={sum(1 for r in rows if r['net']==0)} schedules; "
      f"top3_positive_share_of_gross_positive={sum(r['net'] for r in srt[:3])/pos_net:.4f}", flush=True)
# Equal-schedule-weight counterfactual (alloc counts 22..43 vs uniform): descriptive only,
# per-sd rates estimated on that sd's allocated draws.
eq_pair = float(np.mean([r['ge_pair'] / r['alloc'] for r in rows]))
eq_med = float(np.mean([r['ge_med'] / r['alloc'] for r in rows]))
print(f"ALLOCWEIGHT alloc_min={min(r['alloc'] for r in rows)} alloc_med={np.median([r['alloc'] for r in rows]):.0f} "
      f"alloc_max={max(r['alloc'] for r in rows)} realized_ge_paired_rate={n_pair/REPS:.4f} "
      f"equal_schedule_weight_ge_paired_rate={eq_pair:.4f} realized_ge_med30_rate={n_med/REPS:.4f} "
      f"equal_schedule_weight_ge_med30_rate={eq_med:.4f} realized_gap_pp={(n_pair-n_med)/10:.2f} "
      f"equal_weight_gap_pp={(eq_pair-eq_med)*100:.2f} alloc_weighting_part_pp={(n_pair-n_med)/10-(eq_pair-eq_med)*100:+.2f}",
      flush=True)

# ---- schedule-composition split vs median-seed schedule: same-day substitute vs entry-date set ----
# Exact log accounting: log(strat_sd)-log(strat_ms) =
#   [sum log fac sd common-day-diff-pick - sum log fac ms common-day-diff-pick]   (same-day substitute)
# + [sum log fac sd sd-only-day - sum log fac ms ms-only-day]                   (entry-date set)
# + [sum log fac sd common-day-same-pick - sum log fac ms common-day-same-pick] (capacity-path residual;
#   same stock/day, fac differs only via running-capital capacity truncation frac)
ms_by_en = {x['en']: x for x in scheds[ms]}
comp = []
for sd in range(30):
    by_en = {x['en']: x for x in scheds[sd]}
    common = sorted(set(by_en) & set(ms_by_en))
    same = [t for t in common if by_en[t]['i'] == ms_by_en[t]['i']]
    diff = [t for t in common if by_en[t]['i'] != ms_by_en[t]['i']]
    sd_only = sorted(set(by_en) - set(ms_by_en)); ms_only = sorted(set(ms_by_en) - set(by_en))
    lf = lambda xs, src: float(sum(math.log(src[t]['fac']) for t in xs))
    c_sub = lf(diff, by_en) - lf(diff, ms_by_en)
    c_set = lf(sd_only, by_en) - lf(ms_only, ms_by_en)
    c_same = lf(same, by_en) - lf(same, ms_by_en)
    total = math.log(strat_terms[0.01][sd] / strat_terms[0.01][ms])
    assert abs(c_sub + c_set + c_same - total) < 1e-9, (sd, c_sub + c_set + c_same, total)
    comp.append(dict(sd=sd, trades=len(scheds[sd]), common=len(common), same=len(same), diff=len(diff),
                     sd_only=len(sd_only), ms_only=len(ms_only), c_sub=c_sub, c_set=c_set,
                     c_same=c_same, total=total))
    print(f"COMP sd={sd} trades={len(scheds[sd])} common_days={len(common)} common_same_pick={len(same)} "
          f"common_diff_pick_sameday_sub={len(diff)} sd_only_days={len(sd_only)} ms_only_days={len(ms_only)} "
          f"logdiff_vs_ms={total:+.4f} comp_sameday_sub={c_sub:+.4f} comp_entrydate_set={c_set:+.4f} "
          f"comp_samepick_capacity_resid={c_same:+.4f}", flush=True)
ex = [c for c in comp if c['sd'] != ms]
for key in ('common', 'same', 'diff', 'sd_only', 'ms_only'):
    v = np.array([c[key] for c in ex], float)
    print(f"COMPAGG excl_ms {key} mean={v.mean():.2f} med={np.median(v):.0f} min={v.min():.0f} max={v.max():.0f}", flush=True)
pool_days = sorted(vd['by'].keys())
taken_counts = [sum(1 for sd in range(30) if t in {x['en'] for x in scheds[sd]}) for t in pool_days]
print(f"COMPAGG pool_entry_days={len(pool_days)} union_schedule_days={len(set(x['en'] for sd in range(30) for x in scheds[sd]))} "
      f"intersection_schedule_days={len(set.intersection(*[{x['en'] for x in scheds[sd]} for sd in range(30)]))} "
      f"pool_day_taken_in_schedules min={min(taken_counts)} med={np.median(taken_counts):.0f} max={max(taken_counts)} "
      f"candidate_pool_size_per_pool_day med={np.median([len(vd['by'][t]) for t in pool_days]):.0f} "
      f"min={min(len(vd['by'][t]) for t in pool_days)} max={max(len(vd['by'][t]) for t in pool_days)}", flush=True)
# Variance split of log-terminal dispersion across 30 schedules (population, ddof=0; cov terms raw).
for nm, wts in (('equal_schedule', np.ones(30) / 30),
                ('alloc_weighted', np.array([r['alloc'] for r in rows], float) / REPS)):
    parts = {k: np.array([c[k] for c in comp], float) for k in ('c_sub', 'c_set', 'c_same', 'total')}
    def wvar(x):
        mu = float((wts * x).sum()); return float((wts * (x - mu) ** 2).sum())
    def wcov(x, y):
        return float((wts * (x - (wts * x).sum()) * (y - (wts * y).sum())).sum())
    vt = wvar(parts['total'])
    print(f"VARSPLIT {nm} var_total_logdiff={vt:.6f} sd_total={math.sqrt(vt):.4f} "
          f"var_sameday_sub={wvar(parts['c_sub']):.6f} share={wvar(parts['c_sub'])/vt:.4f} "
          f"var_entrydate_set={wvar(parts['c_set']):.6f} share={wvar(parts['c_set'])/vt:.4f} "
          f"var_samepick_resid={wvar(parts['c_same']):.6f} share={wvar(parts['c_same'])/vt:.4f} "
          f"cov_sub_set={wcov(parts['c_sub'],parts['c_set']):+.6f} cov_sub_same={wcov(parts['c_sub'],parts['c_same']):+.6f} "
          f"cov_set_same={wcov(parts['c_set'],parts['c_same']):+.6f} "
          f"mean_abs_sameday_sub={float((wts*np.abs(parts['c_sub'])).sum()):.4f} "
          f"mean_abs_entrydate_set={float((wts*np.abs(parts['c_set'])).sum()):.4f} "
          f"mean_abs_samepick_resid={float((wts*np.abs(parts['c_same'])).sum()):.4f}", flush=True)
# Composition of the schedules that actually produce the gross flows.
for nm, m in (('only_paired', ~ge_med & ge_pair), ('only_med30', ge_med & ~ge_pair)):
    sds = sorted(set(alloc[m].tolist()))
    if sds:
        print(f"FLOWCOMP {nm} reps={int(m.sum())} schedules={sds} "
              f"mean_common_diff_pick={np.mean([comp[s]['diff'] for s in sds]):.2f} "
              f"mean_sd_only_days={np.mean([comp[s]['sd_only'] for s in sds]):.2f} "
              f"mean_comp_sameday_sub={np.mean([comp[s]['c_sub'] for s in sds]):+.4f} "
              f"mean_comp_entrydate_set={np.mean([comp[s]['c_set'] for s in sds]):+.4f} "
              f"mean_logdiff_vs_ms={np.mean([comp[s]['total'] for s in sds]):+.4f}", flush=True)
strat_all = np.array([strat_terms[0.01][i] for i in range(30)])
print(f"STRATDISP DelA strat30 min={strat_all.min():.4f} p10={np.percentile(strat_all,10):.4f} "
      f"med30={med30:.4f} p90={np.percentile(strat_all,90):.4f} max={strat_all.max():.4f} "
      f"below_med30={int((strat_all<med30).sum())} above_med30={int((strat_all>med30).sum())} "
      f"alloc_reps_below={int(sum(r['alloc'] for r in rows if r['strat']<med30))} "
      f"alloc_reps_above={int(sum(r['alloc'] for r in rows if r['strat']>med30))}", flush=True)
entry_tuples = {tuple(x['en'] for x in scheds[sd]) for sd in range(30)}
assert len(entry_tuples) == 1  # entry-date set identical across all 30 schedules
taken_days = sorted(entry_tuples.pop())
cand_counts = [len(vd['by'][t]) for t in taken_days]
distinct_picks = [len({[x for x in scheds[sd] if x['en'] == t][0]['i'] for sd in range(30)}) for t in taken_days]
print(f"ENTRYSET distinct_entry_date_tuples_across_30={len(entry_tuples)+1} taken_days={len(taken_days)} "
      f"first={days[taken_days[0]]} last={days[taken_days[-1]]} "
      f"candidate_counts_on_taken_days={cand_counts} days_with_gt1_candidate={sum(1 for c in cand_counts if c>1)} "
      f"distinct_picks_per_taken_day={distinct_picks} "
      f"min_gap_trading_days_between_taken={min(b-a for a,b in zip(taken_days,taken_days[1:]))} "
      f"max_hold_span_ex_minus_en={max(x['ex']-x['en'] for sd in range(30) for x in scheds[sd])}", flush=True)
print("NOTE 5810 accounting only: same 1000 random draws both calibers, gap is threshold dispersion "
      "(paired schedule terminal vs constant med30), upstream split same-day substitute vs entry-date set "
      "vs median-seed schedule; no filter, no threshold scan, no pass claim; cumulative trials 548 unchanged")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5810')
