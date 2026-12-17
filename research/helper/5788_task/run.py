#!/usr/bin/env python3
"""5788 548的2022簇11笔共同性: 联合74池中2022事件11笔 vs 非2022 63笔, 行业/市值/公告类型/入场月分布对照,只报告不立过滤。
事件构建/联合约束/篮子逐字复用5777 run.py前段(548部分); 11笔=联合池2022事件数(非成交笔数,成交中位3笔脚本内核)。
formal_pass=0: 只描述共同性,不立过滤不扫阈值不报过线。行业无本地源写未核实。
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



# ---- 5788: 2022 cluster (joint74 pool events with yr==2022) commonalities vs non-2022 joint events ----
# Descriptive only: no filter proposed, no threshold scan, formal_pass=0.
by0=by548
by_j=filt(by0,lambda ev: keep_mcap(ev) and keep_amt(ev))
print(f'FUNNEL 548 base_n={pool_n(by0)} base_days={len(by0)} joint_n={pool_n(by_j)} joint_days={len(by_j)} removed_n={pool_n(by0)-pool_n(by_j)}',flush=True)
assert pool_n(by0)==153 and pool_n(by_j)==74
ev_base=[ev for v in by0.values() for ev in v]
ev_joint=[ev for v in by_j.values() for ev in v]
joint_keys={(ev['en'],ev['i']) for ev in ev_joint}
ev_rem=[ev for ev in ev_base if (ev['en'],ev['i']) not in joint_keys]
J22=sorted([ev for ev in ev_joint if ev['yr']==2022],key=lambda x:(x['en'],x['sym']))
JNON=sorted([ev for ev in ev_joint if ev['yr']!=2022],key=lambda x:(x['en'],x['sym']))
B22=[ev for ev in ev_base if ev['yr']==2022]
R22=[ev for ev in ev_rem if ev['yr']==2022]
print(f'COUNT joint74_2022_events={len(J22)} joint74_non2022_events={len(JNON)} base153_2022_events={len(B22)} removed79_2022_events={len(R22)}',flush=True)
assert len(J22)==11 and len(JNON)==63 and len(B22)==26 and len(R22)==15

# arms for P2 table: joint A100 r2 at 0.25/0.5/1.0% total cost + base 0.5% anchor (5775/5777 calibers)
ARMS=[('BASE153_c0.5',by0,0.005,None,None,1.9259),
      ('JOINT74_A100r2_c0.25',by_j,0.0025,100.0,0.02,2.4452),
      ('JOINT74_A100r2_c0.5',by_j,0.005,100.0,0.02,2.3339),
      ('JOINT74_A100r2_c1.0',by_j,0.01,100.0,0.02,2.1157)]
runs_by={}; terms_by={}
for label,by,cost,A_wan,r,anchor in ARMS:
    med=stats('548',label,by,cost,A_wan,r,yearly=True)
    assert abs(med-anchor)<5e-5, f'{label} {med} != {anchor} STOP'
    print(f'ASSERT {label} anchor {anchor} reproduced OK',flush=True)
    runs=[];terms=[]
    for sd in range(30):
        cap,tr=basket(by,sd,cost,A_wan,r); runs.append(tr); terms.append(cap)
    runs_by[label]=runs; terms_by[label]=np.array(terms)
# definition check: 11 = pool events, NOT basket trades (median seed trades in 2022)
for label in ('BASE153_c0.5','JOINT74_A100r2_c1.0'):
    n22=np.array([sum(1 for x in tr if x['yr']==2022) for tr in runs_by[label]],float)
    ntot=np.array([len(tr) for tr in runs_by[label]],float)
    print(f'TRADES {label} trades_total_med={np.median(ntot):.0f} trades_2022_med={np.median(n22):.0f} trades_2022_min={n22.min():.0f} trades_2022_max={n22.max():.0f}',flush=True)
    sh=np.array([sum(math.log(x['fac']) for x in tr if x['yr']==2022)/sum(math.log(x['fac']) for x in tr) for tr in runs_by[label]])
    print(f'SHARE2022 {label} log2022_over_logtotal per-seed med={np.median(sh):.4f} p10={np.percentile(sh,10):.4f} p90={np.percentile(sh,90):.4f}',flush=True)
def rerun(label,by,cost,A_wan,r):
    terms=np.array([basket(by,sd,cost,A_wan,r)[0] for sd in range(30)])
    print(f'RERUN {label} pool_n={pool_n(by)} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}',flush=True)
by_no22={t:[ev for ev in lst if ev['yr']!=2022] for t,lst in by_j.items()}; by_no22={t:l for t,l in by_no22.items() if l}
rerun('JOINT74_c1.0_A100r2_drop_all2022_events',by_no22,0.01,100.0,0.02)
by_base_no22={t:[ev for ev in lst if ev['yr']!=2022] for t,lst in by0.items()}; by_base_no22={t:l for t,l in by_base_no22.items() if l}
rerun('BASE153_c0.5_drop_all2022_events',by_base_no22,0.005,None,None)

# ---- fin trigger details: rebuild mm/keep exactly as signal build, map (code6, entry_idx) -> row ----
mm2=mm.copy()
detail={}
keep2=[]; last2={}
mm_sorted=mm2.sort_values('pub')
# replicate allr ordering: sort by code, signal_date; keep if >180d since last kept for that code
recs=mm2.assign(code6_=mm2.code.str[-6:]).sort_values(['code6_','pub'])
for _,row in recs.iterrows():
    c=row['code6_']; sd=row['pub']; dd=dt.date.fromisoformat(sd)
    if c not in last2 or (dd-last2[c]).days>180:
        keep2.append((c,sd)); last2[c]=dd
        bi=bisect.bisect_right(days,sd)
        if bi<T:
            detail[(c,bi)]=dict(pub=sd,stat=str(row['statDate'])[:10],stat_month=int(row['statDate'].month),
                                eps=float(row['epsTTM']),eps_prev=float(row['eps_prev']))
print(f'FIN_DETAIL keep={len(keep2)} mapped_entry_keys={len(detail)}',flush=True)

# pos60 matrix (548 caliber: on C)
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sliding_window_view(C[:,j0:j0+512],60,axis=0)
    mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)

def pctile_day(t,i,mat):
    v=mat[t][elig_base[t]]; v=v[np.isfinite(v)]
    x=mat[t,i]
    if not np.isfinite(x) or len(v)==0: return np.nan
    return float(np.mean(v<=x))
def feats(ev):
    en,i=ev['en'],ev['i']; d=detail.get((ev['sym'][-6:],en),{})
    return dict(
        date=ev['date'],sym=ev['sym'],yr=ev['yr'],month=int(ev['date'][5:7]),
        board=ev['sym'][2:5],exch=ev['sym'][:2],
        stat_month=d.get('stat_month',np.nan),pub=d.get('pub',''),stat=d.get('stat',''),
        eps=d.get('eps',np.nan),eps_prev=d.get('eps_prev',np.nan),
        eps_jump=(d.get('eps',np.nan)-d.get('eps_prev',np.nan)),
        pub_lag_days=(dt.date.fromisoformat(ev['date'])-dt.date.fromisoformat(d['pub'])).days if d.get('pub') else np.nan,
        mcap_yi=MCAP[en,i]/1e8, mcap_pct=pctile_day(en,i,MCAP),
        amt20_wan=100.0*amt20[en-1,i]/1e4, amt20_pct=pctile_day(en-1,i,100.0*amt20),
        price_prev=Cf[en-1,i], gap_open=O[en,i]/Cf[en-1,i]-1,
        pre5=Cf[en-1,i]/Cf[en-6,i]-1, pre20=Cf[en-1,i]/Cf[en-21,i]-1, pre60=Cf[en-1,i]/Cf[en-61,i]-1,
        pos60=pos60[en-1,i], off60=off60[en-1,i], r20=r20[en-1,i],
        r=ev['r'], f=ev['f'])
FJ=[feats(ev) for ev in ev_joint]
F22=[x for x in FJ if x['yr']==2022]; FNON=[x for x in FJ if x['yr']!=2022]
FB22=[feats(ev) for ev in B22]; FR22=[feats(ev) for ev in R22]
print(f'FIN_MATCH joint74 matched={sum(1 for x in FJ if x["pub"])}/74 j22={sum(1 for x in F22 if x["pub"])}/11 jnon={sum(1 for x in FNON if x["pub"])}/63',flush=True)
assert all(x['pub'] for x in FJ)

print('== J22_EVENT_LIST (joint74 pool, yr=2022, 11 events) ==')
for x in F22:
    print(f"EV22 date={x['date']} sym={x['sym']} stat={x['stat']} pub={x['pub']} eps_prev={x['eps_prev']:.4f} eps={x['eps']:.4f} "
          f"mcap_yi={x['mcap_yi']:.1f} mcap_pct={x['mcap_pct']:.4f} amt20_wan={x['amt20_wan']:.0f} price_prev={x['price_prev']:.2f} "
          f"gap={x['gap_open']:.4f} pre20={x['pre20']:.4f} pos60={x['pos60']:.4f} r_hold5={x['r']:.4f}",flush=True)

def auc(a,b):
    a=np.array([x for x in a if np.isfinite(x)],float); b=np.array([x for x in b if np.isfinite(x)],float)
    if len(a)==0 or len(b)==0: return np.nan
    return float((np.sum(a[:,None]>b[None,:])+0.5*np.sum(a[:,None]==b[None,:]))/(len(a)*len(b)))
FEATS=['mcap_yi','mcap_pct','amt20_wan','amt20_pct','price_prev','gap_open','pre5','pre20','pre60','pos60','off60','eps','eps_prev','eps_jump','pub_lag_days','r','f']
print('== FEATURE_COMPARE J22(n=11) vs JNON(n=63); AUC=P(J22>JNON)+0.5*tie, descriptive only ==')
for k in FEATS:
    a=np.array([x[k] for x in F22],float); b=np.array([x[k] for x in FNON],float)
    print(f'FEAT {k} j22_med={np.nanmedian(a):.4f} j22_mean={np.nanmean(a):.4f} j22_p25={np.nanpercentile(a,25):.4f} j22_p75={np.nanpercentile(a,75):.4f} '
          f'jnon_med={np.nanmedian(b):.4f} jnon_mean={np.nanmean(b):.4f} jnon_p25={np.nanpercentile(b,25):.4f} jnon_p75={np.nanpercentile(b,75):.4f} '
          f'auc={auc(a,b):.4f} n22={np.sum(np.isfinite(a))} nnon={np.sum(np.isfinite(b))}',flush=True)
# context: 2022 base vs removed on key feats
print('== FEATURE_CONTEXT_2022 base26 / joint11 / removed15 medians ==')
for k in ['mcap_yi','mcap_pct','amt20_wan','pre20','pos60','eps_jump','r']:
    print(f'CTX22 {k} base22_med={np.nanmedian([x[k] for x in FB22]):.4f} joint22_med={np.nanmedian([x[k] for x in F22]):.4f} removed22_med={np.nanmedian([x[k] for x in FR22]):.4f}',flush=True)

def dist(label,rows,key,vals):
    n=len(rows); parts=[]
    for v in vals:
        c=sum(1 for x in rows if x[key]==v); parts.append(f'{v}:{c}({c/n:.4f})')
    print(f'DIST {label} {key} '+' '.join(parts),flush=True)
for label,rows in (('J22',F22),('JNON',FNON),('JALL',FJ)):
    dist(label,rows,'month',list(range(1,13)))
    dist(label,rows,'stat_month',[3,6,9])
    dist(label,rows,'exch',['sh','sz'])
    dist(label,rows,'board',['600','601','603','605','000','001','002','003'])
    dist(label,rows,'yr',list(range(2021,2027)))
# mcap_pct quintile buckets / amt20 buckets (descriptive bins, not thresholds for filtering)
for label,rows in (('J22',F22),('JNON',FNON)):
    for name,key,edges in [('mcap_pct_q','mcap_pct',[0,.2,.4,.6,.8,1.01]),('amt20_wan_b','amt20_wan',[0,5000,10000,20000,50000,1e18]),
                           ('pre20_b','pre20',[-1,-.1,-.05,0,.05,1]),('pos60_b','pos60',[0,.1,.2,.3,.4001])]:
        parts=[]
        for lo,hi in zip(edges[:-1],edges[1:]):
            c=sum(1 for x in rows if lo<=x[key]<hi); parts.append(f'[{lo},{hi}):{c}({c/len(rows):.4f})')
        print(f'BUCKET {label} {name} '+' '.join(parts),flush=True)
# clustering: distinct entry dates, max per date, repeat syms
for label,rows in (('J22',F22),('JNON',FNON),('JALL',FJ)):
    from collections import Counter
    cd=Counter(x['date'] for x in rows); cs=Counter(x['sym'] for x in rows)
    print(f'CLUSTER {label} n={len(rows)} distinct_entry_dates={len(cd)} max_per_date={max(cd.values())} dates_with_ge2={sum(1 for v in cd.values() if v>=2)} '
          f'distinct_syms={len(cs)} repeat_syms={sum(1 for v in cs.values() if v>=2)}',flush=True)
    print(f'CLUSTER {label} top_dates='+','.join(f'{d}x{c}' for d,c in cd.most_common(5)),flush=True)
# win / outcome
for label,rows in (('J22',F22),('JNON',FNON),('B22',FB22),('R22',FR22)):
    rr=np.array([x['r'] for x in rows])
    print(f'OUTCOME {label} n={len(rr)} r_mean={rr.mean():.4f} r_med={np.median(rr):.4f} win={np.mean(rr>0):.4f} r_min={rr.min():.4f} r_max={rr.max():.4f}',flush=True)

# ---- ann co-occurrence: local classified ann (only 6 categories), announce_date in [entry-10d, entry-1d] ----
ann_files=sorted(glob.glob(ANN+'/ann_classified_20*.csv'))
ann=pd.concat([pd.read_csv(f,usecols=['code','announce_date','category','category_cn'],dtype={'code':str}) for f in ann_files],ignore_index=True)
ann['code6']=ann.code.str.extract(r'(\d+)')[0].str.zfill(6)
ann['ad']=pd.to_datetime(ann.announce_date).dt.date
print(f'ANN rows={len(ann)} files={len(ann_files)} categories={sorted(ann.category.unique())} date_range={ann.announce_date.min()}..{ann.announce_date.max()}',flush=True)
by_code=defaultdict(list)
for c,ad,cat in zip(ann.code6,ann.ad,ann.category): by_code[c].append((ad,cat))
CATS=sorted(ann.category.unique())
def ann_flags(rows):
    out=[]
    for x in rows:
        en_d=dt.date.fromisoformat(x['date']); lo=en_d-dt.timedelta(days=10); hi=en_d-dt.timedelta(days=1)
        cats={cat for ad,cat in by_code.get(x['sym'][-6:],[]) if lo<=ad<=hi}
        out.append(cats)
    return out
for label,rows in (('J22',F22),('JNON',FNON)):
    fl=ann_flags(rows); parts=[]
    for cat in CATS:
        c=sum(1 for s in fl if cat in s); parts.append(f'{cat}:{c}({c/len(rows):.4f})')
    anyc=sum(1 for s in fl if s)
    print(f'ANN10D {label} any:{anyc}({anyc/len(rows):.4f}) '+' '.join(parts),flush=True)
print('META_HEADER',open(DATA/'meta.csv').readline().strip())
print('ANN_NOTE classified file contains only 6 categories (restructure/contract/buyback/increase/ctrl_change/earn_up); periodic-report announcements not in this file; industry: no local source in meta.csv (code/name/ipo/out/type/status only) -> unverified')
print('TRIALS this_item_new_params=0 (descriptive commonality only, no filter/threshold scan) cumulative_548=548')
print(f'ELAPSED_SEC {time.time()-t0:.1f}',flush=True)
print('formal_pass=0')
print('DONE 5788')
