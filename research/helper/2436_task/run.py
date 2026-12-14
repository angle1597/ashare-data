#!/usr/bin/env python3
"""2436 周内效应: W4与冷门池入场星期一至五逐日净收益, 周t与两段稳定性。
复用 helper2394 冷门62 canonical 全宇宙引擎(0.5%中位assert 2.8759) 与
helper2394/2397 W4原格引擎(0.5%中位assert 3.7996), 只按入场日星期
(Mon=0..Fri=4, 入场日为实际交易日, 节假日不顺延归类)事后分组描述。
W4: 事件层=全部信号(247, en开盘->en+1收盘顺延, 净=r-cost, 胜率净>0);
  入选层=30种子实际成交笔(净=f*(r-cost)为组合因子增量, 另报r-cost)。
冷门: 30种子入选笔(净=r-cost, 槽口径); log贡献/笔=log(1+r-cost)/8
  (8槽各1/8近似组合log贡献, 全组合终值=8槽终值均值故log终值!=贡献和)。
周聚合t: 每种子按入场日ISO周汇总该组log贡献(W4入选层log(1+f*(r-cost)),
  冷门log(1+r-cost)/8), 无入场周记0, 全302周单样本t vs0, 报30种子中位;
  两段同法限段内周(入场年在段内)。事件层周t: 按周汇总事件净均值? 不做,
  事件层只报n/净均值/胜率, 周t在入选层(可交易口径)。
多重比较: 5星期x2策略=10组, 两段再x2=20组次, 只描述不做星期过滤规则,
  不扫阈值、不选星期。成本0.5%主报, 0.25/1%附(净均值平移)。
区间2021-01-04..2026-11-30, 主板3446含退市逐日真实isST, T+1可执行。
"""
import hashlib, json, os, warnings, datetime
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw
HERE=os.path.dirname(os.path.abspath(__file__)); W=os.path.expanduser("~/workspace/18w-work")
F1,F2=f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"; LINES=[]
def log(*a):
    s=" ".join(str(x) for x in a); LINES.append(s); print(s,flush=True)
