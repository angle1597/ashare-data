"""539 退市票处理审计: 冷门池(A1 amt20<=0.2)内退市/长期停牌代理票估值口径与影响.
基线口径复用536: elig内 r20分位>0.6 & off60分位<=0.2 & amt20分位<=0.2 & 门above[s],
t收盘买(跳封涨停/停牌) 持10日收盘卖(封跌停/停牌顺延, 期末强制按最后价Cf前填平仓)
8槽等权 种子0..29, 基线0.5%应复现1.9264.
退市代理 gone = 主板 & last_trade < E-20 (E=2026-11-30); 退市vs长期停牌无法区分, 未核实.
敏感性: (a)基线 (b)事后剔除gone候选重跑(lookahead, 非可交易规则)
(c)仅对"卡死"持仓计提: 计划卖出日exd至期末无可卖日(traded&非封跌停)且期末未成交,
按最后价再打折-30%/-100%(假设标注; 正常卖出后才退市的票不计提).
计提时点: 自max(exd,last_trade+1)起日估值打折, 期末强制平仓 proceeds=max(ratio*(1-h)-cost,0).
对照: 472 PIT主板等权 + 同门随机elig(种子1000..1029)."""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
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
maskA1=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
S,E=di["2021-01-04"],di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
print(f"FUNNEL elig_signal_stockdays={int(elig[S-1:E-1].sum())} A1_mask={int(maskA1[S-1:E-1].sum())} per_day={maskA1[S-1:E-1].sum()/(E-S-1):.2f}")

# ---------- 退市代理审计(面板层) ----------
last_tr=np.where(traded.any(0),T-1-np.argmax(traded[::-1],0),-1)
first_tr=np.where(traded.any(0),np.argmax(traded,0),-1)
gone=main&(last_tr<E-20)
print(f"DELIST_PROXY def=main&last_trade<{days[E-20]}(E-20) count={int(gone.sum())} of main={int(main.sum())} share={gone.sum()/main.sum():.4f} (delisted vs long-suspension NOT distinguished, unverified)")
for k in (5,20,60,120,250,500):
    c=int((main&(last_tr<E-k)).sum())
    print(f"LAST_TRADE main last_trade<E-{k}({days[E-k]}): {c} share_main={c/main.sum():.4f}")
for y in range(2020,2027):
    c=int((main&(np.array([int(days[t][:4]) if t>=0 else 0 for t in last_tr])==y)).sum())
    print(f"LAST_TRADE_YEAR main last_trade_year={y}: {c}")
print(f"DELIST_PROXY_DECOMP gone_total={int(gone.sum())} gone_ever_traded={int((gone&(last_tr>=0)).sum())} gone_never_traded={int((gone&(last_tr<0)).sum())} (never-traded cannot enter elig/cand: traded&nhist>=120 required)")
for k in (20,60,120,250,500):
    c=int((main&(last_tr>=0)&(last_tr<E-k)).sum())
    print(f"LAST_TRADE_EVER main ever_traded&last_trade<E-{k}: {c}")
print(f"LAST_TRADE main never_traded={int((main&(last_tr<0)).sum())} last_trade>=E={int((main&(last_tr>=E)).sum())} last_trade_in_(E-20,E)={int((main&(last_tr>=E-20)&(last_tr<E)).sum())}")
# gone中曾elig/曾A1候选(信号日口径, 窗口内)
elig_win=elig[S-1:E-1]; a1_win=maskA1[S-1:E-1]
print(f"GONE_EVER elig_stockdays={int(elig_win[:,gone].sum())} share_elig={elig_win[:,gone].sum()/elig_win.sum():.4f} uniq_gone_ever_elig={int((elig_win[:,gone].sum(0)>0).sum())}/{int(gone.sum())}")
print(f"GONE_EVER A1mask_stockdays={int(a1_win[:,gone].sum())} share_A1mask={a1_win[:,gone].sum()/a1_win.sum():.4f} uniq_gone_ever_A1={int((a1_win[:,gone].sum(0)>0).sum())}")
# 停牌面板: 主板上市后(last前)未成交日占比
susp_days=0; span_days=0
for i in np.where(main&(last_tr>first_tr))[0]:
    span=last_tr[i]-first_tr[i]+1; span_days+=span; susp_days+=span-int(traded[first_tr[i]:last_tr[i]+1,i].sum())
