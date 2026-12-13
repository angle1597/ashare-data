#!/usr/bin/env python3
"""2004 涨停买不进约束审计.
A) W4候选(T-1首板涨停,rp60<=0.5): 次日开盘封死/一字比例; 追买变体含vs剔封死终值.
B) 通用涨停次日追买(主板非ST价>=3涨停日): 同上.
C) 冷门A(62冻结: mask+EW>MA20门, lag1收盘买, 8槽持10日): 入场日封死候选比例; 跳过vs假想含入终值.
封死近似(未核实盘口): 开盘涨停 O>=昨收*1.095; 一字近似再加 L>=昨收*1.09.
含封死臂按开盘/收盘价假想成交=不可成交上界, 仅量约束大小. 成本往返三档, 主报0.5%.
"""
import json
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

WORK='/home/hatch/workspace/18w-work'; DATA=WORK+'/data'
d=np.load(f'{DATA}/cache_full5_v2.npz',allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape
b=np.load(f'{WORK}/bs_aligned_v2.npz',allow_pickle=False)
ISST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; valid=np.isfinite(C)&~bad
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
LU=valid&(R>=0.095)
yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
s=didx['2021-01-04']; e=didx['2026-11-30']
print(f'universe T={T} N={N} {days[0]}..{days[-1]} eval {days[s]}..{days[e]}')

# 封死判定矩阵(当日相对昨收)
prevC=np.vstack([Cf[:1],Cf[:-1]])
open_ratio=O/prevC; low_ratio=L/prevC
open_lu=np.isfinite(O)&(open_ratio>=1.095)               # 开盘涨停(竞价封死近似)
yizi=open_lu&np.isfinite(L)&(low_ratio>=1.09)            # 一字近似(全天未打开)
open_lu_opened=open_lu&~yizi                             # 开盘涨停但盘中打开过

H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)

def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)):
        x+=1
    return x if x<T and np.isfinite(C[x,i]) else None

def lot_fraction(p,cap=10000.0):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(cap//(p*100))*100
    return sh*p/cap if sh>0 else 0.0

def run_single(sig,cost=0.005,seeds=range(30)):
    """W4口径两遍单票: 随机1只/日, 开盘买, 次日收盘卖(跌停顺延), 整手比例."""
    runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); tl=[]; free=s
        for en in sorted(sig):
            if en<free or en>=e: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken=[]; free2=s
        for en,x,i in tl:
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f),yr=int(yrs[en])))
            free2=x+1
        eq=1.0; curve=[1.0]
        for tr in taken:
            eq*=1+tr['f']*(tr['r']-cost); curve.append(eq)
        runs.append(dict(terminal=eq,trades=taken,curve=curve))
    return runs

