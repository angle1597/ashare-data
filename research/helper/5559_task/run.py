#!/usr/bin/env python3
"""5559 548取整仓位阻尼构成审计(续5554):f~0.945逐笔/种子构成与
满仓反事实拖累差,只审计不改冻结,formal_pass=0。
口径逐字沿5554/5531:548冻结篮子(153可买事件,单仓位空仓日均匀抽1,
持5日,30种子0..29,每种子29笔);双边冲击入场价*1.003/离场价*0.997,
r'=(1+r)*0.997/1.003-1;成本档每笔往返扣减,因子=1+f*(r'-cost),
f按冲击后入场价100股取整(1万本金),无冲击f0按原入场价取整。
本项问题:5554的f0均值0.9453如何构成(逐笔/价格/年份/种子),
以及它对-15%拖累的阻尼 vs f=1满仓反事实差多少、由什么构成。
满仓/常数仓位反事实(同交易集同成本,仅改f):
 actual : none f=f0, both f=f1(冲击后价取整)
 f0both : none f=f0, both f=f0(去掉取整f0->f1)
 const  : none/both f=fbar(合并870笔f0均值,常数)
 full   : none/both f=1
对数拖累差(阻尼,正=拖累变浅)逐种子精确三段:
 logdrag(actual)-logdrag(full)
 =[logdrag(const)-logdrag(full)]      仓位水平段(fbar<1)
 +[logdrag(f0both)-logdrag(const)]    异质性段(f逐笔散布及其与r协变)
 +[logdrag(actual)-logdrag(f0both)]   取整段(f0->f1)
断言复现5554:29笔/种子、单笔几何均-0.5659%、逐种子中位拖累
-15.1759%(@0.5%)、f0均值0.9453、满仓拖累中位-16.0420%。"""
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

# ---- 548 events (5554/5531 verbatim logic) ----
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
    w=sw(C[:,j0:j0+512],60,axis=0)
    with np.errstate(all='ignore'):
        mn=np.nanmin(w,axis=2); mx=np.nanmax(w,axis=2)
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
assert all(n==29 for n in ntr)

