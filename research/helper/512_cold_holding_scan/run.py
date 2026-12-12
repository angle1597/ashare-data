"""512 冷门池持有期扫描 3/5/10/20日 (497干净口径,只报全部不选最优)."""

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

def run_port(cand_,gate_,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01),banned=None):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); alltrades=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; ban=[False]*K
        eq=np.zeros((end-start+1,nc)); tl=0; trades=[]
        bset=banned[si] if banned is not None else set()
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    gross=P[t,i]/P[ent[j],i]
                    mult=np.ones(nc) if ban[j] else (gross-costs)
                    cap[j]*=mult; tl+=1
                    trades.append(dict(entry=ent[j],exit=t,sym=i,slot=j,gross=float(gross),banned=bool(ban[j])))
                    hold[j]=-1; ban[j]=False
            if t<end and gate_[t] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; ban[j]=(t,int(i)) in bset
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
        print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% t=NA"); return (float("nan"),float("nan"))
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
    return (float(tt),float(pp))

# ---- 512: holding scan, report all, select none ----
print("TRIALS_THIS_ITEM holdings=4 (3/5/10/20) x costs_reported=3 (0.25/0.5/1%, plus 0% diagnostic) =12 primary cells; controls per holding: base472 + random_same_holding; no selection of best")
print("MULTITEST primary_family_m=4 (0.5% vs base gross, one per holding) bonferroni_alpha=0.0125; expanded_m=12 (4 holdings x 3 costs) alpha=0.0042; historical_search_N>=15000 alpha=0.0000033 |z|~4.65 (497/HELPER context); holdings correlated so Bonferroni conservative, effective_m unverified")
wb_g, wb_c = wk_base(0.0), wk_base(0.005)
results={}
for Hd in (3,5,10,20):
    full=run_port(cand,gate,range(30),Hd=Hd)
    rand=run_port(cand_rand,gate,range(1000,1030),Hd=Hd)
    for ci,c in enumerate(COSTS):
        print(f"HOLD{Hd} FULL cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}",flush=True)
    for ci,c in enumerate(COSTS):
        print(f"HOLD{Hd} RANDOM cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
    keys,wk,_=wk_seedmean(full["curves"][:,:,2])
    _,wk_rand,_=wk_seedmean(rand["curves"][:,:,2])
    ps={}
    for lab,wb in (("BASE_gross",wb_g),("BASE_0.5%",wb_c),("RANDOM_0.5%",wk_rand)):
        print(f"HOLD{Hd} WEEKLY@0.5% vs {lab} strat_wk_mean={wk.mean()*100:.4f}% ctrl_wk_mean={wb.mean()*100:.4f}%")
        ps[lab]=tline(f"HOLD{Hd} WEEKLY@0.5% vs {lab}",wk-wb)
    # multiple-testing adjusted p for primary comparison
    t,p = ps["BASE_gross"]; tr,pr = ps["RANDOM_0.5%"]
    print(f"HOLD{Hd} MULTITEST vsBASE_gross p_raw={p:.4f} p_bonf_m4={min(1,p*4):.4f} p_bonf_m12={min(1,p*12):.4f} p_bonf_N15000={min(1,p*15000):.4f} | vsRANDOM p_raw={pr:.4f} p_bonf_m4={min(1,pr*4):.4f} p_bonf_m12={min(1,pr*12):.4f} p_bonf_N15000={min(1,pr*15000):.4f}")
    all_e=[tr_["entry"] for trs in full["trades"] for tr_ in trs]
    print(f"HOLD{Hd} TRADES total_all_seeds={len(all_e)} per_seed_med={int(np.median(full['ntr']))} entry_weeks_unique={len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in all_e))} occ_mean={full['occ'].mean():.2f}")
    # per-trade gross/net at 0.5% (seed-pooled, descriptive; overlapping, not for t)
    gr=np.array([tr_["gross"] for trs in full["trades"] for tr_ in trs])
    print(f"HOLD{Hd} PERTRADE gross_mean={gr.mean():.4f} gross_med={np.median(gr):.4f} net0.5_mean={gr.mean()-0.005:.4f} net0.5_win={(gr-0.005>1).mean():.4f} (seed-pooled overlapping, descriptive only)")
    for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
        s0,e0=seg_bounds(a,b); o=run_port(cand,gate,range(30),start=s0,end=e0,Hd=Hd)
        print(f"HOLD{Hd} SEGMENT {seg} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS)),flush=True)
    for y in range(2021,2027):
        s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
        o=run_port(cand,gate,range(30),start=s0,end=e0,Hd=Hd)
        print(f"HOLD{Hd} YEAR {y} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)
    # pseudo rolling OOS: fixed holding (no selection), test years 2024/2025/2026 standalone already above; product of those 3 medians is NOT a compounded OOS curve, report medians only via YEAR lines
    results[Hd]=full
print("CHECK HOLD10@0.5% must reproduce 497 med=1.9264 (see HOLD10 FULL line above)")
print("NOTE no best holding selected; shorter holding = more trades/more cost drag and faster slot recycling, longer = fewer trades/higher occ; comparisons across holdings are not independent (same candidates, overlapping windows). Standalone year/segment=pseudo-OOS (rule+holdings full-sample specified); no true rolling OOS with parameter selection (selection prohibited by task). Slippage beyond cost unverified; Cf split-adjusted only, dividend unverified; delist vs long-suspension unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