def summ(name,runs,cost):
    terms=np.array([r['terminal'] for r in runs])
    med=runs[int(np.argsort(terms)[len(terms)//2])]
    seg={}
    for nm,m in (('21-23',lambda y:y<=2023),('24-26',lambda y:y>=2024)):
        vals=[float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [1.0])) for r in runs]
        seg[nm]=round(float(np.median(vals)),4)
    yr={}
    for y in range(2021,2027):
        vals=[float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr']==y] or [1.0])) for r in runs]
        yr[y]=round(float(np.median(vals)),4)
    curve=np.array(med['curve']); dd=float(np.min(curve/np.maximum.accumulate(curve)-1)) if len(curve)>1 else 0.0
    out=dict(arm=name,cost=cost,n_trades_med=int(np.median([len(r['trades']) for r in runs])),
             terminal_median=round(float(np.median(terms)),4),
             p10=round(float(np.percentile(terms,10)),4),p90=round(float(np.percentile(terms,90)),4),
             maxdd_median_seed=round(dd,4),segments=seg,yearly=yr)
    print(json.dumps(out,ensure_ascii=False)); return out

def rate_table(name,rows):
    """rows: list of (year, is_open_lu, is_yizi) 逐笔候选."""
    def agg(sel):
        n=len(sel)
        return dict(n=n,open_lu=int(sum(r[1] for r in sel)),
                    open_lu_rate=round(float(np.mean([r[1] for r in sel])),4) if n else None,
                    yizi=int(sum(r[2] for r in sel)),
                    yizi_rate=round(float(np.mean([r[2] for r in sel])),4) if n else None)
    out=dict(group=name,all=agg(rows),
             seg21_23=agg([r for r in rows if r[0]<=2023]),
             seg24_26=agg([r for r in rows if r[0]>=2024]),
             yearly={y:agg([r for r in rows if r[0]==y]) for y in range(2021,2027)})
    print(json.dumps(out,ensure_ascii=False)); return out

# ---------- A) W4候选 ----------
w4_cand={}; rowsA=[]
for t in range(s+1,e):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                  &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand): w4_cand[t]=[int(i) for i in cand]
    for i in cand:
        if np.isfinite(O[t,i]):
            rowsA.append((int(yrs[t]),bool(open_lu[t,i]),bool(yizi[t,i])))
print('A W4候选(次日开盘可观测):'); rate_table('A_W4_candidates',rowsA)
band={t:[i for i in v if 0.96<=open_ratio[t,i]<=0.97] for t,v in w4_cand.items()}
band={t:v for t,v in band.items() if v}
chase_all={t:[i for i in v if np.isfinite(O[t,i])] for t,v in w4_cand.items()}
chase_excl_openlu={t:[i for i in v if np.isfinite(O[t,i]) and not open_lu[t,i]] for t,v in w4_cand.items()}
chase_excl_yizi={t:[i for i in v if np.isfinite(O[t,i]) and not yizi[t,i]] for t,v in w4_cand.items()}
for nm,sig in (('A1_W4_band_actual',band),('A2_W4_chase_incl_sealed_INFEASIBLE',chase_all),
               ('A3_W4_chase_excl_openLU',chase_excl_openlu),('A4_W4_chase_excl_yizi_only',chase_excl_yizi)):
    sig={t:v for t,v in sig.items() if v}
    print(nm,'signal_days',len(sig),'signals',sum(len(v) for v in sig.values()))
    for cost in (0.0025,0.005,0.01):
        summ(nm,run_single(sig,cost=cost),cost)
# 封死子集事件层收益(假想开盘买次日收盘卖,毛)
for nm,cond in (('A_sealed_openLU_subset',open_lu),('A_yizi_subset',yizi),('A_openLU_opened_subset',open_lu_opened)):
    ev=[]
    for t,v in w4_cand.items():
        for i in v:
            if cond[t,i]:
                x=exit_defer(t,i,t+1)
                if x and x>t: ev.append(float(C[x,i]/O[t,i]-1))
    ev=np.array(ev)
    print(json.dumps(dict(subset=nm,n=len(ev),
        mean_gross=round(float(np.mean(ev)),4) if len(ev) else None,
        median_gross=round(float(np.median(ev)),4) if len(ev) else None),ensure_ascii=False))

# ---------- B) 通用涨停次日追买 ----------
lu_cand={}; rowsB=[]
for t in range(s+1,e):
    cand=np.where(LU[t-1]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]
    if len(cand): lu_cand[t]=[int(i) for i in cand]
    for i in cand:
        if np.isfinite(O[t,i]):
            rowsB.append((int(yrs[t]),bool(open_lu[t,i]),bool(yizi[t,i])))
print('B 通用涨停次日候选:'); rate_table('B_all_LU_nextday',rowsB)
for nm,sig in (('B1_LU_chase_incl_sealed_INFEASIBLE',{t:[i for i in v if np.isfinite(O[t,i])] for t,v in lu_cand.items()}),
               ('B2_LU_chase_excl_openLU',{t:[i for i in v if np.isfinite(O[t,i]) and not open_lu[t,i]] for t,v in lu_cand.items()})):
    sig={t:v for t,v in sig.items() if v}
    print(nm,'signal_days',len(sig),'signals',sum(len(v) for v in sig.values()))
    for cost in (0.0025,0.005,0.01):
        summ(nm,run_single(sig,cost=cost),cost)

# ---------- C) 冷门A ----------
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
Hf=np.where(np.isfinite(H),H,Cf)
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&~ISST&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
# EW门: 主板等权水平>MA20(信号日)
Rc=np.where(bad,0.0,R)
ew_ret=np.array([np.mean(Rc[t,main&valid[t]&~ISST[t]]) if (main&valid[t]&~ISST[t]).sum()>300 else 0.0 for t in range(T)])
ew_level=np.cumprod(1+ew_ret); ew_ma20=np.full(T,np.nan)
for t in range(19,T): ew_ma20[t]=np.mean(ew_level[t-19:t+1])
gate=ew_level>ew_ma20
print('C gate open days in eval:',int(gate[s:e].sum()),'/',e-s)
# 入场日封死: 收盘封死近似 R>=0.095 且 C>=H*0.999(62原 luS 口径) + 一字近似
luS=traded&(R>=0.095)&(Cf>=Hf*0.999)
rowsC=[]; candC={}
for t in range(s,e):
    if not gate[t-1]: continue
    idx=np.where(mask[t-1]&traded[t]&elig[t])[0]
    if len(idx): candC[t]=[int(i) for i in idx]
    for i in idx:
        rowsC.append((int(yrs[t]),bool(luS[t,i]),bool(yizi[t,i])))
print('C 冷门A入场候选(门开日):'); rate_table('C_coldA_entry_candidates_closeSealed',rowsC)
P=np.cumprod(1+Rc,axis=0)
dnS=traded&(R<=-0.095)&(Cf<=np.where(np.isfinite(L),L,Cf)*1.001)
def run_cold(skip_sealed,cost=0.005,seeds=range(30)):
    K,Hd=8,10; finals=[]; ntr=[]; curves=[]
    for sd in seeds:
        rng=np.random.default_rng(sd)
        cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; eq=np.zeros(e-s+1); n=0
        for t in range(s,e+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                    cap[j]*=(1+(P[t,i]/P[ent[j],i]-1)-cost); hold[j]=-1; n+=1
            if t<e and t in candC:
                free=[j for j in range(K) if hold[j]<0]
                held=set(h for h in hold if h>=0)
                cl=[i for i in candC[t] if i not in held and not (skip_sealed and luS[t,i])]
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-s]=v.sum()
        finals.append(eq[-1]); ntr.append(n); curves.append(eq)
    finals=np.array(finals); med=curves[int(np.argsort(finals)[len(finals)//2])]
    dd=float(np.min(med/np.maximum.accumulate(med)-1))
    # 两段/逐年: 中位种子净值切分
    def segval(t0,t1): return round(float(med[t1-s]/med[t0-s]),4)
    seg={'21-23':segval(s,didx['2023-12-29']),'24-26':segval(didx['2023-12-29'],e)}
    yr={}
    bounds=[s]+[didx[f'{y}-12-31'] if f'{y}-12-31' in didx else max(i for i in range(T) if yrs[i]==y) for y in range(2021,2026)]+[e]
    for k,y in enumerate(range(2021,2027)): yr[y]=segval(bounds[k],bounds[k+1])
    return dict(terminal_median=round(float(np.median(finals)),4),
                p10=round(float(np.percentile(finals,10)),4),p90=round(float(np.percentile(finals,90)),4),
                maxdd_median_seed=round(dd,4),n_trades_med=int(np.median(ntr)),segments_median_seed=seg,yearly_median_seed=yr)
for nm,skip in (('C1_coldA_skip_sealed_actual',True),('C2_coldA_incl_sealed_INFEASIBLE',False)):
    for cost in (0.0025,0.005,0.01):
        print(json.dumps(dict(arm=nm,cost=cost,**run_cold(skip,cost)),ensure_ascii=False))

# ---------- 对照: 主板等权 + W4带内事件周t ----------
ew_term=float(ew_level[e]/ew_level[s-1]) if s>0 else float(ew_level[e])
print(json.dumps(dict(benchmark_main_EW_gross_terminal=round(ew_term,4),
    seg21_23=round(float(ew_level[didx['2023-12-29']]/ew_level[s-1]),4),
    seg24_26=round(float(ew_level[e]/ew_level[didx['2023-12-29']]),4)),ensure_ascii=False))
from collections import defaultdict
wk=defaultdict(list)
for t,v in band.items():
    iso=days[t][:4]+'-'+str(int(days[t][5:7])*5+int(days[t][8:10])//7)  # 近似周桶(年-月周)
    for i in v:
        x=exit_defer(t,i,t+1)
        if x and x>t: wk[iso].append(float(C[x,i]/O[t,i]-1)-0.005)
wm=np.array([np.mean(v) for v in wk.values() if v])
print(json.dumps(dict(W4_band_event_weeks=len(wm),weekly_t_net05=round(float(np.mean(wm)/(np.std(wm,ddof=1)/np.sqrt(len(wm)))),3),
    note='周桶为年月近似,未核实ISO周'),ensure_ascii=False))
print('DONE')
