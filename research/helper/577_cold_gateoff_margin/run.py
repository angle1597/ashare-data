"""577 冷门门关日反事实边际: 门above关日BASE候选同口径事件净均值 vs 门开日.
只描述门的作用, 不改门、不立过滤、不选参. 复用551事件构造零新参:
9y面板, elig/mask(r20分位>0.6, off60分位<=0.2, amt20分位<=0.2),
门 above[s]=主板等权水平>MA20, s=t-1, t收盘买(跳封涨停/停牌),
持10日收盘卖(封跌停/停牌顺延上限60日/面板末), 8槽种子0..29, 成本0/0.25/0.5/1%.
本项: 门开vs门关二分(关日为反事实同口径事件, 实际不交易) 全期+三时代+逐年;
elig同层对照(门对全池的作用 vs 冷门特有); 差值t=入场日聚类CR
(se_diff=sqrt(se_on^2+se_off^2), 两组入场日不重叠; 跨入场日10日持有重叠相关未处理,
t偏大程度未核实); 日层Welch t(入场日为单位, 当日冷门/elig/冷门-elig净均值)作对照.
组合层仅复现门开基线分段/逐年+周t vs 主板等权毛(非472口径, 明标). 纸面不下单."""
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
    net=a-0.005; ct,se,G=cr_t(ev_cold,sel); ect,ese,eG=cr_t(ev_elig,sel)
    print(f"STRAT {label} sel_days={len(sel)} n={len(a)} entry_days={G} cand/sel_day={len(a)/max(len(sel),1):.2f} "
          f"gross_mean={a.mean()*100:+.3f}% gross_med={np.median(a)*100:+.3f}% net_mean={net.mean()*100:+.3f}% "
          f"net_med={np.median(net)*100:+.3f}% net_win={(net>0).mean()*100:.1f}% std={a.std(ddof=1)*100:.2f}% "
          f"cr_t={ct:+.2f} cr_se={se*100:.3f}% elig_n={len(e)} elig_gross_mean={e.mean()*100:+.3f}% "
          f"sel_diff_pp={(a.mean()-e.mean())*100:+.3f}",flush=True)
    return dict(label=label,n=len(a),net_mean=net.mean(),cr_t=ct,cr_se=se,elig_net_mean=e.mean()-0.005,elig_cr_se=ese,elig_cr_t=ect)

def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
ERAS=(("2018-20","2018-01-02","2020-12-31"),("2021-23","2021-01-01","2023-12-31"),
      ("2024-26","2024-01-01","2026-12-31"),("2021-26","2021-01-01","2026-12-31"),
      ("2018-26","2018-01-02","2026-12-31"))
era_days={}
for lab,a,b in ERAS:
    s0,e0=seg_bounds(a,b); era_days[lab]=np.arange(s0,e0+1)


def diff_line(tag,idx):
    on=idx[gate_open_entry[idx]]; off=idx[~gate_open_entry[idx]]
    r_on=stratum(f"{tag} gate_open",on)
    r_off=stratum(f"{tag} gate_closed_counterfactual",off)
    if r_on is None or r_off is None: return None
    d=r_on["net_mean"]-r_off["net_mean"]
    se_d=np.sqrt(r_on["cr_se"]**2+r_off["cr_se"]**2)
    de=r_on["elig_net_mean"]-r_off["elig_net_mean"]
    se_de=np.sqrt(r_on["elig_cr_se"]**2+r_off["elig_cr_se"]**2)
    did=(r_on["net_mean"]-r_on["elig_net_mean"])-(r_off["net_mean"]-r_off["elig_net_mean"])
    print(f"DIFF {tag} cold_on-off_pp={d*100:+.3f} cr_se={se_d*100:.3f}% cr_t={d/se_d:+.2f} "
          f"elig_on-off_pp={de*100:+.3f} elig_cr_t={de/se_de:+.2f} "
          f"did_cold_minus_elig_pp={did*100:+.3f} "
          f"gate_open_day_frac={len(on)/len(idx):.3f} open_days={len(on)} closed_days={len(off)}",flush=True)
    # 日层 Welch (入场日为单位)
    def day_series(sel):
        c=np.array([ev_cold[t].mean()-0.005 for t in sel if len(ev_cold[t]) and len(ev_elig[t])])
        e=np.array([ev_elig[t].mean()-0.005 for t in sel if len(ev_cold[t]) and len(ev_elig[t])])
        return c,e,c-e
    con,eon,don=day_series(on); coff,eoff,doff=day_series(off)
    parts=[]
    for nm,x,y in (("cold",con,coff),("elig",eon,eoff),("cold-elig",don,doff)):
        tt,pp=stats.ttest_ind(x,y,equal_var=False)
        parts.append(f"{nm} daymean_on={x.mean()*100:+.3f}% off={y.mean()*100:+.3f}% diff_pp={(x.mean()-y.mean())*100:+.3f} welch_t={tt:+.2f} p={pp:.4g}")
    print(f"DAYWELCH {tag} days_on={len(con)} days_off={len(coff)} | "+" | ".join(parts),flush=True)
    return dict(tag=tag,diff=d,cr_t=d/se_d,elig_diff=de,did=did,
                on=r_on["net_mean"],off=r_off["net_mean"])

print("\n=== A 门开vs门关二分: 全期+三时代+2021-26 ===")
era_diff={}
for lab,_,_ in (ERAS[4],ERAS[0],ERAS[1],ERAS[2],ERAS[3]):
    era_diff[lab]=diff_line(f"ERA {lab}",era_days[lab])

print("\n=== B 门开vs门关二分: 逐年 ===")
year_diff={}
for y in range(2018,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31")
    year_diff[y]=diff_line(f"YEAR {y}",np.arange(s0,e0+1))
yd=[v for v in year_diff.values() if v]
print(f"SIGN years_cold_diff_pos={sum(1 for v in yd if v['diff']>0)}/{len(yd)} "
      f"years_on_net_pos={sum(1 for v in yd if v['on']>0)}/{len(yd)} "
      f"years_off_net_pos={sum(1 for v in yd if v['off']>0)}/{len(yd)} "
      f"years_did_pos={sum(1 for v in yd if v['did']>0)}/{len(yd)} "
      f"median_year_diff_pp={np.median([v['diff'] for v in yd])*100:+.3f} "
      f"median_year_did_pp={np.median([v['did'] for v in yd])*100:+.3f}")
ed=[era_diff[k] for k in ("2018-20","2021-23","2024-26")]
print(f"SIGN eras_cold_diff_pos={sum(1 for v in ed if v['diff']>0)}/3 "
      f"eras_did_pos={sum(1 for v in ed if v['did']>0)}/3 "
      f"era_diff_pp="+",".join(f"{v['diff']*100:+.3f}" for v in ed)+
      f" era_did_pp="+",".join(f"{v['did']*100:+.3f}" for v in ed))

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


print("TRIALS 1 frozen rule; descriptive binary gate on/off strata: 5 era-windows + 9 years, each cold+elig+diff+day-Welch; 0 new parameter sets, 0 gate changes, 0 filter rules derived")
print("NOTE gate-closed events are counterfactual same-construction events (not traded); event n=stock-days overlapping (10d holds, consecutive entries), CR t clusters by entry day only, cross-day overlap unhandled -> diff t overstated, magnitude unverified; day-Welch also ignores cross-day overlap; 2018 warmup-truncated; 2026 partial to panel end; universe survivorship/delisted coverage unverified (551/547); slippage beyond 0.5% unverified; descriptive only, no gate change proposed. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