print(f"SUSP_PANEL main within [first,last] nontraded_days={susp_days} span_days={span_days} frac={susp_days/span_days:.4f}")

gate=np.zeros(T,bool); gate[S:E]=above[S-1:E-1]
def make_cand(mask,exclude=None):
    cand=[None]*T; skip=0; denom=0
    for t in range(S,E):
        if above[t-1]:
            b=mask[t-1]&traded[t]
            if exclude is not None: b=b&~exclude
            denom+=int(b.sum())
            idx=np.where(b&~luS[t])[0]; skip+=int(b.sum()-len(idx))
            if len(idx): cand[t]=idx
    return cand,denom,skip
cand_a,den_a,skip_a=make_cand(maskA1)
cand_b,den_b,skip_b=make_cand(maskA1,exclude=gone)
cand_rand=[None]*T
for t in range(S,E):
    if above[t-1]:
        ridx=np.where(elig[t-1]&traded[t]&~luS[t])[0]
        if len(ridx): cand_rand[t]=ridx
for lab,cand,den,skip in (("a_baseline",cand_a,den_a,skip_a),("b_excl_gone",cand_b,den_b,skip_b)):
    tot=sum(len(c) for c in cand if c is not None)
    g=sum(int(gone[c].sum()) for c in cand if c is not None)
    uniq=set()
    for c in cand:
        if c is not None: uniq.update(int(i) for i in c if gone[i])
    print(f"CAND {lab} clean_cand={tot} denom={den} skip_lu={skip} skip_rate={skip/max(den,1):.4f} cand_gone={g} share={g/max(tot,1):.4f} uniq_gone_syms={len(uniq)}")
    yrs={}
    for t in range(S,E):
        if cand[t] is not None:
            y=days[t][:4]; a,b_=yrs.get(y,(0,0)); yrs[y]=(a+len(cand[t]),b_+int(gone[cand[t]].sum()))
    print(f"CAND_YEAR {lab} "+" ".join(f"{y}:{g_}/{n_}={g_/n_:.4f}" for y,(n_,g_) in sorted(yrs.items())))

# 可卖日后缀: sellable[t,i]=traded&~dnS; stuck判定用
sellable=traded&~dnS
sell_suffix=np.zeros((T+1,N),dtype=np.int32)  # sell_suffix[t]=sum sellable[t:]
sell_suffix[:T]=np.cumsum(sellable[::-1],0)[::-1]

