#!/usr/bin/env python3
"""775 信号拥挤度:同日信号数与次日(持有期)收益关系.只描述,不立过滤,纸面不下单.
W4口径=761冻结:前日涨停(R>=9.5%)、t-2无涨停、主板、PIT非ST(信号日)、价>=3、rp60<=0.5
 为低开带前候选;入场日开盘/前收 in [0.96,0.97]为信号,开盘买、次日收盘卖(停牌/跌停顺延).
冷门口径=769/62冻结:elig=主板&traded&nhist>=120&Cf>=3&~isST&bad60==0;
 mask=pct(r20)>0.6&pct(off60)<=0.2&pct(amt20)<=0.2(信号日收盘);入场日门(主板等权>MA20,62版)
 开才计主样本,次日收盘买(跳过停牌/封涨停/入场日不elig),持10日收盘卖(跌停/停牌顺延).
 未过门候选只作敏感性一行.拥挤度=同日计数: W4信号数分1/2/3+,W4候选数与冷门候选数
 按事件日计数三分位分档(阈值全样本事后定,只描述).事件净收益=毛收益-0.5%往返成本.
按周t:事件按入场ISO周聚合周均值后 t=mean/(sd/sqrt(n周));冷门持10日事件重叠,t/p高估.
面板 cache_full5_v2+bs_aligned_v2;环境变量 W4_DATA_DIR 可覆盖面板目录.
"""
import os, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
BASE=os.environ.get('W4_DATA_DIR',os.path.expanduser('~/workspace/18w-work'))
d=np.load(f'{BASE}/data/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
bs=np.load(f'{BASE}/bs_aligned_v2.npz',allow_pickle=True); ISST=bs['isST'].astype(bool)
assert list(bs['days'])==days and list(bs['syms'])==syms
T,N=C.shape; yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
S,E=didx['2021-01-04'],didx['2026-11-30']
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
print(f'PANEL775 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} window_entry={days[S]}..{days[E]}(excl_end_as761/769)')

# ---------- W4 (761 exact) ----------
valid=np.isfinite(C)&~(np.abs(R)>0.25); LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def w4_exit(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
w4_cand={}; w4_sig={}
for t in range(S+1,E):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                  &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    w4_cand[t]=len(cand)
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        if len(keep): w4_sig[t]=[int(i) for i in keep]
w4_ev=[]  # (entry, net, gross, sig_count, cand_count)
for en,idxs in sorted(w4_sig.items()):
    for i in idxs:
        x=w4_exit(en,i)
        if x and x>en:
            g=float(C[x,i]/O[en,i]-1); w4_ev.append((en,g-0.005,g,len(idxs),w4_cand[en]))
print(f'FUNNEL775_W4 cand_total={sum(w4_cand.values())} cand_days={sum(1 for v in w4_cand.values() if v>0)}/{len(w4_cand)} '
      f'signal_days={len(w4_sig)} signals={sum(len(v) for v in w4_sig.values())} events={len(w4_ev)}')

# ---------- Cold (769 exact) ----------
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(off60)<=0.2)&(pct(amt20)<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
def cold_events(gated):
    ev=[]; incompl=0; cand_days=0; buyable=0
    for e in range(S,E):
        if gated and not above[e]: continue
        cand=np.where(mask[e-1])[0]
        if len(cand): cand_days+=1
        idx=np.where(mask[e-1]&traded[e]&~luS[e]&elig[e])[0]; buyable+=len(idx)
        for i in idx:
            x=e+10
            while x<T and not (traded[x,i] and not dnS[x,i]): x+=1
            if x>=T: incompl+=1; continue
            g=float(P[x,i]/P[e,i]-1); ev.append((e,g-0.005,g,len(cand),len(cand)))
    return ev,cand_days,buyable,incompl
cold_ev,cd_days,cd_buy,cd_inc=cold_events(True)
cold_ev_all,_,_,_=cold_events(False)
print(f'FUNNEL775_COLD mask_stockdays_allpanel={int(mask.sum())} gated_cand_days={cd_days} gated_buyable={cd_buy} '
      f'events={len(cold_ev)} incomplete_exit={cd_inc} ungated_events={len(cold_ev_all)}')

# ---------- stats helpers ----------
def weekly(ev):
    wk={}
    for en,net,*_ in ev:
        k=dt.date.fromisoformat(days[en]).isocalendar()[:2]; wk.setdefault(k,[]).append(net)
    wm=np.array([np.mean(v) for v in wk.values()])
    t=wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))) if len(wm)>1 and wm.std(ddof=1)>0 else np.nan
    return len(wm),wm.mean() if len(wm) else np.nan,t,wk
