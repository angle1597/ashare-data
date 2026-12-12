"""551 冷门边际状态依赖量化 (547延伸, 只描述不做新过滤规则).
冻结口径(跑前写定): 复用547事件构造零新参数: 9y面板, elig/mask(r20分位>0.6,
off60分位<=0.2, amt20分位<=0.2), 门 above[s]=主板等权水平>MA20, s=t-1,
t收盘买(跳封涨停/停牌), 持10日收盘卖(封跌停/停牌顺延上限60日/面板末),
8槽种子0..29, 成本0/0.25/0.5/1%.
描述分层(圆整分箱, 非选参/非过滤规则, 不据此立候选):
 (A) 逐年2018-2026 + 三时代 2018-20/2021-23/2024-26 (门开事件);
 (B) 门距 d=lvl/MA20-1 (信号日s): 关门d<=0(反事实不交易) / (0,0.5%] /
     (0.5,1.5%] / (1.5,3%] / >3%; 全期 + 时代x门距(仅开门四箱);
 (C) 开门连续天数 streak(截至s): 1 / 2-5 / 6-10 / 11-20 / >20 (全期);
 (D) 日层 Spearman: 门开入场日(有候选) 当日事件净均值 vs 门距 / streak.
每层: n(股票-日)/入场日数/毛净(0.5%)均值中位胜率/入场日聚类CR t
(CR未处理跨入场日10日重叠相关, 同546口径) / elig同层毛均值与选票差(冷门-elig, pp).
组合层仅复现基线分段/逐年独立重置 + 周t vs 主板等权毛(非472口径, 明标).
无新过滤规则、无阈值扫描、无过线判定; 纸面不下单."""
import os, hashlib, time, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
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
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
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
gate_dist=lvl/ma20-1.0
streak=np.zeros(T,dtype=int)
for t in range(T):
    streak[t]=(streak[t-1]+1) if (above[t] and t>0) else (1 if above[t] else 0)
yrs=np.array([int(x[:4]) for x in days]); di={x:i for i,x in enumerate(days)}

exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
def event_rets(cand_mask):
    out=[np.array([]) for _ in range(T)]
    for t in range(1,T-1):
        idx=np.where(cand_mask[t])[0]
        if len(idx): out[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
    return out
cand_cold=np.zeros_like(mask); cand_elig=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
cand_elig[1:]=elig[:-1]&traded[1:]&~luS[1:]
ev_cold=event_rets(cand_cold); ev_elig=event_rets(cand_elig)
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]
# 信号日属性映射到入场日 t (s=t-1)
dist_entry=np.full(T,np.nan); dist_entry[1:]=gate_dist[:-1]
streak_entry=np.zeros(T,dtype=int); streak_entry[1:]=streak[:-1]

def pool(ev,sel):
    arrs=[ev[t] for t in sel if len(ev[t])]
    return np.concatenate(arrs) if arrs else np.array([])
def cr_t(ev,sel,cost=0.005):
    """入场日聚类 CR t (同546公式; 跨日重叠相关未处理)."""
    parts=[(t,ev[t]-cost) for t in sel if len(ev[t])]
    if len(parts)<2: return np.nan,np.nan,0
    a=np.concatenate([p[1] for p in parts]); mu=a.mean(); G=len(parts)
    sc=np.array([(p[1]-mu).sum() for p in parts])
    se=np.sqrt((G/(G-1))*np.sum(sc**2))/len(a)
    return (mu/se if se>0 else np.nan), se, G
def stratum(label,sel_days):
    sel=[int(t) for t in sel_days]
    a=pool(ev_cold,sel); e=pool(ev_elig,sel)
    if len(a)==0:
        print(f"STRAT {label} entry_days_sel={len(sel)} n=0"); return None
    net=a-0.005; ct,se,G=cr_t(ev_cold,sel)
    print(f"STRAT {label} sel_days={len(sel)} n={len(a)} entry_days={G} cand/sel_day={len(a)/max(len(sel),1):.2f} "
          f"gross_mean={a.mean()*100:+.3f}% gross_med={np.median(a)*100:+.3f}% net_mean={net.mean()*100:+.3f}% "
          f"net_med={np.median(net)*100:+.3f}% net_win={(net>0).mean()*100:.1f}% std={a.std(ddof=1)*100:.2f}% "
          f"cr_t={ct:+.2f} cr_se={se*100:.3f}% elig_n={len(e)} elig_gross_mean={e.mean()*100:+.3f}% "
          f"sel_diff_pp={(a.mean()-e.mean())*100:+.3f}",flush=True)
    return dict(label=label,n=len(a),net_mean=net.mean(),cr_t=ct)

