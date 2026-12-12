"""547 冷门2018-20失败归因: 逐年 门开天数/候选数/事件净均值 拆解538的0.8831.
复用538冻结规则零新参数: elig/mask/gate/entry/hold10/8槽/种子0..29/成本0.5%主列.
新增诊断(非选参): 逐年2018-2026同指标; 事件层全候选毛/净均值(门开 vs 门关反事实,
冷门 vs elig总体); 占槽/候选枯竭指标; 无门反事实组合; 成本/现金拖累分解.
事件收益: t收盘买, t+10收盘卖, 封跌停/停牌顺延(上限面板末), 按入场年归属, 跨年不截断.
组合逐年为独立重置(窗末强制卖, 同538). 纸面不下单."""
import os, hashlib, time
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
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
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
yrs=np.array([int(x[:4]) for x in days]); di={x:i for i,x in enumerate(days)}

# ---- 事件层收益矩阵: 入场t -> 退出日(顺延) 毛收益, 对任意候选集取样 ----
# exit_idx[t,i]: t+10起首个 traded&~dnS 日, 上限 T-1
exit_idx=np.full((T,N),T-1,dtype=int)
ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10
    # 向后递推: 若 e 不可卖则用 e+1 的退出(以 e+1 为基准需单独算, 这里直接逐日扫描上限60)
    ex=np.full(N,e)
    bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