def bucket_line(tag,label,ev):
    if not ev:
        print(f'{tag} {label} days=0 events=0'); return
    net=np.array([r[1] for r in ev]); gross=np.array([r[2] for r in ev])
    nw,wmean,wt,_=weekly(ev)
    seg={}
    for nm,cond in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
        v=[r[1] for r in ev if cond(yrs[r[0]])]; seg[nm]=(np.mean(v) if v else np.nan,len(v))
    print(f'{tag} {label} days={len(set(r[0] for r in ev))} events={len(ev)} net_mean={net.mean():.4f} net_median={np.median(net):.4f} '
          f'win_net={np.mean(net>0):.4f} gross_mean={gross.mean():.4f} weekly_n={nw} weekly_mean={wmean:.4f} weekly_t={wt:.2f} '
          f'seg21-23_mean={seg["21-23"][0]:.4f}(n={seg["21-23"][1]}) seg24-26_mean={seg["24-26"][0]:.4f}(n={seg["24-26"][1]})')
def corr_line(tag,ev,count_idx):
    cnt=np.array([r[count_idx] for r in ev],float); net=np.array([r[1] for r in ev])
    pr=stats.pearsonr(cnt,net); sr=stats.spearmanr(cnt,net)
    byday={}
    for r in ev: byday.setdefault(r[0],[]).append(r)
    dc=np.array([v[0][count_idx] for v in byday.values()],float)
    dm=np.array([np.mean([r[1] for r in v]) for v in byday.values()])
    dpr=stats.pearsonr(dc,dm); dsr=stats.spearmanr(dc,dm)
    print(f'CORR775 {tag} event_pearson={pr[0]:.4f}(p={pr[1]:.4f}) event_spearman={sr[0]:.4f}(p={sr[1]:.4f}) '
          f'day_pearson={dpr[0]:.4f}(p={dpr[1]:.4f},days={len(dc)}) day_spearman={dsr[0]:.4f}(p={dsr[1]:.4f})')
def terciles(ev,count_idx):
    dc=sorted(set((r[0],r[count_idx]) for r in ev)); vals=np.array([c for _,c in dc],float)
    q1,q2=np.quantile(vals,[1/3,2/3]); return q1,q2,vals
def dist_line(tag,vals):
    print(f'DIST775 {tag} n_days={len(vals)} mean={np.mean(vals):.4f} median={np.median(vals):.4f} '
          f'p25={np.quantile(vals,.25):.4f} p75={np.quantile(vals,.75):.4f} p90={np.quantile(vals,.90):.4f} max={np.max(vals):.0f} '
          f'zero_days={int(np.sum(vals==0))}')
def hilo(tag,lo_ev,hi_ev):
    if not lo_ev or not hi_ev: return
    dmean=np.mean([r[1] for r in hi_ev])-np.mean([r[1] for r in lo_ev])
    _,_,_,wlo=weekly(lo_ev); _,_,_,whi=weekly(hi_ev)
    common=sorted(set(wlo)&set(whi))
    diff=np.array([np.mean(whi[k])-np.mean(wlo[k]) for k in common])
    t=diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))) if len(diff)>1 and diff.std(ddof=1)>0 else np.nan
    print(f'HILO775 {tag} hi_minus_lo_event_mean={dmean:.4f} weekly_paired_n={len(common)} weekly_paired_mean_diff={diff.mean() if len(diff) else np.nan:.4f} weekly_paired_t={t:.2f}')