def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
ERAS=(("2018-20","2018-01-02","2020-12-31"),("2021-23","2021-01-01","2023-12-31"),
      ("2024-26","2024-01-01","2026-12-31"),("2021-26","2021-01-01","2026-12-31"),
      ("2018-26","2018-01-02","2026-12-31"))
era_days={}
for lab,a,b in ERAS:
    s0,e0=seg_bounds(a,b); era_days[lab]=np.arange(s0,e0+1)

print("\n=== A 逐年+时代 (门开事件) ===")
year_net={}
for y in range(2018,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); idx=np.arange(s0,e0+1)
    r=stratum(f"YEAR {y} gate_open",idx[gate_open_entry[idx]])
    year_net[y]=r["net_mean"] if r else np.nan
era_net={}
for lab,_,_ in ERAS:
    idx=era_days[lab]; r=stratum(f"ERA {lab} gate_open",idx[gate_open_entry[idx]])
    era_net[lab]=r["net_mean"] if r else np.nan
    stratum(f"ERA {lab} gate_closed_counterfactual",idx[~gate_open_entry[idx]])
print(f"SIGN years_net_pos={sum(1 for v in year_net.values() if v>0)}/9 "
      f"years_net_neg={sum(1 for v in year_net.values() if v<0)}/9 "
      f"best_year={max(year_net,key=year_net.get)} {max(year_net.values())*100:+.3f}% "
      f"worst_year={min(year_net,key=year_net.get)} {min(year_net.values())*100:+.3f}% "
      f"range_pp={(max(year_net.values())-min(year_net.values()))*100:.3f}")

DIST_BINS=(("dist_closed_le0",-np.inf,0.0),("dist_(0,0.5%]",0.0,0.005),
           ("dist_(0.5,1.5%]",0.005,0.015),("dist_(1.5,3%]",0.015,0.03),
           ("dist_>3%",0.03,np.inf))
print("\n=== B 门距分层 全期2018-26 (信号日 d=lvl/MA20-1) ===")
all_idx=era_days["2018-26"]; dist_net={}
for lab,lo,hi in DIST_BINS:
    sel=all_idx[(dist_entry[all_idx]>lo)&(dist_entry[all_idx]<=hi)]
    r=stratum(f"DIST {lab}",sel); dist_net[lab]=r["net_mean"] if r else np.nan
open_bins=[v for k,v in dist_net.items() if "closed" not in k]
print(f"SIGN dist_open_bins_net_pos={sum(1 for v in open_bins if v>0)}/4 "
      f"monotone_increasing={all(open_bins[i]<open_bins[i+1] for i in range(3))} "
      f"monotone_decreasing={all(open_bins[i]>open_bins[i+1] for i in range(3))}")
print("\n=== B2 时代 x 门距 (仅开门四箱) ===")
for lab,_,_ in ERAS[:3]:
    idx=era_days[lab]
    for blab,lo,hi in DIST_BINS[1:]:
        sel=idx[(dist_entry[idx]>lo)&(dist_entry[idx]<=hi)]
        stratum(f"ERAxDIST {lab} {blab}",sel)

STREAK_BINS=(("streak_1",1,1),("streak_2-5",2,5),("streak_6-10",6,10),
             ("streak_11-20",11,20),("streak_>20",21,10**9))
print("\n=== C 开门连续天数分层 全期2018-26 ===")
streak_net={}
for lab,lo,hi in STREAK_BINS:
    sel=all_idx[(streak_entry[all_idx]>=lo)&(streak_entry[all_idx]<=hi)]
    r=stratum(f"STREAK {lab}",sel); streak_net[lab]=r["net_mean"] if r else np.nan
sv=list(streak_net.values())
print(f"SIGN streak_bins_net_pos={sum(1 for v in sv if v>0)}/5 "
      f"monotone_increasing={all(sv[i]<sv[i+1] for i in range(4))} "
      f"monotone_decreasing={all(sv[i]>sv[i+1] for i in range(4))}")

