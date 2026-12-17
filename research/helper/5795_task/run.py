#!/usr/bin/env python3
"""5795 548 occupying-trade mechanism check: sz002045 2022-10-28 entry / 2022-11-03 exit (5791 blocking trade) entry/return/announcement audit, then pool-event deletion of that single event from 5775 joint 74 pool and 30-seed basket rerun; count how many of the 2022-10-31/11-01 two-day cluster 8 then trade. Report only, no filter, formal_pass=0."""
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


# ================= 5795: occupying trade sz002045 audit + pool-event deletion rerun =================
# Head above verbatim 5791/5775 (548 signal/build/constraints/basket/stats). Joint pool 74/45d,
# anchors 2.4452/2.3339/2.1157 (costs 0.25/0.5/1.0%, A=100wan r=2% capacity truncation) + open arm 2.1076.
# Occupying trade (5791 BLOCKING_WINDOW): sz002045 entry 2022-10-28, exit 2022-11-03, taken 30/30 seeds,
# blocking the 2022-10-31 (4) + 2022-11-01 (4) cluster. This item: (1) audit that event (entry/exit prices,
# r, f, per-seed frac/fac at 3 costs, fin_bs disclosure row, local classified-announcement lookup);
# (2) delete ONLY that pool event (pool-event caliber), re-run 30-seed basket at 3 costs + open arm;
# (3) count cluster trades taken after deletion (which sym, per-seed count) and compare terminals/dd/segments/
# yearly/weekly-t vs original. Note: deleting an entry day also removes one rng draw, so later picks can
# shift vs original schedules -- schedule overlap vs original is printed, not assumed. Report only:
# no filter proposed, no threshold scan, no split-half, formal_pass=0.

by_m = filt(by548, keep_mcap); by_a = filt(by548, keep_amt)
by_j = filt(by548, lambda ev: keep_mcap(ev) and keep_amt(ev))
print(f'FUNNEL 548 stage0_base n={pool_n(by548)} entry_days={len(by548)}', flush=True)
print(f'FUNNEL 548 stage1_+mcap n={pool_n(by_m)} entry_days={len(by_m)}', flush=True)
print(f'FUNNEL 548 stage2_joint_+amt5000w n={pool_n(by_j)} entry_days={len(by_j)} keep_vs_base={pool_n(by_j)/pool_n(by548):.4f}', flush=True)
assert pool_n(by548) == 153 and pool_n(by_j) == 74 and len(by_j) == 45, (pool_n(by548), pool_n(by_j), len(by_j))
a0 = stats('548', 'ANCHOR_base_cost0.5', by548, 0.005)
assert abs(a0 - 1.9259) < 5e-5, a0
print('ASSERT 548 baseline anchor 1.9259 reproduced OK', flush=True)
anchors = {}
for cost, anch in ((0.0025, 2.4452), (0.005, 2.3339), (0.01, 2.1157)):
    anchors[cost] = stats('548', f'JOINT_close_A100_r2_cost{cost:.4f}', by_j, cost, 100.0, 0.02, yearly=True)
    assert abs(anchors[cost] - anch) < 5e-5, (cost, anchors[cost], anch)
open_med = stats('548', 'JOINT_open_slip0.005+cost0.005_A100_r2', by_j, 0.005, 100.0, 0.02, slip_open=0.005)
assert abs(open_med - 2.1076) < 5e-5, open_med
print('ASSERT joint anchors 2.4452/2.3339/2.1157 open 2.1076 reproduce 5770 OK', flush=True)

# ---- occupying event audit ----
from collections import Counter
OCC_DATE, OCC_SYM = '2022-10-28', 'sz002045'
CLUSTER_DATES = {'2022-10-31', '2022-11-01'}
occ_evs = [ev for lst in by_j.values() for ev in lst if ev['date'] == OCC_DATE and ev['sym'] == OCC_SYM]
same_day = [ev for lst in by_j.values() for ev in lst if ev['date'] == OCC_DATE]
print(f"OCC_POOL events_on_{OCC_DATE}={len(same_day)} syms={[ev['sym'] for ev in same_day]} occ_matches={len(occ_evs)}", flush=True)
assert len(occ_evs) == 1
occ = occ_evs[0]
print(f"OCC_EV date={occ['date']} sym={occ['sym']} en_idx={occ['en']} ex={days[occ['ex']]} ex_idx={occ['ex']} "
      f"open_en={O[occ['en'],occ['i']]:.4f} close_prev={Cf[occ['en']-1,occ['i']]:.4f} close_ex={C[occ['ex'],occ['i']]:.4f} "
      f"gap_open_vs_prevclose={O[occ['en'],occ['i']]/Cf[occ['en']-1,occ['i']]-1:.4f} r_hold5={occ['r']:.6f} f={occ['f']:.4f} "
      f"amt_en_wan={100.0*AMT[occ['en'],occ['i']]/1e4:.1f} mcap_en_yi={MCAP[occ['en'],occ['i']]/1e8:.2f} "
      f"amt20_prev_wan={100.0*amt20[occ['en']-1,occ['i']]/1e4:.1f}", flush=True)
