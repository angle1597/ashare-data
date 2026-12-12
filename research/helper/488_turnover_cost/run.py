#!/usr/bin/env python3
"""488 换手与成本拆账: 62冷门干净口径(478) / W4(44) / 41停机坪, 年换手+成本占毛收益比.
定义(356口径推广): 买入换手=入场名义额之和/日均净值, 卖出=离场扣成本前回收额/日均净值;
年化=全期值/(1431/252). 冷门名义额=槽资金; 单票=f(1万整手占比)x入场前净值.
成本占比双定义(逐种子中位): log_share=ln(毛终值/净终值)/ln(毛终值);
profit_share=(毛终值-净终值)/(毛终值-1); 毛终值<=1时无毛利可分, 标红.
另报年成本拖累≈年买入换手x往返成本, 及每笔成本/每笔毛收益均值.
成本0/0.25/0.5/1%同票并行(抽票与成本无关), 种子0..29, 窗口2021-01-04..2026-11-30.
对照=472 PIT主板等权(478同法复算). 无参数搜索. 纸面, 不下单; 滑点/真实费率未核实(440)."""
import os, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
from scipy import stats
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
print("TRIALS 3 existing rules x4 costs(0/0.25/0.5/1%), no search/selection; turnover accounting only")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False); ISST=bs["isST"].astype(bool)
assert list(bs["days"])==days and list(bs["syms"])==syms
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
LU=valid&(R>=0.095)
di={x:i for i,x in enumerate(days)}; S,E=di["2021-01-04"],di["2026-11-30"]
yrs=np.array([int(x[:4]) for x in days]); YRS=list(range(2021,2027))
YEARS=(E-S+1)/252.0
COSTS=np.array([0.0,0.0025,0.005,0.01]); CLAB=["0%","0.25%","0.5%","1%"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} years252={YEARS:.4f}")

def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out

# ---------- 472 baseline (478 same) ----------
elig_b=np.zeros_like(valid); elig_b[1:]=main&valid[:-1]&~ISST[:-1]&(Cf[:-1]>=3)&valid[1:]
cnt=elig_b.sum(1); r_b=np.where(cnt>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt,1),0.0)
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
base_turn_annual=sum(months.values())/YEARS
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f}")
print(f"BASE472 turnover_oneway_annual={base_turn_annual:.4f} total={sum(months.values()):.4f} (monthly-rebalance one-way, 472 method)")

def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0.0)+v
    return out
def weekly_vs_base(name,curves05):
    """curves05: (seeds,days S..E) equity; 478 method: per-seed daily log, seed-mean. Paired weekly vs base."""
    dd=days[S+1:E+1]; lr=np.diff(np.log(np.maximum(curves05,1e-12)),axis=1).mean(0)
    wk_d=weekly(dd,lr); keys=list(wk_d.keys()); wk=np.array([wk_d[k] for k in keys])
    for rate,lab in ((0.0,"BASE_gross"),(0.005,"BASE_0.5%")):
        wb=np.array(list(weekly(dd,np.diff(np.log(base_curve(rate)))).values()))
        ex=wk-wb; tt,pp=stats.ttest_1samp(ex,0)
        print(f"WEEKLY {name}@0.5% vs {lab}: n_weeks={len(wk)} excess_mean={ex.mean()*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
        for seg,yy in (("2021-23",(2021,2022,2023)),("2024-26",(2024,2025,2026))):
            sel=np.array([k[0] in yy for k in keys]); tt2,pp2=stats.ttest_1samp(ex[sel],0)
            print(f"WEEKLY_SEG {name}@0.5% vs {lab} {seg}: n={int(sel.sum())} excess_mean={ex[sel].mean()*100:.4f}% t={tt2:.2f} p={pp2:.4f}")

def cost_share(name,fin):
    """fin: (seeds,4) terminals. Print turnover-independent cost shares + red flags."""
    gross=fin[:,0]
    for ci in (1,2,3):
        net=fin[:,ci]
        with np.errstate(divide='ignore',invalid='ignore'):
            ls=np.where(gross>1,np.log(gross/net)/np.log(gross),np.nan)
            ps=np.where(gross>1,(gross-net)/(gross-1),np.nan)
        lm,pm=np.nanmedian(ls),np.nanmedian(ps)
        red="RED>50%" if (np.median(gross)<=1 or lm>0.5 or pm>0.5) else "ok"
        print(f"COSTSHARE {name} cost={CLAB[ci]}: gross_med={np.median(gross):.4f} net_med={np.median(net):.4f} "
              f"log_drag_med={np.median(np.log(gross/net)):.4f} log_share_med={lm:.4f} profit_share_med={pm:.4f} "
              f"net/gross_med={np.median(net/gross):.4f} flag={red}")
def term_summ(name,fin,mdd,ntr):
    for ci,c in enumerate(CLAB):
        f=fin[:,ci]
        print(f"TERM {name} cost={c}: med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
              f"mdd_med={np.median(mdd[:,ci]):.4f} ntr_med={int(np.median(ntr))}")

# ================= 62 cold clean (478 engine + turnover) =================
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
mask=(elig&(pr>0.6))&(elig&(pa<=0.2))&(elig&(po<=0.2))
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
cand=[None]*T; gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]
denom=skip=0
for t in range(S,E):
    if above[t-1]:
        b=mask[t-1]&traded[t]; denom+=int(b.sum())
        idx=np.where(b&~luS[t])[0]; skip+=int(b.sum()-len(idx))
        if len(idx): cand[t]=idx
