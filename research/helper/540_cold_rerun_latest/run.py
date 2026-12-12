"""540 数据补齐后复跑: 519后用最新交易日重跑冷门池全表并对比旧值.
先核数据新鲜度: 面板cache_full5_v2.npz最后日 + daily_bs.parquet最后日(519结论:
parquet止2026-12-09, 缺12-10/12-11本地补不了). 若最新日未变, 同窗
2021-01-04..2026-11-30按536的A1干净口径复跑全表=同值验证, 不编新数据.
口径(536 A1=478/497基线): 主板含退市, PIT isST, 上市>=120日, 价>=3,
近60日无|R|>25%; 信号s=t-1 elig[s]内 r20分位>0.6 & amt20分位<=0.2 &
off60分位<=0.2, 门above[s], t收盘买跳封涨停/停牌, 持10日收盘卖
(封跌停/停牌顺延), 8槽等权, 种子0..29, 往返逐笔扣成本.
全表: 终值三档成本/回撤/周t/两段/逐年/对照随机+472等权/滚动OOS(505的
27组x3窗真滚动选参+冻结伪OOS). 旧值引478/536/505 report, 逐项打印差值."""
import os, hashlib, datetime as dt, time, itertools
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
print(f"PANEL_LAST T={T} N={N} {days[0]}..{days[-1]} last5={days[-5:]}")
# daily_bs.parquet 新鲜度 (519: 止2026-12-09, 缺12-10/12-11)
pq_path=f"{W}/data/daily_bs.parquet"
print(f"MANIFEST {pq_path} bytes={os.path.getsize(pq_path)} mtime={dt.datetime.fromtimestamp(os.path.getmtime(pq_path)).isoformat()}")
try:
    import pyarrow.parquet as pq, pyarrow.compute as pc
    f=pq.ParquetFile(pq_path); tab=f.read(columns=["date"])
    print(f"PARQUET_LAST rows={f.metadata.num_rows} {pc.min(tab['date']).as_py()}..{pc.max(tab['date']).as_py()}")
except Exception as e:
    print(f"PARQUET_LAST unverified (pyarrow unavailable: {e}); 519 recorded max=2026-12-09")
print("DATA_GAP 2026-12-10/2026-12-11 absent from panel(<=2026-12-08) and parquet(<=2026-12-09) per 519; "
      "latest day unchanged since 519 -> rerun is same-window same-value verification, no new data fabricated")
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
S,E=di["2021-01-04"],di["2026-11-30"]
gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
gone=main&(last_tr<E-20)
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())} main={int(main.sum())} delist_proxy={int(gone.sum())} (unverified distinction)")
def make_cand(mask):
    cand=[None]*T; skip=denom=0
    for t in range(S,E):
        if above[t-1]:
            b=mask[t-1]&traded[t]; denom+=int(b.sum())
            idx=np.where(b&~luS[t])[0]; skip+=int(b.sum()-len(idx))
            if len(idx): cand[t]=idx
    return cand,denom,skip
def run_port(cand_,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01)):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1))
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(P[t,i]/P[ent[j],i]-costs); tl+=1; hold[j]=-1
            if t<end and gate[t] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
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
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ)
COSTS=["0%","0.25%","0.5%","1%"]
def med(o,ci): return float(np.median(o["fin"][:,ci]))
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
# 472 baseline (536同款)
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1)
r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
months={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
    tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate,start=S,end=E):
    eq=np.ones(end-start+1); v=1.0
    for i,t in enumerate(range(start,end+1)):
        v*=(1+r_b[t])
        if t==end or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
