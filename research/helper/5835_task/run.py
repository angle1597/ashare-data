#!/usr/bin/env python3
"""5835 548 delete 2025-05-06 paired-percentile jump decomposition: 5830 head verbatim (5805 engine/DelA anchors/run_random/pct_report), tail decomposes Mixture broad paired 94.40->98.20 (@1%) into strat lower-tail lift / distribution narrowing / per-candidate-seed contributions / random-column deletion vs MC redraw. Report only, no filter, formal_pass=0."""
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

alloc, mix, pickdiff = mixture_matched('broad', 58050102, 0)
counts = np.bincount(alloc, minlength=30)
print(f"ALLOC Mixture_broad seed=58050102 counts_min={counts.min()} counts_med={np.median(counts):.0f} counts_max={counts.max()} "
      f"pre_drop_cols_identical=14/14 last7_pick_diff_share={pickdiff:.4f}", flush=True)
# anchors: paired n_ge before/after at three costs + open, and vs-median (5805/5830 values)
EXP = {  # lab: (n_ge_paired_before, n_ge_paired_after, n_ge_med_before, n_ge_med_after, rand_med_before, rand_med_after)
 'cost0.0025': (44, 13, 27, 12, 1.2682, 1.2383),
 'cost0.005':  (46, 14, 28, 13, 1.2182, 1.1877),
 'cost0.01':   (56, 18, 30, 16, 1.1171, 1.0952),
 'open_slip':  (56, 18, 30, 16, 1.1160, 1.0943),
}
STRAT0 = {'cost0.0025': strat_terms[0.0025], 'cost0.005': strat_terms[0.005],
          'cost0.01': strat_terms[0.01], 'open_slip': strat_open}
STRAT1 = {'cost0.0025': del_terms[0.0025], 'cost0.005': del_terms[0.005],
          'cost0.01': del_terms[0.01], 'open_slip': del_open}
MED0 = {'cost0.0025': med[0.0025], 'cost0.005': med[0.005], 'cost0.01': med[0.01],
        'open_slip': float(np.median(list(strat_open.values())))}
MED1 = {'cost0.0025': del_med[0.0025], 'cost0.005': del_med[0.005], 'cost0.01': del_med[0.01],
        'open_slip': del_open_med}
for lab in ('cost0.0025', 'cost0.005', 'cost0.01', 'open_slip'):
    S0 = np.array([STRAT0[lab][i] for i in alloc]); S1 = np.array([STRAT1[lab][i] for i in alloc])
    R0, R1 = mix[lab]['R0'], mix[lab]['R1']
    got = (int((R0 >= S0).sum()), int((R1 >= S1).sum()),
           int((R0 >= MED0[lab]).sum()), int((R1 >= MED1[lab]).sum()))
    assert got == EXP[lab][:4], (lab, got, EXP[lab][:4])
    assert abs(float(np.median(R0)) - EXP[lab][4]) < 5e-5 and abs(float(np.median(R1)) - EXP[lab][5]) < 5e-5, lab
    print(f"PAIRED {lab} broad n_ge_before={got[0]}/1000 pctile_before={(1000-got[0])/10:.2f} "
          f"n_ge_after={got[1]}/1000 pctile_after={(1000-got[1])/10:.2f} delta_pp={(got[0]-got[1])/10:+.2f} "
          f"vs_med n_ge {got[2]}->{got[3]} pctile {(1000-got[2])/10:.2f}->{(1000-got[3])/10:.2f} "
          f"rand_med {np.median(R0):.4f}->{np.median(R1):.4f}", flush=True)
print("ASSERT 5805 paired 94.40 (56/1000) and 5830 paired 98.20 (18/1000) @1% broad reproduced exactly, three costs + open + vs-median", flush=True)
print("DEF paired_pctile: per rep, alloc draws 1 of 30 strat schedules (seed 58050102); random terminal on that "
      "schedule's entry dates vs THAT schedule's own strat terminal (not the 30-seed median); pctile=(1000-n_ge)/10, "
      "n_ge=#{rep: rand>=strat_alloc}; before=DelA 22 trades, after=trade-delete 2025-05-06 21 trades; alloc and "
      "inner seeds identical before/after, so reps match 1:1 (first 14 random cols identical, last 7 redrawn)", flush=True)
pct_report("5835_Mixture_broad_cost0.01_vs_paired_before", mix['cost0.01']['R0'],
           np.array([strat_terms[0.01][i] for i in alloc]))
