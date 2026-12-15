#!/usr/bin/env python3
"""4101 冷门池 x 低换手分位交叉: 主板/非ST/>=3元, 持1/3/5日. formal_pass=0(交叉扫描事后).

事前写死(看结果前定, 不扫阈值/不选优):
- 62冻结冷门池(4095 verbatim): elig=主板前缀600/601/603/605/000/001/002/003 & traded &
  nhist>=120 & Cf>=3 & PIT isST<0.5 & 近61日无|单日|>25% & r20/off60有限 & amt20>0;
  mask=elig & pct(r20)>0.6 & pct(amt20)<=0.2 & pct(off60)<=0.2 (pct仅elig内横截面).
  爆发日(候选>20)不进槽; 信号t-1, 入场t收盘, 入场收盘封涨停luS不买, 跌停/停牌顺延, 8槽等权空槽现金.
- 换手: daily_bs.parquet turn列对齐面板; turn20=信号日(含)近20日turn均值(缺失按0计入分母20?
  否: 用nanmean口径需20日窗内>=10个有限值, 否则该候选无分位剔除并计数);
  pct_turn20=信号日elig内横截面分位; 五档写死 Q1<=0.2 / Q2 0.2-0.4 / Q3 0.4-0.6 / Q4 0.6-0.8 / Q5>0.8.
  注: 冷门池已含amt20低分位, turn与amt相关, Q4/Q5格可能很薄, 漏斗如实打印.
- 持仓 Hd in {1,3,5}, 往返成本0.5%主列(另0.25%/1%引擎终值描述), T+1(入场t收盘, 最早t+1离场).
- 格数: 5档x3持仓=15格全报 + 冷门池整体x3作参照(不计入选优); 试验格数=15(+3参照).
- 五线(4071): L1终值中位>1.44 L2两段(2021-23/2024-26)均>1 L3 p10>1
  L4相对同期随机(同入场日同数量elig非候选抽,30种子)增量>0.2 L5 seed0交易bootstrap p10>1.
  任一格5/5须续跑代码末位奇/偶分半每半五线; 两半全过也不升级, 只标注待预注册. formal_pass恒=0.
机制先行: 低换手可能续涨=筹码锁定/抛压小, 冷门池的20日相对强势(r20>0.6分位)在低换手下
  更像吸筹未派发, 小买盘即可推升; 反面=低换手只是无人关注/流动性差, 强势是薄量噪声,
  入场后无增量资金接力, 且滑点/冲击在低换手票上更大(0.5%成本可能低估), 续涨预期弱.
  高换手格作对照: 若收益随换手单调升, 则"低换手续涨"机制被否, 冷门池边际来自量能而非锁定.
"""
import sys, os, time, pathlib, csv, datetime
from collections import defaultdict
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pandas as pd
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
# ---- turn 对齐 ----
df=pd.read_parquet(W/"18w-work/data/daily_bs.parquet",columns=['date','code','turn'])
df['sym']=df['code'].str.replace('.','',regex=False)
di={x:i for i,x in enumerate(days)}; si={x:i for i,x in enumerate(syms)}
df=df[df['date'].isin(di)&df['sym'].isin(si)]
TURN=np.full((T,N),np.nan)
TURN[df['date'].map(di).values, df['sym'].map(si).values]=df['turn'].values.astype(float)
print(f"TURN aligned rows={len(df)} finite_cells={int(np.isfinite(TURN).sum())}/{T*N}")
# ---- 62冻结信号层 (4095 verbatim) ----
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t]&np.isfinite(x[t]))[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
# turn20: 20日窗 nanmean, 有限值>=10
tf=np.where(np.isfinite(TURN),TURN,0.0); tc=np.isfinite(TURN).astype(float)
turn20=np.full_like(C,np.nan)
s_tf=rsum(tf,20); s_tc=rsum(tc,20)
ok=s_tc>=10; turn20[ok]=s_tf[ok]/s_tc[ok]
p_turn=pct(turn20)
P=np.cumprod(1+Rc,axis=0)
s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1}")
# ---- 候选与分档漏斗 ----
# entry t in (s,e], signal t-1; nonburst; elig[t]&traded[t]&~luS[t]; bin by p_turn[t-1]
def bin_of(p):
    if not np.isfinite(p): return -1
    return min(int(p/0.2),4)  # Q1 p<=0.2 approx (p in (0,1]); boundary measure-zero
