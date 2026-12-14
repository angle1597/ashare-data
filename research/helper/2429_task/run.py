#!/usr/bin/env python3
"""2429 冷门池与W4信号同日重叠度: 重叠日数/两策略相关性/50-50合并曲线与回撤。
事前写定(只描述不调权重不选最优): 权重固定50/50, 两口径并列——
 (A)日再平衡: 合并日收益=0.5*冷门日收益+0.5*W4日收益复利(再平衡本身成本未计,未核实);
 (B)不再平衡: 合并净值=0.5*冷门净值+0.5*W4净值(期初各半,权重漂移)。
种子配对: 冷门seed k 与 W4 seed k 配对(k=0..29,配对任意,报30对分布);
 随机合并同法: 冷门随机mask seed k 与 W4随机 seed 1000+k。
复用2394冷门八槽引擎(全宇宙)与2397/2394 W4原格引擎,基线assert:
 冷门全0.5%终值中位2.8759, W4 0.5%中位3.7996(四舍五入4位)。
重叠定义: 冷门门开候选日=信号日s: above[s]且候选mask[s]非空;
 W4落带信号日=t=en-1且开盘带[0.96,0.97]内有股(落带在en开盘才确认,信号日记t);
 入场日口径另报: 冷门t=s+1可成交候选非空 vs W4 en。
 同股同日: 信号日候选集∩W4落带集、入场日可成交候选集∩W4落带集、
 及实际入选同股同入场日(各种子对)。
相关: 日收益/ISO周收益 Pearson, 全期+两段(2021-23/2024-26,按收益日/年首日年),三档成本,30种子对中位(p10/p90)。
成本往返0.25/0.5/1%;等权未扣成本作锚;随机=两随机袖同法合并。
不报新过线: 合并不做五线判定,W4此前偶半不过降级观察,合并仅描述。
数据 cache_full5_v2+bs_aligned_v2 sha256 assert同2394;净值2021-01-04..2026-11-30;
主板3446含退市,逐日真实isST point-in-time。试验数见TRIALS行,参数搜索=0,权重搜索=0。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE=os.path.dirname(os.path.abspath(__file__))
W=os.path.expanduser("~/workspace/18w-work")
F1=f"{W}/data/cache_full5_v2.npz"; F2=f"{W}/bs_aligned_v2.npz"
LINES=[]
def log(*a):
    s=" ".join(str(x) for x in a); LINES.append(s); print(s,flush=True)
for f,exp in ((F1,"d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
              (F2,"9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h=hashlib.sha256()
    with open(f,"rb") as fh:
        for chunk in iter(lambda:fh.read(1<<20),b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest()==exp,"SHA mismatch STOP"
d=np.load(F1,allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(F2,allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); RAW=bs["close_bs"].astype(float); AMTBS=bs["amt"].astype(float)
T,N=C.shape; yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
s0=days.index("2021-01-04"); e0=days.index("2026-11-30"); COSTS=(0.0025,0.005,0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS cold_full(elig+rand)x30seeds_3costs_parallel + W4(sig+rand)x30seedsx3costs + merge2methodsx3costsx30seedpairs + corr_daily_weeklyx3costsx3periods param_search=0 weight_search=0 weights_fixed=50/50")
log("NOTE 只描述不调权重不选最优; 合并不做五线判定不报新过线; 日再平衡成本未计(未核实)")
# 等权+门
m_eq=main&traded&~bad
mr=np.array([Rc[t,m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw=np.cumprod(1+mr[s0:e0+1])
m_gate=m_eq&(np.arange(T)[:,None]>0)
mr_g=np.array([Rc[t,m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mr_g); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
ext=np.concatenate([[1.0],eqw])
log(f"EQW terminal={eqw[-1]:.4f} mdd={float((ext/np.maximum.accumulate(ext)-1).min()):.4f}")
# 冷门
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=(traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&main&(~ISST)
      &np.isfinite(RAW)&(RAW>=3)&(amt_raw>0))
def pct_within(x,elig_):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig_[t])[0]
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
    nc=len(COSTS); curves=[]; stats_l=[]
    for k in range(nsim):
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent_adj=[0.0]*K; exd=[0]*K
        eq=np.zeros((e0-s0+1,nc)); ntr=0; entries=[]
        for t in range(s0,e0+1):
            if t<e0 and cands_[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cands_[t] if int(i) not in held]
                    rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                    for j,i in zip(free,cl):
                        hold[j]=i; exd[j]=t+Hd; entries.append((t,i))
                        ent_adj[j]=P[t-1,i]*O[t,i]/Cf[t-1,i]
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e0):
                    r=P[t,i]/ent_adj[j]-1; cap[j]*=(1+r-np.array(COSTS)); ntr+=1; hold[j]=-1
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/ent_adj[j]
            eq[t-s0]=v.sum(0)
        curves.append(eq); stats_l.append(dict(ntr=ntr,entries=entries))
    return np.array(curves),stats_l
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
def w4_signals(band=(0.96,0.97)):
    sig={}
    for en in range(s0+1,e0):
        t=en-1
        cand=np.where(LU[t]&~LU[t-1]&main&valid[t]&~ISST[t]&(Cf[t]>=3)
                      &np.isfinite(rp60[t])&(rp60[t]<=0.5))[0]
        if len(cand)==0: continue
        op=O[en,cand]/Cf[t,cand]; keep=cand[(op>=band[0])&(op<=band[1])]
        if len(keep): sig[en]=keep
    return sig
def run_basket(sig,cost=0.005,seeds=range(30)):
    ens=sorted(sig); runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); tl,free=[],s0
        for en in ens:
            if en<free: continue
            idx=sig[en][np.isfinite(O[en,sig[en]])]
            if len(idx)==0: continue
            i=int(idx[rng.integers(len(idx))]); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken,free2=[],s0
        for en,x,i in tl:
            if en<free2: continue
            f=lot_f(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,f=f,r=C[x,i]/O[en,i]-1,cost=cost,yr=int(yrs[en])))
            free2=x+1
        term=float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in taken])) if taken else 1.0
        runs.append(dict(seed=sd,terminal=term,trades=taken))
    return runs
def basket_curves(runs):
    curves=[]
    for r in runs:
        eq=np.ones(e0-s0+1); cap=1.0; ti=0
        tr=sorted(r["trades"],key=lambda z:z["en"]); cur=None
        for tt in range(s0,e0+1):
            while ti<len(tr) and tr[ti]["en"]==tt: cur=(tr[ti],cap); ti+=1
            if cur is not None:
                z,base=cur
                if tt<z["ex"]: eq[tt-s0]=base*(1-z["f"]+z["f"]*Cf[tt,z["i"]]/O[z["en"],z["i"]])
                elif tt==z["ex"]: cap=base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-s0]=cap; cur=None
                else: eq[tt-s0]=cap
            else: eq[tt-s0]=cap
        curves.append(eq)
    return np.array(curves)
# 跑两袖+随机
sig_days=list(range(s0-1,e0-1)); gate_open=int(sum(1 for s in sig_days if above[s]))
cands=cands_by_entry(mask)
log(f"FUNNEL COLD elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
cold_curves,cold_st=run_cold(cands)
cold_rand_curves,cold_rand_st=run_cold(cands_by_entry(elig))
sig=w4_signals()
pool={en:np.where(main&valid[en-1]&~ISST[en-1]&(Cf[en-1]>=3))[0] for en in sig}
log(f"FUNNEL W4 signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
w4_runs={c:run_basket(sig,cost=c) for c in COSTS}
w4_rand_runs={c:run_basket(pool,cost=c,seeds=range(1000,1030)) for c in COSTS}
cold_by={c:cold_curves[:,:,i] for i,c in enumerate(COSTS)}
cold_rand_by={c:cold_rand_curves[:,:,i] for i,c in enumerate(COSTS)}
w4_by={c:basket_curves(w4_runs[c]) for c in COSTS}
w4_rand_by={c:basket_curves(w4_rand_runs[c]) for c in COSTS}
log(f"SELECTED cold_trades_med={np.median([x['ntr'] for x in cold_st]):.0f} cold_rand_trades_med={np.median([x['ntr'] for x in cold_rand_st]):.0f} w4_trades_med={np.median([len(r['trades']) for r in w4_runs[0.005]]):.0f} w4_rand_trades_med={np.median([len(r['trades']) for r in w4_rand_runs[0.005]]):.0f}")
cold_med05=float(np.median(cold_by[0.005][:,-1])); w4_med05=float(np.median(w4_by[0.005][:,-1]))
log(f"BASELINE cold_med_0.5%={cold_med05:.4f} (assert 2.8759) w4_med_0.5%={w4_med05:.4f} (assert 3.7996)")
assert round(cold_med05,4)==2.8759 and round(w4_med05,4)==3.7996,"BASELINE mismatch STOP"
# ---- 重叠 ----
A_sig=set(s for s in sig_days if above[s] and mask[s].any())
B_sig=set(en-1 for en in sig)
A_ent=set(t for t in range(s0,e0) if cands[t] is not None)
B_ent=set(sig.keys())
def overlap_stats(A,B,universe,label):
    inter=A&B; exp=len(A)*len(B)/len(universe) if universe else float('nan')
    jac=len(inter)/len(A|B) if A|B else float('nan')
    log(f"OVERLAP {label} A_days={len(A)} B_days={len(B)} universe_days={len(universe)} overlap_days={len(inter)} expected_indep={exp:.1f} ratio_vs_indep={len(inter)/exp:.3f} jaccard={jac:.4f} A_share_overlapped={len(inter)/len(A):.4f} B_share_overlapped={len(inter)/len(B):.4f}")
    return dict(A=len(A),B=len(B),universe=len(universe),overlap=len(inter),expected_indep=float(exp),
                ratio=float(len(inter)/exp),jaccard=float(jac))
ov={}
ov['signal']=overlap_stats(A_sig,B_sig,set(sig_days),"signal_cold_gate_cand_vs_w4_band")
ov['entry']=overlap_stats(A_ent,B_ent,set(range(s0,e0)),"entry_cold_tradable_vs_w4_en")
# 同股同日
w4_by_sigday={en-1:set(int(i) for i in v) for en,v in sig.items()}
same_sig_days=0; same_sig_pairs=0
for s in A_sig&B_sig:
    inter=set(np.where(mask[s])[0].tolist())&w4_by_sigday.get(s,set())
    same_sig_pairs+=len(inter); same_sig_days+= 1 if inter else 0
same_ent_days=0; same_ent_pairs=0
for t in A_ent&B_ent:
    inter=set(int(i) for i in cands[t])&set(int(i) for i in sig[t])
    same_ent_pairs+=len(inter); same_ent_days+= 1 if inter else 0
log(f"SAME_STOCK signal_day pairs={same_sig_pairs} days_with_any={same_sig_days} (of overlap_days={len(A_sig&B_sig)}) cold_cand_stockdays_on_overlap={int(sum(mask[s].sum() for s in A_sig&B_sig))} w4_stockdays_on_overlap={int(sum(len(w4_by_sigday[s]) for s in A_sig&B_sig))}")
log(f"SAME_STOCK entry_day pairs={same_ent_pairs} days_with_any={same_ent_days} (of overlap_days={len(A_ent&B_ent)}) cold_tradable_stockdays_on_overlap={int(sum(len(cands[t]) for t in A_ent&B_ent))} w4_stockdays_on_overlap={int(sum(len(sig[t]) for t in A_ent&B_ent))}")
# 逐年重叠(信号日)
for y in range(2021,2027):
    A={s for s in A_sig if yrs[s]==y}; B={s for s in B_sig if yrs[s]==y}
    log(f"OVERLAP_YEAR {y} cold_days={len(A)} w4_days={len(B)} overlap_days={len(A&B)}")
# 实际入选同股同入场日 + 同日入场(不同股)
sel_same_stock=[]; sel_same_day=[]
for k in range(30):
    ce=set(cold_st[k]['entries']); we=set((t['en'],t['i']) for t in w4_runs[0.005][k]['trades'])
    sel_same_stock.append(len(ce&we))
    sel_same_day.append(len(set(t for t,_ in ce)&set(t for t,_ in we)))
log(f"SELECTED_OVERLAP same_stock_same_entryday_per_seedpair med={np.median(sel_same_stock):.0f} range={min(sel_same_stock)}..{max(sel_same_stock)} same_entryday_any_stock med={np.median(sel_same_day):.0f} range={min(sel_same_day)}..{max(sel_same_day)}")
ov.update(same_stock_signal_pairs=int(same_sig_pairs),same_stock_signal_days=int(same_sig_days),
          same_stock_entry_pairs=int(same_ent_pairs),same_stock_entry_days=int(same_ent_days),
          selected_same_stock_med=float(np.median(sel_same_stock)),
          selected_same_day_med=float(np.median(sel_same_day)))
# ---- 统计工具 ----
dts=days[s0:e0+1]
wk=pd.Series(dts).str[:4]+"-"+pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS=list(wk.groupby(wk).indices.values()); WK_YR=[int(dts[g[0]][:4]) for g in GROUPS]
def weekly(curves):
    curves=np.atleast_2d(curves); ext=np.hstack([np.ones((len(curves),1)),curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def daily_ret(curves):
    curves=np.atleast_2d(curves); ext=np.hstack([np.ones((len(curves),1)),curves])
    return ext[:,1:]/ext[:,:-1]-1
def seg_year_curve(cur):
    segs,yrs_out=[],[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur))
        yrs_out.append(float(np.median(cur[:,idx[-1]]/base)))
    return segs,yrs_out
def summarize(name,cur,rand_cur):
    fin=cur[:,-1]; ext=np.hstack([np.ones((len(cur),1)),cur])
    mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
    w=weekly(cur); w_eqw=weekly(eqw)[0]; wr=weekly(rand_cur); rfin=rand_cur[:,-1]
    t0=[stats.ttest_1samp(w[k],0).statistic for k in range(len(cur))]
    te=[stats.ttest_rel(w[k],w_eqw).statistic for k in range(len(cur))]
    tr=[stats.ttest_rel(w[k],wr[k]).statistic for k in range(len(cur))]
    segs,yrs_out=seg_year_curve(cur)
    rec=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),
             mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yrs_out,
             wk_t_vs0_med=float(np.median(t0)),wk_t_vsEQW_med=float(np.median(te)),
             wk_t_vsEQW_p10=float(np.percentile(te,10)),wk_t_vsEQW_p90=float(np.percentile(te,90)),
             eqw_terminal=float(eqw[-1]),diff_vs_eqw=float(np.median(fin)-eqw[-1]),
             ratio_vs_eqw=float(np.median(fin)/eqw[-1]),
             rand_med=float(np.median(rfin)),rand_p10=float(np.percentile(rfin,10)),
             rand_p90=float(np.percentile(rfin,90)),rand_inc=float(np.median(fin)-np.median(rfin)),
             wk_t_vsRAND_med=float(np.median(tr)),
             wk_t_vsRAND_p10=float(np.percentile(tr,10)),wk_t_vsRAND_p90=float(np.percentile(tr,90)))
    log(f"{name} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} yrs="+",".join(f"{2021+i}:{y:.4f}" for i,y in enumerate(yrs_out))+f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f} wk_t_vsRAND_p10={rec['wk_t_vsRAND_p10']:.3f} wk_t_vsRAND_p90={rec['wk_t_vsRAND_p90']:.3f}")
    return rec
def merge_curves(a,b,method):
    if method=="daily_rebal":
        ra,rb=daily_ret(a),daily_ret(b); return np.cumprod(1+0.5*ra+0.5*rb,axis=1)
    else: return 0.5*a+0.5*b
results=dict(task="2429 冷门池与W4同日重叠/相关/50-50合并(只描述)",
  panel=dict(T=T,N=N,first=days[0],last=days[-1],main=int(main.sum()),nav_start=days[s0],nav_end=days[e0]),
  costs=list(COSTS),nweeks=len(GROUPS),overlap=ov,
  trials="cold+rand 30seeds; W4+rand 30seeds; merge 2methods x3costs x30 seedpairs; corr daily/weekly x3costs x3periods; param/weight search=0",
  eqw_terminal=float(eqw[-1]),components={},merged={},corr={},
  rolling_oos="未核实（本项未做滚动样本外）")
for c in COSTS:
    results["components"][f"cold_{c}"]=summarize(f"COMPONENT COLD cost={c}",cold_by[c],cold_rand_by[c])
    results["components"][f"w4_{c}"]=summarize(f"COMPONENT W4 cost={c}",w4_by[c],w4_rand_by[c])
for method in ("daily_rebal","no_rebal"):
    results["merged"][method]={}
    for c in COSTS:
        cur=merge_curves(cold_by[c],w4_by[c],method)
        rcur=merge_curves(cold_rand_by[c],w4_rand_by[c],method)
        results["merged"][method][str(c)]=summarize(f"MERGED50 {method} cost={c}",cur,rcur)
# 相关
day_yrs=np.array([int(x[:4]) for x in dts]); wk_yrs=np.array(WK_YR)
for c in COSTS:
    dc,dw=daily_ret(cold_by[c]),daily_ret(w4_by[c])
    wc,ww=weekly(cold_by[c]),weekly(w4_by[c])
    results["corr"][str(c)]={}
    for label,(lo,hi) in dict(full=(2021,2026),seg21_23=(2021,2023),seg24_26=(2024,2026)).items():
        dm=(day_yrs>=lo)&(day_yrs<=hi); wm=(wk_yrs>=lo)&(wk_yrs<=hi)
        dcorr=[np.corrcoef(dc[k,dm],dw[k,dm])[0,1] for k in range(30)]
        wcorr=[np.corrcoef(wc[k,wm],ww[k,wm])[0,1] for k in range(30)]
        # 暴露: 冷门日收益非零日占比/W4非零日占比(全期口径随段)
        rec=dict(daily_med=float(np.median(dcorr)),daily_p10=float(np.percentile(dcorr,10)),
                 daily_p90=float(np.percentile(dcorr,90)),weekly_med=float(np.median(wcorr)),
                 weekly_p10=float(np.percentile(wcorr,10)),weekly_p90=float(np.percentile(wcorr,90)),
                 ndays=int(dm.sum()),nweeks=int(wm.sum()))
        results["corr"][str(c)][label]=rec
        log(f"CORR cost={c} {label} ndays={rec['ndays']} nweeks={rec['nweeks']} daily_corr_med={rec['daily_med']:.4f} daily_p10={rec['daily_p10']:.4f} daily_p90={rec['daily_p90']:.4f} weekly_corr_med={rec['weekly_med']:.4f} weekly_p10={rec['weekly_p10']:.4f} weekly_p90={rec['weekly_p90']:.4f}")
# 波动/暴露描述(0.5%)
for name,cur in (("COLD",cold_by[0.005]),("W4",w4_by[0.005])):
    dr=daily_ret(cur); wr=weekly(cur)
    log(f"VOL {name} cost=0.005 daily_sd_med={np.median(dr.std(1,ddof=1)):.4f} weekly_sd_med={np.median(wr.std(1,ddof=1)):.4f} nonzero_daily_share_med={np.median((np.abs(dr)>1e-12).mean(1)):.4f}")
log(f"EQW_REF terminal={eqw[-1]:.4f} nweeks={len(GROUPS)} cost=none")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json","w") as fh: json.dump(results,fh,ensure_ascii=False,indent=2)
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