pct_report("5835_Mixture_broad_cost0.01_vs_paired_after", mix['cost0.01']['R1'],
           np.array([del_terms[0.01][i] for i in alloc]))

# ---- (ii) strat 30-seed distribution before/after: tail lift vs median/upper, narrowing ----
QS = [0, 10, 25, 50, 75, 90, 100]
for lab, c in (('cost0.0025', 0.0025), ('cost0.005', 0.005), ('cost0.01', 0.01)):
    a = np.array([strat_terms[c][i] for i in range(30)]); b = np.array([del_terms[c][i] for i in range(30)])
    qa = np.percentile(a, QS); qb = np.percentile(b, QS)
    print(f"STRATDIST {lab} before " + ' '.join(f"p{q}={v:.4f}" for q, v in zip(QS, qa)) +
          f" IQR={qa[4]-qa[2]:.4f} p90-p10={qa[5]-qa[1]:.4f} range={qa[6]-qa[0]:.4f} sd={a.std(ddof=1):.4f} sdlog={np.log(a).std(ddof=1):.4f} meanlog={np.log(a).mean():.4f}", flush=True)
    print(f"STRATDIST {lab} after  " + ' '.join(f"p{q}={v:.4f}" for q, v in zip(QS, qb)) +
          f" IQR={qb[4]-qb[2]:.4f} p90-p10={qb[5]-qb[1]:.4f} range={qb[6]-qb[0]:.4f} sd={b.std(ddof=1):.4f} sdlog={np.log(b).std(ddof=1):.4f} meanlog={np.log(b).mean():.4f}", flush=True)
    print(f"STRATDIST {lab} delta  " + ' '.join(f"p{q}={vb-va:+.4f}" for q, va, vb in zip(QS, qa, qb)) +
          f" IQR={qb[4]-qb[2]-(qa[4]-qa[2]):+.4f} p90-p10={qb[5]-qb[1]-(qa[5]-qa[1]):+.4f} range={qb[6]-qb[0]-(qa[6]-qa[0]):+.4f} "
          f"sdlog={np.log(b).std(ddof=1)-np.log(a).std(ddof=1):+.4f} meanlog={np.log(b).mean()-np.log(a).mean():+.4f}", flush=True)
a1 = np.array([strat_terms[0.01][i] for i in range(30)]); b1 = np.array([del_terms[0.01][i] for i in range(30)])
pick_sym = {sd: [x['sym'] for x in scheds[sd] if x['en'] == drop_en][0] for sd in range(30)}
for k in (5, 10, 15):
    bot_a = np.argsort(a1)[:k]; bot_b = np.argsort(b1)[:k]
    print(f"BOTTOM{k} @1% before comp={dict(sorted(_Counter(pick_sym[i] for i in bot_a).items()))} "
          f"after comp={dict(sorted(_Counter(pick_sym[i] for i in bot_b).items()))}", flush=True)
dlog_seed = np.log(b1) - np.log(a1)
print(f"SEEDDELTA @1% dlogS quantiles " + ' '.join(f"p{q}={v:+.4f}" for q, v in zip(QS, np.percentile(dlog_seed, QS))) +
      f" n_up={int((dlog_seed>0).sum())}/30 n_down={int((dlog_seed<0).sum())}/30", flush=True)

# ---- random distribution before / frozen / after @1% ----
for name in ('R0', 'Rf', 'R1'):
    r = mix['cost0.01'][name]; q = np.percentile(r, QS)
    print(f"RANDDIST cost0.01 {name} " + ' '.join(f"p{qq}={v:.4f}" for qq, v in zip(QS, q)) +
          f" p99={np.percentile(r,99):.4f} IQR={q[4]-q[2]:.4f} p90-p10={q[5]-q[1]:.4f} sdlog={np.log(r).std(ddof=1):.4f} meanlog={np.log(r).mean():.4f}", flush=True)

# ---- (i)+(iv) per-rep transitions and accounting decomposition @1% ----
S0 = np.array([strat_terms[0.01][i] for i in alloc]); S1 = np.array([del_terms[0.01][i] for i in alloc])
R0, Rf, R1 = mix['cost0.01']['R0'], mix['cost0.01']['Rf'], mix['cost0.01']['R1']
E = {(rn, sn): (R >= S) for rn, R in (('R0', R0), ('Rf', Rf), ('R1', R1)) for sn, S in (('S0', S0), ('S1', S1))}
for rn in ('R0', 'Rf', 'R1'):
    print(f"CELL {rn} n_ge_vs_S0={int(E[(rn,'S0')].sum())}/1000 pctile={(1000-int(E[(rn,'S0')].sum()))/10:.2f} "
          f"n_ge_vs_S1={int(E[(rn,'S1')].sum())}/1000 pctile={(1000-int(E[(rn,'S1')].sum()))/10:.2f}", flush=True)
