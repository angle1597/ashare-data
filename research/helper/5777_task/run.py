#!/usr/bin/env python3
"""5777 548联合增幅逐年归因: 5770联合池(153->74, L4终值2.1157)逐年/单笔集中度,只报告不立过滤。
事件构建/联合约束/篮子逐字复用5770 run.py(548部分,基线锚1.9259/L2 2.3272/L3 2.3339/L4 2.1157 assert复现)。
归因: 联合vs原153逐年子乘积/log差(同种子配对)、2022占比、top单笔贡献占比、剔top1/3/5后终值(中位种子篮内无替补+池级删事件重跑有替补)。
formal_pass=0: 只描述集中度,不立过滤不扫阈值不报过线。
"""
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


# ---- 5777 attribution: 548 joint uplift yearly / single-trade concentration ----
# Arms: BASE153 cost0.5% no-cap (anchor 1.9259); JOINT74_L2 cost0.5% no-cap (pool effect, same cost, anchor 2.3272);
# JOINT74_L3 cost0.5% A100 r2 (2.3339); JOINT74_L4 cost1.0% A100 r2 (5770 headline 2.1157).
# Only attribution/description: no filter proposed, no threshold scan, formal_pass=0.
by0=by548
by_j=filt(by0,lambda ev: keep_mcap(ev) and keep_amt(ev))
print(f'FUNNEL 548 base_n={pool_n(by0)} base_days={len(by0)} joint_n={pool_n(by_j)} joint_days={len(by_j)} removed_n={pool_n(by0)-pool_n(by_j)}',flush=True)
assert pool_n(by0)==153 and pool_n(by_j)==74
ARMS=[('BASE153_c0.5',by0,0.005,None,None,1.9259),
      ('JOINT74_L2_c0.5',by_j,0.005,None,None,2.3272),
      ('JOINT74_L3_c0.5_A100r2',by_j,0.005,100.0,0.02,2.3339),
      ('JOINT74_L4_c1.0_A100r2',by_j,0.01,100.0,0.02,2.1157)]
runs_by={}; terms_by={}
for label,by,cost,A_wan,r,anchor in ARMS:
    med=stats('548',label,by,cost,A_wan,r,yearly=True)
    assert abs(med-anchor)<5e-5, f'{label} {med} != {anchor} STOP'
    print(f'ASSERT {label} anchor {anchor} reproduced OK',flush=True)
    runs=[];terms=[]
    for sd in range(30):
        cap,tr=basket(by,sd,cost,A_wan,r); runs.append(tr); terms.append(cap)
    runs_by[label]=runs; terms_by[label]=np.array(terms)

def ylog(tr,y): return float(sum(math.log(x['fac']) for x in tr if x['yr']==y))
def tlog(tr): return float(sum(math.log(x['fac']) for x in tr))
YEARS=list(range(2021,2027))
# yearly: median subproduct (5770 segmed caliber: nan if seed has no trade that year), per-seed log med/mean, trades med
for label,_,_,_,_,_ in ARMS:
    runs=runs_by[label]
    for y in YEARS:
        sub=[float(np.prod([x['fac'] for x in tr if x['yr']==y])) if any(x['yr']==y for x in tr) else np.nan for tr in runs]
        lg=np.array([ylog(tr,y) for tr in runs]); ntr=np.array([sum(1 for x in tr if x['yr']==y) for tr in runs],float)
        print(f'YEAR {label} {y} subprod_med={np.nanmedian(sub):.4f} log_med={np.median(lg):.4f} log_mean={lg.mean():.4f} '
              f'trades_med={np.median(ntr):.0f} seeds_with_trade={int(np.sum(ntr>0))}/30',flush=True)
    tl=np.array([tlog(tr) for tr in runs])
    print(f'TOTALLOG {label} log_med={np.median(tl):.4f} log_mean={tl.mean():.4f} term_med={np.median(terms_by[label]):.4f}',flush=True)