# fin_bs disclosure row behind the 548 signal (epsTTM neg->pos, stat month in 3/6/9)
fin_occ = finpd[finpd.code.str[-6:] == '002045'].sort_values('statDate')
for _, row in fin_occ.iterrows():
    if str(row['statDate'])[:10] in ('2022-06-30', '2022-09-30', '2022-12-31'):
        print(f"OCC_FIN stat={str(row['statDate'])[:10]} pub={str(row['pubDate'])[:10]} epsTTM={row['epsTTM']:.4f} eps_prev={row['eps_prev']:.4f}", flush=True)
# local classified announcements: only 6 keyword categories; window entry-10d..entry-1d and pub week
ann_files = sorted(glob.glob(ANN + '/ann_classified_20*.csv'))
ann = pd.concat([pd.read_csv(f, usecols=['code', 'announce_date', 'category', 'category_cn', 'title'], dtype={'code': str})
                 for f in ann_files], ignore_index=True)
ann_occ_all = ann[ann.code == '002045'].sort_values('announce_date')
print(f"ANN_CLASSIFIED files={len(ann_files)} categories={sorted(ann.category.dropna().unique().tolist())} "
      f"rows_code002045_all_years={len(ann_occ_all)}", flush=True)
for _, row in ann_occ_all.iterrows():
    print(f"ANN_ROW code=002045 announce_date={row['announce_date']} category={row['category']} category_cn={row['category_cn']} title={row['title']}", flush=True)
_en_d = dt.date.fromisoformat(OCC_DATE)
_win = ann_occ_all[(ann_occ_all.announce_date >= str(_en_d - dt.timedelta(days=10))) &
                   (ann_occ_all.announce_date <= str(_en_d - dt.timedelta(days=1)))]
print(f"ANN_WINDOW entry_minus10d_to_minus1d rows={len(_win)} "
      f"(classified file holds only 6 keyword categories; periodic-report announcement itself not in this file -> announcement type unverified beyond fin_bs pub/stat)", flush=True)
# cluster definition (5788/5791)
cluster_evs = sorted([ev for lst in by_j.values() for ev in lst if ev['date'] in CLUSTER_DATES],
                     key=lambda x: (x['date'], x['sym']))
for ev in cluster_evs:
    print(f"CLUSTER_EV date={ev['date']} sym={ev['sym']} r_hold5={ev['r']:.4f} f={ev['f']:.4f} ex={days[ev['ex']]}", flush=True)
_cc = Counter(ev['date'] for ev in cluster_evs)
print(f"CLUSTER_DEF pool_events={len(cluster_evs)} per_date=2022-10-31:{_cc.get('2022-10-31',0)},2022-11-01:{_cc.get('2022-11-01',0)}", flush=True)
assert len(cluster_evs) == 8
# original schedules + occupying trade per-seed fac at 3 costs (+open arm fac)
orig_scheds = {}; orig_terms = {c: {} for c in (0.0025, 0.005, 0.01)}; orig_open = {}
for sd in range(30):
    for c in (0.0025, 0.005, 0.01):
        cap, tr = basket(by_j, sd, c, 100.0, 0.02)
        orig_terms[c][sd] = cap
        if c == 0.01: orig_scheds[sd] = tr
    orig_open[sd], _ = basket(by_j, sd, 0.005, 100.0, 0.02, slip_open=0.005)
_n_occ = sum(1 for sd in range(30) for x in orig_scheds[sd] if x['date'] == OCC_DATE and x['sym'] == OCC_SYM)
print(f"OCC_TAKEN orig30 seeds_taking_occ={_n_occ}/30 cluster_trades_orig_total="
      f"{sum(1 for sd in range(30) for x in orig_scheds[sd] if x['date'] in CLUSTER_DATES)}", flush=True)
