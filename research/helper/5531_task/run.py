#!/usr/bin/env python3
"""5531 548组合滑点敏感:成本0.25/0.5/1%(往返) x 冲击无/双边0.3%/单边0.3%。
「六节点」在5525中是2026-11-02批次逆序图的6节点连通分量,无「六节点组合」持仓定义;
本项按548冻结篮子(153可买事件,单仓位顺序抽选,持5日,30种子)执行,该词作组合名未核实。
事件重建逐字复用5422/5404的548段。冲击口径:
 both:入场价*(1.003),离场价*(0.997),r'=(1+r)*0.997/1.003-1(约+0.6pp往返);
 one :仅入场价*(1.003),离场不计,r'=(1+r)/1.003-1(约+0.3pp往返);
 none:r'=r。成本档为每笔往返扣减,因子=1+f*(r'-cost),f按冲击后入场价100股取整。
回撤=逐日盯市权益(持仓期按冲击后入场价计)最大回撤,30种子中位。formal_pass=0。"""
import bisect, datetime as dt, hashlib, pathlib, time
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

t0=time.time(); W=pathlib.Path.home()/"workspace"; WORK=W/"18w-work"; DATA=WORK/"data"
CAP=10000.0; SL=0.003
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
days=[str(x)[:10] for x in d['days']]; syms=[str(x) for x in d['syms']]
T,N=C.shape; assert (T,N)==(1500,3446)
bs=np.load(WORK/'bs_aligned_v2.npz',allow_pickle=False)
isST=bs['isST'].astype(bool); assert list(bs['days'])==days and list(bs['syms'])==syms
code_idx={}
for i,s_ in enumerate(syms): code_idx.setdefault(s_[-6:],i)
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
yrs=np.array([int(x[:4]) for x in days]); jdx=np.arange(N)
s=days.index('2021-01-04'); e=days.index('2026-11-30')
print(f'v2 T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]}',flush=True)

# ---- 548 events (5422 verbatim logic) ----
_sell=np.isfinite(C)&(R>-0.095)
_next=np.full((T,N),T-1,dtype=np.int32); _nxt=np.full(N,T-1,dtype=np.int32)
for _t in range(T-1,-1,-1):
    _nxt=np.where(_sell[_t],_t,_nxt); _next[_t]=_nxt
def defer(ex):
    ex=np.minimum(_next[np.minimum(ex,T-1),jdx],np.minimum(ex+60,T-1))
    return ex,(ex<T)&np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
