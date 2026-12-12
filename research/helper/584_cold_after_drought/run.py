"""584 冷门枯竭后边际: 候选=0门开日(579)之后首个有候选入场日事件 vs 其余 (只描述, 不立规则).
冻结口径(跑前写定): 复用579/577/551事件构造零新参数: 9y面板, elig/mask(r20分位>0.6,
off60分位<=0.2, amt20分位<=0.2), 门 above[s]=主板等权水平>MA20, s=t-1,
t收盘买(跳封涨停/停牌), 持10日收盘卖(封跌停/停牌顺延上限60日/面板末),
8槽种子0..29, 成本0/0.25/0.5/1%.
枯竭后首日定义(写死): 在2018-26入场日序列上, 门开且候选=0置pending(连续多个
只算一个枯竭段); 其后下一个门开且候选>0入场日记为枯竭后首日并清除pending;
中间门关日(无论候选多少)跳过、不清除pending; 期末未兑现pending单报.
对照=其余门开且候选>0入场日. 比较: 事件净均值(三成本)/胜率/CR t/日等权/
周层t(入场周聚合)/三时代+2021-26/逐年; 组合层仅复现579基线供P2表.
无新过滤、无阈值扫描、无过线判定; 纸面不下单."""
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
    print(f"STRAT {label} sel_days={len(sel)} n={len(a)} entry_days={len([t for t in sel if len(ev_cold[t])])} cand/sel_day={len(a)/max(len(sel),1):.2f} "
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

all_idx=era_days["2018-26"]
cand_count=np.array([len(ev_cold[t]) for t in range(T)],dtype=int)


# ===== 584 枯竭后首日标记 =====
is_drought_first=np.zeros(T,bool); drought_len_of_first={}; drought_gap_of_first={}
pending=False; zero_run=0; first_zero_t=None; last_zero_t=None
episodes=[]  # (first_zero,last_zero,first_pos or None,zero_gate_days)
for t in all_idx:
    t=int(t)
    if not gate_open_entry[t]:
        continue
    if cand_count[t]==0:
        if not pending:
            pending=True; zero_run=0; first_zero_t=t
        zero_run+=1; last_zero_t=t
    else:
        if pending:
            is_drought_first[t]=True
            drought_len_of_first[t]=zero_run
            drought_gap_of_first[t]=t-last_zero_t
            episodes.append((first_zero_t,last_zero_t,t,zero_run))
            pending=False; zero_run=0
unresolved=(first_zero_t,last_zero_t,None,zero_run) if pending else None
gate_pos=all_idx[gate_open_entry[all_idx]&(cand_count[all_idx]>0)]
gate_zero=all_idx[gate_open_entry[all_idx]&(cand_count[all_idx]==0)]
df_days=np.array([int(t) for t in gate_pos if is_drought_first[t]],dtype=int)
rest_days=np.array([int(t) for t in gate_pos if not is_drought_first[t]],dtype=int)
print("\n=== A 枯竭段与枯竭后首日计数 ===")
lens=np.array([e[3] for e in episodes],dtype=float) if episodes else np.array([])
gaps=np.array([drought_gap_of_first[int(t)] for t in df_days],dtype=float) if len(df_days) else np.array([])
print(f"DROUGHT gate_open_days={len(gate_pos)+len(gate_zero)} zero_days={len(gate_zero)} pos_days={len(gate_pos)} "
      f"episodes_resolved={len(episodes)} drought_first_days={len(df_days)} rest_days={len(rest_days)} "
      f"drought_first_frac_pos={len(df_days)/max(len(gate_pos),1):.4f} "
      f"episode_zero_len_mean={lens.mean():.2f} med={np.median(lens):.1f} max={int(lens.max())} "
      f"len1={int((lens==1).sum())} len2={int((lens==2).sum())} len_ge3={int((lens>=3).sum())} "
      f"gap_trading_days_mean={gaps.mean():.2f} med={np.median(gaps):.1f} max={int(gaps.max())} "
      f"unresolved_pending={1 if unresolved else 0}" + (f" unresolved_zero_days={unresolved[3]} unresolved_{days[unresolved[0]]}..{days[unresolved[1]]}" if unresolved else ""))
print(f"CAND_ON_DAY drought_first cand_mean={cand_count[df_days].mean():.2f} cand_med={np.median(cand_count[df_days]):.1f} "
      f"cand_min={int(cand_count[df_days].min())} cand_max={int(cand_count[df_days].max())} | "
      f"rest cand_mean={cand_count[rest_days].mean():.2f} cand_med={np.median(cand_count[rest_days]):.1f} "
      f"cand_min={int(cand_count[rest_days].min())} cand_max={int(cand_count[rest_days].max())}")
for lab,_,_ in ERAS[:3]+ERAS[3:]:
    idx=set(int(x) for x in era_days[lab])
    gz=[int(t) for t in gate_zero if int(t) in idx]; df=[int(t) for t in df_days if int(t) in idx]
    rs=[int(t) for t in rest_days if int(t) in idx]
    print(f"DROUGHT_ERA {lab} zero_days={len(gz)} drought_first_days={len(df)} rest_days={len(rs)}")
for y in range(2018,2027):
    gz=[int(t) for t in gate_zero if yrs[t]==y]; df=[int(t) for t in df_days if yrs[t]==y]
    rs=[int(t) for t in rest_days if yrs[t]==y]
    print(f"DROUGHT_YEAR {y} zero_days={len(gz)} drought_first_days={len(df)} rest_days={len(rs)}")

def stratum2(label,sel_days):
    sel=[int(t) for t in sel_days]
    a=pool(ev_cold,sel); e=pool(ev_elig,sel)
    if len(a)==0:
        print(f"STRAT {label} sel_days={len(sel)} n=0"); return None
    ct,se,G=cr_t(ev_cold,sel)
    dn=np.array([ev_cold[t].mean()-0.005 for t in sel if len(ev_cold[t])])
    print(f"STRAT {label} sel_days={len(sel)} n={len(a)} entry_days={len([t for t in sel if len(ev_cold[t])])} cand/sel_day={len(a)/max(len(sel),1):.2f} "
          f"gross_mean={a.mean()*100:+.3f}% gross_med={np.median(a)*100:+.3f}% "
          f"net025_mean={(a.mean()-0.0025)*100:+.3f}% net05_mean={(a.mean()-0.005)*100:+.3f}% net10_mean={(a.mean()-0.01)*100:+.3f}% "
          f"net05_med={np.median(a-0.005)*100:+.3f}% net05_win={((a-0.005)>0).mean()*100:.1f}% std={a.std(ddof=1)*100:.2f}% "
          f"cr_t={ct:+.2f} cr_se={se*100:.3f}% day_net05_mean={dn.mean()*100:+.3f}% day_net_pos_frac={(dn>0).mean():.3f} "
          f"elig_n={len(e)} elig_gross_mean={e.mean()*100:+.3f}% sel_diff_pp={(a.mean()-e.mean())*100:+.3f}",flush=True)
    return dict(n=len(a),gross=a.mean(),se=se,cr_t=ct,day_net=dn)

def compare(tag,idx):
    idxset=set(int(x) for x in idx)
    df=[int(t) for t in df_days if int(t) in idxset]
    rs=[int(t) for t in rest_days if int(t) in idxset]
    r1=stratum2(f"{tag} DROUGHT_FIRST",df); r2=stratum2(f"{tag} REST",rs)
    if r1 and r2:
        diff=(r1["gross"]-r2["gross"])*100
        se_d=np.sqrt(r1["se"]**2+r2["se"]**2)*100
        tw,pw=(stats.ttest_ind(r1["day_net"],r2["day_net"],equal_var=False)
               if min(len(r1["day_net"]),len(r2["day_net"]))>1 else (float("nan"),float("nan")))
        print(f"DIFF {tag} drought_minus_rest_pp={diff:+.3f} cr_se_diff={se_d:.3f}% cr_t_diff={diff/se_d:+.2f} "
              f"day_welch_diff_pp={(r1['day_net'].mean()-r2['day_net'].mean())*100:+.3f} day_welch_t={tw:+.2f} day_welch_p={pw:.4g}")
    return r1,r2

print("\n=== B 枯竭后首日 vs 其余 全期+时代 (事件层; 净三成本0.25/0.5/1%) ===")
for lab,_,_ in ERAS:
    compare(lab,era_days[lab])
print("\n=== C 逐年 (按枯竭后首日/其余入场日所在年) ===")
for y in range(2018,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); compare(f"YEAR {y}",np.arange(s0,e0+1))

print("\n=== D 周层t (入场日ISO周聚合: 周内事件池净均值; 非组合周t) ===")
def week_map(sel):
    out={}
    for t in sel:
        kk=dt.date.fromisoformat(days[int(t)]).isocalendar()[:2]
        out.setdefault(kk,[]).append(int(t))
    return {kk:pool(ev_cold,v).mean()-0.005 for kk,v in out.items() if len(pool(ev_cold,v))}
for lab,_,_ in ERAS:
    idxset=set(int(x) for x in era_days[lab])
    df=[int(t) for t in df_days if int(t) in idxset]; rs=[int(t) for t in rest_days if int(t) in idxset]
    wd,wr=week_map(df),week_map(rs)
    vd=np.array(list(wd.values())); vr=np.array(list(wr.values()))
    td,pd_=(stats.ttest_1samp(vd,0) if len(vd)>1 else (np.nan,np.nan))
    tr,pr=(stats.ttest_1samp(vr,0) if len(vr)>1 else (np.nan,np.nan))
    common=sorted(set(wd)&set(wr))
    if len(common)>1:
        dvec=np.array([wd[k]-wr[k] for k in common]); tp,pp=stats.ttest_1samp(dvec,0)
        paired=f"paired_weeks={len(common)} paired_diff_mean={dvec.mean()*100:+.3f}% paired_t={tp:+.2f} paired_p={pp:.4g}"
    else:
        paired=f"paired_weeks={len(common)} paired_diff_mean=NA paired_t=NA paired_p=NA"
    print(f"WEEK_EVENT {lab} drought_weeks={len(vd)} drought_week_net_mean={vd.mean()*100:+.3f}% drought_week_t={td:+.2f} p={pd_:.4g} "
          f"rest_weeks={len(vr)} rest_week_net_mean={vr.mean()*100:+.3f}% rest_week_t={tr:+.2f} p={pr:.4g} {paired}")

print("\n=== E 时代事件基线 (门开全部, 供对照) ===")
for lab,_,_ in ERAS:
    idx=era_days[lab]; stratum(f"ERA {lab} gate_open",idx[gate_open_entry[idx]])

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

print("TRIALS 1 frozen rule; descriptive strata: 1 drought-first-vs-rest split x (5 era windows + 9 years) + 5 week-layer + era baselines + portfolio segs/years; 0 new parameter sets, 0 filter rules derived (drought-first is a descriptive state, not a trade rule)")
print("NOTE event n=stock-days overlapping (10d holds, consecutive entries), CR t clusters by entry day only, cross-day overlap unhandled -> t overstated, magnitude unverified; drought-first days are sparse and may cluster in warmup/era states; gate-closed days between drought and first pos day are skipped per frozen definition (pending persists); week-layer t aggregates overlapping 10d events by entry week, p optimistic unverified; 2018 warmup-truncated; 2026 partial to panel end; universe survivorship/delisted coverage unverified (551/547); slippage beyond 0.5% unverified. Paper only, no candidate, no rule.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
