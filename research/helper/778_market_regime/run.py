#!/usr/bin/env python3
"""778 大盘状态(MA60上/下)分层的各主线表现. 只描述,不立新过滤,零新参搜索.
大盘=主板等权净值(769口径: 每日主板&traded&~bad(|R|>25%)股票Rc均值连乘,
Rc为前收填充收益,坏收益置0); MA60=净值60日均线(含信号日).
信号日判定(PIT): W4信号日=涨停日t-1收盘,次日开盘买; 冷门信号日s收盘,
次日收盘买(lag1). regime = lvl[信号日] > MA60[信号日].
W4冻结(761/44): t-1涨停,t-2无涨停,主板,PIT非ST,价>=3,rp60<=0.5,
t开盘∈[0.96,0.97]*前收,开盘买,次日收盘卖(停牌/跌停顺延); 单票1万100股整手.
冷门冻结(769/62): elig&mask(pct r20>0.6,off60<=0.2,amt20<=0.2),入场跳封涨停/停牌,
持有10日; 门=等权净值>MA20(P1信号日/62入场日两口径). 8槽30seeds.
事件净收益=毛收益-0.5%往返成本. 按周t: 入场ISO周内事件净收益均值序列的t.
终值贡献: 组合每笔增量(eq增量,W4 f*(r-cost)*eq前;冷门槽位资本增量)按regime
汇总,30seeds取中位,增量和=终值-1(恒等式校验打印). 事件连乘仅作参照(冷门重叠).
"""
import os, json, datetime as dt, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
W = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d = np.load(f'{W}/data/cache_full5_v2.npz', allow_pickle=True)
O,C,H,L,V = [d[k].astype(float) for k in 'OCHLV']
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
bs=np.load(f'{W}/bs_aligned_v2.npz',allow_pickle=True); ISST=bs['isST'].astype(bool)
assert list(bs['days'])==days and list(bs['syms'])==syms
T,N=C.shape; didx={x:i for i,x in enumerate(days)}
print(f'PANEL778 {T}x{N} {days[0]}..{days[-1]}')
main=np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
# ---- market EW level, MA20 gate, MA60 regime ----
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret)
ma20=pd.Series(lvl).rolling(20).mean().values; gate=lvl>ma20
ma60=pd.Series(lvl).rolling(60).mean().values; above60=lvl>ma60
S,E=didx['2021-01-04'],didx['2026-11-30']
yrs=np.array([int(x[:4]) for x in days])
print(f'MKT778 EWlvl_end={lvl[E]:.4f} window={days[S]}..{days[E]} days={E-S+1} '
      f'MA60above_days={int(above60[S:E+1].sum())} share={above60[S:E+1].mean():.4f} '
      f'MA20gate_days={int(gate[S:E+1].sum())} share={gate[S:E+1].mean():.4f}')
for y in range(2021,2027):
    idx=np.where((yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E))[0]
    print(f'MKTYR778 {y} days={len(idx)} MA60above_share={above60[idx].mean():.4f} gate_share={gate[idx].mean():.4f} EWret={lvl[idx[-1]]/lvl[idx[0]-1]-1:.4f}')
# gate vs MA60 contingency (trading days in window)
for lab,sel in [('MA60above',above60[S:E+1]),('MA60below',~above60[S:E+1])]:
    g=gate[S:E+1]
    print(f'GATE778 days {lab} n={int(sel.sum())} gate_open={int((sel&g).sum())} P(gate|{lab})={np.mean(g[sel]):.4f}')
print(f'GATE778 phi_corr={np.corrcoef(above60[S:E+1].astype(float),gate[S:E+1].astype(float))[0,1]:.4f}')