print(f"COLD funnel mask={int(mask[S-1:E-1].sum())} gate_days={int(above[S-1:E-1].sum())} denom={denom} skip_lu_susp={skip} cand={sum(len(c) for c in cand if c is not None)}")
def run_cold(seeds,start=S,end=E,K=8,Hd=10):
    nc=4; fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1))
    buy=np.zeros((len(seeds),nc)); sell=np.zeros((len(seeds),nc))
    buy_y={y:np.zeros((len(seeds),nc)) for y in YRS}; sell_y={y:np.zeros((len(seeds),nc)) for y in YRS}
    nav_y={y:np.zeros((len(seeds),nc)) for y in YRS}; nd_y={y:0 for y in YRS}
    for t in range(start,end+1): nd_y[yrs[t]]+=1
    trade_r=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; entry_cap=[None]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    ratio=P[t,i]/P[ent[j],i]
                    if start==S and end==E:
                        sell[si]+=entry_cap[j]*ratio; sell_y[yrs[t]][si]+=entry_cap[j]*ratio
                        trade_r.append(ratio-1)
                    cap[j]*=(ratio-COSTS); tl+=1; hold[j]=-1
            if t<end and gate[t] and cand[t] is not None and len(cand[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; entry_cap[j]=cap[j].copy()
                            if start==S and end==E:
                                buy[si]+=cap[j]; buy_y[yrs[t]][si]+=cap[j]
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
            if start==S and end==E: nav_y[yrs[t]][si]+=eq[t-start]
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,buy=buy,sell=sell,
                buy_y=buy_y,sell_y=sell_y,nav_y=nav_y,nd_y=nd_y,trade_r=np.array(trade_r))
cold=run_cold(range(30))
term_summ("COLD62clean",cold["fin"],cold["mdd"],cold["ntr"])
print(f"COLD occ_mean={cold['occ'].mean():.2f}/8 trade_gross_mean_pooled={cold['trade_r'].mean():.4f} median={np.median(cold['trade_r']):.4f} n_pooled={len(cold['trade_r'])}")
for ci,c in enumerate(CLAB):
    avg_nav=cold["curves"][:,:,ci].mean(1)
    bt=np.median(cold["buy"][:,ci]/avg_nav)/YEARS; st=np.median(cold["sell"][:,ci]/avg_nav)/YEARS
    print(f"TURNOVER COLD62clean cost={c}: buy_annual_med={bt:.4f} sell_annual_med={st:.4f} twosided={bt+st:.4f} "
          f"annual_cost_drag_approx={bt*COSTS[ci]:.4f} gross_log_annual_med={np.median(np.log(cold['fin'][:,0]))/YEARS:.4f}")
for y in YRS:
    ci=2; avg=cold["nav_y"][y][:,ci]/cold["nd_y"][y]
    bt=np.median(cold["buy_y"][y][:,ci]/avg); st=np.median(cold["sell_y"][y][:,ci]/avg)
    print(f"TURNOVER_YEAR COLD62clean {y} ndays={cold['nd_y'][y]} cost=0.5%: buy={bt:.4f} sell={st:.4f} (raw, not annualised)")
cost_share("COLD62clean",cold["fin"])
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=di[next(x for x in days if x>=a)]; e0=max(i for i,x in enumerate(days) if x<=b)
    o=run_cold(range(30),start=s0,end=e0)
    print(f"SEGMENT COLD62clean {seg} standalone: "+" | ".join(f"{c} med={np.median(o['fin'][:,ci]):.4f} p10={np.percentile(o['fin'][:,ci],10):.4f}" for ci,c in enumerate(CLAB)))
    cost_share(f"COLD62clean_{seg}",o["fin"])
for y in YRS:
    s0=S if y==2021 else di[next(x for x in days if x>=f"{y}-01-01")]
    e0=E if y==2026 else max(i for i,x in enumerate(days) if x<=f"{y}-12-31")
    o=run_cold(range(30),start=s0,end=e0)
    print(f"YEAR COLD62clean {y} standalone: "+" | ".join(f"{c} med={np.median(o['fin'][:,ci]):.4f}" for ci,c in enumerate(CLAB))+f" mdd05={np.median(o['mdd'][:,2]):.4f}")
weekly_vs_base("COLD62clean",cold["curves"][:,:,2])

# ================= single-stock generic (W4 / 41) =================
def lot_f(price):
    if not np.isfinite(price) or price<=0: return 0.0
    sh=int(10000//(price*100))*100
    return sh*price/10000 if sh>0 else 0.0
def exit_defer(x,i,cap60=False):
    lim=x+60 if cap60 else T
    while x<min(lim,T) and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) and not (valid[x,i] and R[x,i]<=-0.095) else None
def select_trades(sig_days,pool,exit_fn,seed,two_pass,rng_int=False):
    """sig_days sorted entry days en; pool[en]=candidate idx list. Returns taken trades."""
    rng=np.random.default_rng(seed); tl=[]; free=S
    for en in sig_days:
        if en<free or en>=E and not two_pass and False: continue
        if en<free: continue
        idx=[i for i in pool.get(en,[]) if np.isfinite(O[en,i])]
        if not idx: continue
        i=int(idx[int(rng.integers(len(idx)))]) if rng_int else int(rng.choice(idx)); x=exit_fn(en,i)
        if x is None or x<=en: continue
        if two_pass:
            tl.append((en,x,i)); free=x+1
        else:
            f=lot_f(O[en,i])
            if f<=0: continue
            tl.append((en,x,i)); free=x+1
    taken=[]; free2=S
    for en,x,i in tl:
        if en<free2: continue
        f=lot_f(O[en,i])
        if f<=0: continue
        taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f),yr=int(yrs[en])))
        free2=x+1
    return taken