yrs=np.array([int(x[:4]) for x in days])
base_old={0.0:1.3380,0.0025:1.2898,0.005:1.2434,0.01:1.1554}
base_new={}
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    base_new[rate]=float(eq[-1])
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021,2027)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} old={base_old[rate]:.4f} diff={eq[-1]-base_old[rate]:+.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
dd=days[S+1:E+1]
def wk_seedmean(curves_ci,dates=dd):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    wk=np.array([list(weekly(dates,lr[i]).values()) for i in range(lr.shape[0])])
    return wk.mean(0)
def wk_base(rate,start=S,end=E):
    return np.array(list(weekly(days[start+1:end+1],np.diff(np.log(base_curve(rate,start,end)))).values()))
def tline(label,ex,old_t=None):
    tt,pp=stats.ttest_1samp(ex,0)
    extra=f" old_t={old_t:.2f} diff_t={tt-old_t:+.2f}" if old_t is not None else ""
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}{extra}")
    return float(tt),float(pp)
# 冷门基线 A1
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cand,denom,skip=make_cand(mask)
tot=sum(len(c) for c in cand if c is not None)
print(f"FUNNEL elig={int(elig[S-1:E-1].sum())} mask={int(mask[S-1:E-1].sum())} clean_cand={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)} (old mask=8423 cand=5760 denom=5893 skip=133)")
full=run_port(cand,range(30))
old_full={0:(2.9473,None,None,None),1:(2.3819,2.0823,2.7431,-0.2169),2:(1.9264,1.6831,2.2308,-0.2457),3:(1.2667,1.0987,1.4682,-0.3302)}
for ci,c in enumerate(COSTS):
    f=full["fin"][:,ci]; om,op10,op90,omdd=old_full[ci]
    print(f"FULL cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f} | OLD med={om:.4f} diff_med={np.median(f)-om:+.4f}"
          +(f" diff_p10={np.percentile(f,10)-op10:+.4f} diff_p90={np.percentile(f,90)-op90:+.4f} diff_mdd={np.median(full['mdd'][:,ci])-omdd:+.4f}" if op10 else ""),flush=True)
# 随机对照
cand_rand=[None]*T
for t in range(S,E):
    if above[t-1]:
        ridx=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(ridx): cand_rand[t]=ridx
rand=run_port(cand_rand,range(1000,1030))
old_rand={1:1.3261,2:1.0277,3:0.6161}
for ci,c in enumerate(COSTS):
    extra=f" old_med={old_rand[ci]:.4f} diff={med(rand,ci)-old_rand[ci]:+.4f}" if ci in old_rand else ""
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}{extra}",flush=True)
wk=wk_seedmean(full["curves"][:,:,2]); wk_rand=wk_seedmean(rand["curves"][:,:,2])
tline("WEEKLY cold@0.5% vs BASE_gross",wk-wk_base(0.0),old_t=0.83)
tline("WEEKLY cold@0.5% vs BASE_0.5%",wk-wk_base(0.005),old_t=0.99)
tline("WEEKLY cold@0.5% vs RANDOM_0.5%",wk-wk_rand,old_t=1.81)
# 两段 + 逐年
old_seg={("2021-23",1):1.2117,("2021-23",2):1.0942,("2021-23",3):0.8919,
         ("2024-26",1):1.9557,("2024-26",2):1.7523,("2024-26",3):1.4059}
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0,e0=seg_bounds(a,b); o=run_port(cand,range(30),start=s0,end=e0)
    print(f"SEGMENT {seg} standalone: "+" | ".join(f"{c} {summ(o,ci)} diff_med={med(o,ci)-old_seg[(seg,ci)]:+.4f}" for ci,c in enumerate(COSTS) if ci>0),flush=True)
old_yr={2021:0.9793,2022:1.0331,2023:1.0384,2024:1.2520,2025:1.4597,2026:1.0204}
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o=run_port(cand,range(30),start=s0,end=e0)
    print(f"YEAR {y} {days[s0]}..{days[e0]} standalone 0.5%: {summ(o,2)} occ={o['occ'].mean():.2f} old_med={old_yr[y]:.4f} diff={med(o,2)-old_yr[y]:+.4f}",flush=True)