def run_port(cand_,gate_,seeds,start=S,end=E,K=8,Hd=10,costs=(0.0,0.0025,0.005,0.01),haircut=0.0,log=False):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); trades=[]; end_snap=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; stuck=[False]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            if log and t==end:
                for j in range(K):
                    if hold[j]>=0:
                        i=hold[j]
                        end_snap.append(dict(seed=int(seed),sym=syms[i],ent=days[ent[j]],exd=days[min(exd[j],T-1)],
                            gone=bool(gone[i]),traded_end=bool(traded[end,i]),last_trade=days[last_tr[i]] if last_tr[i]>=0 else "none",
                            stale_days=int(end-last_tr[i]),ratio=float(P[end,i]/P[ent[j],i]),stuck=bool(stuck[j])))
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    ratio=P[t,i]/P[ent[j],i]
                    forced=(t==end and not (traded[t,i] and not dnS[t,i]))
                    h=haircut if (stuck[j] and forced) else 0.0
                    cap[j]*=np.maximum(ratio*(1-h)-costs,0.0) if h>0 else (ratio-costs)
                    if log:
                        delay=t-exd[j]
                        seg=slice(exd[j],t)  # 顺延等待日 [exd, exit)
                        trades.append(dict(seed=int(seed),sym=syms[i],idx=int(i),ent=days[ent[j]],exd=days[min(exd[j],T-1)],
                            exit=days[t],delay=int(delay),gone=bool(gone[i]),forced_end=bool(forced),
                            traded_exit=bool(traded[t,i]),last_trade=days[last_tr[i]] if last_tr[i]>=0 else "none",
                            ent_to_last=int(last_tr[i]-ent[j]),ratio=float(ratio),stuck=bool(stuck[j]),
                            wait_notraded=int((~traded[seg,i]).sum()) if delay>0 else 0,
                            wait_dn=int(dnS[seg,i].sum()) if delay>0 else 0))
                    tl+=1; hold[j]=-1; stuck[j]=False
            if t<end and gate_[t] and cand_[t] is not None and len(cand_[t]):
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                            # 卡死: exd..end 无可卖日 (含exd>end则窗口空, 期末强制但属未到期, 不算卡死)
                            stuck[j]=bool(last_tr[i]<=end and exd[j]<T and sell_suffix[exd[j],i]==0)  # exd后至面板末无可卖日且期末后不再成交
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0:
                    i=hold[j]; val=cap[j]*P[t,i]/P[ent[j],i]
                    if haircut>0 and stuck[j] and (t>=max(exd[j],last_tr[i]+1) or t==end):
                        val=val*(1-haircut)
                    v[j]=val
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,trades=trades,end_snap=end_snap)

COSTS=["0%","0.25%","0.5%","1%"]
def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a,b):
    return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)