for f,exp in ((F1,"d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
              (F2,"9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h=hashlib.sha256(open(f,"rb").read()).hexdigest()
    log(f"INPUT {f} sha256={h} bytes={os.path.getsize(f)}"); assert h==exp
d=np.load(F1,allow_pickle=True); O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(F2,allow_pickle=True); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); RAW=bs["close_bs"].astype(float); AMTBS=bs["amt"].astype(float)
T,N=C.shape; yrs=np.array([int(x[:4]) for x in days])
wd=np.array([datetime.date.fromisoformat(x).weekday() for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0); Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
s0=days.index("2021-01-04"); e0=days.index("2026-11-30"); COSTS=(0.0025,0.005,0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS weekday_groups=5x2strategies=10 segment_groups=20 param_search=0 weekday_filter_rule=none descriptive_only")
# 等权+门
m=main[None,:]&traded&~bad
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
eqw=np.cumprod(1+mret[s0:e0+1])
mg=main[None,:]&traded&~bad&(np.arange(T)[:,None]>0)
mret_g=np.array([Rc[t,mg[t]].mean() if mg[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret_g); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
log(f"EQW terminal={eqw[-1]:.4f} mdd={(np.concatenate([[1],eqw])/np.maximum.accumulate(np.concatenate([[1],eqw]))-1).min():.4f}")
# 冷门
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=(traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&main[None,:]&(~ISST)
      &np.isfinite(RAW)&(RAW>=3)&(amt_raw>0))
def pct_within(x,e_):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(e_[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
P=np.cumprod(1+Rc,axis=0)
with np.errstate(invalid="ignore",divide="ignore"):
    open_gap=np.full_like(C,np.nan); open_gap[1:]=O[1:]/Cf[:-1]-1
tradable_entry=traded&np.isfinite(O)&(O>0)&np.isfinite(open_gap)&(open_gap<0.095)
def cands_by_entry(mask_):
    cands=[None]*T
    for t in range(s0,e0):
        s=t-1
        if not above[s]: continue
        idx=np.where(mask_[s]&tradable_entry[t])[0]
        if len(idx): cands[t]=idx
    return cands
def run_cold(cands_,K=8,Hd=10,nsim=30):
    nc=len(COSTS); curves=[]; alltr=[]
    for k in range(nsim):
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent_adj=[0.0]*K; exd=[0]*K; ent=[0]*K
        eq=np.zeros((e0-s0+1,nc)); trades=[]
        for t in range(s0,e0+1):
            if t<e0 and cands_[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cands_[t] if int(i) not in held]
                    rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                    for j,i in zip(free,cl):
                        hold[j]=i; exd[j]=t+Hd; ent[j]=t; ent_adj[j]=P[t-1,i]*O[t,i]/Cf[t-1,i]
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e0):
                    r=P[t,i]/ent_adj[j]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1
                    trades.append(dict(en=int(ent[j]),ex=int(t),i=int(i),r=float(r),yr=int(yrs[ent[j]])))
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/ent_adj[j]
            eq[t-s0]=v.sum(0)
        curves.append(eq); alltr.append(trades)
    return np.array(curves),alltr
sig_days=list(range(s0-1,e0-1)); gate_open=int(sum(1 for s in sig_days if above[s]))
log(f"FUNNEL COLD62 univ_main={int(main.sum())} signal_days={len(sig_days)} elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
cold_curves,cold_trades=run_cold(cands_by_entry(mask))
rand_curves,_=run_cold(cands_by_entry(elig))
# W4
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_f(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(10000//(p*100))*100; return sh*p/10000 if sh>0 else 0.0
sig={}
for en in range(s0+1,e0):
    t=en-1
    cand=np.where(LU[t]&~LU[t-1]&main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(rp60[t])&(rp60[t]<=0.5))[0]
    if len(cand)==0: continue
    op=O[en,cand]/Cf[t,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
    if len(keep): sig[en]=keep
log(f"FUNNEL W4 univ_main={int(main.sum())} signals={sum(len(v) for v in sig.values())} signal_days={len(sig)} band=[0.96,0.97] rp60<=0.5 hold=1")
def run_basket(sig_,cost=0.005,seeds=range(30)):
    ens=sorted(sig_); runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); tl=[]; free=s0
        for en in ens:
            if en<free: continue
            idx=sig_[en][np.isfinite(O[en,sig_[en]])]
            if len(idx)==0: continue
            i=int(idx[rng.integers(len(idx))]); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken=[]; free2=s0
        for en,x,i in tl:
            if en<free2: continue
            f=lot_f(O[en,i])
            if f<=0: continue
            taken.append(dict(en=int(en),ex=int(x),i=int(i),f=float(f),r=float(C[x,i]/O[en,i]-1),yr=int(yrs[en])))
            free2=x+1
        term=float(np.prod([1+t["f"]*(t["r"]-cost) for t in taken])) if taken else 1.0
        runs.append(dict(seed=sd,terminal=term,trades=taken))
    return runs
def basket_curves(runs,cost):
    curves=[]
    for r in runs:
        eq=np.ones(e0-s0+1); cap=1.0; ti=0
        tr=sorted(r["trades"],key=lambda z:z["en"]); cur=None
        for tt in range(s0,e0+1):
            while ti<len(tr) and tr[ti]["en"]==tt: cur=(tr[ti],cap); ti+=1
            if cur is not None:
                z,base=cur
                if tt<z["ex"]: eq[tt-s0]=base*(1-z["f"]+z["f"]*Cf[tt,z["i"]]/O[z["en"],z["i"]])
                elif tt==z["ex"]: cap=base*(1+z["f"]*(z["r"]-cost)); eq[tt-s0]=cap; cur=None
                else: eq[tt-s0]=cap
            else: eq[tt-s0]=cap
        curves.append(eq)
    return np.array(curves)
pool={en:np.where(main&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3))[0] for en in sig}
w4_runs={c:run_basket(sig,cost=c) for c in COSTS}
w4_rand={c:run_basket(pool,cost=c,seeds=range(1000,1030)) for c in COSTS}
# 周结构
dts=days[s0:e0+1]
wk_key=[]
for x in dts:
    iso=datetime.date.fromisoformat(x).isocalendar(); wk_key.append(f"{x[:4]}-{iso[1]:02d}")  # 同2394 wk_groups口径(日历年+ISO周号)
uniq=sorted(set(wk_key)); wk_idx={k:i for i,k in enumerate(uniq)}
day_wk=np.array([wk_idx[k] for k in wk_key]); NW=len(uniq)
wk_year=np.array([int(dts[np.where(day_wk==i)[0][0]][:4]) for i in range(NW)])
def weekly(curves):
    ext=np.hstack([np.ones((len(curves),1)),curves]); out=np.zeros((len(curves),NW))
    for i in range(NW):
        idx=np.where(day_wk==i)[0]; out[:,i]=ext[:,idx[-1]+1]/ext[:,idx[0]]-1
    return out
def t1(x):
    x=np.asarray(x,float)
    if len(x)<2 or np.std(x,ddof=1)==0: return float("nan")
    return float(stats.ttest_1samp(x,0).statistic)
def seg_year_curve(cur):
    segs=[]; yo=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur)); segs.append(float(np.median(cur[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur)); yo.append(float(np.median(cur[:,idx[-1]]/base)))
    return segs,yo
def seg_year_trades(runs,cost):
    def med(lo,hi):
        vals=[float(np.prod([1+t["f"]*(t["r"]-cost) for t in r["trades"] if lo<=t["yr"]<=hi])) if any(lo<=t["yr"]<=hi for t in r["trades"]) else np.nan for r in runs]
        return float(np.nanmedian(vals))
    return [med(2021,2023),med(2024,2026)],[med(y,y) for y in range(2021,2027)]
results={"task":"2436 weekday effect","nweeks":NW,"cold":{},"w4":{},"weekday":{}}
def summarize(name,curves_by,rand_by,seg_fn):
    out={}
    w_eqw=weekly(eqw[None,:])[0]
    for cost in COSTS:
        cur=curves_by[cost]; fin=cur[:,-1]
        ext=np.hstack([np.ones((len(cur),1)),cur]); mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
        w=weekly(cur); segs,yo=seg_fn(cost); rfin=rand_by[cost][:,-1]
        rec=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),
                 mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yo,
                 wk_t_vs0_med=float(np.median([t1(w[k]) for k in range(len(cur))])),
                 wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w[k],w_eqw).statistic for k in range(len(cur))])),
                 eqw=float(eqw[-1]),diff=float(np.median(fin)-eqw[-1]),
                 rand_med=float(np.median(rfin)),rand_p10=float(np.percentile(rfin,10)),rand_p90=float(np.percentile(rfin,90)))
        out[str(cost)]=rec
        log(f"BASE {name} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} yrs="+",".join(f"{2021+i}:{y:.4f}" for i,y in enumerate(yo))+f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} eqw={rec['eqw']:.4f} diff_vs_eqw={rec['diff']:+.4f} rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f}")
    return out
cold_by={c:cold_curves[:,:,i] for i,c in enumerate(COSTS)}
cold_rby={c:rand_curves[:,:,i] for i,c in enumerate(COSTS)}
results["cold"]=summarize("COLD62",cold_by,cold_rby,lambda c:seg_year_curve(cold_by[c]))
assert abs(results["cold"]["0.005"]["med"]-2.8759)<5e-5, results["cold"]["0.005"]["med"]
log(f"CHECK cold_med_0.5pct={results['cold']['0.005']['med']:.4f} assert=2.8759 PASS trades_med={np.median([len(x) for x in cold_trades]):.0f} trades_allseeds={sum(len(x) for x in cold_trades)} rand_trades_med=720")
w4_by={c:basket_curves(w4_runs[c],c) for c in COSTS}
w4_rby={c:basket_curves(w4_rand[c],c) for c in COSTS}
results["w4"]=summarize("W4",w4_by,w4_rby,lambda c:seg_year_trades(w4_runs[c],c))
assert abs(results["w4"]["0.005"]["med"]-3.7996)<5e-5, results["w4"]["0.005"]["med"]
log(f"CHECK w4_med_0.5pct={results['w4']['0.005']['med']:.4f} assert=3.7996 PASS trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f} trades_allseeds={sum(len(r['trades']) for r in w4_runs[0.005])}")
# 入场日星期分布(交易日历)
for w_ in range(5):
    log(f"CALENDAR wd={w_} trading_days={int(sum(1 for t in range(s0,e0+1) if wd[t]==w_))}")
log(f"WEEKS nweeks={NW} seg21-23_weeks={int(((wk_year>=2021)&(wk_year<=2023)).sum())} seg24-26_weeks={int(((wk_year>=2024)&(wk_year<=2026)).sum())} (week assigned by first trading day year)")
# ---- W4 事件层 ----
events=[]
for en in sorted(sig):
    for i in sig[en]:
        x=exit_defer(en,int(i),en+1)
        if x is None: continue
        events.append(dict(en=int(en),r=float(C[x,i]/O[en,i]-1),yr=int(yrs[en])))
log(f"EVENT W4 n={len(events)} gross_mean={np.mean([e['r'] for e in events]):+.4f} net05_mean={np.mean([e['r']-0.005 for e in events]):+.4f} win_net05={np.mean([e['r']-0.005>0 for e in events]):.4f}")
def group_stats(trades_list,logfn,netfn):
    """trades_list: list per seed of trade dicts; returns per wd dict."""
    out={}
    for w_ in range(5):
        for seg,(lo,hi) in [("all",(2021,2026)),("21-23",(2021,2023)),("24-26",(2024,2026))]:
            per_seed_n=[]; nets=[]; logs=[]
            wk_t=[]
            wk_mask=np.ones(NW,bool) if seg=="all" else ((wk_year>=lo)&(wk_year<=hi))
            for trades in trades_list:
                sel=[t for t in trades if wd[t["en"]]==w_ and lo<=t["yr"]<=hi]
                per_seed_n.append(len(sel)); nets += [netfn(t) for t in sel]; logs += [logfn(t) for t in sel]
                wk_sum=np.zeros(NW)
                for t in sel: wk_sum[day_wk[t["en"]-s0]]+=logfn(t)
                wk_t.append(t1(wk_sum[wk_mask]))
            out[(w_,seg)]=dict(n_all=len(nets),n_med=float(np.median(per_seed_n)),
                net_mean=float(np.mean(nets)) if nets else float("nan"),
                net_med=float(np.median(nets)) if nets else float("nan"),
                win=float(np.mean(np.array(nets)>0)) if nets else float("nan"),
                log_sum_med=float(np.median([sum(logfn(t) for t in trades if wd[t["en"]]==w_ and lo<=t["yr"]<=hi) for trades in trades_list])),
                log_mean=float(np.mean(logs)) if logs else float("nan"),
                wk_t_med=float(np.nanmedian(wk_t)),nweeks=int(wk_mask.sum()))
    return out
WN=["Mon","Tue","Wed","Thu","Fri"]
# W4 event table (no seed)
for seg,(lo,hi) in [("all",(2021,2026)),("21-23",(2021,2023)),("24-26",(2024,2026))]:
    for w_ in range(5):
        sel=[e for e in events if wd[e["en"]]==w_ and lo<=e["yr"]<=hi]
        if sel:
            log(f"W4EVENT seg={seg} wd={WN[w_]} n={len(sel)} net025_mean={np.mean([e['r']-0.0025 for e in sel]):+.4f} net05_mean={np.mean([e['r']-0.005 for e in sel]):+.4f} net10_mean={np.mean([e['r']-0.01 for e in sel]):+.4f} net05_med={np.median([e['r']-0.005 for e in sel]):+.4f} win_net05={np.mean([e['r']-0.005>0 for e in sel]):.4f}")
        else:
            log(f"W4EVENT seg={seg} wd={WN[w_]} n=0 net05_mean=NA win_net05=NA")
# W4 selected
w4_sel=group_stats([r["trades"] for r in w4_runs[0.005]],
                   lambda t: float(np.log(1+t["f"]*(t["r"]-0.005))),
                   lambda t: t["r"]-0.005)
for seg in ("all","21-23","24-26"):
    for w_ in range(5):
        g=w4_sel[(w_,seg)]
        log(f"W4SEL seg={seg} wd={WN[w_]} n_allseeds={g['n_all']} n_med={g['n_med']:.0f} net05_mean={g['net_mean']:+.4f} net05_med={g['net_med']:+.4f} win_net05={g['win']:.4f} logsum_med={g['log_sum_med']:+.4f} wk_t_med={g['wk_t_med']:.3f} nweeks={g['nweeks']}")
# Cold selected
cold_sel=group_stats(cold_trades,
                     lambda t: float(np.log(max(1+t["r"]-0.005,1e-12))/8),
                     lambda t: t["r"]-0.005)
for seg in ("all","21-23","24-26"):
    for w_ in range(5):
        g=cold_sel[(w_,seg)]
        log(f"COLDSEL seg={seg} wd={WN[w_]} n_allseeds={g['n_all']} n_med={g['n_med']:.0f} net025_mean={g['net_mean']+0.0025:+.4f} net05_mean={g['net_mean']:+.4f} net10_mean={g['net_mean']-0.005:+.4f} net05_med={g['net_med']:+.4f} win_net05={g['win']:.4f} logcontrib_sum_med={g['log_sum_med']:+.4f} logcontrib_mean={g['log_mean']:+.5f} wk_t_med={g['wk_t_med']:.3f} nweeks={g['nweeks']}")
# 汇总: 各组log贡献占比(中位种子口径用log_sum_med)
for name,sel in (("W4SEL",w4_sel),("COLDSEL",cold_sel)):
    tot=sum(sel[(w_,"all")]["log_sum_med"] for w_ in range(5))
    log(f"SHARE {name} logsum_med_total={tot:+.4f} "+" ".join(f"{WN[w_]}={sel[(w_,'all')]['log_sum_med']/tot:.4f}" if tot!=0 else f"{WN[w_]}=NA" for w_ in range(5)))
    for seg in ("21-23","24-26"):
        tot2=sum(sel[(w_,seg)]["log_sum_med"] for w_ in range(5))
        log(f"SHARE {name} seg={seg} logsum_med_total={tot2:+.4f} "+" ".join(f"{WN[w_]}={sel[(w_,seg)]['log_sum_med']/tot2:.4f}" if tot2!=0 else f"{WN[w_]}=NA" for w_ in range(5)))
results["weekday"]={"w4_sel":{f"{WN[w_]}_{seg}":w4_sel[(w_,seg)] for w_ in range(5) for seg in ("all","21-23","24-26")},
                    "cold_sel":{f"{WN[w_]}_{seg}":cold_sel[(w_,seg)] for w_ in range(5) for seg in ("all","21-23","24-26")}}
log("MULTIPLE_COMPARISON groups=5weekdayx2strategies=10 segment_cells=20 wk_t_cells=20(10all+20seg=30 t-values reported) no_weekday_filter no_threshold_scan")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
json.dump(results,open(f"{HERE}/results.json","w"),ensure_ascii=False,indent=2)
open(f"{HERE}/output.txt","w").write("\n".join(LINES)+"\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