def strat(ev,label):
    """ev: list of (entry_idx, signal_idx, gross_r). Print above/below/all."""
    print(f'-- {label} --')
    wk_by={}
    for name,cond in [('MA60above',lambda s: above60[s]),('MA60below',lambda s: not above60[s]),('ALL',lambda s: True)]:
        sub=[(en,r-0.005) for en,s,r in ev if cond(s)]
        if not sub: print(f'STRAT778 {label} {name} n=0'); continue
        net=np.array([r for _,r in sub]); wk={}
        for en,r in sub:
            k=dt.date.fromisoformat(days[en]).isocalendar()[:2]; wk.setdefault(k,[]).append(r)
        wm=np.array([np.mean(v) for v in wk.values()])
        tstat=wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))) if len(wm)>1 else np.nan
        wk_by[name]={k:np.mean(v) for k,v in wk.items()}
        print(f'STRAT778 {label} {name} n={len(net)} share={len(net)/len(ev):.4f} net_mean={net.mean():.4f} '
              f'net_median={np.median(net):.4f} win_net={np.mean(net>0):.4f} weeks={len(wm)} weekly_mean={wm.mean():.4f} weekly_t={tstat:.2f} '
              f"event_compound_net={np.prod(1+net):.4f}" if len(net)<=500 else 'event_compound_net=NA_overlap')
        for seg,condy in [('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)]:
            sn=np.array([r for en,r in sub if condy(yrs[en])])
            if len(sn): print(f'SEG778 {label} {name} {seg} n={len(sn)} net_mean={sn.mean():.4f} win_net={np.mean(sn>0):.4f}')
    common=sorted(set(wk_by.get('MA60above',{}))&set(wk_by.get('MA60below',{})))
    if len(common)>2:
        diff=np.array([wk_by['MA60above'][k]-wk_by['MA60below'][k] for k in common])
        print(f'DIFF778 {label} above-below common_weeks={len(common)} weekly_diff_mean={diff.mean():.4f} paired_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f}')

# ================= W4 =================
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60); CAP=10000.0
def exit_day(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
sig={}; pool={}
for t in range(S+1,E):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                  &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand):
        op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        if len(keep): sig[t]=[int(i) for i in keep]
    pool[t]=[int(i) for i in np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]]
print(f'FUNNEL778 W4 signal_days={len(sig)} signals={sum(len(v) for v in sig.values())}')
w4ev=[]
for en,idxs in sig.items():
    for i in idxs:
        x=exit_day(en,i)
        if x and x>en: w4ev.append((en,en-1,float(C[x,i]/O[en,i]-1)))
strat(w4ev,'W4_event')
# W4 gate relation (no gate in rule; descriptive)
for lab,cond in [('MA60above',lambda s:above60[s]),('MA60below',lambda s:not above60[s])]:
    sub=[(en,s) for en,s,r in w4ev if cond(s)]
    print(f'GATE778 W4 {lab} signals={len(sub)} gate_open_share={np.mean([gate[s] for _,s in sub]):.4f}')
