"""573 冷门与W4同日重叠与固定50/50组合 (只描述, 不优化权重/不选最优). 纸面, 不下单.
冷门腿: 复用567引擎 BASE候选/门above/s=t-1信号t收盘买(跳封涨停)/持10日收盘卖(封跌停顺延)
 K=8八槽, 种子0..199; 腿逐日收益 = 200种子逐日收益的中位数(逐日收益中位口径, 非中位路径;
 故腿终值=该中位逐日收益复利, 与种子终值中位并列报告对照). 成本每笔往返 net=gross-C 于卖出日扣.
W4腿: 557 adj口径 funnel (前日adj涨停/前2日无/主板valid非ST价>=3/rp60<=0.5/开盘带[0.96,0.97]),
 入场日t开盘买, t+1收盘卖; 事件等权逐日收益: 当日活跃事件(入场日 open->close, 离场日
 close->close且卖出扣成本 net=gross-C)等权平均, 无活跃事件日现金0. 重叠日(前批离场+新批入场)
 同等权平均, 即逐日再平衡满仓口径.
组合: 固定50/50逐日再平衡 r=0.5*r_cold+0.5*r_w4. 成本三档0.25/0.5/1%按腿内交易扣.
对照: 主板等权(567 mret: 主板traded非|R|>25%日收益均值)."""
import os, hashlib, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
def manifest(f): print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
panel_f,bs_f=f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"
for f in (panel_f,bs_f): manifest(f)
d=np.load(panel_f,allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(bs_f,allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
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
BASE=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
S=di["2021-01-04"]; E=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_signal_days={int(above[S-1:E-1].sum())}")
cand=[None]*T; skip=0; denom=0
for t in range(max(S,1),E):
    if above[t-1]:
        bb=BASE[t-1]&traded[t]; denom+=int(bb.sum())
        idx=np.where(bb&~luS[t])[0]; skip+=int(bb.sum()-len(idx))
        if len(idx): cand[t]=idx
cold_days={t for t in range(S,E) if cand[t] is not None}
print(f"COLD cand_days={len(cold_days)} clean_cand={sum(len(cand[t]) for t in cold_days)} denom={denom} skip={skip} (567 target 741/5760/5893/133)")

# ---- W4 adj funnel (557) ----
valid=np.isfinite(C)&(np.abs(R)<=0.25)
LU=np.zeros_like(valid); rate=np.where(ISST[1:],0.05,0.10)
lim=np.floor(Cf[:-1]*(1+rate)*100+0.5)/100.0
LU[1:]=valid[1:]&np.isfinite(Cf[:-1])&(C[1:]>=lim-1e-9)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
w4=[]; stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band"],0)
for t in range(max(2,S),E):
    a=LU[t-1]; stages["lu_prev"]+=int(a.sum())
    a=a&~LU[t-2]; stages["no_lu_prev2"]+=int(a.sum())
    a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
    idx=np.where(a)[0]
    if len(idx):
        opx=O[t,idx]/Cf[t-1,idx]; keep=idx[(opx>=0.96)&(opx<=0.97)]
        stages["open_band"]+=int(len(keep)); w4 += [(t,int(i)) for i in keep]
w4_days={t for t,_ in w4}
print("W4_FUNNEL "+" ".join(f"{k}={v}" for k,v in stages.items())+f" signals={len(w4)} signal_days={len(w4_days)} (557 adj target 220/169)")

# ---- overlap ----
inter=cold_days&w4_days; union=cold_days|w4_days
same=[(t,i) for t,i in w4 if cand[t] is not None and i in set(cand[t].tolist())]
print(f"OVERLAP_DAYS cold={len(cold_days)} w4={len(w4_days)} inter={len(inter)} union={len(union)} "
      f"jaccard={len(inter)/len(union):.4f} inter_over_w4={len(inter)/len(w4_days):.4f} inter_over_cold={len(inter)/len(cold_days):.4f} "
      f"window_days={E-S+1} cold_share={len(cold_days)/(E-S+1):.4f} w4_share={len(w4_days)/(E-S+1):.4f} "
      f"expected_inter_if_indep={len(cold_days)*len(w4_days)/(E-S+1):.1f}")
print(f"OVERLAP_SAME_STOCK_DAY n={len(same)} days={len({t for t,_ in same})} of_w4_signals={len(same)/len(w4):.4f} "
      f"cold_cand_on_w4_days={sum(len(cand[t]) for t in w4_days if cand[t] is not None)}")
# yearly overlap
for y in range(2021,2027):
    cd={t for t in cold_days if days[t][:4]==str(y)}; wd={t for t in w4_days if days[t][:4]==str(y)}
    print(f"OVERLAP_YEAR {y} cold_days={len(cd)} w4_days={len(wd)} inter={len(cd&wd)}")

COSTS=[0.0025,0.005,0.01]; CLAB=["0.25%","0.5%","1%"]; ND=E-S+1
# ---- cold K=8 seeds daily eq ----
def run_cold(seeds,K=8,Hd=10):
    nc=len(COSTS); eqs=np.zeros((len(seeds),ND,nc)); occ=np.zeros((len(seeds),ND)); ntr=np.zeros(len(seeds))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed); cap=np.full((K,nc),1.0/K)
        hold=[-1]*K; ent=[0]*K; exd=[0]*K; tl=0
        for t in range(S,E+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    cap[j]*=(P[t,i]/P[ent[j],i]-np.array(COSTS)); tl+=1; hold[j]=-1
            if t<E and above[t-1] and cand[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}; cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[si,t-S]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eqs[si,t-S]=v.sum(0)
        ntr[si]=tl
    return eqs,occ,ntr
eqs,occ,ntr=run_cold(range(200))
print(f"COLD_K8 seeds=200 ntr_med={np.median(ntr):.0f} occ_mean={occ.mean():.3f} occ_med_day={np.median(np.median(occ,0)):.1f} "
      f"days_medocc_gt0={int((np.median(occ,0)>0).sum())}/{ND} days_medocc_eq8={int((np.median(occ,0)==8).sum())}")
cold_r=np.zeros((ND,len(COSTS)))  # index by t-S, [0]=0
seed_daily=np.zeros_like(eqs); seed_daily[:,1:,:]=eqs[:,1:,:]/eqs[:,:-1,:]-1
cold_r[1:]=np.median(seed_daily[:,1:,:],axis=0)
for ci,cl in enumerate(CLAB):
    fin=eqs[:,-1,ci]
    print(f"COLD_SEED_TERMINAL cost{cl} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"median_daily_compounded={np.prod(1+cold_r[1:,ci]):.4f}")

# ---- W4 daily ----
w4_r=np.zeros((ND,len(COSTS))); active=np.zeros(ND,int)
sealed_exit=sum(1 for t,i in w4 if dnS[t+1,i]); susp_exit=sum(1 for t,i in w4 if not traded[t+1,i])
for ci,c in enumerate(COSTS):
    ev={}
    for t,i in w4:
        f1=Cf[t,i]/O[t,i]; gross=Cf[t+1,i]/O[t,i]
        ev.setdefault(t,[]).append(f1-1)
        ev.setdefault(t+1,[]).append((gross-c)/f1-1)
    for t,rs in ev.items():
        if S<=t<=E: w4_r[t-S,ci]=float(np.mean(rs))
        if ci==0 and S<=t<=E: active[t-S]=len(rs)
print(f"W4_ACTIVE days={int((active>0).sum())}/{ND} entry_days={len(w4_days)} mean_active_events_on_active={active[active>0].mean():.3f} "
      f"max_active={active.max()} sealed_limitdown_exit={sealed_exit} suspended_exit={susp_exit} (次日收盘卖口径, 封跌停可执行性未核实)")
grosses=np.array([Cf[t+1,i]/O[t,i] for t,i in w4])
print(f"W4_EVENT gross_mean={grosses.mean():.4f} gross_med={np.median(grosses):.4f} win_gross_gt1={(grosses>1).mean():.4f}")

bench_r=np.zeros(ND); bench_r[1:]=mret[S+1:E+1]
wk_keys=[pd.Timestamp(days[S+k]).strftime("%G-%V") for k in range(ND)]
def summ(r,a=1,b=ND):  # r indexed t-S, returns a..b-1
    x=r[a:b]; eq=np.cumprod(1+x); pk=np.maximum.accumulate(np.concatenate([[1],eq]))
    mdd=float((np.concatenate([[1],eq])/pk-1).min())
    wk={}
    for k in range(a,b): wk[wk_keys[k]]=wk.get(wk_keys[k],1.0)*(1+r[k])
    wr=np.array(list(wk.values()))-1
    tstat=float(wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr)))) if len(wr)>1 and wr.std(ddof=1)>0 else float('nan')
    return float(eq[-1]) if len(eq) else 1.0,mdd,tstat,len(wr),float(x.mean()),float(x.std(ddof=1))