def build_events(sig,hold=5):
    by={}; sk=dict(no_open=0,st_en=0,sealed=0,lot0=0,exit_void=0,lowprice=0)
    for t in [t for t in range(s,e+1) if sig[t].any()]:
        en=t; ex_tgt=en+hold-1
        if ex_tgt>=T: continue
        sel=np.where(sig[t])[0]; ex_all,ok=defer(np.full(N,ex_tgt,dtype=np.int32)); lst=[]
        for i in sel:
            o=O[en,i]
            if not np.isfinite(o) or o<=0: sk['no_open']+=1; continue
            if isST[en,i]: sk['st_en']+=1; continue
            if Cf[t-1,i]<3: sk['lowprice']+=1; continue
            if o>=1.095*Cf[t-1,i]: sk['sealed']+=1; continue
            if int(CAP//(o*100))*100<=0: sk['lot0']+=1; continue
            if not ok[i]: sk['exit_void']+=1; continue
            lst.append(dict(en=int(en),ex=int(ex_all[i]),i=int(i),p=float(o),
                            r=float(C[ex_all[i],i]/o-1),yr=int(yrs[t])))
        if lst: by[t]=lst
    return by,sk
fin=pd.read_csv(DATA/'fin_bs.csv.gz',dtype={'code':str}).dropna(subset=['epsTTM','pubDate','statDate'])
fin['statDate']=pd.to_datetime(fin.statDate); fin['pubDate']=pd.to_datetime(fin.pubDate)
fin=fin.sort_values(['code','statDate','pubDate']).drop_duplicates(subset=['code','statDate'],keep='first')
fin['eps_prev']=fin.groupby('code').epsTTM.shift(1)
m=fin[(fin.statDate.dt.month.isin([3,6,9]))&(fin.epsTTM>0)&(fin.eps_prev<0)]
m=m.sort_values('pubDate').drop_duplicates(subset=['code','statDate'],keep='first')
m['code6']=m.code.str[-6:]; m['pub']=m.pubDate.dt.strftime('%Y-%m-%d')
allr=m[['code6','pub']].rename(columns={'code6':'code','pub':'signal_date'}).sort_values(['code','signal_date'])
keep,last=[],[]
last={}
for c,sd_ in zip(allr.code,allr.signal_date):
    dd=dt.date.fromisoformat(sd_)
    if c not in last or (dd-last[c]).days>180: keep.append((c,sd_)); last[c]=dd
inc=np.zeros((T,N),bool)
for code,sd_ in keep:
    bi=bisect.bisect_right(days,sd_)
    if bi<T and code in code_idx: inc[bi,code_idx[code]]=True
sig=inc.copy(); sig[:s]=False; sig[e+1:]=False
pos60=np.full((T,N),np.nan)
for j0 in range(0,N,512):
    w=sw(C[:,j0:j0+512],60,axis=0); mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
    pos60[59:,j0:j0+512]=np.where(mx>mn,(C[59:,j0:j0+512]-mn)/np.where(mx>mn,mx-mn,np.nan),np.nan)
lowcold=np.zeros((T,N),bool); lowcold[61:]=(pos60[60:-1]<=0.40)&(Cf[60:-1]/Cf[40:-21]-1<=0)
print(f'548 LOWCOLD {int(sig.sum())} -> {int((sig&lowcold).sum())}',flush=True)
by,sk=build_events(sig&lowcold,5)
nev=sum(len(v) for v in by.values())
print(f'548 buyable={nev} days={len(by)} skips={sk}',flush=True)
assert nev==153 and len(by)==69
def basket_trades(seed):
    rng=np.random.default_rng(seed); taken=[]; free=-1
    for t in sorted(by):
        if t<=free: continue
        tr=by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free=tr['ex']
    return taken
runs=[basket_trades(sd) for sd in range(30)]
print(f'trades_med={np.median([len(r) for r in runs]):.0f} trades_range={min(len(r) for r in runs)}-{max(len(r) for r in runs)}',flush=True)

def r_adj(r,mode):
    if mode=='both': return (1+r)*(1-SL)/(1+SL)-1
    if mode=='one': return (1+r)/(1+SL)-1
    return r
def factor(tr,cost,mode):
    p_s=tr['p']*(1+SL) if mode!='none' else tr['p']
    sh=int(CAP//(p_s*100))*100; f=sh*p_s/CAP if sh>0 else 0.0
    return 1+f*(r_adj(tr['r'],mode)-cost),p_s,f
def evaluate(cost,mode):
    terms,dds=[],[]
    for trades in runs:
        eq=np.ones(e-s+1); cap=1.0
        for tr in trades:
            fac,p_s,f=factor(tr,cost,mode); en,ex,i=tr['en'],tr['ex'],tr['i']
            if ex>en: eq[en-s:ex-s]=cap*(1+f*(Cf[en:ex,i]/p_s-1))
            cap*=fac; eq[ex-s:]=cap
        terms.append(cap); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    a=np.array(terms)
    return dict(med=float(np.median(a)),p10=float(np.percentile(a,10)),p90=float(np.percentile(a,90)),
                dd=float(np.median(dds)),dd_min=float(np.min(dds)))
res={}
for mode in ('none','one','both'):
    for cost in (0.0025,0.005,0.01):
        r=evaluate(cost,mode); res[(mode,cost)]=r
        print(f"mode={mode} cost={cost:.2%} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
              f"dd_med={r['dd']:.4f} dd_worst_seed={r['dd_min']:.4f}",flush=True)
# anchors: frozen baseline and 5404 both-0.3% at 0.5% cost
assert abs(res[('none',0.005)]['med']-1.9259)<0.00005,res[('none',0.005)]
assert abs(res[('both',0.005)]['med']-1.6378)<0.00005,res[('both',0.005)]
assert abs(res[('none',0.005)]['dd']-(-0.0914))<0.00005
print('ASSERT baseline 1.9259 / 5404 both@0.5% 1.6378 / dd -0.0914 OK',flush=True)
for cost in (0.0025,0.005,0.01):
    b,n,o=res[('both',cost)]['med'],res[('none',cost)]['med'],res[('one',cost)]['med']
    print(f"drag cost={cost:.2%} both_vs_none={b/n-1:+.4%} one_vs_none={o/n-1:+.4%} "
          f"both_vs_1.44={b-1.44:+.4f} dd_both_minus_none={res[('both',cost)]['dd']-res[('none',cost)]['dd']:+.4f}",flush=True)
# segments + yearly (trade-factor product median) for none/both at each cost; yearly at 0.5%
for mode in ('none','both'):
    for cost in (0.0025,0.005,0.01):
        seg={}
        for nm,cond in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
            vals=[float(np.prod([factor(tr,cost,mode)[0] for tr in trades if cond(tr['yr'])])) for trades in runs]
            seg[nm]=float(np.median(vals))
        print(f"SEG mode={mode} cost={cost:.2%} 21-23={seg['21-23']:.4f} 24-26={seg['24-26']:.4f}",flush=True)
for mode in ('none','both'):
    for y in range(2021,2027):
        vals=[]
        for trades in runs:
            fac=[factor(tr,0.005,mode)[0] for tr in trades if tr['yr']==y]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        print(f"YEAR mode={mode} cost=0.50% {y} seg_med={np.nanmedian(vals):.4f} seeds_with_trades={int(np.sum(np.isfinite(vals)))}",flush=True)
# weekly equal-weight t on all 153 events, net r at cost 0.5%, none vs both
ev=[tr for t in sorted(by) for tr in by[t]]
for mode in ('none','both'):
    wk={}
    for tr in ev:
        d0=dt.date.fromisoformat(days[tr['en']]); k=d0.isocalendar()[:2]
        wk.setdefault(k,[]).append(r_adj(tr['r'],mode)-0.005)
    wm=np.array([np.mean(v) for v in wk.values()])
    tt=float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))))
    print(f'WEEKLY mode={mode} cost=0.50% weeks={len(wm)} week_mean={wm.mean():+.6f} t={tt:+.4f}',flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0'); print('DONE 5531')