def lot_frac(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(CAP//(p*100))*100; return sh*p/CAP if sh>0 else 0.0
def run_w4(sig_,cost=0.005,seed0=0,entry_days=None):
    out=[]
    for sd in range(30):
        rng=np.random.default_rng(seed0+sd); tl=[]; free=S
        for en in sorted(entry_days if entry_days is not None else sig_):
            if en<S or en>=E or en<free: continue
            idx=[i for i in sig_[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_day(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        eq=1.0; curve=[1.0]; inc={'above':0.0,'below':0.0}; cnt={'above':0,'below':0}; yrinc={}
        free2=S
        for en,x,i in tl:
            if en<free2: continue
            f=lot_frac(O[en,i])
            if f<=0: continue
            r=float(C[x,i]/O[en,i]-1); delta=eq*f*(r-cost); eq+=delta; curve.append(eq)
            k='above' if above60[en-1] else 'below'; inc[k]+=delta; cnt[k]+=1
            yrinc[int(yrs[en])]=yrinc.get(int(yrs[en]),0.0)+delta; free2=x+1
        out.append(dict(term=eq,curve=curve,inc=inc,cnt=cnt,yrinc=yrinc,n=sum(cnt.values())))
    return out
def summ_w4(runs):
    terms=np.array([r['term'] for r in runs])
    med=runs[int(np.argsort(terms)[15])]; curve=np.array(med['curve'])
    return terms,med,float(np.min(curve/np.maximum.accumulate(curve)-1))
for cost in (0.0025,0.005,0.01):
    runs=run_w4(sig,cost); terms,med,dd=summ_w4(runs)
    print(f'W4ANCHOR778 cost={cost:.3%} med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_medseed={dd:.4f} ntr_med={int(np.median([r["n"] for r in runs]))}')
runs=run_w4(sig,0.005); terms,med,dd=summ_w4(runs)
for k in ('above','below'):
    incs=np.array([r['inc'][k] for r in runs]); cnts=np.array([r['cnt'][k] for r in runs])
    print(f'CONTRIB778 W4 MA60{k} trades_med={np.median(cnts):.1f} incr_med={np.median(incs):.4f} incr_p10={np.percentile(incs,10):.4f} incr_p90={np.percentile(incs,90):.4f}')
print(f'CONTRIB778 W4 check medseed incr_sum={med["inc"]["above"]+med["inc"]["below"]:.4f} term-1={med["term"]-1:.4f} medseed_term={med["term"]:.4f}')
for seg,ys in [('21-23',range(2021,2024)),('24-26',range(2024,2027))]:
    vals=[1+sum(r['yrinc'].get(y,0.0) for y in ys) for r in runs]
    print(f'W4SEG778 {seg} incr_plus1_med={np.median(vals):.4f} (增量口径,非独立终值)')
print('W4YR778 incr_med_by_year '+json.dumps({y:round(float(np.median([r['yrinc'].get(y,0.0) for r in runs])),4) for y in range(2021,2027)}))
rc=run_w4(pool,0.005,seed0=1000,entry_days=list(sig)); rterms,_,_=summ_w4(rc)
print(f'W4CTRL778 random_samedays med={np.median(rterms):.4f} p10={np.percentile(rterms,10):.4f} diff_med={np.median(terms)-np.median(rterms):.4f} (30seeds非独立)')
for y in range(2022,2027):
    sub={en:v for en,v in sig.items() if yrs[en]==y}
    # yearly standalone: reuse engine but restrict entries; eq starts 1 (free=S ok, entries filtered)
    rr=run_w4(sub,0.005); tt,_,_=summ_w4(rr)
    print(f'W4ROLL778 {y} med={np.median(tt):.4f} ntr_med={int(np.median([r["n"] for r in rr]))}')

# ================= 冷门 =================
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
print(f'FUNNEL778 COLD cand_stockdays_all={int(mask.sum())} cand_days={int((mask.sum(1)>0).sum())}')
# cold events: signal s, entry e=s+1 in [S,E], buyable, exit e+10 deferred
coldev=[]; unresolved=0; cand_in_window=0
for s in range(S-1,E):
    e=s+1; idx=np.where(mask[s])[0]; cand_in_window+=len(idx)
    for i in idx:
        if not (traded[e,i] and not luS[e,i] and elig[e,i]): continue
        x=e+10
        while x<T and not (traded[x,i] and not dnS[x,i]): x+=1
        if x>=T: unresolved+=1; continue
        coldev.append((e,s,float(P[x,i]/P[e,i]-1)))
print(f'COLD778 cand_in_window={cand_in_window} buyable_events={len(coldev)} unresolved_exit={unresolved}')
strat(coldev,'COLD_event_allcand')
strat([(e,s,r) for e,s,r in coldev if gate[s]],'COLD_event_gate_sig_open')
strat([(e,s,r) for e,s,r in coldev if gate[e]],'COLD_event_gate_entry_open')
for lab,cond in [('MA60above',lambda s:above60[s]),('MA60below',lambda s:not above60[s])]:
    sub=[(e,s) for e,s,r in coldev if cond(s)]
    print(f'GATE778 COLD {lab} events={len(sub)} gate_sig_open_share={np.mean([gate[s] for _,s in sub]):.4f} gate_entry_open_share={np.mean([gate[e] for e,_ in sub]):.4f}')
# cold 8-slot engine (62 entry gate) with regime increments
def run_cold(mask_=None,gate_on='entry',start='2021-01-04',end='2026-11-30',nsim=30):
    mask_=mask if mask_ is None else mask_
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s0,e0):
        if gate_on=='entry' and not gate[t]: continue
        if gate_on=='signal' and not gate[t-1]: continue
        idx=np.where(mask_[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    costs=(0.0025,0.005,0.01); fin=np.zeros((nsim,3)); mdd=np.zeros((nsim,3)); curves=[]
    incs=[]; cnts=[]; yrincs=[]
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e0-s0+1,3)); inc={'above':0.0,'below':0.0}; cnt={'above':0,'below':0}; yrinc={}
        for t in range(s0,e0+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e0):
                    fac=P[t,i]/P[ent[j],i]-np.array(costs)
                    delta=cap[j,1]*(fac[1]-1); inc['above' if above60[ent[j]-1] else 'below']+=delta
                    cnt['above' if above60[ent[j]-1] else 'below']+=1
                    yrinc[int(yrs[ent[j]])]=yrinc.get(int(yrs[ent[j]]),0.0)+delta
                    cap[j]*=fac; hold[j]=-1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    cl=[i for i in cands[t] if i not in set(h for h in hold if h>=0)]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-s0]=v.sum(0)
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); curves.append(eq)
        incs.append(inc); cnts.append(cnt); yrincs.append(yrinc)
    return fin,mdd,np.array(curves),s0,e0,incs,cnts,yrincs
fin,mdd,cur,s0,e0,incs,cnts,yrincs=run_cold()
print(f'COLDANCHOR778 entry-gate med 0.25%={np.median(fin[:,0]):.4f} 0.5%={np.median(fin[:,1]):.4f} 1%={np.median(fin[:,2]):.4f} '
      f'p10_0.5={np.percentile(fin[:,1],10):.4f} p90_0.5={np.percentile(fin[:,1],90):.4f} mdd_med={np.median(mdd[:,1]):.4f}')
for k in ('above','below'):
    iv=np.array([x[k] for x in incs]); cv=np.array([x[k] for x in cnts])
    print(f'CONTRIB778 COLD MA60{k} trades_med={np.median(cv):.1f} incr_med={np.median(iv):.4f} incr_p10={np.percentile(iv,10):.4f} incr_p90={np.percentile(iv,90):.4f}')
medk=int(np.argsort(fin[:,1])[15])
print(f'CONTRIB778 COLD check medseed incr_sum={incs[medk]["above"]+incs[medk]["below"]:.4f} term-1={fin[medk,1]-1:.4f} medseed_term={fin[medk,1]:.4f} (期末未平仓估值差见注)')
for seg,kw in [('2021-23',dict(end='2023-12-29')),('2024-26',dict(start='2024-01-02'))]:
    f_,m_,_,_,_,_,_,_=run_cold(**kw); print(f'COLDSEG778 {seg} med0.5={np.median(f_[:,1]):.4f}')
dts=np.array(days[s0:e0+1]); medcurve=np.median(cur[:,:,1],axis=0)
print('COLDYR778 medcurve_ret '+json.dumps({y:round(float(medcurve[np.where([x[:4]==str(y) for x in dts])[0][-1]]/(medcurve[max(np.where([x[:4]==str(y) for x in dts])[0][0]-1,0)] if y>2021 else 1.0)-1),4) for y in range(2021,2027)}))
lr=np.diff(np.log(medcurve)); br=mret[s0+1:e0+1]; wk={}
for i,dd in enumerate(dts[1:]):
    kk=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(kk,[0.,0.]); wk[kk][0]+=lr[i]; wk[kk][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
tt,pp=stats.ttest_rel(a,b)
print(f'COLDWEEKLY778 vsEW n={len(a)} mean_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f} EW_term_window={np.exp(b.sum()):.4f}')
fr,mr,_,_,_,_,_,_=run_cold(mask_=elig)
print(f'COLDCTRL778 random_gated_elig med0.5={np.median(fr[:,1]):.4f} diff_med={np.median(fin[:,1])-np.median(fr[:,1]):.4f} (30seeds非独立)')
roll=[]
for y in range(2022,2027):
    f_,_,_,_,_,_,_,_=run_cold(start=f'{y}-01-01',end=f'{y}-12-31'); roll.append(np.median(f_[:,1]))
    print(f'COLDROLL778 {y} med={roll[-1]:.4f}')
print(f'COLDROLL778 product2022-26={np.prod(roll):.4f} (伪OOS)')
print('TRIALS778 零新参: MA60为任务给定分层变量,未搜MA长度/阈值; W4/冷门规则冻结; 只描述不立过滤')
print('NOTE778 纸面only不下单; 冷门事件重叠非独立,按周t仍受重叠持有期影响; 退市最后崩跌完整性未核实')
print('DONE778')