cand_by_bin={b:defaultdict(list) for b in range(5)}
cand_all=defaultdict(list); funnel=defaultdict(int)
for t in range(s+1,e+1):
    sig=t-1; ii=np.where(mask[sig])[0]
    funnel['cand_signal']+=len(ii)
    if len(ii)>20: funnel['burst_cand']+=len(ii); continue
    for i in ii:
        funnel['nonburst_cand']+=1
        if not (traded[t,i] and elig[t,i]): funnel['entry_inelig']+=1; continue
        if luS[t,i]: funnel['entry_luS']+=1; continue
        cand_all[t].append(int(i)); funnel['entry_ok']+=1
        b=bin_of(p_turn[sig,i])
        if b<0: funnel['no_turn_pct']+=1; continue
        cand_by_bin[b][t].append(int(i)); funnel[f'Q{b+1}']+=1
print("FUNNEL "+" ".join(f"{k}={v}" for k,v in sorted(funnel.items())))
for b in range(5):
    ps=[p_turn[t-1,i] for t,cl in cand_by_bin[b].items() for i in cl]
    ts=[turn20[t-1,i] for t,cl in cand_by_bin[b].items() for i in cl]
    if ps: print(f"BIN Q{b+1} n={len(ps)} entry_days={len(cand_by_bin[b])} p_turn_med={np.median(ps):.4f} turn20_med={np.median(ts):.4f}")
# ---- 引擎 (4071/4095 verbatim, Hd参数化) ----
def run(seed,cost,s_,e_,cands,Hd):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e_-s_+1); trades=[]
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
                r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append((ent[j],t,int(i),r))
        if t<e_ and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
        eq[t-s_]=v.sum()
    return eq,trades
def stats(cost,s_,e_,cands,Hd,seeds=range(30)):
    terms=[];dds=[];ntr=[];curves=[]
    for sd in seeds:
        eq,tr=run(sd,cost,s_,e_,cands,Hd); terms.append(eq[-1]);curves.append(eq);ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
                dd=float(np.median(dds)),ntr=float(np.median(ntr)),curve=np.median(curves,axis=0))
def rand_med(cands,Hd,univ=None):
    terms=[]
    for sd in range(30):
        rng=np.random.default_rng(1000+sd); rc={}
        for t,cl in cands.items():
            pool=np.where(elig[t]&traded[t]&~luS[t])[0] if univ is None else np.where(elig[t]&traded[t]&~luS[t]&univ)[0]
            pool=np.array([i for i in pool if i not in set(cl)])
            if len(pool): rc[t]=list(rng.choice(pool,min(len(cl),len(pool)),replace=False))
        eq,_=run(sd,0.005,s,e,rc,Hd); terms.append(eq[-1])
    return float(np.median(terms))
def boot_p10(trades,cost=0.005,nb=500):
    f=np.array([1+t[3]-cost for t in trades]); n=len(f)
    if n<16: return float('nan')
    rng=np.random.default_rng(7); per=n//8; out=[]
    for _ in range(nb):
        samp=rng.choice(f,size=per*8,replace=True).reshape(8,per); out.append(np.prod(samp,axis=1).mean())
    return float(np.percentile(out,10))
def seg_idx(a,b):
    return days.index(next(x for x in days if x>=a)), max(i for i,x in enumerate(days) if x<=b)
s1,e1=seg_idx('2021-01-04','2023-12-31'); s2,e2=seg_idx('2024-01-01','2026-11-30')
def seg_cands(cands,a,b): return {t:v for t,v in cands.items() if a<=t<=b}
def weekly_t(curve):
    wk=curve[4::5]; wr=np.diff(np.log(np.maximum(wk,1e-12)))
    return float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))), len(wr)
# elig等权对照 (前日elig等权日收益复利)
ew=np.ones(e-s+1)
for t in range(s+1,e+1):
    ii=np.where(elig[t-1])[0]
    ew[t-s]=ew[t-s-1]*(1+Rc[t,ii].mean()) if len(ii) else ew[t-s-1]  # elig空日(nhist<120初期)现金
