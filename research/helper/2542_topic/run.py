#!/usr/bin/env python3
# 2542 滚动样本外: 前三年定参/次年检验(det冷门袖+W4合并50/50, 奇偶分半).
# 事前写死: 参数候选集=9臂单因子扰动(见ARMS, base为原参); 每折每半以训练期(前三年连续段)
# 合并终值30种子中位最大选参(并列取臂序靠前, base居首); 检验年独立重启段(冷门空仓起步/
# W4信号限检验年内, 段末强制了结同引擎), 三检验年日收益逐种子拼接=样本外曲线;
# 固定原参同窗同口径拼接对照; 等权同窗对照. 折: 2021-23->2024, 2022-24->2025,
# 2023-25->2026残年(引擎净值至2026-11-30, 非12-11, 如实标); 数据起点2021, 更早折不可得.
# 选择层前视: 参数族/候选集本身看过全期(原参由全期研究定), 本项只测"滚动重选"增量, 非纯样本外.
# assert全期基线合并中位奇2.1381/偶2.0583, det冷门奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691.
# 不扫阈值救活/不挑折升级; 即使五线全过也不报过线(本项不判五线), 正式过线=0; 纸面不动真钱.
# 试验数: 9臂x2半x(3训练折+3检验年)合并曲线(每条30种子) + 全期基线; 选参3折x2半=6次.
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COST = 0.005
UNIV = [("odd", 1), ("even", 0)]

# ---- 事前写死参数候选集(9臂单因子扰动; base=原参) ----
# 冷门: amt_pct成交额分位上限(原0.2), Hd持仓日(原10), pg价格门RAW>=pg(原3); r20>0.6/off60<=0.2/K=8/门above固定
# W4: band低开带(原[0.96,0.97]), rp60上限(原0.5)
ARMS = [
 dict(name="base",        amt=0.2, Hd=10, pg=3.0, band=(0.96,0.97), rp=0.5),
 dict(name="amt0.1",      amt=0.1, Hd=10, pg=3.0, band=(0.96,0.97), rp=0.5),
 dict(name="amt0.3",      amt=0.3, Hd=10, pg=3.0, band=(0.96,0.97), rp=0.5),
 dict(name="Hd5",         amt=0.2, Hd=5,  pg=3.0, band=(0.96,0.97), rp=0.5),
 dict(name="Hd15",        amt=0.2, Hd=15, pg=3.0, band=(0.96,0.97), rp=0.5),
 dict(name="pg5",         amt=0.2, Hd=10, pg=5.0, band=(0.96,0.97), rp=0.5),
 dict(name="band95-97",   amt=0.2, Hd=10, pg=3.0, band=(0.95,0.97), rp=0.5),
 dict(name="band96-98",   amt=0.2, Hd=10, pg=3.0, band=(0.96,0.98), rp=0.5),
 dict(name="rp0.3",       amt=0.2, Hd=10, pg=3.0, band=(0.96,0.97), rp=0.3),
]
FOLDS = [(2021,2023,2024),(2022,2024,2025),(2023,2025,2026)]  # 训练起,训练止,检验年
def yr_range(y):
    idx=[i for i,x in enumerate(days) if int(x[:4])==y]
    a=max(idx[0],s0); b=min(idx[-1],e0); return a,b
SEG = {}
for tr0,tr1,te in FOLDS:
    SEG[f"train{tr0}-{tr1}"]=(yr_range(tr0)[0], yr_range(tr1)[1])
    SEG[f"test{te}"]=yr_range(te)
SEG["full"]=(s0,e0)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]}")
for k,(a,b) in SEG.items(): log(f"SEG {k} {days[a]}..{days[b]} ndays={b-a+1}")
log("ARMS " + "; ".join(f"{i}:{a['name']}(amt{a['amt']},Hd{a['Hd']},pg{a['pg']},band{a['band']},rp{a['rp']})" for i,a in enumerate(ARMS)))
log("TRIALS 9arms x2halves x(3train+3test) merged30seeds + full baseline; selections=6; criterion=train merged terminal median max, tie=arm order; split=code_last_digit_only")
log("NOTE 选择层前视: 参数族看过全期; 2026残年至2026-11-30; 更早折数据起点2021不可得; 正式过线=0不判五线")

def pmask(par): return parity==par
def eqw_mret(par):
    m = main & pmask(par)[None,:] & traded & ~bad
    return np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:,None]>0)
