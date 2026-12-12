"""535 冷门池等权 vs 波动率倒数加权 (518干净口径原样, 只改仓位权重).

配对设计: 两臂候选/门/8槽/随机抽选种子/入场离场完全相同, 唯一差别=每笔投入倍数 w.
波动率: 信号日 s=t-1 及之前 20 个交易日 (含 s) 日收益 Rc 的样本标准差,
  仅用 traded 且 |R|<=0.25 的日子; 有效日<15 或 vol<=0 时 w=1 (计数报告).
权重: 入场日 t 候选池内 raw=(1/vol)/mean(1/vol) (候选均值=1), 截断 [0.5,2.0] 后
  在候选池内迭代归一至均值=1 (截断+归一重复10次, 最终仍截断, 均值近似1并报告).
  槽位会计: 槽资金 cap 中投入 w*cap, 其余 (1-w)*cap 现金 (w>1 即槽内杠杆, 明示);
  退出 cap *= 1 + w*(P_exit/P_entry - cost - 1); 逐日盯市同式. 等权臂 w=1.
稳健性 (预定义, 不挑最优): vol60 窗口同法; vol20 不截断 (仅归一).
整手约束: 以 10万/1万 初始资金、槽资金实时值、入场价 Cf (复权价代理, 未核实) 估
  目标金额 w*cap_slot 向下取整到 100 股的偏差/零手率/现金拖累, 仅量化不改主结果.
"""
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
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<= -0.095)&(Cf<=Lf*1.001)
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
mask=(elig&(pr>0.6))&(elig&(pa<=0.2))&(elig&(po<=0.2))
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
S,E=di["2021-01-04"],di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
cand=[None]*T; cand_rand=[None]*T; gate=np.zeros(T,bool); skip=denom=0
for t in range(S,E+1):
    gate[t]=above[t-1]
    if above[t-1]:
        b=mask[t-1]&traded[t]
        denom+=int(b.sum()); skip+=int(b.sum()-int((b&~luS[t]).sum()))
        idx=np.where(b&~luS[t])[0]
        if len(idx): cand[t]=idx
        ridx=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(ridx): cand_rand[t]=ridx
tot=sum(len(cand[t]) for t in range(S,E) if cand[t] is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} mask={int(mask[S-1:E-1].sum())} zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
gone=main&(last_tr<E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} cand_from_gone={sum(int(gone[cand[t]].sum()) for t in range(S,E) if cand[t] is not None)} (delisted vs long-suspension not distinguished, unverified)")