print(f"ELIG first_nonempty={days[next(t for t in range(s,e+1) if elig[t].any())]} elig_med={int(np.median(elig[s:e+1].sum(1)))}")
print(f"CONTROL eligEW terminal={ew[-1]:.4f} weekly_t={weekly_t(ew)[0]:.3f} weeks={weekly_t(ew)[1]}")
def evaluate(label,cands,Hd,univ=None):
    st=stats(0.005,s,e,cands,Hd)
    g1=stats(0.005,s1,e1,seg_cands(cands,s1,e1),Hd)
    g2=stats(0.005,s2,e2,seg_cands(cands,s2,e2),Hd)
    rm=rand_med(cands,Hd,univ)
    _,tr0=run(0,0.005,s,e,cands,Hd); bt=boot_p10(tr0)
    wt,nwk=weekly_t(st['curve'])
    # 周差t vs eligEW (同周采样点)
    a=np.diff(np.log(np.maximum(st['curve'][4::5],1e-12))); b=np.diff(np.log(np.maximum(ew[4::5],1e-12)))
    m=min(len(a),len(b)); dif=a[:m]-b[:m]
    dt=float(dif.mean()/(dif.std(ddof=1)/np.sqrt(m))) if dif.std(ddof=1)>0 else float('nan')
    lines=[st['med']>1.44, g1['med']>1 and g2['med']>1, st['p10']>1, st['med']-rm>0.2, bt>1]
    c25=stats(0.0025,s,e,cands,Hd)['med']; c100=stats(0.01,s,e,cands,Hd)['med']
    print(f"CELL {label} H{Hd} cand={sum(len(v) for v in cands.values())} days={len(cands)} trades_med={st['ntr']:.0f} "
          f"med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd={st['dd']:.4f} seg1={g1['med']:.4f} seg2={g2['med']:.4f} "
          f"rand={rm:.4f} incr={st['med']-rm:+.4f} boot_p10={bt:.4f} weekly_t={wt:.3f} weeks={nwk} ew_diff_t={dt:.3f} "
          f"cost25={c25:.4f} cost50={st['med']:.4f} cost100={c100:.4f} FIVE={sum(lines)}/5 lines={''.join('1' if x else '0' for x in lines)}")
    return dict(st=st,g1=g1,g2=g2,rm=rm,bt=bt,lines=lines,wt=wt,dt=dt,c25=c25,c100=c100)
rows=[]
def event_stats(label,cands,Hd):
    rec=[]
    for t,cl in cands.items():
        if t+Hd>e: continue
        for i in cl: rec.append((t,P[t+Hd,i]/P[t,i]-1-0.005))
    r=np.array([x[1] for x in rec]); yrs={}
    for y in range(2021,2027):
        ry=np.array([x[1] for x in rec if int(days[x[0]][:4])==y])
        yrs[y]=(len(ry),float(ry.mean()) if len(ry) else float('nan'))
    h1=np.array([x[1] for x in rec if int(days[x[0]][:4])<=2023]); h2=np.array([x[1] for x in rec if int(days[x[0]][:4])>=2024])
    print(f"EVENT {label} H{Hd} n={len(r)} mean_net={r.mean():.5f} med_net={np.median(r):.5f} win={(r>0).mean():.4f} "
          f"hit50={(r>=0.5).mean():.4f} half1_mean={h1.mean():.5f}(n={len(h1)}) half2_mean={h2.mean():.5f}(n={len(h2)}) "
          +" ".join(f"y{y}={yrs[y][1]:+.5f}(n={yrs[y][0]})" for y in range(2021,2027)))
    return r,yrs
results={}
for Hd in (1,3,5):
    res=evaluate("ALLCOLD",cand_all,Hd); event_stats("ALLCOLD",cand_all,Hd); results[("ALL",Hd)]=res
    for b in range(5):
        res=evaluate(f"Q{b+1}",cand_by_bin[b],Hd); r,yrs=event_stats(f"Q{b+1}",cand_by_bin[b],Hd)
        results[(f"Q{b+1}",Hd)]=res
        rows.append(dict(bin=f"Q{b+1}",hold=Hd,cand=sum(len(v) for v in cand_by_bin[b].values()),
            trades_med=res['st']['ntr'],med=res['st']['med'],p10=res['st']['p10'],p90=res['st']['p90'],dd=res['st']['dd'],
            seg1=res['g1']['med'],seg2=res['g2']['med'],rand=res['rm'],incr=res['st']['med']-res['rm'],boot=res['bt'],
            weekly_t=res['wt'],ew_diff_t=res['dt'],cost25=res['c25'],cost100=res['c100'],
            five=sum(res['lines']),event_n=len(r),event_mean=float(r.mean()),event_med=float(np.median(r))))
# ---- 五线全过格续奇偶分半 ----
parity=np.array([int(syms[i][-1])%2 for i in range(N)])
any5=False
for (lab,Hd),res in results.items():
    if lab=="ALL": continue
    if sum(res['lines'])==5:
        any5=True; b=int(lab[1])-1
        print(f"SPLIT_REQUIRED {lab} H{Hd} five=5/5 -> odd/even")
        for pname,pv in (("ODD",1),("EVEN",0)):
            univ=parity==pv
            sub={t:[i for i in cl if univ[i]] for t,cl in cand_by_bin[b].items()}
            sub={t:v for t,v in sub.items() if v}
            r2=evaluate(f"{lab}_{pname}",sub,Hd,univ=univ)
            print(f"SPLIT {lab} H{Hd} {pname} five={sum(r2['lines'])}/5 (两半全过也不升级, 待预注册)")
if not any5: print("SPLIT none: no cell 5/5, odd/even not triggered")
with open(pathlib.Path(__file__).parent/"cells.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("CSV cells.csv written rows=15")
print("TRIALS cells=15 (5 turn-quintile x 3 holds) + 3 ALLCOLD reference, all reported, no selection")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
