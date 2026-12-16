#!/usr/bin/env python3
"""5554 548冲击拖累逐笔构成审计(续5531):双边0.3%拖累约-15%中
成交笔数放大 x 单笔拖累分解,只审计不改冻结,formal_pass=0。
事件/篮子/冲击口径逐字沿5531(其事件段复用5422/5404的548段):
 153可买事件,单仓位空仓日均匀抽1,持5日,30种子(0..29),每种子29笔;
 both:入场价*1.003,离场价*0.997,r'=(1+r)*0.997/1.003-1;
 one :仅入场价*1.003,r'=(1+r)/1.003-1;none:r'=r。
 成本档=每笔往返扣减,因子=1+f*(r'-cost),f按冲击后入场价100股取整(1万本金)。
分解(对数可加,逐笔精确求和):
 A=1+f0*(r-c)                       无冲击
 B=1+f0*((1+r)/1.003-1-c)           入场价冲击(保持f0)
 C=1+f1*((1+r)/1.003-1-c)           +取整f0->f1(=5531单边)
 D=1+f1*((1+r)*0.997/1.003-1-c)     +离场价冲击(=5531双边)
 log(D/A)=log(B/A)+log(C/B)+log(D/C) 入场价/取整/离场价三段。
另:笔数反事实(纯比例^N)、种子分布、年份构成、收益分桶、成本档交互。
锚点断言复现5531:无冲击@0.5%中位1.9259、双边@0.5%中位1.6378。"""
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

# ---- 548 events (5531/5422 verbatim logic) ----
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
keep=[]; last={}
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
ntr=[len(r) for r in runs]
print(f'trades per seed min={min(ntr)} med={np.median(ntr):.0f} max={max(ntr)} pooled_seed_trades={sum(ntr)}',flush=True)

