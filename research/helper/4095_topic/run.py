#!/usr/bin/env python3
"""4095 62规则剔涨停封死票后的可成交率统计(开盘一字占比). 可成交率审计, 非新策略, formal_pass=0.
机制/可执行性先行: 62冻结引擎入场=信号t-1, 入场日t收盘买, 持10日T+1, 8槽, 爆发日候选>20不进槽,
入场日收盘封涨停(luS)不买/跌停顺延. 本项只审计: 候选入场日开盘一字/开盘涨停/收盘封涨停占比,
及剔除口径对终值的影响(不剔=假定封死也能买的上界虚增; 冻结=只剔收盘封; 严格=再剔开盘涨停),
不改规则、不调参、不扫阈值. 试验计数=1冻结规则x3剔除口径描述性对照.
口径沿用4008(候选分母8425, T+1收盘封187=2.22%, 一字0.17%, 开盘涨停0.38%)与4047(分钟覆盖0, 真回放未核实):
本地18w-work/data只有日线缓存(cache_full5_v2/bs_aligned_v2), 无分钟数据 -> 分钟真封死未核实, 只用日线代理:
  开盘涨停 open_lu: O[t]/Cf[t-1]-1>=0.095 且 traded[t]
  开盘一字 yizi: open_lu 且 H[t]<=L[t]*1.001 (全天一字代理; 开盘一字后打开者日线不可见, 未核实)
  收盘封涨停 luS: traded & R>=0.095 & Cf>=Hf*0.999 (引擎verbatim)
成本0.5%往返一档(任务指定), 30种子同4073. 两段=2021-23/2024-26, 逐年按入场年.
"""
import sys, os, time, pathlib, csv, datetime
from collections import defaultdict
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} minute_data=NONE_LOCAL_UNVERIFIED daily_proxy_only")
# ---------- 冷门引擎信号层 (4073/4005 verbatim) ----------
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
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P_[t,ii]=(o+0.5)/len(ii)
    return P_
mask=elig&(pct(r20)>0.6)&(pct(amt20)<=0.2)&(pct(off60)<=0.2)
P_coarse=np.cumprod(1+Rc,axis=0)
s=days.index(next(x for x in days if x>='2021-01-04'))
e=max(i for i,x in enumerate(days) if x<='2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
# ---------- 入场日封板代理 ----------
open_ret=np.full_like(C,np.nan); open_ret[1:]=O[1:]/Cf[:-1]-1
open_lu=traded&(open_ret>=0.095)
yizi=open_lu&(Hf<=Lf*1.001)
print(f"SUBSET yizi_not_luS_cells={int((yizi&~luS).sum())} open_lu_not_luS_cells={int((open_lu&~luS).sum())} (全样本格, 一字应为收盘封子集)")
# 候选层: 信号日sig in [s,e), 入场日t=sig+1 (4008分母)
cand=[]  # (entry_t, i, burst)
for sig in range(s,e):
    ii=np.where(mask[sig])[0]; burst=len(ii)>20
    for i in ii: cand.append((sig+1,int(i),burst))
print(f"FUNNEL cand_total={len(cand)} burst_cand={sum(1 for x in cand if x[2])} nonburst_cand={sum(1 for x in cand if not x[2])}")
def rate_block(lab, rows):
    n=len(rows)
    if n==0: print(f"RATE {lab} n=0"); return None
    yz=sum(1 for t,i,_ in rows if yizi[t,i]); ol=sum(1 for t,i,_ in rows if open_lu[t,i])
    cl=sum(1 for t,i,_ in rows if luS[t,i]); ol_only=sum(1 for t,i,_ in rows if open_lu[t,i] and not luS[t,i])
    buyable=n-cl  # 冻结口径: 收盘封不可买, 其余收盘可买
    print(f"RATE {lab} n={n} yizi={yz} ({yz/n*100:.2f}%) open_lu={ol} ({ol/n*100:.2f}%) close_sealed={cl} ({cl/n*100:.2f}%) "
          f"open_lu_not_sealed={ol_only} ({ol_only/n*100:.2f}%) buyable_frozen={buyable} ({buyable/n*100:.2f}%) buyable_strict={n-ol-cl+sum(1 for t,i,_ in rows if open_lu[t,i] and luS[t,i])} ({(n-len(set((t,i) for t,i,_ in rows if open_lu[t,i] or luS[t,i])))/n*100:.2f}%)")
    return dict(n=n,yizi=yz,open_lu=ol,close_sealed=cl,open_lu_not_sealed=ol_only)
allr=rate_block("ALL_CAND_4008",cand)
rate_block("NONBURST_CAND",[x for x in cand if not x[2]])
eng=[x for x in cand if not x[2] and traded[x[0],x[1]] and elig[x[0],x[1]]]
rate_block("ENGINE_ENTRY_ELIG_NONBURST",eng)
print(f"REPLICA_4008 cand={len(cand)} close_sealed={allr['close_sealed']} (4008: 8425, 187=2.22%, yizi0.17%, open_lu0.38%)")
# 逐年+两段 (入场年)
rows_csv=[]
def seg_of(t):
    y=int(days[t][:4]); return "2021-23" if y<=2023 else "2024-26"
for lab,rows in [("HALF_2021-23",[x for x in cand if seg_of(x[0])=="2021-23"]),
                 ("HALF_2024-26",[x for x in cand if seg_of(x[0])=="2024-26"])]:
    r=rate_block(lab,rows); rows_csv.append((lab,r))
for y in range(2021,2027):
    r=rate_block(f"YEAR_{y}",[x for x in cand if int(days[x[0]][:4])==y])
    if r: rows_csv.append((f"YEAR_{y}",r))
# ---------- 组合引擎 (4073 verbatim) + 3剔除口径 ----------
def cand_lists(s_,e_,mode):
    out={}
    for t in range(s_,e_):
        if int(mask[t-1].sum())>20: continue
        mm=mask[t-1]&traded[t]&elig[t]
        if mode=="baseline": mm=mm&~luS[t]
        elif mode=="strict": mm=mm&~luS[t]&~open_lu[t]
        elif mode=="noexcl": pass
        ii=np.where(mm)[0]
        if len(ii): out[t]=ii
    return out
def run(seed,cost,s_,e_,cands,Pmat,Hd=10):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int); cap_ent=np.zeros(K)
    eq=np.zeros(e_-s_+1); trades=[]
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e_):
                r=Pmat[t,i]/Pmat[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                trades.append((ent[j],t,int(i),r,r-cost,cap_ent[j]))
        if t<e_ and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; cap_ent[j]=cap[j]
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*Pmat[t,hold[j]]/Pmat[ent[j],hold[j]]
        eq[t-s_]=v.sum()
    return eq,trades
def window_idx(a,b):
    return days.index(next(x for x in days if x>=a)), max(i for i,x in enumerate(days) if x<=b)
WINDOWS=[("FULL","2021-01-04","2026-11-30"),("HALF_2021-23","2021-01-04","2023-12-31"),
         ("HALF_2024-26","2024-01-01","2026-11-30")]+[(f"YEAR_{y}",f"{y}-01-01",f"{y}-12-31") for y in range(2021,2027)]
MODES=["noexcl","baseline","strict"]; cost=0.005; seeds=list(range(30))
res={}; base_trades=[]
for lab,a,b in WINDOWS:
    s_,e_=window_idx(a,b); s_=max(s_,s); e_=min(e_,e)
    if e_<=s_: continue
    med={}
    for mode in MODES:
        cl=cand_lists(s_,e_,mode); terms=[]; dds=[]; ntr=[]
        for sd in seeds:
            eq,tr=run(sd,cost,s_,e_,cl,P_coarse)
            terms.append(eq[-1]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1)); ntr.append(len(tr))
            if lab=="FULL" and mode=="baseline": base_trades += [(sd,)+x for x in tr]
        terms=np.array(terms); med[mode]=float(np.median(terms)); res[(lab,mode)]=terms
        print(f"TERM {lab} {days[s_]}..{days[e_]} mode={mode} med={med[mode]:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
              f"dd_med={np.median(dds):.4f} trades_med={np.median(ntr):.0f}")
    print(f"DIFF {lab} noexcl-baseline_med={med['noexcl']-med['baseline']:+.4f} strict-baseline_med={med['strict']-med['baseline']:+.4f} "
          f"noexcl/baseline={med['noexcl']/med['baseline']:.4f} strict/baseline={med['strict']/med['baseline']:.4f}")
