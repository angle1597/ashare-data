"""517 冷门池中位数口径复核: 30种子分布/逐票贡献/去单票 (497干净口径, 基线0.5%中位1.9264)."""
# Contribution (0.5%): trade dollar P&L = slot capital before exit x (gross-cost-1); sums exactly to terminal-1.
# Exact leave-one-stock-out = rerun banning that symbol from candidates (replacement picks allowed); accounting LOO = terminal minus that symbol P&L (no replacement/compounding change).

import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
assert list(bs["days"])==days and list(bs["syms"])==syms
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
G=[elig&(pr>0.6),elig&(pa<=0.2),elig&(po<=0.2)]
mask=G[0]&G[1]&G[2]
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
ma120=pd.Series(lvl).rolling(120).mean().values; bull=lvl>ma120  # regime known at day close; weekly label uses prior trading day
di={x:i for i,x in enumerate(days)}
S,E=di["2021-01-04"],di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
base_n=int(elig[S-1:E-1].sum())
print(f"FUNNEL elig_signal_stockdays={base_n} per_day={base_n/(E-S-1):.1f}")
for i,nm in enumerate(["G1_r20>0.6","G2_amt20<=0.2","G3_off60<=0.2"]):
    pas=int(G[i][S-1:E-1].sum()); print(f"FUNNEL {nm} pass={pas} share={pas/base_n:.4f}")
print(f"FUNNEL mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
gone=main&(last_tr<E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")
cand=[None]*T; cand_rand=[None]*T; gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]
skip=0; denom=0
for t in range(S,E):
    if above[t-1]:
        b=mask[t-1]&traded[t]; denom+=int(b.sum())
        idx=np.where(b&~luS[t])[0]; skip+=int(b.sum()-len(idx))
        if len(idx): cand[t]=idx
        rb=elig[t-1]&traded[t]&~luS[t]
        ridx=np.where(rb)[0]
        if len(ridx): cand_rand[t]=ridx
tot=sum(len(c) for c in cand if c is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} cand_from_gone={sum(int(gone[c].sum()) for c in cand if c is not None)}")
print(f"FUNNEL RANDOM elig_pool_gate_days_cells={sum(len(c) for c in cand_rand if c is not None)}")

def run_port(cand_,gate_,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01),banned=None,banned_syms=None):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); alltrades=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; ban=[False]*K; ent_w=[0.0]*K
        eq=np.zeros((end-start+1,nc)); tl=0; trades=[]
        bset=banned[si] if banned is not None else set()
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]
                    mult=np.ones(nc) if ban[j] else (gross-costs)
                    _capb=float(cap[j,2]); cap[j]*=mult; tl+=1
                    trades.append(dict(entry=ent[j],exit=t,sym=i,slot=j,gross=float(gross),banned=bool(ban[j]),cap_before05=_capb,profit05=float(_capb*(gross-0.005-1.0)),entry_weight05=float(ent_w[j])))
                    hold[j]=-1; ban[j]=False
            if t<end and gate_[t] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held and (banned_syms is None or int(i) not in banned_syms)]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        _v=cap[:,2].copy()
                        for _j in range(K):
                            if hold[_j]>=0: _v[_j]=cap[_j,2]*P[t,hold[_j]]/P[ent[_j],hold[_j]]
                        _eq=float(_v.sum())
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; ban[j]=(t,int(i)) in bset; ent_w[j]=float(cap[j,2]/_eq) if _eq>0 else 0.0
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0 and not ban[j]: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl; alltrades.append(trades)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,trades=alltrades)
COSTS=["0%","0.25%","0.5%","1%"]
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
# 472 baseline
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
def base_curve(rate):
    eq=np.ones(E-S+1); v=1.0
    for i,t in enumerate(range(S,E+1)):
        v*=(1+r_b[t])
        if t==E or days[t+1][:7]!=days[t][:7]: v*=(1-rate*months.get(days[t][:7],0.0))
        eq[i]=v
    return eq