e0, e1 = E[('R0', 'S0')], E[('R1', 'S1')]
print(f"TRANSITION exceed_both={int((e0&e1).sum())} exceed_before_only={int((e0&~e1).sum())} "
      f"exceed_after_only={int((~e0&e1).sum())} exceed_neither={int((~e0&~e1).sum())} net_n_ge_delta={int(e1.sum()-e0.sum()):+d} "
      f"(pctile delta {(int(e0.sum())-int(e1.sum()))/10:+.2f}pp)", flush=True)
# paths from (R0,S0) to (R1,S1); steps: S=strat delete, D=random frozen delete, M=MC redraw
PATHS = {'S_D_M': [('R0', 'S0'), ('R0', 'S1'), ('Rf', 'S1'), ('R1', 'S1')],
         'D_S_M': [('R0', 'S0'), ('Rf', 'S0'), ('Rf', 'S1'), ('R1', 'S1')],
         'D_M_S': [('R0', 'S0'), ('Rf', 'S0'), ('R1', 'S0'), ('R1', 'S1')]}
STEPNAME = {('R0', 'S0', 'R0', 'S1'): 'S', ('Rf', 'S0', 'Rf', 'S1'): 'S', ('R1', 'S0', 'R1', 'S1'): 'S',
            ('R0', 'S0', 'Rf', 'S0'): 'D', ('R0', 'S1', 'Rf', 'S1'): 'D',
            ('Rf', 'S1', 'R1', 'S1'): 'M', ('Rf', 'S0', 'R1', 'S0'): 'M'}
marg = {'S': [], 'D': [], 'M': []}
for pname, cells in PATHS.items():
    ns = [int(E[c].sum()) for c in cells]
    steps = []
    for (c_a, c_b), na, nb in zip(zip(cells, cells[1:]), ns, ns[1:]):
        st = STEPNAME[(c_a[0], c_a[1], c_b[0], c_b[1])]
        marg[st].append(nb - na); steps.append(f"{st}:{nb-na:+d}")
    print(f"PATH {pname} n_ge {'->'.join(str(n) for n in ns)} steps_n_ge_delta {' '.join(steps)}", flush=True)
tot = int(e1.sum() - e0.sum())
avg = {k: float(np.mean(v)) for k, v in marg.items()}
print(f"ATTRIB avg_over_3_paths n_ge_delta S_strat_delete={avg['S']:+.2f} D_random_frozen_delete={avg['D']:+.2f} "
      f"M_MC_redraw={avg['M']:+.2f} sum={sum(avg.values()):+.2f} total={tot:+d} "
      f"shares_of_net S={avg['S']/tot:.4f} D={avg['D']/tot:.4f} M={avg['M']/tot:.4f} "
      f"(accounting identity, order-dependent; M is redraw noise, not a deletion effect)", flush=True)
# paired margin decomposition: M=log(S/R); dM = dlogS - dlogRf_del - dlogR_redraw
m0 = np.log(S0) - np.log(R0); m1 = np.log(S1) - np.log(R1)
comp = {'dlogS_strat': np.log(S1) - np.log(S0),
        'minus_dlogR_frozen_delete': -(np.log(Rf) - np.log(R0)),
        'minus_dlogR_MC_redraw': -(np.log(R1) - np.log(Rf)),
        'dM_total': m1 - m0}
assert np.allclose(comp['dM_total'], comp['dlogS_strat'] + comp['minus_dlogR_frozen_delete'] + comp['minus_dlogR_MC_redraw'])
for name, v in comp.items():
    print(f"MARGIN {name} mean={v.mean():+.4f} sd={v.std(ddof=1):.4f} " +
          ' '.join(f"p{q}={x:+.4f}" for q, x in zip([10, 25, 50, 75, 90], np.percentile(v, [10, 25, 50, 75, 90]))), flush=True)
print(f"MARGIN level before mean={m0.mean():.4f} sd={m0.std(ddof=1):.4f} after mean={m1.mean():.4f} sd={m1.std(ddof=1):.4f} "
      f"share_margin_up={float((m1>m0).mean()):.4f}", flush=True)