assert _n_occ == 30
for c in (0.0025, 0.005, 0.01):
    facs, fracs = [], []
    for sd in range(30):
        _, tr = basket(by_j, sd, c, 100.0, 0.02)
        x = [y for y in tr if y['date'] == OCC_DATE and y['sym'] == OCC_SYM][0]
        facs.append(x['fac']); fracs.append(x['frac'])
    facs, fracs = np.array(facs), np.array(fracs)
    print(f"OCC_FAC cost={c:.4f} r={occ['r']:.6f} f={occ['f']:.4f} frac_med={np.median(fracs):.4f} frac_min={fracs.min():.4f} frac_max={fracs.max():.4f} "
          f"fac_med={np.median(facs):.6f} fac_min={facs.min():.6f} fac_max={facs.max():.6f} logfac_med={np.median(np.log(facs)):.4f}", flush=True)
_, _tro = basket(by_j, 20, 0.005, 100.0, 0.02, slip_open=0.005)
_xo = [y for y in _tro if y['date'] == OCC_DATE and y['sym'] == OCC_SYM][0]
print(f"OCC_FAC open_slip0.005+cost0.005 median_seed20 fac={_xo['fac']:.6f} frac={_xo['frac']:.4f}", flush=True)
_n22o = np.array([sum(1 for x in orig_scheds[sd] if x['yr'] == 2022) for sd in range(30)], float)
print(f"TRADES_ORIG total_med={np.median([len(orig_scheds[sd]) for sd in range(30)]):.0f} "
      f"trades_2022_med={np.median(_n22o):.0f} min={_n22o.min():.0f} max={_n22o.max():.0f}", flush=True)
for x in orig_scheds[20]:
    if x['yr'] == 2022:
        print(f"ORIG2022 median_seed20 date={x['date']} sym={x['sym']} ex={days[x['ex']]} r={x['r']:.4f} fac_cost1.0={x['fac']:.4f}", flush=True)

# ---- delete occupying pool event only, re-run 30-seed basket ----
by_del = {t: [ev for ev in lst if not (ev['date'] == OCC_DATE and ev['sym'] == OCC_SYM)] for t, lst in by_j.items()}
by_del = {t: lst for t, lst in by_del.items() if lst}
print(f'FUNNEL 548 joint_del_occ pool_n={pool_n(by_del)} entry_days={len(by_del)} '
      f'removed_events={pool_n(by_j)-pool_n(by_del)} removed_entry_days={len(by_j)-len(by_del)}', flush=True)
assert pool_n(by_del) == 73
del_anchors = {}
for cost in (0.0025, 0.005, 0.01):
    del_anchors[cost] = stats('548', f'JOINTdelOcc_close_A100_r2_cost{cost:.4f}', by_del, cost, 100.0, 0.02, yearly=True)
del_open = stats('548', 'JOINTdelOcc_open_slip0.005+cost0.005_A100_r2', by_del, 0.005, 100.0, 0.02, slip_open=0.005, yearly=True)
print(f"DELTA_DEL_OCC term_med_cost0.0025 orig={anchors[0.0025]:.4f} del={del_anchors[0.0025]:.4f} ratio={del_anchors[0.0025]/anchors[0.0025]:.4f} "
      f"cost0.005 orig={anchors[0.005]:.4f} del={del_anchors[0.005]:.4f} ratio={del_anchors[0.005]/anchors[0.005]:.4f} "
      f"cost0.01 orig={anchors[0.01]:.4f} del={del_anchors[0.01]:.4f} ratio={del_anchors[0.01]/anchors[0.01]:.4f} "
      f"open orig={open_med:.4f} del={del_open:.4f} ratio={del_open/open_med:.4f}", flush=True)
# deleted schedules: cluster uptake + overlap vs original + per-seed terminal ratio
del_scheds = {}; del_terms = {c: {} for c in (0.0025, 0.005, 0.01)}
for sd in range(30):
    for c in (0.0025, 0.005, 0.01):
        cap, tr = basket(by_del, sd, c, 100.0, 0.02)
        del_terms[c][sd] = cap
        if c == 0.01: del_scheds[sd] = tr