yrs=np.array([int(x[:4]) for x in days])
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021,2027)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} term_excl_first={eq[-1]/eq[0]:.4f} {yr}")
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
dd=days[S+1:E+1]
def wk_seedmean(curves_ci):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    wk=np.array([list(weekly(dd,lr[i]).values()) for i in range(lr.shape[0])])
    keys=list(weekly(dd,lr[0]).keys())
    return keys,wk.mean(0),wk
def wk_base(rate):
    lr=np.diff(np.log(base_curve(rate)))
    return np.array(list(weekly(dd,lr).values()))
def tline(label,ex):
    if len(ex)<3 or np.std(ex,ddof=1)==0:
        print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% t=NA"); return
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
full=run_port(cand,gate,range(30))
for ci,c in enumerate(COSTS):
    print(f"FULL CLEAN cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}",flush=True)
rand=run_port(cand_rand,gate,range(1000,1030))
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
keys,wk,wk_all=wk_seedmean(full["curves"][:,:,2])
_,wk_rand,_=wk_seedmean(rand["curves"][:,:,2])
for lab,wb in (("BASE_gross",wk_base(0.0)),("BASE_0.5%",wk_base(0.005)),("RANDOM_0.5%",wk_rand)):
    print(f"WEEKLY CLEAN@0.5% vs {lab} strat_wk_mean={wk.mean()*100:.4f}% ctrl_wk_mean={wb.mean()*100:.4f}%")
    tline(f"WEEKLY CLEAN@0.5% vs {lab}",wk-wb)
# trade count / independent weeks
all_e=[tr["entry"] for trs in full["trades"] for tr in trs]
print(f"TRADES total_all_seeds={len(all_e)} per_seed_med={int(np.median(full['ntr']))} entry_weeks_unique={len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in all_e))} signal_gate_days={int(gate[S:E].sum())}")


# ---- 517: 30-seed distribution (mean vs median, skew) ----
for ci,c in enumerate(COSTS):
    f=full["fin"][:,ci]
    print(f"DIST CLEAN cost={c}: nseeds={len(f)} mean={f.mean():.4f} med={np.median(f):.4f} mean_minus_med={f.mean()-np.median(f):+.4f} mean_over_med={f.mean()/np.median(f):.4f} p10={np.percentile(f,10):.4f} p25={np.percentile(f,25):.4f} p75={np.percentile(f,75):.4f} p90={np.percentile(f,90):.4f} min={f.min():.4f} max={f.max():.4f} std={f.std(ddof=1):.4f} iqr={np.percentile(f,75)-np.percentile(f,25):.4f} skew={stats.skew(f,bias=False):.4f} skew_log={stats.skew(np.log(f),bias=False):.4f} share_gt2={np.mean(f>2):.4f} share_gt1={np.mean(f>1):.4f} trim_mean_drop_minmax={np.sort(f)[1:-1].mean():.4f}")
    print(f"DIST_SEEDS cost={c}: "+" ".join(f"{x:.4f}" for x in f))
for ci,c in enumerate(COSTS):
    f=rand["fin"][:,ci]
    print(f"DIST RANDOM cost={c}: mean={f.mean():.4f} med={np.median(f):.4f} mean_minus_med={f.mean()-np.median(f):+.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} skew={stats.skew(f,bias=False):.4f}")
