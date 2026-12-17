#!/usr/bin/env python3
"""5800 548 cluster-ticket composition after deleting occupying sz002045 + delete-cluster terminals (A delOcc+cluster8, B delOcc+1031group4). Report only, no filter, formal_pass=0."""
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


# ================= 5800: cluster-ticket return composition after deleting occupying trade + delete-cluster terminals =================
# Head verbatim 5795/5791/5775. Joint pool 74/45d anchors 2.4452/2.3339/2.1157 + open 2.1076.
# (1) Delete occupying pool event sz002045 2022-10-28 only (73 pool), rerun 30 seeds; for the four
# 2022-10-31 cluster tickets taken there report per-ticket r, f, seeds taken, frac/fac median at
# 3 costs, and contribution = per-seed log(fac) if taken else 0 (mean/med over 30 seeds; share =
# mean log contrib / mean log terminal at that cost). (2) Delete-cluster variants, BOTH reported:
# A = delOcc + delete two-day cluster 8 pool events (2022-10-31 4 + 2022-11-01 4);
# B = delOcc + delete 2022-10-31 group 4 only (11-01 group remains and may trade).
# Each: 30-seed basket 3 costs + open arm, terminal med/p10/p90, dd, two segments, yearly, weekly t
# via stats(). Deleting entry days removes rng draws, later picks shift; overlap printed.
# Report only: no filter, no threshold scan, no split-half, formal_pass=0.
from collections import Counter
OCC_DATE, OCC_SYM = '2022-10-28', 'sz002045'
CLUSTER_DATES = {'2022-10-31', '2022-11-01'}
G1031 = ['sz002514', 'sz000767', 'sz000570', 'sh600860']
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
    print(f"CLUSTER_EV date={ev['date']} sym={ev['sym']} r_hold5={ev['r']:.6f} f={ev['f']:.4f} ex={days[ev['ex']]} "
          f"open_en={O[ev['en'],ev['i']]:.4f} close_ex={C[ev['ex'],ev['i']]:.4f}", flush=True)
assert len(cluster_evs) == 8
assert sorted(ev['sym'] for ev in cluster_evs if ev['date']=='2022-10-31') == sorted(G1031)

def del_pool(by, pred):
    out = {t: [ev for ev in lst if not pred(ev)] for t, lst in by.items()}
    return {t: lst for t, lst in out.items() if lst}

# ---- (1) delete occupying only: four 10-31 tickets composition ----
by_del = del_pool(by_j, lambda ev: ev['date']==OCC_DATE and ev['sym']==OCC_SYM)
print(f'FUNNEL joint_delOcc pool_n={pool_n(by_del)} entry_days={len(by_del)}', flush=True)
assert pool_n(by_del) == 73
del_med = {}
for cost in (0.0025, 0.005, 0.01):
    del_med[cost] = stats('548', f'JOINTdelOcc_close_A100_r2_cost{cost:.4f}', by_del, cost, 100.0, 0.02, yearly=True)
del_open = stats('548', 'JOINTdelOcc_open_slip0.005+cost0.005_A100_r2', by_del, 0.005, 100.0, 0.02, slip_open=0.005, yearly=True)
# per-ticket fac/contrib at each cost
for cost in (0.0025, 0.005, 0.01):
    terms = []; scheds = []
    for sd in range(30):
        cap, tr = basket(by_del, sd, cost, 100.0, 0.02)
        terms.append(cap); scheds.append(tr)
    mean_log_term = float(np.mean(np.log(terms)))
    print(f"CONTRIB_BASE cost={cost:.4f} term_med={np.median(terms):.4f} mean_log_term={mean_log_term:.4f}", flush=True)
    tot_mean_log = 0.0
    for sym in G1031:
        ev = [e for e in cluster_evs if e['date']=='2022-10-31' and e['sym']==sym][0]
        facs = []; fracs = []; logs = []
        for tr in scheds:
            x = [y for y in tr if y['date']=='2022-10-31' and y['sym']==sym]
            if x:
                facs.append(x[0]['fac']); fracs.append(x[0]['frac']); logs.append(math.log(x[0]['fac']))
            else:
                logs.append(0.0)
        logs = np.array(logs); tot_mean_log += float(logs.mean())
        print(f"TICKET1031 sym={sym} cost={cost:.4f} r_hold5={ev['r']:.6f} f={ev['f']:.4f} ex={days[ev['ex']]} "
              f"seeds_taken={len(facs)}/30 frac_med={np.median(fracs) if fracs else float('nan'):.4f} "
              f"fac_med_taken={np.median(facs) if facs else float('nan'):.6f} fac_min={min(facs) if facs else float('nan'):.6f} fac_max={max(facs) if facs else float('nan'):.6f} "
              f"logcontrib_mean30={logs.mean():.4f} logcontrib_med30={np.median(logs):.4f} share_of_mean_log_term={logs.mean()/mean_log_term:.4f}", flush=True)
    print(f"TICKET1031_SUM cost={cost:.4f} sum_mean_logcontrib_4tickets={tot_mean_log:.4f} share_of_mean_log_term={tot_mean_log/mean_log_term:.4f} "
          f"(exactly one of the four taken per seed in 5795; verified below at cost1.0)", flush=True)