# ---- volatility (signal day s and before only) ----
okday=traded&~bad
def vol_mat(win):
    x=np.where(okday,Rc,0.0); cnt=rsum(okday.astype(float),win)
    s1=rsum(x,win); s2=rsum(x*x,win)
    var=(s2-s1*s1/np.maximum(cnt,1))/np.maximum(cnt-1,1)
    vol=np.sqrt(np.maximum(var,0)); vol[cnt<max(15,win//2)]=np.nan; vol[vol<=0]=np.nan
    return vol  # vol[s] uses days s-win+1..s
VOL={20:vol_mat(20),60:vol_mat(60)}
def weight_mat(win,cap):
    """w[t,i] for entry t, from vol at s=t-1, normalised over cand[t]."""
    wm=np.ones((T,N)); fb=0; tot_c=0; caphit=0
    for t in range(S,E+1):
        if cand[t] is None: continue
        idx=cand[t]; v=VOL[win][t-1,idx]; tot_c+=len(idx)
        good=np.isfinite(v)
        if good.sum()<2:
            fb+=len(idx); continue
        inv=np.where(good,1.0/np.where(good,v,1.0),np.nan)
        mean_inv=np.nanmean(inv)
        raw=np.where(good,inv/mean_inv,1.0); fb+=int((~good).sum())
        if cap:
            w=np.clip(raw,0.5,2.0); caphit+=int((w!=raw).sum())
            for _ in range(10):
                w=np.clip(w/w.mean(),0.5,2.0)
        else:
            w=raw/raw.mean()
        wm[t,idx]=w
    return wm,fb,tot_c,caphit
W20,fb20,totc,caphit=weight_mat(20,True)
W60,fb60,_,caphit60=weight_mat(60,True)
W20NC,_,_,_=weight_mat(20,False)
allw=np.concatenate([W20[t,cand[t]] for t in range(S,E) if cand[t] is not None])
allv=np.concatenate([VOL[20][t-1,cand[t]] for t in range(S,E) if cand[t] is not None])
print(f"VOL20 cand vol p10/med/p90={np.nanpercentile(allv,10):.4f}/{np.nanmedian(allv):.4f}/{np.nanpercentile(allv,90):.4f} fallback_w1={fb20}/{totc} cap_hit={caphit}")
print(f"WEIGHT20 cand w mean={allw.mean():.4f} p10/med/p90={np.percentile(allw,10):.4f}/{np.median(allw):.4f}/{np.percentile(allw,90):.4f} frac_w_gt1={np.mean(allw>1):.4f} frac_at_cap={np.mean((allw<=0.5001)|(allw>=1.9999)):.4f}")
print(f"VOL60 fallback_w1={fb60}/{totc} cap_hit={caphit60}")
_cpd=np.array([len(cand[t]) for t in range(S,E) if cand[t] is not None])
print(f"CAND_DAY ndays={len(_cpd)} per_day p10/med/p90/max={np.percentile(_cpd,10):.1f}/{np.median(_cpd):.1f}/{np.percentile(_cpd,90):.1f}/{_cpd.max()} frac_w_eq1={np.mean(np.abs(allw-1)<1e-12):.4f} frac_cand_in_singleton_days={_cpd[_cpd==1].sum()/max(_cpd.sum(),1):.4f}")

def run_port(cand_,seeds,start,end,wm=None,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01),lot_capital=None):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); picked_w=[]; lot_stats=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; wgt=[1.0]*K
        eq=np.zeros((end-start+1,nc)); tl=0; lots=[]
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    cap[j]*=(1+wgt[j]*(P[t,i]/P[ent[j],i]-costs-1)); tl+=1; hold[j]=-1
            if t<end and gate[t] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                            wgt[j]=float(wm[t,i]) if wm is not None else 1.0
                            if wm is not None: picked_w.append(wgt[j])
                            if lot_capital:
                                amt=wgt[j]*cap[j,2]*lot_capital; px=Cf[t,i]
                                nl=int(amt//(100*px)) if px>0 else 0
                                lots.append((amt,nl*100*px,nl))
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(1+wgt[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1))
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl
        if lots: lot_stats.append(lots)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,picked_w=np.array(picked_w),lots=lot_stats)
COSTS=["0%","0.25%","0.5%","1%"]
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)],max(i for i,x in enumerate(days) if x<=b)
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
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate,S,E); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f}")
def weekly_map(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
def wk_seedmean(curves_ci,start,end):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1); dd=days[start+1:end+1]
    wk=np.array([list(weekly_map(dd,lr[i]).values()) for i in range(lr.shape[0])])
    return wk.mean(0)
def wk_base(rate,start,end):
    lr=np.diff(np.log(base_curve(rate,start,end)))
    return np.array(list(weekly_map(days[start+1:end+1],lr).values()))
def tline(label,ex):
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")

ARMS=[("EQUAL",None),("INVVOL20",W20),("INVVOL60",W60),("INVVOL20_NOCAP",W20NC)]
res={}
for name,wm in ARMS:
    o=run_port(cand,range(30),S,E,wm=wm); res[name]=o
    for ci,c in enumerate(COSTS):
        print(f"FULL {name} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}",flush=True)
    if len(o["picked_w"]):
        pw=o["picked_w"]
        print(f"PICKED_W {name} n={len(pw)} mean={pw.mean():.4f} p10/med/p90={np.percentile(pw,10):.4f}/{np.median(pw):.4f}/{np.percentile(pw,90):.4f} frac_gt1={np.mean(pw>1):.4f}")
rand=run_port(cand_rand,range(1000,1030),S,E)
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
# paired per-seed terminal diff (same seeds/picks)
for name in ("INVVOL20","INVVOL60","INVVOL20_NOCAP"):
    for ci,c in enumerate(COSTS):
        ratio=res[name]["fin"][:,ci]/res["EQUAL"]["fin"][:,ci]
        print(f"PAIRED {name}/EQUAL cost={c} med_ratio={np.median(ratio):.4f} p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} seeds_better={int((ratio>1).sum())}/30 mdd_diff_med={np.median(res[name]['mdd'][:,ci]-res['EQUAL']['mdd'][:,ci]):.4f}")