# yearly diff joint vs base (paired by seed index; note same seed != same picks, pool differs)
for label in ('JOINT74_L2_c0.5','JOINT74_L4_c1.0_A100r2'):
    print(f'== DIFF {label} minus BASE153_c0.5 (paired seed index) ==',flush=True)
    tot_d=np.array([tlog(a)-tlog(b) for a,b in zip(runs_by[label],runs_by['BASE153_c0.5'])])
    print(f'DIFF_TOTAL {label} dlog_med={np.median(tot_d):.4f} dlog_mean={tot_d.mean():.4f} seeds_positive={int(np.sum(tot_d>0))}/30 '
          f'term_ratio_med={np.median(terms_by[label])/np.median(terms_by["BASE153_c0.5"]):.4f}',flush=True)
    for y in YEARS:
        d=np.array([ylog(a,y)-ylog(b,y) for a,b in zip(runs_by[label],runs_by['BASE153_c0.5'])])
        share_mean=d.mean()/tot_d.mean() if tot_d.mean()!=0 else float('nan')
        print(f'DIFF_YEAR {label} {y} dlog_med={np.median(d):.4f} dlog_mean={d.mean():.4f} share_of_mean_total_dlog={share_mean:.4f} '
              f'seeds_positive={int(np.sum(d>0))}/30',flush=True)
    # 2022 share of joint total log, per seed
    sh=np.array([ylog(tr,2022)/tlog(tr) if tlog(tr)>0 else np.nan for tr in runs_by[label]])
    print(f'SHARE2022 {label} log2022_over_logtotal per-seed med={np.nanmedian(sh):.4f} p10={np.nanpercentile(sh,10):.4f} p90={np.nanpercentile(sh,90):.4f}',flush=True)
    shb=np.array([ylog(tr,2022)/tlog(tr) if tlog(tr)>0 else np.nan for tr in runs_by['BASE153_c0.5']])
    print(f'SHARE2022 BASE153_c0.5 log2022_over_logtotal per-seed med={np.nanmedian(shb):.4f} p10={np.nanpercentile(shb,10):.4f} p90={np.nanpercentile(shb,90):.4f}',flush=True)

# event-level yearly funnel: base / joint / removed (fac_event=1+f*(r-cost0.5), no capacity/seed/overlap: diagnostic only)
ev_base=[ev for v in by0.values() for ev in v]
ev_joint=[ev for v in by_j.values() for ev in v]
joint_keys={(ev['en'],ev['i']) for ev in ev_joint}
ev_rem=[ev for ev in ev_base if (ev['en'],ev['i']) not in joint_keys]
assert len(ev_rem)==79
for name,evs in (('BASE153',ev_base),('JOINT74',ev_joint),('REMOVED79',ev_rem)):
    for y in YEARS:
        yy=[ev for ev in evs if ev['yr']==y]
        if not yy:
            print(f'EVENT_YEAR {name} {y} n=0',flush=True); continue
        rr=np.array([ev['r'] for ev in yy]); lg=np.array([math.log(1+ev['f']*(ev['r']-0.005)) for ev in yy])
        print(f'EVENT_YEAR {name} {y} n={len(yy)} r_mean={rr.mean():.4f} r_med={np.median(rr):.4f} win={np.mean(rr>0):.4f} sum_logfac_c0.5={lg.sum():.4f}',flush=True)
    rr=np.array([ev['r'] for ev in evs]); lg=np.array([math.log(1+ev['f']*(ev['r']-0.005)) for ev in evs])
    print(f'EVENT_ALL {name} n={len(evs)} r_mean={rr.mean():.4f} r_med={np.median(rr):.4f} win={np.mean(rr>0):.4f} sum_logfac_c0.5={lg.sum():.4f} '
          f'n2022={sum(1 for ev in evs if ev["yr"]==2022)} share2022_n={sum(1 for ev in evs if ev["yr"]==2022)/len(evs):.4f}',flush=True)

# top single-trade concentration: median seed basket (5770 caliber argsort[15]) + across seeds
for label,_,_,_,_,_ in ARMS:
    runs=runs_by[label]; terms=terms_by[label]; ms=int(np.argsort(terms)[15]); tr=runs[ms]
    srt=sorted(tr,key=lambda x:math.log(x['fac']),reverse=True); tl=tlog(tr)
    pos=sum(math.log(x['fac']) for x in tr if x['fac']>1)
    print(f'TOP_MEDSEED {label} median_seed={ms} trades={len(tr)} term={terms[ms]:.4f} total_log={tl:.4f} pos_log={pos:.4f}',flush=True)
    cum=0.0
    for k,x in enumerate(srt[:5],1):
        lg=math.log(x['fac']); cum+=lg
        print(f'TOP_MEDSEED {label} rank{k} date={x["date"]} sym={x["sym"]} yr={x["yr"]} r={x["r"]:.4f} f={x["f"]:.4f} frac={x["frac"]:.4f} fac={x["fac"]:.4f} '
              f'log={lg:.4f} share_total_log={lg/tl:.4f} cum_share_total_log={cum/tl:.4f} share_pos_log={lg/pos:.4f}',flush=True)
    # remove topk within median basket, no replacement
    for k in (1,3,5):
        rest=float(np.prod([x['fac'] for x in srt[k:]])) if len(srt)>k else 1.0
        print(f'REMOVE_MEDSEED {label} drop_top{k}_no_replace term={rest:.4f} (from {terms[ms]:.4f})',flush=True)
    rest22=float(np.prod([x['fac'] for x in tr if x['yr']!=2022]))
    print(f'REMOVE_MEDSEED {label} drop_2022_trades n2022={sum(1 for x in tr if x["yr"]==2022)} term={rest22:.4f} (from {terms[ms]:.4f})',flush=True)
    # across seeds topk share of total log
    for k in (1,3,5):
        sh=[]
        for t_ in runs:
            lgs=sorted((math.log(x['fac']) for x in t_),reverse=True); tt=sum(lgs)
            sh.append(sum(lgs[:k])/tt if tt>0 else np.nan)
        sh=np.array(sh)
        print(f'TOP_ACROSS_SEEDS {label} top{k}_share_total_log med={np.nanmedian(sh):.4f} p10={np.nanpercentile(sh,10):.4f} p90={np.nanpercentile(sh,90):.4f}',flush=True)
    # HHI of positive log contributions, median seed
    pl=np.array([math.log(x['fac']) for x in tr if x['fac']>1]); w=pl/pl.sum(); hhi=float(np.sum(w*w))
    print(f'HHI_MEDSEED {label} pos_trades={len(pl)} hhi={hhi:.4f} eff_n={1/hhi:.2f}',flush=True)