mr_g = np.array([Rc[t,mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma

Hf = np.where(np.isfinite(H),H,Cf); Lf = np.where(np.isfinite(L),L,Cf)
dnS = traded & (R<=-0.095) & (Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS>0), AMTBS/100.0, 0.0),20)/20
r20 = np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist=np.cumsum(traded,0)
elig_base = (traded & (nhist>=120) & (bad60==0) & np.isfinite(r20) & np.isfinite(off60)
             & main & (~ISST) & np.isfinite(RAW) & (RAW>=3) & (amt_raw>0))
def pct_within(x,elig_):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig_[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
P=np.cumprod(1+Rc,axis=0)
with np.errstate(invalid="ignore",divide="ignore"):
    open_gap=np.full_like(C,np.nan); open_gap[1:]=O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O>0) & np.isfinite(open_gap) & (open_gap<0.095)
def cands_by_entry(mask_):
    cands=[None]*T
    for t in range(1,T):
        s=t-1
        if not above[s]: continue
        idx=np.where(mask_[s]&tradable_entry[t])[0]
        if len(idx): cands[t]=idx
    return cands
def run_cold_det(cands_,a,b,K=8,Hd=10):
    cap=np.full(K,1.0/K); hold=[-1]*K; ent_adj=[0.0]*K; exd=[0]*K
    eq=np.zeros(b-a+1); ntr=0; nent=0
    for t in range(a,b+1):
        if t<b and cands_[t] is not None:
            free=[j for j in range(K) if hold[j]<0]
            if free:
                held=set(h for h in hold if h>=0)
                cl=[int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i:(amt_raw[t-1,i],syms[i]))
                    for j,i in zip(free,cl):
                        hold[j]=i; exd[j]=t+Hd; nent+=1
                        ent_adj[j]=P[t-1,i]*O[t,i]/Cf[t-1,i]
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==b):
                r=P[t,i]/ent_adj[j]-1; cap[j]*=(1+r-COST); ntr+=1; hold[j]=-1
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/ent_adj[j]
        eq[t-a]=v.sum()
    return eq,dict(ntr=ntr,nent=nent)

H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
with np.errstate(invalid="ignore",divide="ignore"):
    rp60=(Cf-L60)/(H60-L60)
def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_f(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(10000//(p*100))*100
    return sh*p/10000 if sh>0 else 0.0
def w4_signals(par,band,rp):
    sig={}; pm=pmask(par)
    for en in range(s0,e0):
        t=en-1
        cand=np.where(LU[t]&~LU[t-1]&main&valid[t]&~ISST[t]&(Cf[t]>=3)
                      &np.isfinite(rp60[t])&(rp60[t]<=rp)&pm)[0]
        if len(cand)==0: continue
        op=O[en,cand]/Cf[t,cand]
        keep=cand[(op>=band[0])&(op<=band[1])]
        if len(keep): sig[en]=keep
    return sig
def run_w4_segment(sig,a,b,cost=COST,seeds=range(30)):
    ens=sorted(en for en in sig if a<=en<b); runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); tl,free=[],a
        for en in ens:
            if en<free: continue
            idx=sig[en][np.isfinite(O[en,sig[en]])]
            if len(idx)==0: continue
            i=int(idx[rng.integers(len(idx))]); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken,free2=[],a
        for en,x,i in tl:
            if en<free2: continue
            f=lot_f(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,f=f,
                r=(C[x,i]/O[en,i]-1) if x<=b else (Cf[b,i]/O[en,i]-1),
                realized=bool(x<=b)))
            free2=x+1
        eq=np.ones(b-a+1); cap=1.0; ti=0
        tr=sorted(taken,key=lambda z:z["en"]); cur=None
        for tt in range(a,b+1):
            while ti<len(tr) and tr[ti]["en"]==tt:
                cur=(tr[ti],cap); ti+=1
            if cur is not None:
                z,base=cur
                if tt<min(z["ex"],b+1) and tt<b or (tt==b and not z["realized"]):
                    eq[tt-a]=base*(1-z["f"]+z["f"]*Cf[tt,z["i"]]/O[z["en"],z["i"]])
                elif tt==z["ex"] and z["realized"]:
                    cap=base*(1+z["f"]*(z["r"]-cost)); eq[tt-a]=cap; cur=None
                else: eq[tt-a]=cap
            else: eq[tt-a]=cap
        runs.append(dict(seed=sd,terminal=float(eq[-1]),curve=eq,ntr=len(taken)))
    return runs

def daily_ret(curves):
    curves=np.atleast_2d(curves)
    ext=np.hstack([np.ones((len(curves),1)),curves])
    return ext[:,1:]/ext[:,:-1]-1