full_base=float(np.median(res[("FULL","baseline")]))
assert abs(full_base-2.7307)<0.00005, f"replica failed {full_base}"
print("REPLICA_OK baseline_med=2.7307")
for mode in ("noexcl","strict"):
    diff=res[("FULL",mode)]-res[("FULL","baseline")]
    tt=float(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))) if diff.std(ddof=1)>0 else float('nan')
    print(f"PAIRED_SEED_DIFF {mode}-baseline mean={diff.mean():+.4f} med={np.median(diff):+.4f} t_across30seeds={tt:.3f} pos_seeds={int((diff>0).sum())}/30 (种子非独立样本, 描述性)")
# 基线成交笔入场日封板复核 (应为0收盘封/一字, 开盘涨停未封可成交占比)
bt=base_trades
print(f"BASE_TRADES pooled={len(bt)} entry_close_sealed={sum(1 for x in bt if luS[x[1],x[3]])} entry_yizi={sum(1 for x in bt if yizi[x[1],x[3]])} "
      f"entry_open_lu_not_sealed={sum(1 for x in bt if open_lu[x[1],x[3]] and not luS[x[1],x[3]])} ({sum(1 for x in bt if open_lu[x[1],x[3]])/max(len(bt),1)*100:.2f}%)")
g=defaultdict(list)
for sd,ent,ex,i,r,rn,ce in bt:
    g[datetime.date.fromisoformat(days[ent]).isocalendar()[:2]].append(rn)
wm=np.array([np.mean(v) for v in g.values()])
print(f"WEEKLY baseline weeks={len(wm)} weekly_mean_net={wm.mean():.5f} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.3f}")
with open(pathlib.Path(__file__).parent/"rates_by_year.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["segment","n_cand","yizi","open_lu","close_sealed","open_lu_not_sealed"])
    for lab,r in rows_csv:
        if r: w.writerow([lab,r['n'],r['yizi'],r['open_lu'],r['close_sealed'],r['open_lu_not_sealed']])
print("CSV rates_by_year.csv written")
print("NOTE minute_true_sealed=UNVERIFIED(4047 coverage0/142, local no minute data); yizi=open+allday H~L proxy, intraday-open-then-break invisible in daily")
print("TRIALS configs=1 frozen rule x 3 exclusion modes descriptive, no param search")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