def lots(p):
    sh=int(CAP//(p*100))*100
    return sh*p/CAP if sh>0 else 0.0
def shares(p): return int(CAP//(p*100))*100
def fac(tr,cost,mode,fbar=None):
    """(none_factor,both_factor) under f-mode actual/f0both/const/full."""
    r=tr['r']; rb=(1+r)*(1-SL)/(1+SL)-1
    f0=lots(tr['p']); f1=lots(tr['p']*(1+SL))
    if mode=='actual': fn,fb=f0,f1
    elif mode=='f0both': fn,fb=f0,f0
    elif mode=='const': fn,fb=fbar,fbar
    elif mode=='full': fn,fb=1.0,1.0
    else: raise ValueError(mode)
    return 1+fn*(r-cost),1+fb*(rb-cost)
def q(a,p): return float(np.percentile(a,p))
def maxdd(factors):
    eq=np.concatenate([[1.0],np.cumprod(factors)])
    return float(np.min(eq/np.maximum.accumulate(eq)-1))

pooled=[tr for trades in runs for tr in trades]
f0_all=np.array([lots(tr['p']) for tr in pooled])
f1_all=np.array([lots(tr['p']*(1+SL)) for tr in pooled])
FBAR=float(f0_all.mean())
print(f'FBAR pooled870 f0 mean={FBAR:.6f} f1 mean={f1_all.mean():.6f}',flush=True)
COSTS=(0.0025,0.005,0.01); MODES=('actual','f0both','const','full')

# ---- anchors, terminals, DD, full-counterfactual drag by cost ----
seed={}  # cost -> mode -> dict arrays
for cost in COSTS:
    seed[cost]={}
    for mode in MODES:
        tn=[];tb=[];dg=[];lg=[];ddn=[];ddb=[]
        for trades in runs:
            A=np.array([fac(tr,cost,mode,FBAR)[0] for tr in trades])
            B=np.array([fac(tr,cost,mode,FBAR)[1] for tr in trades])
            tn.append(np.prod(A)); tb.append(np.prod(B))
            dg.append(np.prod(B)/np.prod(A)-1); lg.append(np.sum(np.log(B/A)))
            ddn.append(maxdd(A)); ddb.append(maxdd(B))
        seed[cost][mode]=dict(tn=np.array(tn),tb=np.array(tb),dg=np.array(dg),
                              lg=np.array(lg),ddn=np.array(ddn),ddb=np.array(ddb))
    a=seed[cost]['actual']; fu=seed[cost]['full']
    damp_pp=(a['dg']-fu['dg'])*100
    print(f"ANCHOR cost={cost:.2%} med_none={np.median(a['tn']):.4f} p10_none={q(a['tn'],10):.4f} p90_none={q(a['tn'],90):.4f} "
          f"med_both={np.median(a['tb']):.4f} p10_both={q(a['tb'],10):.4f} p90_both={q(a['tb'],90):.4f} "
          f"drag_median_seed={np.median(a['dg']):+.4%} drag_ratio_of_medians={np.median(a['tb'])/np.median(a['tn'])-1:+.4%}",flush=True)
    print(f"FULLCF cost={cost:.2%} full_med_none={np.median(fu['tn']):.4f} full_med_both={np.median(fu['tb']):.4f} "
          f"full_drag_median_seed={np.median(fu['dg']):+.4%} actual_drag_median_seed={np.median(a['dg']):+.4%} "
          f"damping_pp paired_median={np.median(damp_pp):+.4f} paired_mean={damp_pp.mean():+.4f} "
          f"paired_min={damp_pp.min():+.4f} paired_max={damp_pp.max():+.4f} "
          f"diff_of_medians_pp={(np.median(a['dg'])-np.median(fu['dg']))*100:+.4f}",flush=True)
    print(f"MAXDD cost={cost:.2%} none_median={np.median(a['ddn']):+.4f} both_median={np.median(a['ddb']):+.4f} "
          f"full_none_median={np.median(fu['ddn']):+.4f} full_both_median={np.median(fu['ddb']):+.4f}",flush=True)
    # log-damping exact 3-part decomposition, per seed
    lvl=seed[cost]['const']['lg']-fu['lg']
    het=seed[cost]['f0both']['lg']-seed[cost]['const']['lg']
    lot=a['lg']-seed[cost]['f0both']['lg']
    tot=a['lg']-fu['lg']
    assert np.allclose(lvl+het+lot,tot)
    print(f"DAMPDECOMP cost={cost:.2%} log_damping median={np.median(tot):+.6f} mean={tot.mean():+.6f} "
          f"level_const_vs_full median={np.median(lvl):+.6f} mean={lvl.mean():+.6f} share_mean={lvl.mean()/tot.mean():.2%} "
          f"heterogeneity median={np.median(het):+.6f} mean={het.mean():+.6f} share_mean={het.mean()/tot.mean():.2%} "
          f"lot_f0_to_f1 median={np.median(lot):+.6f} mean={lot.mean():+.6f} share_mean={lot.mean()/tot.mean():.2%}",flush=True)
    for mode in ('f0both','const'):
        mm=seed[cost][mode]
        print(f"MODE cost={cost:.2%} {mode} med_none={np.median(mm['tn']):.4f} med_both={np.median(mm['tb']):.4f} "
              f"drag_median_seed={np.median(mm['dg']):+.4%}",flush=True)

# ---- assert 5554 key numbers ----
dg05=np.median(seed[0.005]['actual']['dg'])
per_trade=(1+dg05)**(1/29)-1
print(f'IMPLIED cost=0.50% median_seed_drag={dg05:+.4%} per_trade_geomean={per_trade:+.4%} f0_mean={FBAR:.4f} '
      f'full_drag_median={np.median(seed[0.005]["full"]["dg"]):+.4%}',flush=True)
assert abs(dg05-(-0.151759))<0.00005, dg05
assert abs(per_trade-(-0.005659))<0.00005, per_trade
assert abs(FBAR-0.9453)<0.00005, FBAR
assert abs(np.median(seed[0.005]['full']['dg'])-(-0.160420))<0.00005
assert abs(np.median(seed[0.005]['actual']['tn'])-1.9259)<0.00005
assert abs(np.median(seed[0.005]['actual']['tb'])-1.6378)<0.00005
print('ASSERT 5554 reproduce n=29 per_trade=-0.5659% median_drag=-15.1759% f0_mean=0.9453 full=-16.0420% OK',flush=True)

# ---- 1) f composition: pooled / distinct taken / event pool / never taken ----
ev=[tr for t in sorted(by) for tr in by[t]]
taken_keys={(tr['en'],tr['i']) for tr in pooled}
ev_taken=[tr for tr in ev if (tr['en'],tr['i']) in taken_keys]
ev_never=[tr for tr in ev if (tr['en'],tr['i']) not in taken_keys]
def fstats(nm,trs):
    f=np.array([lots(tr['p']) for tr in trs]); p=np.array([tr['p'] for tr in trs])
    r=np.array([tr['r'] for tr in trs])
    print(f'FSTATS {nm} n={len(trs)} f0 mean={f.mean():.4f} median={np.median(f):.4f} sd={f.std(ddof=1):.4f} '
          f'min={f.min():.4f} p10={q(f,10):.4f} p90={q(f,90):.4f} max={f.max():.4f} idle_mean={1-f.mean():.4f} '
          f'price median={np.median(p):.2f} mean={p.mean():.2f} r_mean={r.mean():+.4%}',flush=True)
    return f
f_pool=fstats('pooled870',pooled)
fstats('distinct_taken',ev_taken); fstats('eventpool153',ev); fstats('never_taken',ev_never)
print(f'TAKEN distinct={len(ev_taken)} of 153 never={len(ev_never)} pooled_repeats={len(pooled)-len(ev_taken)}',flush=True)
# idle cash in yuan terms
idle_yuan=(1-f0_all)*CAP
print(f'IDLE pooled870 yuan mean={idle_yuan.mean():.1f} median={np.median(idle_yuan):.1f} '
      f'p10={q(idle_yuan,10):.1f} p90={q(idle_yuan,90):.1f} max={idle_yuan.max():.1f}',flush=True)
sh=np.array([shares(tr['p']) for tr in pooled]); p_all=np.array([tr['p'] for tr in pooled])
r_all=np.array([tr['r'] for tr in pooled])
print(f'SHARES pooled870 median={np.median(sh):.0f} p10={q(sh,10):.0f} p90={q(sh,90):.0f} '
      f'one_lot_cost_yuan median={np.median(p_all*100):.1f} corr_price_f0={np.corrcoef(p_all,f0_all)[0,1]:+.4f} '
      f'corr_f0_r={np.corrcoef(f0_all,r_all)[0,1]:+.4f} corr_idle_r={np.corrcoef(1-f0_all,r_all)[0,1]:+.4f}',flush=True)
# f0->f1 lot change composition
dsh=np.array([shares(tr['p']*(1+SL))-shares(tr['p']) for tr in pooled])
print(f'LOTCHANGE pooled870 shares_down_share={np.mean(dsh<0):.2%} shares_same_share={np.mean(dsh==0):.2%} '
      f'f1_minus_f0 mean={(f1_all-f0_all).mean():+.6f} median={np.median(f1_all-f0_all):+.6f} '
      f'f1_lt_f0_share={np.mean(f1_all<f0_all):.2%}',flush=True)

# ---- 2) per-trade damping by f bucket / price bucket / r sign (@0.5%) ----
cost=0.005
rows=[]
for tr in pooled:
    A,B=fac(tr,cost,'actual',FBAR); Af,Bf=fac(tr,cost,'full',FBAR)
    rows.append(dict(f0=lots(tr['p']),f1=lots(tr['p']*(1+SL)),p=tr['p'],r=tr['r'],yr=tr['yr'],
                     lg=np.log(B/A),lgfull=np.log(Bf/Af),damp=np.log(B/A)-np.log(Bf/Af)))
lg=np.array([x['lg'] for x in rows]); damp=np.array([x['damp'] for x in rows])
print(f'PERTRADE_DAMP cost=0.50% pooled=870 logdrag mean={lg.mean():+.6f} full_logdrag mean={np.mean([x["lgfull"] for x in rows]):+.6f} '
      f'damping_log mean={damp.mean():+.6f} median={np.median(damp):+.6f} p10={q(damp,10):+.6f} p90={q(damp,90):+.6f} '
      f'min={damp.min():+.6f} max={damp.max():+.6f} corr_f0_damping={np.corrcoef(f0_all,damp)[0,1]:+.4f} '
      f'corr_f0_logdrag={np.corrcoef(f0_all,lg)[0,1]:+.4f}',flush=True)
def bucket(nm,edges,key):
    tot=damp.sum()
    for lo,hi in edges:
        sel=[x for x in rows if lo<=x[key]<hi]
        if not sel:
            print(f'{nm} [{lo},{hi}) n=0',flush=True); continue
        f=np.array([x['f0'] for x in sel]); dd=np.array([x['damp'] for x in sel])
        l=np.array([x['lg'] for x in sel]); rr=np.array([x['r'] for x in sel]); pp=np.array([x['p'] for x in sel])
        print(f'{nm} [{lo},{hi}) n={len(sel)} share_n={len(sel)/len(rows):.2%} f0_mean={f.mean():.4f} '
              f'price_median={np.median(pp):.2f} r_mean={rr.mean():+.4%} logdrag_mean={l.mean():+.6f} '
              f'damping_log_mean={dd.mean():+.6f} share_of_pooled_damping={dd.sum()/tot:.2%}',flush=True)
bucket('FBUCKET',[(0,0.80),(0.80,0.90),(0.90,0.95),(0.95,0.99),(0.99,1.01)],'f0')
bucket('PBUCKET',[(0,5),(5,10),(10,20),(20,50),(50,1e9)],'p')
for nm,cond in (('r<=0',lambda x:x['r']<=0),('r>0',lambda x:x['r']>0)):
    sel=[x for x in rows if cond(x)]
    f=np.array([x['f0'] for x in sel]); dd=np.array([x['damp'] for x in sel])
    print(f'RSIGN {nm} n={len(sel)} share_n={len(sel)/len(rows):.2%} f0_mean={f.mean():.4f} '
          f'damping_log_mean={dd.mean():+.6f} share_of_pooled_damping={dd.sum()/damp.sum():.2%}',flush=True)
# effective f: logdrag / log(pure full, cost/r-adjusted full logdrag) per trade
eff=lg/np.array([x['lgfull'] for x in rows])
print(f'EFFECTIVE_F pooled870 logdrag_over_full_logdrag mean={eff.mean():.4f} median={np.median(eff):.4f} '
      f'aggregate={lg.sum()/np.sum([x["lgfull"] for x in rows]):.4f} vs f0_mean={FBAR:.4f} f1_mean={f1_all.mean():.4f}',flush=True)

# ---- 3) seed composition @0.5% ----
a=seed[cost]['actual']; fu=seed[cost]['full']
seed_f=np.array([np.mean([lots(tr['p']) for tr in trades]) for trades in runs])
seed_f1=np.array([np.mean([lots(tr['p']*(1+SL)) for tr in trades]) for trades in runs])
seed_damp_pp=(a['dg']-fu['dg'])*100
seed_damp_log=a['lg']-fu['lg']
print(f'SEEDF mean_f0_per_seed min={seed_f.min():.4f} p10={q(seed_f,10):.4f} median={np.median(seed_f):.4f} '
      f'p90={q(seed_f,90):.4f} max={seed_f.max():.4f} sd={seed_f.std(ddof=1):.4f}',flush=True)
print(f'SEEDDAMP cost=0.50% damping_pp min={seed_damp_pp.min():+.4f} p10={q(seed_damp_pp,10):+.4f} '
      f'median={np.median(seed_damp_pp):+.4f} p90={q(seed_damp_pp,90):+.4f} max={seed_damp_pp.max():+.4f} '
      f'sd={seed_damp_pp.std(ddof=1):.4f} log_damping median={np.median(seed_damp_log):+.6f} sd={seed_damp_log.std(ddof=1):.6f}',flush=True)
print(f'SEEDCORR mean_f0_vs_damping_pp={np.corrcoef(seed_f,seed_damp_pp)[0,1]:+.4f} '
      f'mean_f0_vs_actual_drag={np.corrcoef(seed_f,a["dg"])[0,1]:+.4f} '
      f'mean_f0_vs_full_drag={np.corrcoef(seed_f,fu["dg"])[0,1]:+.4f} '
      f'damping_pp_vs_term_none={np.corrcoef(seed_damp_pp,a["tn"])[0,1]:+.4f}',flush=True)
for sd in range(30):
    print(f'SEED {sd} mean_f0={seed_f[sd]:.4f} mean_f1={seed_f1[sd]:.4f} drag={a["dg"][sd]:+.4%} '
          f'full_drag={fu["dg"][sd]:+.4%} damping_pp={seed_damp_pp[sd]:+.4f} '
          f'term_none={a["tn"][sd]:.4f} full_term_none={fu["tn"][sd]:.4f}',flush=True)
# return-side damping: idle cash also scales gains (not an advantage)
print(f'RETURNSIDE cost=0.50% med_term_none actual={np.median(a["tn"]):.4f} full={np.median(fu["tn"]):.4f} '
      f'ratio_of_medians={np.median(a["tn"])/np.median(fu["tn"])-1:+.4%} paired_median_ratio={np.median(a["tn"]/fu["tn"])-1:+.4%} '
      f'med_term_both actual={np.median(a["tb"]):.4f} full={np.median(fu["tb"]):.4f} '
      f'paired_median_ratio_both={np.median(a["tb"]/fu["tb"])-1:+.4%}',flush=True)

# ---- 4) year / segment f and damping composition @0.5% ----
for y in range(2021,2027):
    sel=[x for x in rows if x['yr']==y]
    f=np.array([x['f0'] for x in sel]); dd=np.array([x['damp'] for x in sel])
    print(f'YEAR {y} pooled_n={len(sel)} per_seed={len(sel)//30} f0_mean={f.mean():.4f} idle_mean={1-f.mean():.4f} '
          f'damping_log_per_seed_mean={dd.sum()/30:+.6f} share_of_total_damping={dd.sum()/damp.sum():.2%} '
          f'share_n={len(sel)/len(rows):.2%}',flush=True)
for nm,cond in (('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)):
    sel=[x for x in rows if cond(x['yr'])]
    f=np.array([x['f0'] for x in sel]); dd=np.array([x['damp'] for x in sel])
    print(f'SEG {nm} pooled_n={len(sel)} per_seed={len(sel)//30} f0_mean={f.mean():.4f} idle_mean={1-f.mean():.4f} '
          f'damping_log_per_seed_mean={dd.sum()/30:+.6f} share_of_total_damping={dd.sum()/damp.sum():.2%}',flush=True)

# ---- 5) weekly t on 153 events @0.5% (net=f*(r'-cost), ISO week equal weight) ----
from collections import defaultdict
for nm,impact in (('none',False),('both',True)):
    wk=defaultdict(list)
    for tr in ev:
        if impact:
            net=lots(tr['p']*(1+SL))*((1+tr['r'])*(1-SL)/(1+SL)-1-cost)
        else:
            net=lots(tr['p'])*(tr['r']-cost)
        iso=dt.date.fromisoformat(days[tr['en']]).isocalendar()
        wk[(iso[0],iso[1])].append(net)
    wm=np.array([np.mean(v) for v in wk.values()])
    tt=wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))
    print(f'WEEKT {nm} cost=0.50% weeks={len(wm)} week_mean_net={wm.mean():+.4%} t={tt:+.4f}',flush=True)

# ---- 6) repeat-weighting check: distinct taken (64) vs pooled (870) ----
dt_f=np.array([lots(tr['p']) for tr in ev_taken]); dt_r=np.array([tr['r'] for tr in ev_taken])
dt_p=np.array([tr['p'] for tr in ev_taken])
print(f'DISTINCT taken=64 corr_f0_r={np.corrcoef(dt_f,dt_r)[0,1]:+.4f} corr_price_f0={np.corrcoef(dt_p,dt_f)[0,1]:+.4f} '
      f'f_lt_0.8_n={int(np.sum(dt_f<0.8))} f_lt_0.8_r_mean={dt_r[dt_f<0.8].mean():+.4%} '
      f'(pooled870为种子重复加权,低f桶高r须按distinct读)',flush=True)
for lo,hi in [(0,0.80),(0.80,0.90),(0.90,0.95),(0.95,0.99),(0.99,1.01)]:
    msk=(dt_f>=lo)&(dt_f<hi)
    print(f'DISTINCT_FBUCKET [{lo},{hi}) n={int(msk.sum())} share_n={msk.mean():.2%} '
          f'r_mean={dt_r[msk].mean():+.4%}' if msk.any() else f'DISTINCT_FBUCKET [{lo},{hi}) n=0',flush=True)
# weekly t alt definition (no f) to check against 5531 cited +3.0091/+2.4688
for nm,impact in (('none_nof',False),('both_nof',True)):
    wk=defaultdict(list)
    for tr in ev:
        net=((1+tr['r'])*(1-SL)/(1+SL)-1-cost) if impact else (tr['r']-cost)
        iso=dt.date.fromisoformat(days[tr['en']]).isocalendar()
        wk[(iso[0],iso[1])].append(net)
    wm=np.array([np.mean(v) for v in wk.values()])
    tt=wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))
    print(f'WEEKT_ALT {nm} cost=0.50% weeks={len(wm)} week_mean_net={wm.mean():+.4%} t={tt:+.4f}',flush=True)

print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0'); print('DONE 5559')