wk={name:wk_seedmean(res[name]["curves"][:,:,2],S,E) for name,_ in ARMS}
wk_rand=wk_seedmean(rand["curves"][:,:,2],S,E)
for name,_ in ARMS:
    print(f"WEEKLY {name}@0.5% wk_mean={wk[name].mean()*100:.4f}% nweeks={len(wk[name])}")
    tline(f"WEEKLY {name}@0.5% vs BASE_gross",wk[name]-wk_base(0.0,S,E))
    tline(f"WEEKLY {name}@0.5% vs BASE_0.5%",wk[name]-wk_base(0.005,S,E))
    tline(f"WEEKLY {name}@0.5% vs RANDOM_0.5%",wk[name]-wk_rand)
for name in ("INVVOL20","INVVOL60","INVVOL20_NOCAP"):
    tline(f"WEEKLY {name}@0.5% vs EQUAL@0.5% (paired)",wk[name]-wk["EQUAL"])
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0,e0=seg_bounds(a,b)
    for name,wm in ARMS[:2]:
        o=run_port(cand,range(30),s0,e0,wm=wm)
        print(f"SEGMENT {seg} {name} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS)))
for y in range(2021,2027):
    s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
    for name,wm in ARMS[:2]:
        o=run_port(cand,range(30),s0,e0,wm=wm)
        print(f"YEAR {y} {name} {days[s0]}..{days[e0]} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+f" occ={o['occ'].mean():.2f}",flush=True)
print("ROLLING_OOS no parameter fitted (vol20/cap[0.5,2] predefined); fixed rule standalone 2024/2025/2026 years above = pseudo-OOS only, rule selected on full sample history")
# event layer: all clean candidates, equal vs invvol-weighted mean (overlapping, not independent)
ev_g=[]; ev_w=[]
for t in range(S,E):
    if cand[t] is None: continue
    for i in cand[t]:
        ex=t+10
        while ex<=E and not (traded[ex,i] and not dnS[ex,i]): ex+=1
        if ex>E: continue
        ev_g.append(P[ex,i]/P[t,i]-1); ev_w.append(W20[t,i])
ev_g=np.array(ev_g); ev_w=np.array(ev_w)
for cost in (0.0025,0.005,0.01):
    print(f"EVENT n={len(ev_g)} cost={cost:.4f} equal_net_mean={(ev_g.mean()-cost)*100:.4f}% invvol_wtd_net_mean={(np.average(ev_g,weights=ev_w)-cost)*100:.4f}% net_med@equal={(np.median(ev_g)-cost)*100:.4f}% win@equal={np.mean(ev_g>cost):.4f}")
# corr vol vs forward return (descriptive)
vv=np.concatenate([VOL[20][t-1,cand[t]] for t in range(S,E) if cand[t] is not None])
print(f"EVENT corr_w_fwdret={np.corrcoef(ev_w[:len(ev_g)],ev_g)[0,1]:.4f} (w from pre-signal vol20)")
# whole-lot quantification (proxy price Cf, unverified)
for capital in (100000,10000):
    for name,wm in ARMS[:2]:
        o=run_port(cand,range(30),S,E,wm=wm,lot_capital=capital)
        lots=[x for seed_lots in o["lots"] for x in seed_lots]
        amt=np.array([x[0] for x in lots]); act=np.array([x[1] for x in lots]); nl=np.array([x[2] for x in lots])
        print(f"LOT capital={capital} {name} entries={len(lots)} target_amt_med={np.median(amt):.1f} zero_lot_frac={np.mean(nl==0):.4f} invested_frac_of_target_mean={np.mean(act/np.maximum(amt,1e-9)):.4f} shortfall_frac_mean={np.mean((amt-act)/np.maximum(amt,1e-9)):.4f} (price=Cf adjusted proxy, unverified; main result ignores lots)")
print("TRIALS 4 arms (equal/invvol20 primary/invvol60/invvol20-nocap) x3 costs(+gross), predefined, no search; random control 30 seeds; prior rule history ~15000 sets")
print("NOTE w>1 = slot-level leverage funded by cash of other slots only in aggregate approx (picked mean w reported); slippage beyond cost unverified; Cf split-adjusted only, dividend unverified; earnings gate not in code. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