def lots(p):
    sh=int(CAP//(p*100))*100
    return sh*p/CAP if sh>0 else 0.0
def parts(tr,cost):
    """return A,B,C,D factors and f0,f1 (see docstring)."""
    r=tr['r']; f0=lots(tr['p']); f1=lots(tr['p']*(1+SL))
    A=1+f0*(r-cost)
    B=1+f0*((1+r)/(1+SL)-1-cost)
    Cc=1+f1*((1+r)/(1+SL)-1-cost)
    D=1+f1*((1+r)*(1-SL)/(1+SL)-1-cost)
    return A,B,Cc,D,f0,f1

def q(a,p): return float(np.percentile(a,p))
COSTS=(0.0025,0.005,0.01)
# ---- anchors + seed-level drag (ratio of medians vs median of ratios) ----
seed_rows={}   # cost -> list of dicts
for cost in COSTS:
    rows=[]
    for sd,trades in enumerate(runs):
        A=np.array([parts(tr,cost)[0] for tr in trades])
        D=np.array([parts(tr,cost)[3] for tr in trades])
        rows.append(dict(seed=sd,n=len(trades),term_none=float(np.prod(A)),
                         term_both=float(np.prod(D)),drag=float(np.prod(D)/np.prod(A)-1),
                         logdrag=float(np.sum(np.log(D/A))),
                         mean_r=float(np.mean([tr['r'] for tr in trades])),
                         mean_f0=float(np.mean([parts(tr,cost)[4] for tr in trades]))))
    seed_rows[cost]=rows
    tn=np.array([x['term_none'] for x in rows]); tb=np.array([x['term_both'] for x in rows])
    dg=np.array([x['drag'] for x in rows])
    print(f"ANCHOR cost={cost:.2%} med_none={np.median(tn):.4f} med_both={np.median(tb):.4f} "
          f"drag_ratio_of_medians={np.median(tb)/np.median(tn)-1:+.4%} "
          f"drag_median_of_seed_ratios={np.median(dg):+.4%} drag_mean_seed={dg.mean():+.4%}",flush=True)
assert abs(np.median([x['term_none'] for x in seed_rows[0.005]])-1.9259)<0.00005
assert abs(np.median([x['term_both'] for x in seed_rows[0.005]])-1.6378)<0.00005
print('ASSERT 5531 anchors none@0.5%=1.9259 both@0.5%=1.6378 OK',flush=True)

# ---- 1) count amplification: pure proportional drag ^N ----
pure=(1-SL)/(1+SL)          # f=1,cost=0,r任意时单笔 D/A 恰为此(分子分母同乘)
print(f'PURE per-trade ratio f=1 cost=0 both=(0.997/1.003)={pure:.6f} drag={pure-1:+.4%} log={np.log(pure):+.6f}',flush=True)
for nn in (1,5,10,15,20,29,40,58,153):
    print(f'COUNT_N N={nn} pure_drag={pure**nn-1:+.4%} (153=事件池全复利假想,重叠不可执行,仅量级)',flush=True)
# implied per-trade from actual median-of-seed drag at 0.5%
dg05=np.median([x['drag'] for x in seed_rows[0.005]])
print(f'IMPLIED cost=0.50% median_seed_drag={dg05:+.4%} over n=29 -> per_trade_geomean={(1+dg05)**(1/29)-1:+.4%} '
      f'vs pure {pure-1:+.4%} ratio_of_logs={np.log(1+dg05)/(29*np.log(pure)):.4f}',flush=True)

# ---- 2) exact log decomposition entry-price / lot / exit-price, per cost ----
for cost in COSTS:
    comp=np.zeros((30,4))  # entry, lot, exit, total (summed log per seed)
    per_trade=[]
    for sd,trades in enumerate(runs):
        for tr in trades:
            A,B,Cc,D,f0,f1=parts(tr,cost)
            e_,l_,x_=np.log(B/A),np.log(Cc/B),np.log(D/Cc)
            comp[sd]+= [e_,l_,x_,e_+l_+x_]
            per_trade.append((e_,l_,x_,e_+l_+x_,f0,f1,tr['r']))
    assert np.allclose(comp[:,3],[x['logdrag'] for x in seed_rows[cost]])
    pt=np.array(per_trade)
    med=np.median(comp,axis=0); mean=comp.mean(axis=0)
    print(f'DECOMP cost={cost:.2%} per-seed logdrag median={med[3]:+.6f} (drag {np.exp(med[3])-1:+.4%}) '
          f'entry_med={med[0]:+.6f} lot_med={med[1]:+.6f} exit_med={med[2]:+.6f} '
          f'shares_of_median_total entry={med[0]/med[3]:.2%} lot={med[1]/med[3]:.2%} exit={med[2]/med[3]:.2%}',flush=True)
    print(f'DECOMP cost={cost:.2%} per-seed logdrag mean={mean[3]:+.6f} entry_mean={mean[0]:+.6f} '
          f'lot_mean={mean[1]:+.6f} exit_mean={mean[2]:+.6f} shares entry={mean[0]/mean[3]:.2%} '
          f'lot={mean[1]/mean[3]:.2%} exit={mean[2]/mean[3]:.2%}',flush=True)
    print(f'PERTRADE cost={cost:.2%} pooled={len(pt)} logdrag mean={pt[:,3].mean():+.6f} median={np.median(pt[:,3]):+.6f} '
          f'p10={q(pt[:,3],10):+.6f} p90={q(pt[:,3],90):+.6f} drag_ratio mean={np.exp(pt[:,3]).mean()-1:+.4%} '
          f'median={np.exp(np.median(pt[:,3]))-1:+.4%}',flush=True)
    print(f'F_LOT cost={cost:.2%} f0 mean={pt[:,4].mean():.4f} median={np.median(pt[:,4]):.4f} '
          f'f1 mean={pt[:,5].mean():.4f} median={np.median(pt[:,5]):.4f} '
          f'f_changed_share={np.mean(pt[:,4]!=pt[:,5]):.2%} f1_lt_f0_share={np.mean(pt[:,5]<pt[:,4]):.2%}',flush=True)
    # counterfactual f=1 (full position, same cost) drag, seed median
    cf=[]
    for trades in runs:
        lg=sum(np.log((1+((1+tr['r'])*(1-SL)/(1+SL)-1-cost))/(1+(tr['r']-cost))) for tr in trades)
        cf.append(np.exp(lg)-1)
    print(f'COUNTERFACT f=1 cost={cost:.2%} median_seed_drag={np.median(cf):+.4%} '
          f'(actual {np.median([x["drag"] for x in seed_rows[cost]]):+.4%}; f<1取整仓位对拖累的阻尼)',flush=True)

# ---- 3) seed distribution @0.5% (main) + correlations ----
rows=seed_rows[0.005]; dg=np.array([x['drag'] for x in rows])
tn=np.array([x['term_none'] for x in rows]); mr=np.array([x['mean_r'] for x in rows])
mf=np.array([x['mean_f0'] for x in rows])
print(f'SEEDDIST cost=0.50% drag min={dg.min():+.4%} p10={q(dg,10):+.4%} median={np.median(dg):+.4%} '
      f'p90={q(dg,90):+.4%} max={dg.max():+.4%} sd={dg.std(ddof=1):.4%} range_pp={(dg.max()-dg.min())*100:.3f}',flush=True)
print(f'SEEDCORR drag_vs_term_none={np.corrcoef(dg,tn)[0,1]:+.4f} drag_vs_mean_r={np.corrcoef(dg,mr)[0,1]:+.4f} '
      f'drag_vs_mean_f0={np.corrcoef(dg,mf)[0,1]:+.4f} n_trades_sd={np.std(ntr,ddof=1):.4f} (笔数恒定,种子间拖累差非笔数驱动)',flush=True)
for cost in (0.0025,0.01):
    dgc=np.array([x['drag'] for x in seed_rows[cost]])
    print(f'SEEDDIST cost={cost:.2%} drag min={dgc.min():+.4%} p10={q(dgc,10):+.4%} median={np.median(dgc):+.4%} '
          f'p90={q(dgc,90):+.4%} max={dgc.max():+.4%} sd={dgc.std(ddof=1):.4%}',flush=True)

# ---- 4) year composition @0.5%: counts, per-trade, log contribution share ----
cost=0.005
total_mean_log=np.mean([x['logdrag'] for x in rows])
for y in range(2021,2027):
    per_seed_log=[]; per_seed_n=[]; pooled=[]
    for trades in runs:
        sel=[tr for tr in trades if tr['yr']==y]
        per_seed_n.append(len(sel))
        lg=[np.log(parts(tr,cost)[3]/parts(tr,cost)[0]) for tr in sel]
        per_seed_log.append(sum(lg)); pooled+=lg
    pooled=np.array(pooled)
    print(f'YEAR {y} seed_trades={len(pooled)} trades_per_seed med={np.median(per_seed_n):.0f} '
          f'range={min(per_seed_n)}-{max(per_seed_n)} per_trade_log mean={pooled.mean():+.6f} '
          f'median={np.median(pooled):+.6f} log_contrib_per_seed mean={np.mean(per_seed_log):+.6f} '
          f'median={np.median(per_seed_log):+.6f} share_of_total_mean_log={np.mean(per_seed_log)/total_mean_log:.2%} '
          f'year_alone_drag_meanbasis={np.exp(np.mean(per_seed_log))-1:+.4%}',flush=True)
for nm,cond in (('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)):
    per_seed_log=[]; per_seed_n=[]
    for trades in runs:
        sel=[tr for tr in trades if cond(tr['yr'])]
        per_seed_n.append(len(sel))
        per_seed_log.append(sum(np.log(parts(tr,cost)[3]/parts(tr,cost)[0]) for tr in sel))
    print(f'SEG {nm} trades_per_seed med={np.median(per_seed_n):.0f} range={min(per_seed_n)}-{max(per_seed_n)} '
          f'log_contrib mean={np.mean(per_seed_log):+.6f} share={np.mean(per_seed_log)/total_mean_log:.2%} '
          f'seg_alone_drag_meanbasis={np.exp(np.mean(per_seed_log))-1:+.4%}',flush=True)

# ---- 5) r-bucket composition @0.5% pooled seed-trades ----
buckets=[('r<=-5%',lambda r:r<=-0.05),('-5%<r<=0',lambda r:-0.05<r<=0),
         ('0<r<=5%',lambda r:0<r<=0.05),('5%<r<=15%',lambda r:0.05<r<=0.15),
         ('r>15%',lambda r:r>0.15)]
allpt=[(tr['r'],np.log(parts(tr,cost)[3]/parts(tr,cost)[0])) for trades in runs for tr in trades]
tot_log=sum(x[1] for x in allpt)
for nm,cond in buckets:
    sel=[x for x in allpt if cond(x[0])]
    if not sel:
        print(f'RBUCKET {nm} n=0',flush=True); continue
    lg=np.array([x[1] for x in sel])
    print(f'RBUCKET {nm} n={len(sel)} share_n={len(sel)/len(allpt):.2%} per_trade_log mean={lg.mean():+.6f} '
          f'median={np.median(lg):+.6f} share_of_pooled_log={lg.sum()/tot_log:.2%}',flush=True)
rs=np.array([x[0] for x in allpt])
print(f'RSTATS pooled r mean={rs.mean():+.4%} median={np.median(rs):+.4%} win_share={np.mean(rs>0):.2%}',flush=True)

# ---- 6) event-pool contrast: 153 events per-event drag (not a portfolio) ----
ev=[tr for t in sorted(by) for tr in by[t]]
evlog=np.array([np.log(parts(tr,cost)[3]/parts(tr,cost)[0]) for tr in ev])
print(f'EVENTPOOL n={len(ev)} per_event_log mean={evlog.mean():+.6f} median={np.median(evlog):+.6f} '
      f'p10={q(evlog,10):+.6f} p90={q(evlog,90):+.6f} (篮子只成交其中29笔/种子,非153笔复利)',flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0'); print('DONE 5554')