# 滚动OOS (505: 27组x3窗, 训练0.5%终值中位选参)
GRID=list(itertools.product((0.5,0.6,0.7),(0.15,0.2,0.25),(0.15,0.2,0.25))); FROZEN=(0.6,0.2,0.2)
cands={}
for g in GRID:
    cands[g],_,_=make_cand(elig&(pr>g[0])&(pa<=g[1])&(po<=g[2]))
def yr_range(y):
    s0=S if y==2021 else di[next(x for x in days if x>=f"{y}-01-01")]
    e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
    return s0,e0
old_sel={2024:1.1428,2025:1.1069,2026:0.9828}; old_fro={2024:1.2520,2025:1.4597,2026:1.0204}
sel_meds=[]; fro_meds=[]; pooled={0.0:[],0.005:[]}; pooled_f={0.0:[],0.005:[]}
for tr_y,te_y in ((2021,2024),(2022,2025),(2023,2026)):
    tr_s,_=yr_range(tr_y); _,tr_e=yr_range(tr_y+2); te_s,te_e=yr_range(te_y)
    train_med={g:med(run_port(cands[g],range(30),start=tr_s,end=tr_e),2) for g in GRID}
    ranked=sorted(train_med.items(),key=lambda kv:-kv[1]); sel=ranked[0][0]
    fro_rank=[g for g,_ in ranked].index(FROZEN)+1
    print(f"ROLLING train {days[tr_s]}..{days[tr_e]} test{te_y} selected={sel} train_med={train_med[sel]:.4f} frozen_train={train_med[FROZEN]:.4f} frozen_rank={fro_rank}/27",flush=True)
    for lab,g,pool,old in (("SELECTED",sel,pooled,old_sel[te_y]),("FROZEN",FROZEN,pooled_f,old_fro[te_y])):
        o=run_port(cands[g],range(30),start=te_s,end=te_e)
        (sel_meds if lab=="SELECTED" else fro_meds).append(med(o,2))
        print(f"ROLLING_TEST {te_y} {lab} {g}: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS) if ci>0)
              +f" old_med05={old:.4f} diff={med(o,2)-old:+.4f}",flush=True)
        w=wk_seedmean(o["curves"][:,:,2],dates=days[te_s+1:te_e+1])
        for rate in (0.0,0.005):
            ex=w-wk_base(rate,te_s,te_e); pool[rate].extend(ex.tolist())
            tline(f"ROLLING_WEEKLY test{te_y} {lab}@0.5% vs BASE_{rate}",ex)
print(f"ROLLING_POOLED selected_meds={[round(x,4) for x in sel_meds]} product={np.prod(sel_meds):.4f} old_product=1.2432 diff={np.prod(sel_meds)-1.2432:+.4f}")
print(f"ROLLING_POOLED frozen_meds={[round(x,4) for x in fro_meds]} product={np.prod(fro_meds):.4f} old_product=1.8647 diff={np.prod(fro_meds)-1.8647:+.4f}")
for lab,pool,old_t in (("SELECTED_true_rolling",pooled,0.31),("FROZEN_pseudo",pooled_f,1.43)):
    for rate in (0.0,0.005):
        tline(f"ROLLING_WEEKLY_POOLED {lab}@0.5% vs BASE_{rate}",np.array(pool[rate]),old_t=old_t if rate==0 else None)
print("TRIALS 1 frozen calibre x3 costs(+gross) + segments/years standalone + 1 random control 30 seeds + rolling 27 combos x3 train windows (81 evals)+3 selected+3 frozen tests; no new params, no selection beyond predeclared 505 rule; rule family full-sample history ~15000 sets (unverified count)")
print("NOTE data NOT supplemented since 519: panel last 2026-12-08, parquet last 2026-12-09, 2026-12-10/11 still missing unverified; "
      "same-window rerun = same-value verification only, NOT a latest-day update; segments/years/frozen=pseudo-OOS; slippage/Cf dividend/delist truth unverified. Paper only, no orders, no push.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
