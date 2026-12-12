"""533 冷门池与前期涨幅: 近20/60日涨跌幅固定分档, 找收益来源.

基线 = 518 干净口径原样 (478/497/518, 0.5% 终值中位 1.9264), 不改规则.
前期涨幅只用信号日 s 及以前: r20=Cf[s]/Cf[s-20]-1, r60=Cf[s]/Cf[s-60]-1
(Cf 前向填充收盘, 与基线 r20 同定义; s=t-1, 入场 t 收盘, 无前视).
分档预先固定 (写死在本文件, 看结果前定): 
  r20: <-10%, [-10,-5), [-5,0), [0,5), [5,10), >=10%
  r60: <-20%, [-20,-10), [-10,0), [0,10), [10,20), >=20%
共 12 档全列, 不选最优、不扫边界; 多重检验 Holm/Bonferroni 校正 12 档.
注意基线 mask 已含 r20 分位>0.6, r20 左尾被构造截断, 分档只在候选内解读.
每档臂 = 候选限制在该档, 其余 (门/8槽/持10/跳封涨停/顺延) 全同基线.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
r60 = np.full_like(C, np.nan); r60[60:] = Cf[60:]/Cf[:-60]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = (elig & (pr > 0.6)) & (elig & (pa <= 0.2)) & (elig & (po <= 0.2))
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1}")
cand = [None]*T; cand_rand = [None]*T; gate = np.zeros(T, bool)
skip = denom = 0
for t in range(S, E+1):
    gate[t] = above[t-1]
    if above[t-1]:
        b = mask[t-1] & traded[t]
        denom += int(b.sum()); skip += int(b.sum()-int((b & ~luS[t]).sum()))
        idx = np.where(b & ~luS[t])[0]
        if len(idx): cand[t] = idx
        ridx = np.where(elig[t-1] & traded[t] & ~luS[t])[0]
        if len(ridx): cand_rand[t] = ridx
tot = sum(len(cand[t]) for t in range(S, E+1) if cand[t] is not None)
cand_days = sum(1 for t in range(S, E+1) if cand[t] is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} mask={int(mask[S-1:E].sum())} cand_days={cand_days} elig_stockdays={int(elig[S-1:E].sum())}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
gone = main & (last_tr < E-20)
gone_cand = sum(int(gone[cand[t]].sum()) for t in range(S, E+1) if cand[t] is not None)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} cand_from_gone={gone_cand} (delisted vs long-suspension not distinguished, unverified)")

# ---- fixed bins (predeclared) ----
BINS = {
 "r20": ([-np.inf,-0.10,-0.05,0.0,0.05,0.10,np.inf],
         ["r20<-10%","r20[-10,-5)%","r20[-5,0)%","r20[0,5)%","r20[5,10)%","r20>=10%"], r20),
 "r60": ([-np.inf,-0.20,-0.10,0.0,0.10,0.20,np.inf],
         ["r60<-20%","r60[-20,-10)%","r60[-10,0)%","r60[0,10)%","r60[10,20)%","r60>=20%"], r60),
}
bin_cand = {}; bin_n = {}; bin_days = {}
for key,(edges,labels,arr) in BINS.items():
    for bi,lab in enumerate(labels):
        cc = [None]*T; n=0; nd=0
        for t in range(S, E+1):
            if cand[t] is None: continue
            v = arr[t-1, cand[t]]  # signal day s=t-1 only
            sel = cand[t][(v>=edges[bi]) & (v<edges[bi+1])]
            if len(sel): cc[t]=sel; n+=len(sel); nd+=1
        bin_cand[lab]=cc; bin_n[lab]=n; bin_days[lab]=nd
        print(f"BIN {lab} cand={n} share={n/tot:.4f} cand_days={nd}")
# candidate prior-return distribution
for key,(edges,labels,arr) in BINS.items():
    vals = np.concatenate([arr[t-1, cand[t]] for t in range(S,E+1) if cand[t] is not None])
    qs = np.percentile(vals,[5,10,25,50,75,90,95])
    print(f"DIST {key} n={len(vals)} nan={int(np.isnan(vals).sum())} p5/p10/p25/med/p75/p90/p95=" +
          "/".join(f"{q*100:.2f}%" for q in qs) + f" share_neg={np.mean(vals<0):.4f} mean={vals.mean()*100:.2f}%")
# elig-universe prior return for context (signal days, gate irrelevant)
for key,(edges,labels,arr) in BINS.items():
    vals = arr[S-1:E][elig[S-1:E]]
    print(f"DIST_ELIG {key} n={len(vals)} med={np.nanmedian(vals)*100:.2f}% share_neg={np.nanmean(vals<0):.4f}")

def run_port(cand_, gate_, seeds, start, end, K=8, Hd=10, costs=(0.0,0.0025,0.005,0.01)):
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
            if t<end and gate_[t] and cand_[t] is not None and len(cand_[t]):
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
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
# 472 baseline
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1)
r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
months={}
for t in range(S,E):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    if not len(idx) or not len(nxt): continue
    w=np.zeros(N); w[idx]=(1.0/len(idx))*(1+R[t,idx])/(1+r_b[t])
    tgt=np.zeros(N); tgt[nxt]=1.0/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def base_curve(rate,start,end):
    eq=np.ones(end-start+1); v=1.0
    for i,t in enumerate(range(start,end+1)):
        v*=(1+r_b[t])
        if t==end or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
yrs=np.array([int(x[:4]) for x in days])
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate,S,E); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021,2027)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
def weekly_map(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
def wk_seedmean(curves_ci,start,end):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    dd=days[start+1:end+1]
    wk=np.array([list(weekly_map(dd,lr[i]).values()) for i in range(lr.shape[0])])
    return wk.mean(0)
def wk_base(rate,start,end):
    lr=np.diff(np.log(base_curve(rate,start,end)))
    return np.array(list(weekly_map(days[start+1:end+1],lr).values()))
def tstat(ex):
    if len(ex)<3 or np.std(ex,ddof=1)==0: return float("nan"),float("nan")
    tt,pp=stats.ttest_1samp(ex,0); return float(tt),float(pp)
def holm(ps):
    ps=np.array(ps,float); k=len(ps); o=np.argsort(ps); adj=np.empty(k); run=0.0
    for rank,idx in enumerate(o):
        run=max(run,(k-rank)*ps[idx]); adj[idx]=min(1.0,run)
    return adj

arms = [("BASELINE",cand)] + [(lab,bin_cand[lab]) for _,(_,labels,_) in BINS.items() for lab in labels]
results={}
for name,cc in arms:
    o=run_port(cc,gate,range(30),S,E); results[name]=o
    for ci,c in enumerate(COSTS):
        print(f"FULL {name} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}",flush=True)
rand=run_port(cand_rand,gate,range(1000,1030),S,E)
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
wk_base_gross=wk_base(0.0,S,E); wk_base_05=wk_base(0.005,S,E)
wk_rand=wk_seedmean(rand["curves"][:,:,2],S,E)
wk={name:wk_seedmean(results[name]["curves"][:,:,2],S,E) for name,_ in arms}
print(f"WEEKS n={len(wk_base_gross)}")
bin_names=[n for n,_ in arms[1:]]
# weekly t: each bin vs baseline / vs base gross / vs random; Holm over 12 bins each family
for ctrl_name,ctrl in (("BASE472_gross",wk_base_gross),("BASELINE",wk["BASELINE"]),("RANDOM",wk_rand)):
    rows=[]
    for name in ["BASELINE"]+bin_names:
        ex=wk[name]-ctrl; tt,pp=tstat(ex)
        rows.append((name,ex.mean()*100,tt,pp,int((ex>0).sum())))
    adj=holm([r[3] for r in rows[1:]])
    for i,(name,mu,tt,pp,win) in enumerate(rows):
        extra=f" holm12_p={adj[i-1]:.4f} bonf12_p={min(1.0,12*pp):.4f}" if i>0 else ""
        print(f"WEEKLY {name}@0.5% vs {ctrl_name}: n={len(wk_base_gross)} excess_mean={mu:.4f}% t={tt:.2f} p={pp:.4f} win={win}/{len(wk_base_gross)}{extra}")
# segments + years (standalone, 0.5% med; years baseline+bins basket below)
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0,e0=seg_bounds(a,b)
    for name,cc in arms:
        o=run_port(cc,gate,range(30),s0,e0)
        print(f"SEGMENT {seg} {name} {days[s0]}..{days[e0]} standalone 0.5%: {summ(o,2)} occ={o['occ'].mean():.2f}",flush=True)
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o=run_port(cand,gate,range(30),s0,e0)
    print(f"YEAR {y} BASELINE {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)

# ---- event basket: every clean candidate, entry t close, exit t+10 extend dn/susp, cap E ----
def basket(cc):
    rows=[]  # (entry_t, gross)
    for t in range(S,E+1):
        if cc[t] is None: continue
        for i in cc[t]:
            ex=t+10
            while ex<E and not (traded[ex,i] and not dnS[ex,i]): ex+=1
            ex=min(ex,E)
            rows.append((t,float(P[ex,i]/P[t,i])))
    return rows
base_rows=basket(cand)
tot_excess=sum(g-1-0.005 for _,g in base_rows)
print(f"BASKET_TOTAL n={len(base_rows)} sum_net_excess@0.5%={tot_excess:.4f} (units: sum of per-trade net returns)")
ev_p=[]
for name,cc in arms:
    rows=basket(cc); g=np.array([x[1] for x in rows]); tt=[x[0] for x in rows]
    if len(g)==0:
        print(f"BASKET {name} n=0"); ev_p.append(1.0); continue
    # weekly mean net (weeks with >=1 candidate), t vs 0
    wkmap={}
    for t,gg in rows:
        kk=dt.date.fromisoformat(days[t]).isocalendar()[:2]
        wkmap.setdefault(kk,[]).append(gg-1-0.005)
    wmean=np.array([np.mean(v) for v in wkmap.values()])
    tt_s,pp_s=tstat(wmean)
    if name!="BASELINE": ev_p.append(pp_s)
    seg=[]
    for a,b in (("2021-01-04","2023-12-29"),("2024-01-02","2026-11-30")):
        s0,e0=seg_bounds(a,b); gg=np.array([x[1] for x in rows if s0<=x[0]<=e0])
        seg.append(f"n={len(gg)} net_mean@0.5%={(gg.mean()-1.005)*100:.4f}%" if len(gg) else "n=0")
    yr=[]
    for y in range(2021,2027):
        gg=np.array([x[1] for x in rows if int(days[x[0]][:4])==y])
        yr.append(f"y{y}:n={len(gg)},{(gg.mean()-1.005)*100:.2f}%" if len(gg) else f"y{y}:n=0")
    trim=np.sort(g)[:max(1,int(len(g)*0.95))] if len(g)>=20 else g
    print(f"BASKET {name} n={len(g)} share={len(g)/len(base_rows):.4f} "
          f"net_mean@0.25%={(g.mean()-1.0025)*100:.4f}% net_mean@0.5%={(g.mean()-1.005)*100:.4f}% net_mean@1%={(g.mean()-1.01)*100:.4f}% "
          f"net_med@0.5%={(np.median(g)-1.005)*100:.4f}% win@0.5%={np.mean(g-0.005>1):.4f} "
          f"contrib_share_of_total_excess={sum(g-1-0.005)/tot_excess:.4f} trim_top5pct_net_mean@0.5%={(trim.mean()-1.005)*100:.4f}% "
          f"weekly_mean_t={tt_s:.2f} weekly_p={pp_s:.4f} nweeks={len(wmean)} seg21-23[{seg[0]}] seg24-26[{seg[1]}] "+" ".join(yr))
adj=holm(ev_p)
for name,a,p in zip(bin_names,adj,ev_p):
    print(f"BASKET_HOLM {name} weekly_p={p:.4f} holm12_p={a:.4f} bonf12_p={min(1.0,12*p):.4f}")
# rank correlation prior vs forward (pooled candidates, overlapping, descriptive)
for key,(edges,labels,arr) in BINS.items():
    xs=[]; ys=[]
    for t in range(S,E+1):
        if cand[t] is None: continue
        for i in cand[t]:
            ex=t+10
            while ex<E and not (traded[ex,i] and not dnS[ex,i]): ex+=1
            xs.append(arr[t-1,i]); ys.append(float(P[min(ex,E),i]/P[t,i])-1-0.005)
    rho,pp=stats.spearmanr(xs,ys)
    print(f"SPEARMAN {key}_signal_vs_fwd10_net n={len(xs)} rho={rho:.4f} p={pp:.4g} (overlapping holds, p overstated)")
print("TRIALS 12 fixed bin arms (6 r20 + 6 r60, predeclared edges, no boundary search, no best-pick) + baseline + random; "
      "x3 costs(+gross); Holm/Bonferroni over 12 per family; predecessor search ~15000 sets not erased by this item")
print("ROLLING no parameter fitted in this item (edges fixed a priori); yearly standalone + basket-by-year are pseudo-OOS descriptive, "
      "cold rule itself selected on full sample, true rolling OOS = none")
print("NOTE r20 binning inside candidate pool already truncated by mask pr>0.6 (r20 top-40% of elig); "
      "bin arms with few candidates suffer cash drag (occ printed), terminal not comparable as pure alpha; "
      "basket overlapping holds not independent; Cf split-adjusted only, dividend unverified; earnings-loss gate not in code; "
      "slippage beyond cost unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