def wk_t(x):
    x=np.asarray(x,float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float("nan")
def weekly_from_daily(dret, day_list):
    # dret: (..., ndays) 日收益, day_list对应日期; ISO周分组
    iso=pd.Series(pd.to_datetime(day_list)).dt.isocalendar()
    wk=iso.year.astype(str)+"-"+iso.week.astype(str).str.zfill(2)
    groups=list(wk.groupby(wk,sort=False).indices.values())
    curve=np.cumprod(1+dret,axis=-1)
    ext=np.concatenate([np.ones(curve.shape[:-1]+(1,)),curve],axis=-1)
    return np.stack([ext[...,g[-1]+1]/ext[...,g[0]]-1 for g in groups],axis=-1), len(groups)

EXP_MERGE={"odd":2.1381,"even":2.0583}; EXP_DET={"odd":1.8854,"even":2.2684}; EXP_EQW={"odd":1.3569,"even":1.3691}
results=dict(task="2542 rolling OOS 3y-train/1y-test param reselection, det-cold+W4 merged 50/50, odd/even",
  arms=[{k:(list(v) if isinstance(v,tuple) else v) for k,v in a.items()} for a in ARMS],
  folds=FOLDS, segments={k:[days[a],days[b]] for k,(a,b) in SEG.items()},
  criterion="train merged terminal median (30 seeds) max, tie arm order",
  selection_lookahead="参数族/候选集看过全期, 只测滚动重选增量, 非纯样本外",
  trials="9arms x2halves x(3train+3test) merged30seeds + full baseline; selections=6",
  formal_pass=0, universes={})

for uname,par in UNIV:
    pm=pmask(par)
    # 冷门配置缓存: (amt,Hd,pg) -> cands; pg改elig重算分位, amt阈值共用分位矩阵
    pct_cache={}
    def cold_cands(amt,Hd,pg):
        if pg not in pct_cache:
            elig=elig_base & pm[None,:] & (RAW>=pg)
            pct_cache[pg]=dict(elig=elig, r20p=pct_within(r20,elig),
                               amtp=pct_within(amt_raw,elig), offp=pct_within(off60,elig))
        c=pct_cache[pg]
        mask=c["elig"]&(c["r20p"]>0.6)&(c["amtp"]<=amt)&(c["offp"]<=0.2)
        return cands_by_entry(mask), int(mask[s0-1:e0].sum())
    cold_cache={}   # (amt,Hd,pg,seg) -> (curve,stats)
    def cold_curve(arm,seg):
        key=(arm["amt"],arm["Hd"],arm["pg"],seg)
        if key not in cold_cache:
            cands,csd=cold_cands(arm["amt"],arm["Hd"],arm["pg"])
            a,b=SEG[seg]
            eq,st=run_cold_det(cands,a,b,Hd=arm["Hd"])
            cold_cache[key]=(eq,st,csd)
        return cold_cache[key]
    w4_cache={}     # (band,rp,seg) -> runs
    def w4_runs(arm,seg):
        key=(arm["band"],arm["rp"],seg)
        if key not in w4_cache:
            sig=w4_signals(par,arm["band"],arm["rp"])
            sig={en:v for en,v in sig.items() if en>s0}
            a,b=SEG[seg]
            w4_cache[key]=(run_w4_segment(sig,a,b), sum(len(v) for en,v in sig.items() if a<=en<b))
        return w4_cache[key]
    def merged(arm,seg):
        ceq,cst,csd=cold_curve(arm,seg)
        runs,nsig=w4_runs(arm,seg)
        wcur=np.array([r["curve"] for r in runs])
        m=np.cumprod(1+0.5*daily_ret(ceq[None,:])+0.5*daily_ret(wcur),axis=1)
        return m,ceq,cst,runs,nsig
    # 全期基线 assert
    mfull,ceq,cst,runs,nsig=merged(ARMS[0],"full")
    mr=eqw_mret(par); eqw_full=float(np.prod(1+mr[s0:e0+1]))
    assert round(float(np.median(mfull[:,-1])),4)==EXP_MERGE[uname],f"merge {uname} STOP"
    assert round(float(ceq[-1]),4)==EXP_DET[uname],f"det {uname} STOP"
    assert round(eqw_full,4)==EXP_EQW[uname],f"eqw {uname} STOP"
    log(f"BASELINE {uname} merge_med={np.median(mfull[:,-1]):.4f} expect={EXP_MERGE[uname]} det_cold={ceq[-1]:.4f} expect={EXP_DET[uname]} eqw={eqw_full:.4f} expect={EXP_EQW[uname]} cold_trades={cst['ntr']} w4_trades_med={np.median([r['ntr'] for r in runs]):.0f} OK")
    urec=dict(univ_main=int((main&pm).sum()),baseline_merge_med=float(np.median(mfull[:,-1])),
              det_cold=float(ceq[-1]),eqw_full=eqw_full,folds=[])
    # 各臂训练/检验终值中位
    arm_seg={}
    for ai,arm in enumerate(ARMS):
        arm_seg[ai]={}
        for seg in [f"train{tr0}-{tr1}" for tr0,tr1,_ in FOLDS]+[f"test{te}" for _,_,te in FOLDS]:
            m,ceq2,cst2,runs2,nsig2=merged(arm,seg)
            arm_seg[ai][seg]=dict(med=float(np.median(m[:,-1])),p10=float(np.percentile(m[:,-1],10)),
                p90=float(np.percentile(m[:,-1],90)),cold_term=float(ceq2[-1]),
                w4_med=float(np.median([r["terminal"] for r in runs2])),
                cold_trades=int(cst2["ntr"]),w4_trades_med=float(np.median([r["ntr"] for r in runs2])),
                w4_signals=int(nsig2))
        log(f"ARM {uname} {ai}:{arm['name']} " + " ".join(
            f"{seg}={arm_seg[ai][seg]['med']:.4f}" for seg in arm_seg[ai]))
    # 选参 + 拼接
    chosen=[]; oos_dret=[]; fixed_dret=[]; oos_days=[]
    for tr0,tr1,te in FOLDS:
        tseg=f"train{tr0}-{tr1}"; eseg=f"test{te}"
        scores=[arm_seg[ai][tseg]["med"] for ai in range(len(ARMS))]
        best=int(np.argmax(scores))  # 并列取靠前
        chosen.append(best)
        m_ch,_,_,_,_=merged(ARMS[best],eseg)
        m_fx,_,_,_,_=merged(ARMS[0],eseg)
        oos_dret.append(daily_ret(m_ch)); fixed_dret.append(daily_ret(m_fx))
        a,b=SEG[eseg]; oos_days+=days[a:b+1]
        log(f"FOLD {uname} train{tr0}-{tr1}->test{te} chosen={best}:{ARMS[best]['name']} "
            f"train_med={scores[best]:.4f} base_train_med={scores[0]:.4f} "
            f"test_med_chosen={arm_seg[best][eseg]['med']:.4f} test_med_base={arm_seg[0][eseg]['med']:.4f} "
            f"test_p10/p90_chosen={arm_seg[best][eseg]['p10']:.4f}/{arm_seg[best][eseg]['p90']:.4f} "
            f"cold_term_chosen={arm_seg[best][eseg]['cold_term']:.4f} w4_med_chosen={arm_seg[best][eseg]['w4_med']:.4f} "
            f"cold_trades={arm_seg[best][eseg]['cold_trades']} w4_trades_med={arm_seg[best][eseg]['w4_trades_med']:.0f} w4_signals={arm_seg[best][eseg]['w4_signals']}")
        urec["folds"].append(dict(train=[tr0,tr1],test=te,chosen_arm=best,chosen_name=ARMS[best]["name"],
            train_scores={ARMS[ai]["name"]:scores[ai] for ai in range(len(ARMS))},
            test_chosen=arm_seg[best][eseg],test_base=arm_seg[0][eseg]))
    oos_dr=np.hstack(oos_dret); fx_dr=np.hstack(fixed_dret)
    oos_curve=np.cumprod(1+oos_dr,axis=1); fx_curve=np.cumprod(1+fx_dr,axis=1)
    # 等权同窗(连续口径: 2024首日至2026-11-30, 与拼接日历同窗)
    a24=SEG["test2024"][0]
    eqw_dr=mr[a24:e0+1]; eqw_term=float(np.prod(1+eqw_dr))
    assert len(eqw_dr)==oos_dr.shape[1], (len(eqw_dr),oos_dr.shape)
    wk_oos,nwk=weekly_from_daily(oos_dr,oos_days)
    wk_fx,_=weekly_from_daily(fx_dr,oos_days)
    wk_eq,_=weekly_from_daily(eqw_dr[None,:],oos_days)
    med_curve=np.median(oos_curve,axis=0); fx_med_curve=np.median(fx_curve,axis=0)
    wk_med,_=weekly_from_daily(daily_ret(med_curve[None,:]),oos_days)
    wk_fxmed,_=weekly_from_daily(daily_ret(fx_med_curve[None,:]),oos_days)
    def mdd(curves):
        ext=np.hstack([np.ones((len(curves),1)),curves])
        return (ext/np.maximum.accumulate(ext,1)-1).min(1)
    rec=dict(chosen=[ARMS[i]["name"] for i in chosen],
        oos_terminal_med=float(np.median(oos_curve[:,-1])),
        oos_p10=float(np.percentile(oos_curve[:,-1],10)),oos_p90=float(np.percentile(oos_curve[:,-1],90)),
        oos_mdd_med=float(np.median(mdd(oos_curve))),
        fixed_terminal_med=float(np.median(fx_curve[:,-1])),
        fixed_p10=float(np.percentile(fx_curve[:,-1],10)),fixed_p90=float(np.percentile(fx_curve[:,-1],90)),
        fixed_mdd_med=float(np.median(mdd(fx_curve))),
        eqw_terminal_same_window=eqw_term, nweeks=int(nwk), ndays=int(oos_dr.shape[1]),
        wk_t_oos_medcurve=wk_t(wk_med[0]), wk_t_oos_diff_eqw_medcurve=wk_t(wk_med[0]-wk_eq[0]),
        wk_t_fixed_medcurve=wk_t(wk_fxmed[0]), wk_t_fixed_diff_eqw_medcurve=wk_t(wk_fxmed[0]-wk_eq[0]),
        wk_t_oos_perseed_med=float(np.median([wk_t(wk_oos[k]) for k in range(30)])),
        wk_t_oos_diff_perseed_med=float(np.median([wk_t(wk_oos[k]-wk_eq[0]) for k in range(30)])),
        wk_t_fixed_perseed_med=float(np.median([wk_t(wk_fx[k]) for k in range(30)])),
        wk_t_fixed_diff_perseed_med=float(np.median([wk_t(wk_fx[k]-wk_eq[0]) for k in range(30)])),
        yearly_test_med_chosen=[arm_seg[chosen[i]][f"test{FOLDS[i][2]}"]["med"] for i in range(3)],
        yearly_test_med_base=[arm_seg[0][f"test{FOLDS[i][2]}"]["med"] for i in range(3)])
    urec["splice"]=rec; urec["arm_seg"]={ARMS[ai]["name"]:arm_seg[ai] for ai in range(len(ARMS))}
    log(f"SPLICE {uname} chosen={rec['chosen']} oos_med={rec['oos_terminal_med']:.4f} p10={rec['oos_p10']:.4f} p90={rec['oos_p90']:.4f} mdd_med={rec['oos_mdd_med']:.4f} "
        f"fixed_med={rec['fixed_terminal_med']:.4f} p10={rec['fixed_p10']:.4f} p90={rec['fixed_p90']:.4f} mdd_med={rec['fixed_mdd_med']:.4f} "
        f"eqw_same={eqw_term:.4f} ratio_oos/fixed={rec['oos_terminal_med']/rec['fixed_terminal_med']:.4f} ratio_oos/eqw={rec['oos_terminal_med']/eqw_term:.4f} ratio_fixed/eqw={rec['fixed_terminal_med']/eqw_term:.4f}")
    log(f"WKT {uname} nweeks={nwk} ndays={rec['ndays']} oos_medcurve_t={rec['wk_t_oos_medcurve']:.3f} oos_diff_eqw_t={rec['wk_t_oos_diff_eqw_medcurve']:.3f} "
        f"fixed_medcurve_t={rec['wk_t_fixed_medcurve']:.3f} fixed_diff_eqw_t={rec['wk_t_fixed_diff_eqw_medcurve']:.3f} "
        f"oos_perseed_t_med={rec['wk_t_oos_perseed_med']:.3f} oos_diff_perseed_t_med={rec['wk_t_oos_diff_perseed_med']:.3f} "
        f"fixed_perseed_t_med={rec['wk_t_fixed_perseed_med']:.3f} fixed_diff_perseed_t_med={rec['wk_t_fixed_diff_perseed_med']:.3f}")
    results["universes"][uname]=urec

log("VERDICT 见FOLD/SPLICE/WKT两半; 重选增益以oos vs fixed同窗判; 不判五线不升级不扫阈值 正式过线=0")
log("DONE")
with open(f"{HERE}/results.json","w") as fh: json.dump(results,fh,ensure_ascii=False,indent=2)
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