# 472对照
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
yrs_arr=np.array([int(x[:4]) for x in days])
for rate,lab in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    eq=base_curve(rate); pk=np.maximum.accumulate(eq); s1=eq[di["2023-12-29"]-S]
    yr=" ".join(f"y{y}={np.prod(1+r_b[(yrs_arr==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021,2027)) if rate==0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
def weekly(dates,lr):
    out={}
    for x,v in zip(dates,lr):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+v
    return out
dd=days[S+1:E+1]
def wk_seedmean(curves_ci):
    lr=np.diff(np.log(np.maximum(curves_ci,1e-12)),axis=1)
    wk=np.array([list(weekly(dd,lr[i]).values()) for i in range(lr.shape[0])])
    return wk.mean(0)
def wk_base(rate):
    return np.array(list(weekly(dd,np.diff(np.log(base_curve(rate)))).values()))
def tline(label,ex):
    if np.allclose(ex,0):
        print(f"{label}: n={len(ex)} excess_mean=0.0000% identical_series t=nan p=nan win=0/{len(ex)}"); return
    tt,pp=stats.ttest_1samp(ex,0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
rand=run_port(cand_rand,gate,range(1000,1030))
for ci,c in enumerate(COSTS):
    print(f"FULL RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}",flush=True)
wk_rand=wk_seedmean(rand["curves"][:,:,2]); wb_g=wk_base(0.0)

CELLS=[("a_baseline",cand_a,0.0),("b_excl_gone",cand_b,0.0),
       ("c_haircut30",cand_a,0.30),("c_haircut100",cand_a,1.00)]
results={}
for name,cand,hc in CELLS:
    full=run_port(cand,gate,range(30),haircut=hc,log=True)
    for ci,c in enumerate(COSTS):
        print(f"FULL cell={name} cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}",flush=True)
    tr=full["trades"]; n=len(tr)
    ng=sum(x["gone"] for x in tr); nst=sum(x["stuck"] for x in tr); nf=sum(x["forced_end"] for x in tr)
    print(f"TRADES cell={name} total_30seeds={n} per_seed_med={int(np.median(full['ntr']))} gone_trades={ng} share={ng/n:.4f} "
          f"uniq_gone_held={len(set(x['sym'] for x in tr if x['gone']))} stuck_trades={nst} share={nst/n:.4f} forced_end={nf} "
          f"gone_and_stuck={sum(x['gone'] and x['stuck'] for x in tr)} stuck_not_gone={sum(x['stuck'] and not x['gone'] for x in tr)}")
    wk=wk_seedmean(full["curves"][:,:,2])
    tline(f"WEEKLY cell={name}@0.5% vs BASE_gross",wk-wb_g)
    tline(f"WEEKLY cell={name}@0.5% vs RANDOM_0.5%",wk-wk_rand)
    if name!="a_baseline":
        tline(f"WEEKLY cell={name}@0.5% vs a_baseline_0.5% (paired weeks)",wk-results["a_baseline"]["wk"])
        dmed=np.median(full["fin"][:,2])-np.median(results["a_baseline"]["full"]["fin"][:,2])
        print(f"DIFF cell={name} med05_minus_a={dmed:+.4f} rel={dmed/np.median(results['a_baseline']['full']['fin'][:,2]):+.4f}")
    segs={}
    for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
        s0,e0=seg_bounds(a,b); o=run_port(cand,gate,range(30),start=s0,end=e0,haircut=hc,log=True); segs[seg]=o
        print(f"SEGMENT cell={name} {seg} standalone: "+" | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))+
              f" stuck={sum(x['stuck'] for x in o['trades'])} forced_end={sum(x['forced_end'] for x in o['trades'])} gone_trades={sum(x['gone'] for x in o['trades'])}/{len(o['trades'])} "
              f"end_unclosed_30seeds={len(o['end_snap'])} end_gone={sum(x['gone'] for x in o['end_snap'])} end_nottraded={sum(not x['traded_end'] for x in o['end_snap'])} end_stuck={sum(x['stuck'] for x in o['end_snap'])}",flush=True)
    for y in range(2021,2027):
        s0,e0=seg_bounds(f"{y}-01-01",f"{y}-12-31"); s0=max(s0,S); e0=min(e0,E)
        o=run_port(cand,gate,range(30),start=s0,end=e0,haircut=hc,log=True)
        print(f"YEAR cell={name} {y} standalone 0.5%: {summ(o,2)} occ={o['occ'].mean():.2f} stuck={sum(x['stuck'] for x in o['trades'])} forced_end={sum(x['forced_end'] for x in o['trades'])} gone_trades={sum(x['gone'] for x in o['trades'])}/{len(o['trades'])} end_unclosed_30seeds={len(o['end_snap'])} end_gone={sum(x['gone'] for x in o['end_snap'])} end_nottraded={sum(not x['traded_end'] for x in o['end_snap'])} end_stuck={sum(x['stuck'] for x in o['end_snap'])}",flush=True)
    results[name]=dict(full=full,wk=wk,segs=segs)

# ---------- 持仓层审计(基线a, 30种子逐笔) ----------
tr=results["a_baseline"]["full"]["trades"]; n=len(tr)
delay=np.array([x["delay"] for x in tr])
print(f"DELAY baseline n={n} delay0={int((delay==0).sum())} share0={(delay==0).mean():.4f} delay>0={int((delay>0).sum())} share={(delay>0).mean():.4f} "
      f"mean={delay.mean():.4f} med={np.median(delay):.1f} p90={np.percentile(delay,90):.1f} p99={np.percentile(delay,99):.1f} max={delay.max()}")
for k in (1,2,3,5,10,20,60):
    print(f"DELAY_GE delay>={k}: {int((delay>=k).sum())} share={(delay>=k).mean():.4f}")
wd=[x for x in tr if x["delay"]>0]
print(f"DELAY_CAUSE delayed={len(wd)} wait_notraded_days_total={sum(x['wait_notraded'] for x in wd)} wait_dn_days_total={sum(x['wait_dn'] for x in wd)} "
      f"delayed_with_notraded={sum(x['wait_notraded']>0 for x in wd)} delayed_with_dn={sum(x['wait_dn']>0 for x in wd)} delayed_both={sum(x['wait_notraded']>0 and x['wait_dn']>0 for x in wd)}")
print(f"DELAY_GONE gone_trades_delay>0={sum(x['gone'] and x['delay']>0 for x in tr)}/{sum(x['gone'] for x in tr)} nongone_delay>0={sum(not x['gone'] and x['delay']>0 for x in tr)}/{sum(not x['gone'] for x in tr)}")
gt=[x for x in tr if x["gone"]]
if gt:
    etl=np.array([x["ent_to_last"] for x in gt]); rat=np.array([x["ratio"] for x in gt])
    print(f"GONE_TRADES n={len(gt)} ent_to_last_trade_days med={np.median(etl):.0f} p10={np.percentile(etl,10):.0f} min={etl.min()} "
          f"last_within_hold(<=10)={int((etl<=10).sum())} last_within_60={int((etl<=60).sum())} ratio_med={np.median(rat):.4f} ratio_mean={rat.mean():.4f}")
    print("GONE_TRADE_EXAMPLES "+" ; ".join(f"{x['sym']} ent={x['ent']} exit={x['exit']} last={x['last_trade']} delay={x['delay']} ratio={x['ratio']:.4f}" for x in sorted(gt,key=lambda z:z['ent_to_last'])[:8]))
st=[x for x in tr if x["stuck"]]
print(f"STUCK baseline stuck_trades={len(st)} (exd..E no sellable day; exit forced at E last price Cf-ffill)")
for x in st[:20]:
    print(f"STUCK_EX sym={x['sym']} seed={x['seed']} ent={x['ent']} exd={x['exd']} exit={x['exit']} last={x['last_trade']} gone={x['gone']} ratio={x['ratio']:.4f} delay={x['delay']}")
snap=results["a_baseline"]["full"]["end_snap"]
print(f"END_SNAP baseline at {days[E]} before forced exit: holdings_30seeds={len(snap)} per_seed={len(snap)/30:.2f} "
      f"gone={sum(x['gone'] for x in snap)} not_traded_end={sum(not x['traded_end'] for x in snap)} stuck={sum(x['stuck'] for x in snap)} "
      f"stale>20d={sum(x['stale_days']>20 for x in snap)} max_stale={max([x['stale_days'] for x in snap],default=0)} "
      f"valuation=last Cf ffill via P (flat during suspension, Rc=0), forced exit ratio-cost at E")
for x in sorted(snap,key=lambda z:-z["stale_days"])[:8]:
    print(f"END_EX seed={x['seed']} sym={x['sym']} ent={x['ent']} exd={x['exd']} last={x['last_trade']} stale={x['stale_days']} gone={x['gone']} traded_end={x['traded_end']} stuck={x['stuck']} ratio={x['ratio']:.4f}")
print(f"LAST_ENTRY baseline max_ent={max(x['ent'] for x in tr)} gate_open_last={days[max(t for t in range(S,E) if gate[t])]} cand_last_day={days[max(t for t in range(S,E) if cand_a[t] is not None)]}")
from collections import Counter
gc=Counter(x['sym'] for x in gt)
print("GONE_HELD_UNIQ "+" ; ".join(f"{sym}:n={c} last={[x['last_trade'] for x in gt if x['sym']==sym][0]} ent_range={min(x['ent'] for x in gt if x['sym']==sym)}..{max(x['ent'] for x in gt if x['sym']==sym)}" for sym,c in gc.most_common()))
print("TRIALS 4 cells (a baseline, b ex-post excl gone lookahead, c stuck-only haircut -30%/-100% assumption) x4 costs + segments/years standalone + 1 random control 30 seeds; no threshold scan (gone=E-20 fixed from 536), no selection; rule family full-sample history (~15000 sets, unverified count carried from 536)")
print("NOTE b is lookahead sensitivity NOT tradable (gone known only ex post); c haircut is assumption, true delisting recovery unverified; delisted vs long-suspension not distinguished (unverified); standalone segment/year=pseudo-OOS; Cf split-adjusted only, dividend unverified; slippage beyond cost unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