def analyse_single(name,sig_days,pool,exit_fn,two_pass,event_rs,rng_int=False):
    all_trades=[select_trades(sig_days,pool,exit_fn,sd,two_pass,rng_int) for sd in range(30)]
    fin=np.zeros((30,4)); mdd=np.zeros((30,4)); curves=np.zeros((30,E-S+1,4))
    buy=np.zeros((30,4)); sell=np.zeros((30,4))
    buy_y={y:np.zeros((30,4)) for y in YRS}; sell_y={y:np.zeros((30,4)) for y in YRS}
    nav_y={y:np.zeros((30,4)) for y in YRS}; nd_y={y:int(((yrs[S:E+1])==y).sum()) for y in YRS}
    for si,trades in enumerate(all_trades):
        for ci,cost in enumerate(COSTS):
            eq=1.0; curve=np.ones(E-S+1); cur=None; ti=0
            # daily curve S..E with mark-to-market; trades may exit after E (terminal still full)
            for t in range(S,E+1):
                while ti<len(trades) and trades[ti]["en"]==t:
                    cur=(trades[ti],eq); ti+=1
                    buy[si,ci]+=trades[ti-1]["f"]*eq; buy_y[yrs[t]][si,ci]+=trades[ti-1]["f"]*eq
                if cur is not None:
                    z,base=cur
                    if t<=z["ex"]:
                        curve[t-S]=base*(1-z["f"]+z["f"]*Cf[t,z["i"]]/O[z["en"],z["i"]])
                        if t==z["ex"]:
                            sell[si,ci]+=z["f"]*base*(1+z["r"])
                            if yrs[t] in sell_y: sell_y[yrs[t]][si,ci]+=z["f"]*base*(1+z["r"])
                            eq=base*(1+z["f"]*(z["r"]-cost)); curve[t-S]=eq; cur=None
                    else:
                        cur=None; curve[t-S]=eq
                else: curve[t-S]=eq
                nav_y[yrs[t]][si,ci]+=curve[t-S]
            # trades entering after E or exiting after E: finish terminal accounting
            # (buy/sell for post-E entries counted here; curve truncated at E)
            rest=[z for z in trades if z["en"]>E]
            # eq currently reflects trades exited <=E; open trade at E not yet settled:
            open_tr=[z for z in trades if z["en"]<=E<z["ex"]]
            eq_full=eq
            if open_tr:
                z=open_tr[0]; base=None
                # recompute base: product of settled factors before z
                base=1.0
                for zz in trades:
                    if zz is z: break
                    base*= (1+zz["f"]*(zz["r"]-cost))
                sell[si,ci]+=z["f"]*base*(1+z["r"])
                eq_full=base*(1+z["f"]*(z["r"]-cost))
            for z in rest:
                buy[si,ci]+=z["f"]*eq_full; sell[si,ci]+=z["f"]*eq_full*(1+z["r"])
                eq_full*= (1+z["f"]*(z["r"]-cost))
            fin[si,ci]=eq_full; curves[si,:,ci]=curve
            pk=np.maximum.accumulate(curve); mdd[si,ci]=(curve/pk-1).min()
    ntr=np.array([len(t) for t in all_trades],float)
    term_summ(name,fin,mdd,ntr)
    pooled=np.array([z["r"] for tr in all_trades for z in tr])
    print(f"{name} trades_med={int(np.median(ntr))} per_year={np.median(ntr)/YEARS:.2f} trade_gross_mean_pooled={pooled.mean():.4f} median={np.median(pooled):.4f} "
          f"event_n={len(event_rs)} event_gross_mean={event_rs.mean():.4f} event_median={np.median(event_rs):.4f} event_win={np.mean(event_rs>0):.4f} "
          f"cost_per_trade_over_event_mean: 0.25%={0.0025/event_rs.mean():.4f} 0.5%={0.005/event_rs.mean():.4f} 1%={0.01/event_rs.mean():.4f}")
    for ci,c in enumerate(CLAB):
        avg_nav=curves[:,:,ci].mean(1)
        bt=np.median(buy[:,ci]/avg_nav)/YEARS; st=np.median(sell[:,ci]/avg_nav)/YEARS
        print(f"TURNOVER {name} cost={c}: buy_annual_med={bt:.4f} sell_annual_med={st:.4f} twosided={bt+st:.4f} "
              f"annual_cost_drag_approx={bt*COSTS[ci]:.4f} gross_log_annual_med={np.median(np.log(np.maximum(fin[:,0],1e-12)))/YEARS:.4f}")
    for y in YRS:
        ci=2; avg=nav_y[y][:,ci]/max(nd_y[y],1)
        print(f"TURNOVER_YEAR {name} {y} ndays={nd_y[y]} cost=0.5%: buy={np.median(buy_y[y][:,ci]/avg):.4f} sell={np.median(sell_y[y][:,ci]/avg):.4f} (raw, not annualised)")
    cost_share(name,fin)
    for seg,cond in (("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)):
        fseg=np.zeros((30,4))
        for si,tr in enumerate(all_trades):
            for ci,cost in enumerate(COSTS):
                fseg[si,ci]=np.prod([1+z["f"]*(z["r"]-cost) for z in tr if cond(z["yr"])]) if any(cond(z["yr"]) for z in tr) else 1.0
        print(f"SEGMENT {name} {seg} by-entry-year product: "+" | ".join(f"{c} med={np.median(fseg[:,ci]):.4f} p10={np.percentile(fseg[:,ci],10):.4f}" for ci,c in enumerate(CLAB)))
        cost_share(f"{name}_{seg}",fseg)
    for y in YRS:
        fy=np.zeros((30,4))
        for si,tr in enumerate(all_trades):
            for ci,cost in enumerate(COSTS):
                fy[si,ci]=np.prod([1+z["f"]*(z["r"]-cost) for z in tr if z["yr"]==y]) if any(z["yr"]==y for z in tr) else 1.0
        print(f"YEAR {name} {y} by-entry-year: "+" | ".join(f"{c} med={np.median(fy[:,ci]):.4f}" for ci,c in enumerate(CLAB)))
    weekly_vs_base(name,curves[:,:,2])
    return fin

# ---- W4 (44 verbatim signals) ----
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
sig={}; allpool={}
for t in range(S+1,E):
    candw=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(candw)==0: continue
    op=O[t,candw]/Cf[t-1,candw]; keep=candw[(op>=0.96)&(op<=0.97)]
    if len(keep): sig[t]=[int(i) for i in keep]
    allpool[t]=[int(i) for i in np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]]
print(f"W4 signals_total={sum(len(v) for v in sig.values())} signal_days={len(sig)} (anchor 247/186)")
ev_w4=np.array([C[exit_defer(en+1,i),i]/O[en,i]-1 for en,idxs in sig.items() for i in idxs if exit_defer(en+1,i) is not None])
analyse_single("W4",sorted(sig),sig,lambda en,i: exit_defer(en+1,i),True,ev_w4)
# W4 random control 0.5% (44 method, two-pass, seeds1000+)
rc=[]
for sd in range(30):
    tr=select_trades(sorted(sig),allpool,lambda en,i: exit_defer(en+1,i),1000+sd,True)
    rc.append(np.prod([1+z["f"]*(z["r"]-0.005) for z in tr]))
print(f"CONTROL W4 random@0.5%: med={np.median(rc):.4f} p10={np.percentile(rc,10):.4f} (anchor med 0.6756)")

# ---- 41 parking apron (41 verbatim signal/eligibility) ----
meta=pd.read_csv(f"{W}/data/meta.csv",dtype=str).fillna("")
meta_idx={r["code"]:r for _,r in meta.iterrows()}
day_ord=np.array([(dt.date.fromisoformat(x)-dt.date(2020,9,28)).days for x in days])
ipo_days=np.full(N,-10**9); out_days=np.full(N,10**9)
for j,sy in enumerate(syms):
    k=sy[:2]+"."+sy[2:]
    if k not in meta_idx: ipo_days[j]=10**9; continue
    r=meta_idx[k]
    if r["ipoDate"]: ipo_days[j]=(dt.date.fromisoformat(r["ipoDate"])-dt.date(2020,9,28)).days
    if r["outDate"]: out_days[j]=(dt.date.fromisoformat(r["outDate"])-dt.date(2020,9,28)).days
listed180=(day_ord[:,None]-ipo_days[None,:])>=180; not_delisted=day_ord[:,None]<out_days[None,:]
Vpos=np.where(V>0,V,np.nan)
def roll_mean_prior(X,w,min_n):
    Xf=np.where(np.isfinite(X),X,0.0); cnt=np.isfinite(X).astype(float)
    cs=np.cumsum(Xf,0); cc=np.cumsum(cnt,0); out=np.full_like(X,np.nan)
    for t in range(T):
        lo=max(0,t-w); hi=t
        sv=cs[hi-1]-(cs[lo-1] if lo>0 else 0.0) if hi>0 else 0.0
        sc=cc[hi-1]-(cc[lo-1] if lo>0 else 0.0) if hi>0 else 0.0
        out[t]=np.where(sc>=min_n,sv/np.maximum(sc,1),np.nan)
    return out
V20mean=roll_mean_prior(Vpos,20,16)
SPIKE=np.isfinite(V20mean)&(V>0)&(V>=2.0*V20mean)
RISE=np.full_like(C,np.nan); RISE[18:]=Cf[15:T-3]/Cf[0:T-18]-1
_vcs=np.concatenate([np.zeros((1,N)),np.cumsum(valid.astype(float),0)],0)
_seg=np.zeros_like(valid); _seg[18:]=(_vcs[16:T-2]-_vcs[0:T-18])==16
COND_RISE=np.isfinite(RISE)&(RISE>=0.095)&_seg
_scs=np.concatenate([np.zeros((1,N)),np.cumsum(SPIKE.astype(float),0)],0)
_spk=np.zeros_like(valid); _spk[18:]=(_scs[16:T-2]-_scs[1:T-17])>=1
HI=np.zeros_like(valid)
HI[1:]=valid[1:]&valid[:-1]&np.isfinite(O[1:])&(O[1:]>C[:-1])&(R[1:]>=0)&(R[1:]<=0.02)
COND_PAT=np.zeros_like(valid); COND_PAT[2:]=HI[2:]&HI[1:-1]&HI[:-2]
SIG=COND_RISE&_spk&COND_PAT
pool41={}; elig41={}
for t in range(S,E+1):
    en=t+1
    if en>=T: continue
    U=main&valid[t]&~ISST[t]&(Cf[t]>=3)&listed180[t]&not_delisted[t]&(V[t]>0)
    o=O[en]; rel=o/C[t]-1
    entry_ok=np.isfinite(o)&(rel>-0.095)&(rel<0.095)
    # buyable = entry_ok & exit exists (41 BUY grid, unmasked)
    buyable=np.zeros(N,bool)
    for i in np.where(U&entry_ok)[0]:
        if exit_defer(en+5,int(i),cap60=True) is not None: buyable[i]=True
    elig41[en]=[int(i) for i in np.where(U&buyable)[0]]
    sidx=[int(i) for i in np.where(U&SIG[t]&buyable)[0]]
    if sidx: pool41[en]=sidx
print(f"P41 signals_buyable={sum(len(v) for v in pool41.values())} signal_days={len(pool41)} (anchor 565 events)")
ev41=np.array([C[exit_defer(en+5,i,cap60=True),i]/O[en,i]-1 for en,idxs in pool41.items() for i in idxs])
analyse_single("P41",sorted(pool41),pool41,lambda en,i: exit_defer(en+5,i,cap60=True),False,ev41,rng_int=True)
rc=[]
for sd in range(30):
    tr=select_trades(sorted(pool41),elig41,lambda en,i: exit_defer(en+5,i,cap60=True),1000+sd,False,rng_int=True)
    # 41 control picks from elig buyable on signal days only; select_trades iterates sig days = pool41 days: ok
    rc.append(np.prod([1+z["f"]*(z["r"]-0.005) for z in tr]) if tr else 1.0)
print(f"CONTROL P41 random@0.5%: med={np.median(rc):.4f} p10={np.percentile(rc,10):.4f} (anchor med 0.5777)")
print(f"NOTE anchors: COLD clean@0.5% med 1.9264 (478); W4@0.5% 3.7996 (44); P41@0.5% 0.7876 (41). "
      f"356 anchor-calibre buy turnover 14.937@0.5% (old same-day gate, NOT clean). "
      f"440 real-cost: 62/1wan 0.8744% vs 62/10wan 0.2027% vs W4/1wan 0.2321% vs W4/10wan 0.3553% (scenario, unverified). "
      f"Slippage beyond fixed cost unverified; Cf split-adjusted only. Elapsed {time.time()-t0:.0f}s. Paper only.")
print("DONE")