# ---- (iii) per-candidate group and per-seed contribution @1% ----
net = int(e0.sum() - e1.sum())
for sym in sorted(set(pick_sym.values())):
    seeds_g = [sd for sd in range(30) if pick_sym[sd] == sym]
    reps_g = np.isin(alloc, seeds_g)
    ev = [x for x in by_v[drop_en] if x['sym'] == sym][0]
    print(f"GROUP sym={sym} r={ev['r']:+.4f} seeds={len(seeds_g)} reps={int(reps_g.sum())} "
          f"S0_med={np.median(a1[seeds_g]):.4f} S0_p10={np.percentile(a1[seeds_g],10):.4f} S0_p90={np.percentile(a1[seeds_g],90):.4f} "
          f"S1_med={np.median(b1[seeds_g]):.4f} dlogS_med={np.median(dlog_seed[seeds_g]):+.4f} dlogS_mean={dlog_seed[seeds_g].mean():+.4f} "
          f"exceed_before={int(e0[reps_g].sum())} exceed_after={int(e1[reps_g].sum())} "
          f"net_contrib={int(e0[reps_g].sum()-e1[reps_g].sum()):+d} share_of_net={int(e0[reps_g].sum()-e1[reps_g].sum())/net:.4f} "
          f"exceed_rate_before={e0[reps_g].mean():.4f} exceed_rate_after={e1[reps_g].mean():.4f} "
          f"strat_only_n_ge_delta={int(E[('R0','S1')][reps_g].sum()-e0[reps_g].sum()):+d} "
          f"frozen_del_n_ge_delta_at_S1={int(E[('Rf','S1')][reps_g].sum()-E[('R0','S1')][reps_g].sum()):+d} "
          f"redraw_n_ge_delta_at_S1={int(e1[reps_g].sum()-E[('Rf','S1')][reps_g].sum()):+d}", flush=True)
for sd in range(30):
    reps_s = alloc == sd
    print(f"SEED seed={sd} sym={pick_sym[sd]} reps={int(reps_s.sum())} S0={a1[sd]:.4f} S1={b1[sd]:.4f} "
          f"dlogS={dlog_seed[sd]:+.4f} exceed_before={int(e0[reps_s].sum())} exceed_after={int(e1[reps_s].sum())} "
          f"net_contrib={int(e0[reps_s].sum()-e1[reps_s].sum()):+d}", flush=True)
exc0_comp = _Counter(pick_sym[i] for i in alloc[e0]); exc1_comp = _Counter(pick_sym[i] for i in alloc[e1])
print(f"EXCEEDERS before_comp={dict(sorted(exc0_comp.items()))} after_comp={dict(sorted(exc1_comp.items()))} "
      f"alloc_comp={dict(sorted(_Counter(pick_sym[i] for i in alloc).items()))}", flush=True)
# joint_elig secondary check (same decomposition headline only)
alloc_j, mix_j, pickdiff_j = mixture_matched('joint_elig', 58050202, 1000)
S0j = np.array([strat_terms[0.01][i] for i in alloc_j]); S1j = np.array([del_terms[0.01][i] for i in alloc_j])
R0j, Rfj, R1j = mix_j['cost0.01']['R0'], mix_j['cost0.01']['Rf'], mix_j['cost0.01']['R1']
assert int((R0j >= S0j).sum()) == 48 and int((R1j >= S1j).sum()) == 23
print(f"JOINT_ELIG paired@1% n_ge {int((R0j>=S0j).sum())}->{int((R1j>=S1j).sum())} pctile 95.20->97.70 "
      f"cells R0/S1={int((R0j>=S1j).sum())} Rf/S0={int((Rfj>=S0j).sum())} Rf/S1={int((Rfj>=S1j).sum())} R1/S0={int((R1j>=S0j).sum())} "
      f"last7_pick_diff_share={pickdiff_j:.4f}", flush=True)
print(f"BONF paired_after p_adj={(18+1)/1001:.5f} p_adj_x548={(18+1)/1001*548:.4f} bonf_capped=1.0000 "
      f"paired_before p_adj={(56+1)/1001:.5f} p_adj_x548={(56+1)/1001*548:.4f} bonf_capped=1.0000 (cumulative trials 548)", flush=True)
print("NOTE 5835 decomposition only; paired jump is an ex-post in-sample accounting identity on matched MC reps: "
      "strat side is frozen trade-delete of one middle day, random side deletes that column and redraws the last 7 "
      "columns (rng stream shift), so part of the jump is MC redraw noise quantified above, not evidence for any "
      "delete-day/select-day filter; no filter proposed, no threshold scanned, mainboard equal-weight and rolling "
      "OOS not rerun, unverified; cumulative trials 548 unchanged, no new params")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5835')