# ---- 517: per-symbol contribution concentration at 0.5% ----
from collections import defaultdict
per_seed_sym=[]; pooled=defaultdict(float); pooled_n=defaultdict(int); pooled_seeds=defaultdict(set)
max_check=0.0; topk_net={1:[],3:[],5:[],10:[]}; topk_pos={1:[],3:[],5:[],10:[]}
distinct=[]; max_n_sym=[]; hhi_pos=[]; eff_n=[]; acct_loo_best=[]; acct_loo_worst=[]
trade_top={1:[],5:[]}; weights=[]; capb=[]; sens10=[]
for si,trs in enumerate(full["trades"]):
    agg=defaultdict(float); cnt=defaultdict(int)
    for tr in trs:
        agg[tr["sym"]]+=tr["profit05"]; cnt[tr["sym"]]+=1
        pooled[tr["sym"]]+=tr["profit05"]; pooled_n[tr["sym"]]+=1; pooled_seeds[tr["sym"]].add(si)
        weights.append(tr["entry_weight05"]); capb.append(tr["cap_before05"])
    per_seed_sym.append(agg)
    net=float(full["fin"][si,2]-1.0); ssum=sum(agg.values()); max_check=max(max_check,abs(ssum-net))
    vals=np.array(sorted(agg.values(),reverse=True)); pos=vals[vals>0]
    for k in topk_net:
        topk_net[k].append(vals[:k].sum()/net if net!=0 else np.nan)
        topk_pos[k].append(vals[:k].sum()/pos.sum() if pos.sum()>0 else np.nan)
    distinct.append(len(agg)); max_n_sym.append(max(cnt.values()))
    sh=pos/pos.sum(); hhi_pos.append(float((sh**2).sum())); eff_n.append(float(1.0/(sh**2).sum()))
    acct_loo_best.append(float(full["fin"][si,2]-vals[0])); acct_loo_worst.append(float(full["fin"][si,2]-vals[-1]))
    tp=np.array(sorted((tr["profit05"] for tr in trs),reverse=True))
    for k in trade_top: trade_top[k].append(tp[:k].sum()/net if net!=0 else np.nan)
    sens10.append(float(np.max([tr["cap_before05"] for tr in trs])*0.10))
print(f"CONTRIB_CHECK max_abs_sum_profit_minus_terminal_minus1={max_check:.2e} distinct_syms_per_seed_med={int(np.median(distinct))} distinct_pooled={len(pooled)} max_trades_same_sym_per_seed_med={int(np.median(max_n_sym))}")
for k in (1,3,5,10):
    print(f"CONTRIB top{k}_sym_share_of_net_profit: med={np.median(topk_net[k]):.4f} p10={np.percentile(topk_net[k],10):.4f} p90={np.percentile(topk_net[k],90):.4f} | share_of_positive_profit med={np.median(topk_pos[k]):.4f} p10={np.percentile(topk_pos[k],10):.4f} p90={np.percentile(topk_pos[k],90):.4f}")
print(f"CONTRIB hhi_positive med={np.median(hhi_pos):.4f} effective_n_positive med={np.median(eff_n):.2f} acct_loo_remove_best_sym_terminal med={np.median(acct_loo_best):.4f} p10={np.percentile(acct_loo_best,10):.4f} p90={np.percentile(acct_loo_best,90):.4f} acct_loo_remove_worst_sym_terminal med={np.median(acct_loo_worst):.4f}")
for k in (1,5):
    print(f"CONTRIB top{k}_trade_share_of_net_profit med={np.median(trade_top[k]):.4f} p10={np.percentile(trade_top[k],10):.4f} p90={np.percentile(trade_top[k],90):.4f}")