# cluster uptake check at cost 1.0 + 11-01 group
_, _ = basket(by_del, 0, 0.01, 100.0, 0.02)
scheds10 = [basket(by_del, sd, 0.01, 100.0, 0.02)[1] for sd in range(30)]
_cl = Counter((x['date'], x['sym']) for tr in scheds10 for x in tr if x['date'] in CLUSTER_DATES)
print(f"CLUSTER_AFTER_DELOCC total={sum(_cl.values())} distinct={len(_cl)}/8 detail={sorted(_cl.items())}", flush=True)

# ---- (2) delete-cluster variants A and B ----
variants = {
 'A_delOcc_delCluster8': del_pool(by_del, lambda ev: ev['date'] in CLUSTER_DATES),
 'B_delOcc_del1031group4': del_pool(by_del, lambda ev: ev['date']=='2022-10-31'),
}
for name, by_v in variants.items():
    print(f'FUNNEL {name} pool_n={pool_n(by_v)} entry_days={len(by_v)} removed_vs_joint={pool_n(by_j)-pool_n(by_v)}', flush=True)
    meds = {}
    for cost in (0.0025, 0.005, 0.01):
        meds[cost] = stats('548', f'{name}_close_A100_r2_cost{cost:.4f}', by_v, cost, 100.0, 0.02, yearly=True)
    om = stats('548', f'{name}_open_slip0.005+cost0.005_A100_r2', by_v, 0.005, 100.0, 0.02, slip_open=0.005, yearly=True)
    for cost in (0.0025, 0.005, 0.01):
        print(f"DELTA {name} cost={cost:.4f} term_med={meds[cost]:.4f} vs_orig_joint={anchors[cost]:.4f} ratio_vs_orig={meds[cost]/anchors[cost]:.4f} "
              f"vs_delOcc={del_med[cost]:.4f} ratio_vs_delOcc={meds[cost]/del_med[cost]:.4f}", flush=True)
    print(f"DELTA {name} open term_med={om:.4f} vs_orig_joint={open_med:.4f} ratio_vs_orig={om/open_med:.4f} vs_delOcc={del_open:.4f} ratio_vs_delOcc={om/del_open:.4f}", flush=True)
    # window trades + overlap vs delOcc schedule (cost1.0) + per-seed ratio vs delOcc
    scheds_v = []; terms_v = []
    for sd in range(30):
        cap, tr = basket(by_v, sd, 0.01, 100.0, 0.02); terms_v.append(cap); scheds_v.append(tr)
    terms_d = [basket(by_del, sd, 0.01, 100.0, 0.02)[0] for sd in range(30)]
    _win = Counter((x['date'], x['sym'], days[x['ex']]) for tr in scheds_v for x in tr if '2022-10-28' <= x['date'] <= '2022-11-08')
    for (d0, sym0, ex0), c0 in sorted(_win.items()):
        _r = [x['r'] for tr in scheds_v for x in tr if x['date']==d0 and x['sym']==sym0][0]
        print(f"WINDOW {name} date={d0} sym={sym0} ex={ex0} seeds={c0}/30 r_hold5={_r:.4f}", flush=True)
    print(f"WINDOW {name} window_trades_total_across30={sum(_win.values())} seeds_with_window_trade={sum(1 for tr in scheds_v if any('2022-10-28'<=x['date']<='2022-11-08' for x in tr))}/30", flush=True)
    _same = [len(set((x['en'],x['sym']) for x in scheds_v[sd]) & set((x['en'],x['sym']) for x in scheds10[sd])) for sd in range(30)]
    _ratio = np.array([terms_v[sd]/terms_d[sd] for sd in range(30)])
    print(f"SCHED_COMPARE {name}_vs_delOcc common_trades min={min(_same)} med={np.median(_same):.0f} max={max(_same)} "
          f"term_ratio_cost1.0 med={np.median(_ratio):.4f} p10={np.percentile(_ratio,10):.4f} p90={np.percentile(_ratio,90):.4f} seeds_ge_delOcc={int((_ratio>=1).sum())}/30", flush=True)
print("NOTE 5800 report only; contribution=log(fac) per seed (0 if not taken) share vs mean log terminal; "
      "delete-cluster A=delOcc+cluster8 B=delOcc+1031group4 both reported; rng-draw removal shifts later picks, "
      "terminal deltas are not pure ticket removal; mainboard equal-weight, same-turnover random and rolling OOS not rerun, unverified; "
      "cumulative trials 548 unchanged, no new params, no filter proposed")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5800')