def line(lab,r,a=1,b=ND):
    f,m,t,nw,mu,sd=summ(r,a,b)
    print(f"{lab} terminal={f:.4f} MDD={m:.4f} weekly_t={t:.3f} nweeks={nw} daily_mean={mu:.6f} daily_sd={sd:.6f}")
    return f,m,t
for ci,cl in enumerate(CLAB):
    combo=0.5*cold_r[:,ci]+0.5*w4_r[:,ci]
    line(f"LEG cost{cl} cold_K8_median_daily",cold_r[:,ci])
    line(f"LEG cost{cl} w4_event_eq",w4_r[:,ci])
    line(f"COMBO5050 cost{cl}",combo)
line("BENCH main_equal_weight",bench_r)
# correlation (0.5% primary + all costs), full window returns k=1..ND-1
both_mask=(np.median(occ,0)>0)&(active>0); both_mask[0]=False
w4act_mask=active>0; w4act_mask[0]=False
for ci,cl in enumerate(CLAB):
    x,y=cold_r[1:,ci],w4_r[1:,ci]
    xb,yb=cold_r[both_mask,ci],w4_r[both_mask,ci]
    print(f"CORR cost{cl} full_n={len(x)} pearson={np.corrcoef(x,y)[0,1]:.4f} spearman={stats.spearmanr(x,y).statistic:.4f} "
          f"both_invested_n={int(both_mask.sum())} pearson_both={np.corrcoef(xb,yb)[0,1]:.4f} spearman_both={stats.spearmanr(xb,yb).statistic:.4f} "
          f"w4_active_n={int(w4act_mask.sum())} cold_sd_full={x.std(ddof=1):.6f} w4_sd_full={y.std(ddof=1):.6f} "
          f"cold_sd_both={xb.std(ddof=1):.6f} w4_sd_both={yb.std(ddof=1):.6f}")