w=np.array(weights); cb=np.array(capb)
print(f"WEIGHT entry_slot_weight05: med={np.median(w):.4f} p90={np.percentile(w,90):.4f} p99={np.percentile(w,99):.4f} max={w.max():.4f} nominal_1over8=0.1250 cap_before05 med={np.median(cb):.4f} p90={np.percentile(cb,90):.4f} max={cb.max():.4f}")
print(f"WEIGHT sens_largest_cap_trade_pm10pp_terminal_units med={np.median(sens10):.4f} p90={np.percentile(sens10,90):.4f} max={np.max(sens10):.4f} (initial capital=1, before later compounding in that slot)")
ranked=sorted(pooled.items(),key=lambda kv:-kv[1])
net_pooled=sum(pooled.values()); pos_pooled=sum(v for v in pooled.values() if v>0); neg_pooled=sum(v for v in pooled.values() if v<0)
print(f"CONTRIB_POOLED net_profit_sum30seeds={net_pooled:.4f} avg_per_seed={net_pooled/30:.4f} positive_sum={pos_pooled:.4f} negative_sum={neg_pooled:.4f} n_sym_positive={sum(1 for v in pooled.values() if v>0)} n_sym_negative={sum(1 for v in pooled.values() if v<0)}")
for k in (1,3,5,10,20):
    print(f"CONTRIB_POOLED top{k}_share_of_net={sum(v for _,v in ranked[:k])/net_pooled:.4f} top{k}_share_of_positive={sum(v for _,v in ranked[:k])/pos_pooled:.4f}")
for rank,(sym_i,v) in enumerate(ranked[:10],1):
    print(f"TOPSYM rank={rank} sym={syms[sym_i]} pooled_profit={v:.4f} avg_per_seed={v/30:.4f} share_net_pooled={v/net_pooled:.4f} share_pos_pooled={v/pos_pooled:.4f} trades_all_seeds={pooled_n[sym_i]} seeds_present={len(pooled_seeds[sym_i])}/30 acct_loo_avg_terminal={full['fin'][:,2].mean()-v/30:.4f}")
for rank,(sym_i,v) in enumerate(ranked[-5:],1):
    print(f"BOTSYM rank_from_bottom={rank} sym={syms[sym_i]} pooled_profit={v:.4f} avg_per_seed={v/30:.4f} share_net_pooled={v/net_pooled:.4f} trades_all_seeds={pooled_n[sym_i]} seeds_present={len(pooled_seeds[sym_i])}/30")
# ---- 517: exact leave-one-stock-out reruns (ban symbol, replacement allowed) ----
base_med=float(np.median(full["fin"][:,2])); base_mean=float(full["fin"][:,2].mean())
for rank,(sym_i,v) in enumerate(ranked[:10],1):
    o=run_port(cand,gate,range(30),banned_syms={int(sym_i)})
    f=o["fin"][:,2]
    print(f"LOO_EXACT ban_rank={rank} sym={syms[sym_i]}: med={np.median(f):.4f} delta_med={np.median(f)-base_med:+.4f} mean={f.mean():.4f} delta_mean={f.mean()-base_mean:+.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,2]):.4f} ntr_med={int(np.median(o['ntr']))} occ_mean={o['occ'].mean():.2f}",flush=True)
o=run_port(cand,gate,range(30),banned_syms={int(x) for x,_ in ranked[:5]})
f=o["fin"][:,2]
print(f"LOO_EXACT ban_top5_together: med={np.median(f):.4f} delta_med={np.median(f)-base_med:+.4f} mean={f.mean():.4f} delta_mean={f.mean()-base_mean:+.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} mdd_med={np.median(o['mdd'][:,2]):.4f} ntr_med={int(np.median(o['ntr']))} occ_mean={o['occ'].mean():.2f}")

print("TRIALS 1 clean calibre x3 costs, descriptive distribution/concentration/LOO only, no parameter search/selection; random control 30 seeds; exact LOO reruns top10 pooled symbols + top5 together")
# standalone segments / years / halves
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30"),("2024-25","2024-01-02","2025-12-31")):
    s0,e0=seg_bounds(a,b); o=run_port(cand,gate,range(30),start=s0,end=e0)
    print(f"SEGMENT {seg} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS)))
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    o=run_port(cand,gate,range(30),start=s0,end=e0)
    print(f"YEAR {y} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)
print("NOTE standalone year/segment=pseudo-OOS (params full-sample); contribution=dollar P&L at 0.5% cost, sums to terminal-1; exact LOO bans symbol and allows replacement picks (rng path changes), accounting LOO has no replacement; slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