# W4 by signal count 1/2/3+
bucket_line('ALL775_W4','all',w4_ev)
dist_line('w4_cand_alldays',np.array(list(w4_cand.values()),float))
dist_line('w4_cand_signal_days',np.array([w4_cand[t] for t in w4_sig],float))
dist_line('w4_sigcount_signal_days',np.array([len(v) for v in w4_sig.values()],float))
w4_by_sig={}
for lab,cond in (('sig=1',lambda c:c==1),('sig=2',lambda c:c==2),('sig>=3',lambda c:c>=3)):
    w4_by_sig[lab]=[r for r in w4_ev if cond(r[3])]; bucket_line('BUCKET775_W4_SIG',lab,w4_by_sig[lab])
corr_line('w4_sigcount',w4_ev,3); hilo('w4_sig>=3_minus_sig=1',w4_by_sig['sig=1'],w4_by_sig['sig>=3'])
# W4 by candidate count tercile (signal days)
q1,q2,_=terciles(w4_ev,4); print(f'TERCILE775 w4_cand thresholds q1={q1:.4f} q2={q2:.4f} (signal-day cand count)')
w4_by_cand={}
for lab,cond in ((f'cand<={q1:.1f}',lambda c:c<=q1),(f'{q1:.1f}<cand<={q2:.1f}',lambda c:q1<c<=q2),(f'cand>{q2:.1f}',lambda c:c>q2)):
    w4_by_cand[lab]=[r for r in w4_ev if cond(r[4])]; bucket_line('BUCKET775_W4_CAND',lab,w4_by_cand[lab])
corr_line('w4_candcount',w4_ev,4)
hilo('w4_cand_hi_minus_lo',list(w4_by_cand.values())[0],list(w4_by_cand.values())[2])
# Cold by candidate count tercile (gated main + ungated sensitivity)
bucket_line('ALL775_COLD_GATED','all',cold_ev)
q1c,q2c,cvals=terciles(cold_ev,3); dist_line('cold_cand_gated_event_days',cvals)
print(f'TERCILE775 cold_cand thresholds q1={q1c:.4f} q2={q2c:.4f} (gated event-day mask count, signal day)')
cold_by={}
for lab,cond in ((f'cand<={q1c:.1f}',lambda c:c<=q1c),(f'{q1c:.1f}<cand<={q2c:.1f}',lambda c:q1c<c<=q2c),(f'cand>{q2c:.1f}',lambda c:c>q2c)):
    cold_by[lab]=[r for r in cold_ev if cond(r[3])]; bucket_line('BUCKET775_COLD_GATED',lab,cold_by[lab])
corr_line('cold_candcount_gated',cold_ev,3)
hilo('cold_cand_hi_minus_lo_gated',list(cold_by.values())[0],list(cold_by.values())[2])
bucket_line('ALL775_COLD_UNGATED','all',cold_ev_all)
for lab,cond in ((f'cand<={q1c:.1f}',lambda c:c<=q1c),(f'{q1c:.1f}<cand<={q2c:.1f}',lambda c:q1c<c<=q2c),(f'cand>{q2c:.1f}',lambda c:c>q2c)):
    bucket_line('BUCKET775_COLD_UNGATED_SENS',lab,[r for r in cold_ev_all if cond(r[3])])
corr_line('cold_candcount_ungated',cold_ev_all,3)
print('TRIALS775 bucketings=3 main (w4_sig 3 cells + w4_cand tercile 3 + cold_gated tercile 3 =9 cells) '
      '+ ungated sensitivity 3 cells + corr 4 series x(event/day x pearson/spearman) + hilo 3; '
      'no parameter search, no filter selected, tercile thresholds post-hoc descriptive')
print('NOTE775 paper only; event layer (no single-stock/slot mutual exclusion, no lot sizing); '
      'cold 10d holds overlap so weekly t / corr p overstated; crowding count known at entry '
      '(W4 signal count known at open auction, cold cand count known signal-day close)')
print('DONE775')