# segments & yearly at 0.5% (+ combo all costs in segments)
segs=[("2021-2023",S,max(i for i,x in enumerate(days) if x<="2023-12-31")),
      ("2024-2026",min(i for i,x in enumerate(days) if x>="2024-01-01"),E)]
for lab,a,b in segs:
    print(f"SEGMENT {lab} {days[a]}..{days[b]}")
    for ci,cl in enumerate(CLAB):
        line(f"  COMBO5050 cost{cl}",0.5*cold_r[:,ci]+0.5*w4_r[:,ci],max(a-S,1),b-S+1)
    line("  cold cost0.5%",cold_r[:,1],max(a-S,1),b-S+1)
    line("  w4 cost0.5%",w4_r[:,1],max(a-S,1),b-S+1)
    line("  bench",bench_r,max(a-S,1),b-S+1)
    m=np.zeros(ND,bool); m[max(a-S,1):b-S+1]=True
    print(f"  corr_full_seg pearson={np.corrcoef(cold_r[m,1],w4_r[m,1])[0,1]:.4f} n={int(m.sum())} "
          f"corr_both pearson={np.corrcoef(cold_r[m&both_mask,1],w4_r[m&both_mask,1])[0,1]:.4f} n_both={int((m&both_mask).sum())}")
for y in range(2021,2027):
    idx=[k for k in range(ND) if days[S+k][:4]==str(y)]
    a,b=max(idx[0],1),idx[-1]+1
    print(f"YEAR {y} {days[S+idx[0]]}..{days[S+idx[-1]]}")
    line("  combo cost0.5%",0.5*cold_r[:,1]+0.5*w4_r[:,1],a,b)
    line("  cold cost0.5%",cold_r[:,1],a,b)
    line("  w4 cost0.5%",w4_r[:,1],a,b)
    line("  bench",bench_r,a,b)
print("TRIALS 1 fixed 50/50 only (no weight scan/selection); cold K8 seeds0-199 median-daily, W4 adj220; rule family ~15000 sets unverified")
print("NOTE cold leg = median of 200 seeds' daily returns (not a single executable path; seed dispersion in COLD_SEED_TERMINAL); "
      "W4 overlapping cohorts equal-weighted daily (full investment whenever active, capital reuse assumed); "
      "cost additive roundtrip gross-C both legs, real slippage/impact/auction fill unverified; Cf dividend unverified; "
      "weekly t = ISO-week compounded returns, weeks not independent (overlapping holds) so t overstated, descriptive only. Paper only.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