def event_rets(cand_mask):
    """cand_mask[t,i]=入场日t候选. 返回每入场日的收益数组列表."""
    out=[np.array([])]*T
    for t in range(1,T-1):
        idx=np.where(cand_mask[t])[0]
        if len(idx): out[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
    return out  # index by entry day t
# 候选矩阵 (入场日口径)
cand_cold=np.zeros_like(mask); cand_elig=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
cand_elig[1:]=elig[:-1]&traded[1:]&~luS[1:]
ev_cold=event_rets(cand_cold); ev_elig=event_rets(cand_elig)
# pad to T
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

def pool(ev,sel_days):
    arrs=[ev[t] for t in sel_days if len(ev[t])]
    return np.concatenate(arrs) if arrs else np.array([])
def stats(a,cost=0.005):
    if len(a)==0: return "n=0"
    net=a-cost
    return (f"n={len(a)} gross_mean={a.mean()*100:+.3f}% gross_med={np.median(a)*100:+.3f}% "
            f"net_mean={net.mean()*100:+.3f}% net_win={(net>0).mean()*100:.1f}% std={a.std(ddof=1)*100:.2f}%")

# ---- 组合引擎 (同538, 记录逐笔) ----
def run_port(cand_list,seeds,start,end,use_gate=True,K=8,Hd=10,costs=(0.0,0.005)):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    occ=np.zeros((len(seeds),end-start+1)); trades=[]  # seed0逐笔毛收益
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    g=P[t,i]/P[ent[j],i]-1.0
                    if si==0: trades.append((days[ent[j]],days[t],g))
                    cap[j]*=(1.0+g-costs); tl+=1; hold[j]=-1
            if t<end and t>=1 and (above[t-1] or not use_gate) and cand_list[t] is not None and len(cand_list[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_list[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,occ=occ,trades0=trades)
def cand_list_from(mat):
    return [np.where(mat[t])[0] if mat[t].any() else None for t in range(T)]
candL=cand_list_from(cand_cold)
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)

print("\n=== 逐年表 2018-2026 (入场年口径; 2026至面板末; 2018暖机截断) ===")
print("YEAR ndays gate_open_days gate_frac elig/day mask/day cand_gate cand_per_gate_day entry_days_cand>0 cand_gateclosed | EV_COLD_GATEOPEN | EV_COLD_GATECLOSED | EV_ELIG_GATEOPEN | PORT_standalone_med_gross/med_net0.5/p10_net/mdd_med/ntr_med/occ")
year_rows={}
for y in range(2018,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31")
    idx=np.arange(s0,e0+1)
    gate_days=idx[gate_open_entry[idx]]; closed_days=idx[~gate_open_entry[idx]]
    cand_gate=int(cand_cold[gate_days].sum()) if len(gate_days) else 0
    cand_closed=int(cand_cold[closed_days].sum()) if len(closed_days) else 0
    entry_days=int(sum(1 for t in gate_days if cand_cold[t].any()))
    ev_o=pool(ev_cold,gate_days); ev_c=pool(ev_cold,closed_days); ev_e=pool(ev_elig,gate_days)
    o=run_port(candL,range(30),s0,e0)
    year_rows[y]=dict(s0=s0,e0=e0,gate=len(gate_days),ndays=len(idx),cand=cand_gate,
                      ev_o=ev_o,ev_c=ev_c,ev_e=ev_e,port=o,entry_days=entry_days)
    print(f"YEAR {y} ndays={len(idx)} gate_open={len(gate_days)} gate_frac={len(gate_days)/len(idx):.3f} "
          f"elig/day={elig[idx].sum(1).mean():.0f} mask/day={mask[idx].sum(1).mean():.2f} "
          f"cand_gate={cand_gate} cand/gate_day={cand_gate/max(len(gate_days),1):.2f} entry_days={entry_days} "
          f"cand_gateclosed={cand_closed} | COLD_OPEN {stats(ev_o)} | COLD_CLOSED {stats(ev_c)} | "
          f"ELIG_OPEN {stats(ev_e)} | PORT gross_med={np.median(o['fin'][:,0]):.4f} net_med={np.median(o['fin'][:,1]):.4f} "
          f"p10={np.percentile(o['fin'][:,1],10):.4f} mdd_med={np.median(o['mdd'][:,1]):.4f} "
          f"ntr_med={int(np.median(o['ntr']))} occ={o['occ'].mean():.2f} "
          f"taken0_n={len(o['trades0'])} taken0_gross_mean={np.mean([x[2] for x in o['trades0']])*100:+.3f}% "
          f"taken0_net_mean={(np.mean([x[2] for x in o['trades0']])-0.005)*100:+.3f}%",flush=True)

print("\n=== 分段汇总 ===")
for lab,a,b in (("2018-20","2018-01-02","2020-12-31"),("2021-26","2021-01-01","2026-12-31"),
                ("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31")):
    s0,e0=seg_bounds(a,b); idx=np.arange(s0,e0+1)
    gate_days=idx[gate_open_entry[idx]]; closed_days=idx[~gate_open_entry[idx]]
    ev_o=pool(ev_cold,gate_days); ev_c=pool(ev_cold,closed_days); ev_e=pool(ev_elig,gate_days)
    o=run_port(candL,range(30),s0,e0)
    print(f"SEG {lab} {days[s0]}..{days[e0]} ndays={len(idx)} gate_open={len(gate_days)}({len(gate_days)/len(idx):.3f}) "
          f"mask/day={mask[idx].sum(1).mean():.2f} cand_gate={int(cand_cold[gate_days].sum())} "
          f"cand/gate_day={cand_cold[gate_days].sum()/max(len(gate_days),1):.2f} "
          f"entry_days={int(sum(1 for t in gate_days if cand_cold[t].any()))} | COLD_OPEN {stats(ev_o)} | "
          f"COLD_CLOSED {stats(ev_c)} | ELIG_OPEN {stats(ev_e)} | PORT gross_med={np.median(o['fin'][:,0]):.4f} "
          f"net_med={np.median(o['fin'][:,1]):.4f} p10={np.percentile(o['fin'][:,1],10):.4f} "
          f"mdd_med={np.median(o['mdd'][:,1]):.4f} ntr_med={int(np.median(o['ntr']))} occ={o['occ'].mean():.2f} "
          f"taken0_gross_mean={np.mean([x[2] for x in o['trades0']])*100:+.3f}%",flush=True)
    if lab=="2018-20": seg1820=(s0,e0,o,ev_o,ev_c,ev_e)

print("\n=== 0.8831 分解 (2018-20) ===")
s0,e0,o,ev_o,ev_c,ev_e=seg1820
g_med,n_med=np.median(o['fin'][:,0]),np.median(o['fin'][:,1])
print(f"DECOMP terminal gross_med={g_med:.4f} net_med={n_med:.4f} (538: 1.0576/0.8831) "
      f"log_net={np.log(n_med):.4f} log_gross={np.log(g_med):.4f} cost_log_drag={np.log(n_med)-np.log(g_med):.4f} "
      f"ntr_med={int(np.median(o['ntr']))} trades_per_slot={np.median(o['ntr'])/8:.1f} occ={o['occ'].mean():.2f}/8 "
      f"cash_frac~{1-o['occ'].mean()/8:.3f}")
tr=o['trades0']; g=np.array([x[2] for x in tr])
print(f"DECOMP seed0 taken trades n={len(g)} gross_mean={g.mean()*100:+.3f}% gross_med={np.median(g)*100:+.3f}% "
      f"net_mean={(g-0.005).mean()*100:+.3f}% win_net={(g>0.005).mean()*100:.1f}% "
      f"mean_log_factor_net={np.log(np.maximum(1+g-0.005,1e-9)).mean()*100:+.3f}%/trade")
# 恒等式近似: 全仓等效 = occ/8 暴露; 若事件净均值为正但占槽低, 现金拖累量级
print(f"DECOMP event_all_cand net_mean={(ev_o-0.005).mean()*100:+.3f}% x ntr_per_slot={np.median(o['ntr'])/8:.1f} "
      f"=> naive_slot_compound={(1+(ev_o-0.005).mean())**(np.median(o['ntr'])/8):.4f} (忽略方差拖累/时序, 仅量级)")
# 无门反事实 + 门质量: 主板等权日收益 门开/门关
o_nogate=run_port(candL,range(30),s0,e0,use_gate=False)
print(f"COUNTERFACTUAL no_gate 2018-20 gross_med={np.median(o_nogate['fin'][:,0]):.4f} net_med={np.median(o_nogate['fin'][:,1]):.4f} "
      f"ntr_med={int(np.median(o_nogate['ntr']))} occ={o_nogate['occ'].mean():.2f}")
for lab,a,b in (("2018-20","2018-01-02","2020-12-31"),("2021-26","2021-01-01","2026-12-31")):
    ss,ee=seg_bounds(a,b); idx=np.arange(ss,ee+1)
    go=idx[gate_open_entry[idx]]; gc=idx[~gate_open_entry[idx]]
    print(f"GATE_QUALITY {lab} mainEW_daily_ret gate_open_mean={mret[go].mean()*100:+.4f}% (n={len(go)}) "
          f"gate_closed_mean={mret[gc].mean()*100:+.4f}% (n={len(gc)})")
    # 门关最长连续段
    runs=[]; cur=0
    for t in idx:
        cur=cur+1 if not gate_open_entry[t] else 0; runs.append(cur)
    print(f"GATE_QUALITY {lab} longest_closed_stretch={max(runs)}d gate_open_entry_days_with_cand_frac="
          f"{np.mean([cand_cold[t].any() for t in go]):.3f} cand_per_gate_day_p50={np.median(cand_cold[go].sum(1)):.0f} "
          f"p90={np.percentile(cand_cold[go].sum(1),90):.0f} max={cand_cold[go].sum(1).max()}")
# 候选枯竭: 维持满仓需 picks/day = 8槽/10日=0.8 (门开日口径需更高); 实际成交/门开日
print(f"EXHAUSTION need_picks_per_cal_day_for_full=0.80 actual_taken_per_day={np.median(o['ntr'])/(e0-s0+1):.3f} "
      f"cand_supply_per_cal_day={cand_cold[s0:e0+1][gate_open_entry[s0:e0+1]].sum()/(e0-s0+1):.2f}")
print("TRIALS 1 frozen rule; diagnostics: 9 yearly + 4 segments standalone + 1 no-gate counterfactual + event pools; 0 new parameter sets searched (rule family historically ~15000, unverified, carried from 497/536/538)")
print("NOTE event pools overlap heavily (same stock consecutive days, 10d holds) -> n is stock-days not independent trades, no t-test on events; 2018 warmup-truncated; universe survivorship/delisted coverage unverified (538); 2026 partial to panel end; slippage beyond 0.5% unverified. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