# pool-level removal: delete topk joint events (ranked by event fac at cost1.0%, no capacity) then rerun L4 basket 30 seeds (replacement allowed)
def ev_fac(ev,cost): return 1+ev['f']*(ev['r']-cost)
ranked=sorted(ev_joint,key=lambda ev:ev_fac(ev,0.01),reverse=True)
print('TOP_EVENTS_JOINT74 ranked by ev_fac_c1.0 (no capacity, diagnostic):',flush=True)
cum=0.0; tot_ev_log=sum(math.log(ev_fac(ev,0.01)) for ev in ev_joint)
for k,ev in enumerate(ranked[:10],1):
    lg=math.log(ev_fac(ev,0.01)); cum+=lg
    print(f'TOP_EVENT rank{k} date={ev["date"]} sym={ev["sym"]} yr={ev["yr"]} r={ev["r"]:.4f} f={ev["f"]:.4f} ev_fac_c1.0={ev_fac(ev,0.01):.4f} '
          f'log={lg:.4f} cum_share_event_sumlog={cum/tot_ev_log:.4f}',flush=True)
print(f'EVENT_SUMLOG JOINT74 c1.0 sum_log={tot_ev_log:.4f} (all 74 events, overlaps double-counted, diagnostic only)',flush=True)
def rerun(label,by,cost,A_wan,r):
    terms=np.array([basket(by,sd,cost,A_wan,r)[0] for sd in range(30)])
    ntr=np.median([len(basket(by,sd,cost,A_wan,r)[1]) for sd in range(30)])
    print(f'RERUN {label} pool_n={pool_n(by)} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} trades_med={ntr:.0f}',flush=True)
    return float(np.median(terms))
for k in (1,3,5):
    drop={(ev['en'],ev['i']) for ev in ranked[:k]}
    by_drop={t:[ev for ev in lst if (ev['en'],ev['i']) not in drop] for t,lst in by_j.items()}
    by_drop={t:lst for t,lst in by_drop.items() if lst}
    rerun(f'JOINT74_L4_drop_top{k}_events_replace',by_drop,0.01,100.0,0.02)
    rerun(f'JOINT74_L2_drop_top{k}_events_replace',by_drop,0.005,None,None)
by_no22={t:[ev for ev in lst if ev['yr']!=2022] for t,lst in by_j.items()}
by_no22={t:lst for t,lst in by_no22.items() if lst}
rerun('JOINT74_L4_drop_all2022_events_replace',by_no22,0.01,100.0,0.02)
rerun('JOINT74_L2_drop_all2022_events_replace',by_no22,0.005,None,None)
by_base_no22={t:[ev for ev in lst if ev['yr']!=2022] for t,lst in by0.items()}
by_base_no22={t:lst for t,lst in by_base_no22.items() if lst}
rerun('BASE153_c0.5_drop_all2022_events_replace',by_base_no22,0.005,None,None)
# top events in removed pool (what joint threw away)
ranked_rem=sorted(ev_rem,key=lambda ev:ev_fac(ev,0.005),reverse=True)
for k,ev in enumerate(ranked_rem[:5],1):
    print(f'TOP_EVENT_REMOVED79 rank{k} date={ev["date"]} sym={ev["sym"]} yr={ev["yr"]} r={ev["r"]:.4f} ev_fac_c0.5={ev_fac(ev,0.005):.4f}',flush=True)
print('TRIALS this_item_new_params=0 (attribution only, arms/thresholds all from 5770, no scan) cumulative_548=548')
print(f'ELAPSED_SEC {time.time()-t0:.1f}',flush=True)
print('formal_pass=0')
print('DONE 5777')