print("\n=== D 日层 Spearman (门开且有候选的入场日, 当日事件净均值) ===")
for lab,idx in (("2018-26",all_idx),("2018-20",era_days["2018-20"]),
                ("2021-23",era_days["2021-23"]),("2024-26",era_days["2024-26"])):
    sel=[int(t) for t in idx if gate_open_entry[t] and len(ev_cold[t])]
    day_net=np.array([ev_cold[t].mean()-0.005 for t in sel])
    for name,x in (("dist",dist_entry[sel]),("streak",streak_entry[sel].astype(float)),
                   ("cand_count",np.array([len(ev_cold[t]) for t in sel],dtype=float))):
        rho,p=stats.spearmanr(x,day_net)
        print(f"DAY_SPEARMAN {lab} x={name} days={len(sel)} rho={rho:+.3f} p={p:.4g} "
              f"day_net_mean={day_net.mean()*100:+.3f}% day_net_pos_frac={(day_net>0).mean():.3f}")

# ---- 组合基线复现 (同547引擎, 成本四档, 记录曲线供周t) ----
def run_port(cand_list,seeds,start,end,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01)):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    occ=np.zeros((len(seeds),end-start+1)); curves=np.zeros((len(seeds),end-start+1,nc))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    g=P[t,i]/P[ent[j],i]-1.0; cap[j]*=(1.0+g-costs); tl+=1; hold[j]=-1
            if t<end and t>=1 and above[t-1] and cand_list[t] is not None and len(cand_list[t]):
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
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        ntr[si]=tl; curves[si]=eq
    return dict(fin=fin,mdd=mdd,ntr=ntr,occ=occ,curves=curves)
candL=[np.where(cand_cold[t])[0] if cand_cold[t].any() else None for t in range(T)]
COST_LAB=("0%","0.25%","0.5%","1%")
def port_line(tag,s0,e0):
    o=run_port(candL,range(30),s0,e0)
    parts=[]
    for ci,lab in enumerate(COST_LAB):
        f=o["fin"][:,ci]
        parts.append(f"{lab} med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,ci]):.4f}")
    print(f"PORT {tag} {days[s0]}..{days[e0]} ndays={e0-s0+1} ntr_med={int(np.median(o['ntr']))} "
          f"occ={o['occ'].mean():.2f} | "+" | ".join(parts),flush=True)
    return o
print("\n=== E 组合基线复现 分段+逐年独立重置 (9y面板; 非v2干净口径1.9264窗) ===")
port_objs={}
for lab,a,b in ERAS:
    s0,e0=seg_bounds(a,b); port_objs[lab]=port_line(f"SEG {lab}",s0,e0)
for y in range(2018,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); port_line(f"YEAR {y}",s0,e0)

print("\n=== F 周t vs 主板等权毛 (种子均值曲线周对数收益差; 非472口径) ===")
def weekly_t(tag,s0,e0,o,ci=2):
    dd=days[s0+1:e0+1]
    def wk(lr):
        out={}
        for x,v in zip(dd,lr):
            kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
        return np.array(list(out.values()))
    lr=np.diff(np.log(np.maximum(o["curves"][:,:,ci],1e-12)),axis=1)
    wk_port=np.array([wk(lr[i]) for i in range(lr.shape[0])]).mean(0)
    wk_ew=wk(np.log1p(mret[s0+1:e0+1]))
    ex=wk_port-wk_ew; tt,pp=stats.ttest_1samp(ex,0)
    ew_term=float(np.prod(1+mret[s0+1:e0+1]))
    print(f"WEEKLY {tag} cost=0.5% weeks={len(ex)} excess_mean={ex.mean()*100:+.4f}%/wk t={tt:+.2f} p={pp:.4f} "
          f"win_weeks={int((ex>0).sum())}/{len(ex)} mainEW_gross_term={ew_term:.4f}")
for lab,a,b in ERAS[:4]:
    s0,e0=seg_bounds(a,b); weekly_t(lab,s0,e0,port_objs[lab])

print("TRIALS 1 frozen rule; descriptive strata: 9 years + 5 eras(x2 gate) + 5 dist bins + 12 era-x-dist + 5 streak bins + 12 day-Spearman + portfolio segs/years; 0 new parameter sets, 0 filter rules derived (bins are round-number descriptive, not thresholds to trade)")
print("NOTE event n=stock-days overlapping (10d holds, consecutive entries), CR t clusters by entry day only, cross-day overlap unhandled -> t overstated, magnitude unverified; 2018 warmup-truncated; 2026 partial to panel end; universe survivorship/delisted coverage unverified (547/538); slippage beyond 0.5% unverified; v2 clean baseline 1.9264 / 472 EW 1.3380 are different panel/window, not recomputed here (9y 2021-26 port above differs by construction). Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