_cl_per_seed = np.array([sum(1 for x in del_scheds[sd] if x['date'] in CLUSTER_DATES) for sd in range(30)], float)
_cl_syms = Counter((x['date'], x['sym']) for sd in range(30) for x in del_scheds[sd] if x['date'] in CLUSTER_DATES)
print(f"CLUSTER_AFTER_DEL trades_per_seed min={_cl_per_seed.min():.0f} med={np.median(_cl_per_seed):.0f} max={_cl_per_seed.max():.0f} "
      f"total_across_30seeds={int(_cl_per_seed.sum())} distinct_of_8_taken={len(_cl_syms)}/8", flush=True)
for (d0, sym0), c0 in sorted(_cl_syms.items()):
    _ev = [ev for ev in cluster_evs if ev['date'] == d0 and ev['sym'] == sym0][0]
    _facs = [x['fac'] for sd in range(30) for x in del_scheds[sd] if x['date'] == d0 and x['sym'] == sym0]
    print(f"CLUSTER_TAKEN date={d0} sym={sym0} seeds={c0}/30 r_hold5={_ev['r']:.4f} ex={days[_ev['ex']]} fac_cost1.0_med={np.median(_facs):.4f}", flush=True)
for ev in cluster_evs:
    if (ev['date'], ev['sym']) not in _cl_syms:
        print(f"CLUSTER_NOT_TAKEN date={ev['date']} sym={ev['sym']} seeds=0/30 r_hold5={ev['r']:.4f}", flush=True)
_block = Counter((x['date'], x['sym'], days[x['ex']]) for sd in range(30) for x in del_scheds[sd]
                 if '2022-10-28' <= x['date'] <= '2022-11-01')
for (d0, sym0, ex0), c0 in sorted(_block.items()):
    print(f"WINDOW_AFTER_DEL trade date={d0} sym={sym0} ex={ex0} seeds={c0}/30", flush=True)
_n22d = np.array([sum(1 for x in del_scheds[sd] if x['yr'] == 2022) for sd in range(30)], float)
print(f"TRADES_DEL total min={min(len(del_scheds[sd]) for sd in range(30))} med={np.median([len(del_scheds[sd]) for sd in range(30)]):.0f} "
      f"max={max(len(del_scheds[sd]) for sd in range(30))} trades_2022_med={np.median(_n22d):.0f} min={_n22d.min():.0f} max={_n22d.max():.0f}", flush=True)
_ms_del = int(np.argsort([del_terms[0.01][i] for i in range(30)])[15])
print(f"DEL_MEDIAN_SEED cost1.0 median_seed={_ms_del} term={del_terms[0.01][_ms_del]:.4f}", flush=True)
for x in del_scheds[_ms_del]:
    if x['yr'] == 2022:
        print(f"DEL2022 median_seed{_ms_del} date={x['date']} sym={x['sym']} ex={days[x['ex']]} r={x['r']:.4f} fac_cost1.0={x['fac']:.4f}", flush=True)
_same = []
for sd in range(30):
    _o = set((x['en'], x['sym']) for x in orig_scheds[sd]); _d = set((x['en'], x['sym']) for x in del_scheds[sd])
    _same.append(len(_o & _d))
print(f"SCHED_COMPARE del_vs_orig common_entry_sym_trades_per_seed min={min(_same)} med={np.median(_same):.0f} max={max(_same)} "
      f"(orig trades med={np.median([len(orig_scheds[sd]) for sd in range(30)]):.0f}; rng-draw removal shifts later picks)", flush=True)
for c in (0.0025, 0.005, 0.01):
    _ratio = np.array([del_terms[c][sd] / orig_terms[c][sd] for sd in range(30)])
    print(f"TERM_RATIO_PER_SEED cost={c:.4f} del_over_orig med={np.median(_ratio):.4f} p10={np.percentile(_ratio,10):.4f} "
          f"p90={np.percentile(_ratio,90):.4f} min={_ratio.min():.4f} max={_ratio.max():.4f} seeds_del_ge_orig={int((_ratio>=1).sum())}/30", flush=True)
print("NOTE 5795 pool-event deletion of occupying trade only; announcement type from local classified file unverified if no row "
      "(6 keyword categories only, periodic report not in file); mainboard equal-weight, same-turnover random and rolling OOS not rerun, unverified; "
      "cumulative trials 548 unchanged, no new params, no filter proposed")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5795')
