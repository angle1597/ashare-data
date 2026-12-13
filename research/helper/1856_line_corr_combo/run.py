"""1856: pairwise correlation of three main lines + equal-weight combo drawdown.
Lines (all frozen, 0 new param search):
 62   = 1844/1765 current engine verbatim (single-stock cold, pend substitute, hold10, flat cost)
 W4   = 1844/44 current engine verbatim (first-board next-day open in [0.96,0.97], next close sell, 1w lot)
 PANIC= item11 panic-only leg verbatim (LD>=50 all valid nonST count; t+1 close buy top
        r20+vr rank-sum picks into free of 3 slots, hold10 close, LD defer, cash else; deterministic)
Window 2021-01-04..2026-11-30. Costs 0.25/0.5/1% flat, 30 seeds (panic deterministic, replicated).
Anchors must match or stop: 62 med 2.9899/2.3442/1.4380; W4 0.5% 3.7996, 1% 1.9034; PANIC 0.5% 2.0441.
Correlation main caliber: daily returns of per-line seed-median equity curve (median across 30 seeds
per day, then pct change; day0 excluded). Also: per-seed paired corr distribution, weekly-ret corr,
active-day (either line nonzero) corr. Combo main: per-seed daily-rebalanced equal weight
(r=mean of line daily rets, seed k of 62 paired with seed k of W4, panic same); buy-hold
(mean of equities, no rebalance) and 2-line combos as appendix. Descriptive only, no passing verdict (292)."""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("DEF1856 62/W4 engines verbatim 1844 current arms; PANIC=item11 panic_only verbatim (K3 slots 1/3, LD>=50 count over all valid nonST, t+1 close buy r20+vr rank-sum top picks into free slots if R<9.5%, hold10 close LD-defer, cash else, deterministic). Corr main=daily ret of seed-median equity curve. Combo main=per-seed daily-rebalanced EW; BH=mean equity no rebalance.")

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
def curve_stats(name, curves):
    fin = curves[:,-1]; ext = np.hstack([np.ones((len(curves),1)), curves])
    mdd = (ext/np.maximum.accumulate(ext,1)-1).min(1)
    eqw = np.cumprod(1+mret[s0:e0+1]); we = weekly(eqw[None,:])[0]; w = weekly(curves)
    t0 = [stats.ttest_1samp(w[k],0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k],we).statistic for k in range(len(curves))]
    segs=[]; yrs=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        segs.append(float(np.median(curves[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        yrs.append(float(np.median(curves[:,idx[-1]]/base)))
    o=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),
           mn=float(fin.min()),mx=float(fin.max()),below1=float((fin<1).mean()),ge2=float((fin>=2).mean()),
           mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yrs,
           eqw=float(eqw[-1]),t0=float(np.median(t0)),te=float(np.median(te)),te_p10=float(np.percentile(te,10)))
    print(f"CELL {name} med={o['med']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} min={o['mn']:.4f} max={o['mx']:.4f} "
          f"below1={o['below1']:.4f} ge2={o['ge2']:.4f} mdd_med={o['mdd_med']:.4f} mdd_worst={o['mdd_worst']:.4f} "
          f"seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+
          f" wk_t0_med={o['t0']:.3f} wk_tEW_med={o['te']:.3f} wk_tEW_p10={o['te_p10']:.3f} eqw_term={o['eqw']:.4f} nweeks={len(GROUPS)}")
    return o

# ---------- 62 (1844 verbatim) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS>0), AMTBS/100.0, 0.0),20)/20
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
base_elig = traded & (nhist>=120) & (bad60==0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW>=3) & (amt_raw>0)
def pct_within(x,elig):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc,axis=0)
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
mask = elig_b & (pct_within(r20,elig_b)>0.6) & (pct_within(amt_raw,elig_b)<=0.2) & (pct_within(off60,elig_b)<=0.2)
cands=[None]*T
for t in range(s0,e0):
    if not above[t-1]: continue
    idx=np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t]=idx
print(f"FUNNEL62 gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={sum(1 for c in cands[s0:e0] if c is not None)} cand_pool={sum(len(c) for c in cands[s0:e0] if c is not None)}")
def run62(k,cost,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+Hd
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,ntr

# ---------- W4 (1844 verbatim) ----------
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_fraction(op):
    if not np.isfinite(op) or op<=0: return 0.0
    sh=int(10000//(op*100))*100
    return sh*op/10000 if sh>0 else 0.0
sig_band={}; n_cand=0
for t in range(s0+1,e0):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand)==0: continue
    n_cand+=len(cand); op=O[t,cand]/Cf[t-1,cand]
    kb=cand[(op>=0.96)&(op<=0.97)]
    if len(kb): sig_band[t]=[int(i) for i in kb]
nb=sum(len(v) for v in sig_band.values())
print(f"FUNNELW4 n_cand={n_cand} band_n={nb} band_days={len(sig_band)}")
def run_w4(cost):
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=s0
        for en in sorted(sig_band):
            if en<free or en>=e0: continue
            idx=[i for i in sig_band[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append(dict(en=en,ex=x,i=i)); free=x+1
        taken=[]; free2=s0
        for tr in tl:
            en,x,i=tr['en'],tr['ex'],tr['i']
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f))); free2=x+1
        curve=np.ones(e0-s0+1); base=1.0; ti=0
        for t in range(s0,e0+1):
            while ti<len(taken) and taken[ti]['ex']<t: ti+=1
            if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
                tr=taken[ti]
                if t<tr['ex']: curve[t-s0]=base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else: base*=(1+tr['f']*(tr['r']-cost)); curve[t-s0]=base
            else: curve[t-s0]=base
        runs.append((curve,len(taken)))
    return runs

# ---------- PANIC (item11 panic_only verbatim) ----------
# item11 R had NaN where Cf ratio nan; here R zero-filled: LD/LU/R<0.095 checks equivalent on valid cells.
LD=valid&(R<=-0.095); nDN=(LD&~ISST&valid).sum(1)
csA=np.cumsum(np.where(valid,AMTBS,0.),axis=0); cnA=np.cumsum(valid.astype(float),axis=0)
csV=np.cumsum(np.where(valid,V,0.),axis=0)
V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
V5[5:]=(csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5],1); V60[60:]=(csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60],1)
vr=V5/V60
def qrank_day(X,mask_):
    out=np.full(N,np.nan); idx=np.where(mask_&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out
panic_days=sorted(t for t in range(s0-1,e0) if nDN[t]>=50)
panic_pick={}
for t in panic_days:
    if t<s0: continue
    U=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
    score=np.where(U,qrank_day(r20[t],U)+qrank_day(vr[t],U),np.inf)
    panic_pick[t]=[int(i) for i in np.argsort(score) if np.isfinite(score[i])]
print(f"FUNNELPANIC panic_days_in_window={sum(1 for t in panic_days if s0<=t<e0)} by_year="+
      " ".join(f"{y}={sum(1 for t in panic_days if s0<=t<e0 and int(days[t][:4])==y)}" for y in range(2021,2027)))
def run_panic(cost,K=3,hold=10):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); ntr=0; occ=0
    pset=set(panic_days)
    for t in range(s0,e0+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); ntr+=1; hold_i[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hold_i[j]<0]
            if free:
                pool=[i for i in panic_pick.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K
    return eq,ntr,occ/len(eq)

# ---------- build lines per cost ----------
LINES={}
for cost in [0.0025,0.005,0.01]:
    c62=[]; n62=[]
    for k in range(30):
        eq,n=run62(k,cost); c62.append(eq); n62.append(n)
    w4=run_w4(cost); cw4=np.array([r[0] for r in w4]); nw4=[r[1] for r in w4]
    ep,npan,occ=run_panic(cost)
    LINES[cost]=dict(**{"62":np.array(c62),"W4":cw4,"PANIC":np.tile(ep,(30,1))})
    print(f"TRADES cost={cost} 62_med={np.median(n62):.0f} W4_med={np.median(nw4):.0f} PANIC={npan} panic_occ={occ:.4f} panic_term={ep[-1]:.4f}")
    for nm in ["62","W4","PANIC"]:
        curve_stats(f"{nm}_flat{cost}",LINES[cost][nm])
ok=(abs(np.median(LINES[0.0025]["62"][:,-1])-2.9899)<5e-5 and abs(np.median(LINES[0.005]["62"][:,-1])-2.3442)<5e-5
    and abs(np.median(LINES[0.01]["62"][:,-1])-1.4380)<5e-5
    and abs(np.median(LINES[0.005]["W4"][:,-1])-3.7996)<5e-5 and abs(np.median(LINES[0.01]["W4"][:,-1])-1.9034)<5e-5
    and nb==247 and abs(LINES[0.005]["PANIC"][0,-1]-2.0441)<5e-5)
print(f"ANCHOR 62meds={[round(float(np.median(LINES[c]['62'][:,-1])),4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] "
      f"W4_05={np.median(LINES[0.005]['W4'][:,-1]):.4f} must=3.7996 W4_1={np.median(LINES[0.01]['W4'][:,-1]):.4f} must=1.9034 "
      f"PANIC_05={LINES[0.005]['PANIC'][0,-1]:.4f} must=2.0441 band={nb} match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- correlations ----------
def drets(curve):  # curve 1d equity starting day0; ret[0]=curve0/1-1 dropped by caller slices
    ext=np.concatenate([[1.0],curve]); return ext[1:]/ext[:-1]-1
def corr(a,b):
    return float(np.corrcoef(a,b)[0,1]), float(stats.spearmanr(a,b).statistic)
for cost in [0.0025,0.005,0.01]:
    med={nm:np.median(LINES[cost][nm],axis=0) for nm in ["62","W4","PANIC"]}
    dr={nm:drets(med[nm])[1:] for nm in med}  # drop day0
    print(f"MEDCURVE cost={cost} "+" ".join(f"{nm}_term={med[nm][-1]:.4f}" for nm in med)+
          " nonzero_days="+" ".join(f"{nm}={int((np.abs(dr[nm])>1e-12).sum())}" for nm in med)+f" ndays_ret={len(dr['62'])}")
    for a,b in [("62","W4"),("62","PANIC"),("W4","PANIC")]:
        pr,sr=corr(dr[a],dr[b])
        act=(np.abs(dr[a])>1e-12)|(np.abs(dr[b])>1e-12)
        pra,_=corr(dr[a][act],dr[b][act])
        both=(np.abs(dr[a])>1e-12)&(np.abs(dr[b])>1e-12)
        prb=float(np.corrcoef(dr[a][both],dr[b][both])[0,1]) if both.sum()>2 else float('nan')
        wa=weekly(med[a][None,:])[0]; wb=weekly(med[b][None,:])[0]
        prw,srw=corr(wa,wb)
        # per-seed paired daily corr distribution
        ps=[]
        for k in range(30):
            ra=drets(LINES[cost][a][k])[1:]; rb=drets(LINES[cost][b][k])[1:]
            ps.append(np.corrcoef(ra,rb)[0,1])
        ps=np.array(ps)
        # segment corr on median curve
        segc=[]
        for y0,y1 in [(2021,2023),(2024,2026)]:
            idx=[i for i,x in enumerate(dts[1:],start=0) if y0<=int(x[:4])<=y1]
            segc.append(float(np.corrcoef(dr[a][idx],dr[b][idx])[0,1]))
        print(f"CORR cost={cost} {a}-{b} medcurve_daily_pearson={pr:.4f} spearman={sr:.4f} active_either_n={int(act.sum())} pearson_active={pra:.4f} "
              f"both_nonzero_n={int(both.sum())} pearson_both={prb:.4f} weekly_pearson={prw:.4f} weekly_spearman={srw:.4f} "
              f"persseed_daily_med={np.median(ps):.4f} p10={np.percentile(ps,10):.4f} p90={np.percentile(ps,90):.4f} "
              f"seg21_23={segc[0]:.4f} seg24_26={segc[1]:.4f}")
    # vol / beta vs EW on median curve
    ew=drets(np.cumprod(1+mret[s0:e0+1]))[1:]
    for nm in ["62","W4","PANIC"]:
        print(f"VOL cost={cost} {nm} daily_sd={dr[nm].std(ddof=1):.4f} ann_sd={dr[nm].std(ddof=1)*np.sqrt(252):.4f} "
              f"corr_EW={np.corrcoef(dr[nm],ew)[0,1]:.4f} worst_day={dr[nm].min():.4f} best_day={dr[nm].max():.4f}")

# ---------- combos ----------
def combo_curves(cost,names,mode):
    # per-seed: RB daily-rebalanced EW of daily rets; BH mean equity
    rets={nm:np.array([drets(LINES[cost][nm][k]) for k in range(30)]) for nm in names}
    out=[]
    for k in range(30):
        if mode=="RB":
            r=np.mean([rets[nm][k] for nm in names],axis=0); out.append(np.cumprod(1+r))
        else:
            out.append(np.mean([LINES[cost][nm][k] for nm in names],axis=0))
    return np.array(out)
for cost in [0.0025,0.005,0.01]:
    for names,mode in [(["62","W4","PANIC"],"RB"),(["62","W4","PANIC"],"BH"),
                       (["62","W4"],"RB"),(["62","PANIC"],"RB"),(["W4","PANIC"],"RB")]:
        curve_stats(f"COMBO_{'+'.join(names)}_{mode}_flat{cost}",combo_curves(cost,names,mode))
# combo vs singles deltas at 0.5 (median level + per-seed paired vs each single for RB triple)
cost=0.005; comb=combo_curves(cost,["62","W4","PANIC"],"RB")
def mdd_arr(curves):
    ext=np.hstack([np.ones((len(curves),1)),curves]); return (ext/np.maximum.accumulate(ext,1)-1).min(1)
for nm in ["62","W4","PANIC"]:
    s=LINES[cost][nm]
    print(f"DELTA05 COMBO_RB_vs_{nm} med_term_diff={np.median(comb[:,-1])-np.median(s[:,-1]):.4f} "
          f"paired_term_ratio_med={np.median(comb[:,-1]/s[:,-1]):.4f} frac_seeds_combo_gt={(comb[:,-1]>s[:,-1]).mean():.4f} "
          f"mdd_med_diff_pp={100*(np.median(mdd_arr(comb))-np.median(mdd_arr(s))):.2f} "
          f"paired_mdd_diff_med_pp={100*np.median(mdd_arr(comb)-mdd_arr(s)):.2f} frac_seeds_mdd_shallower={(mdd_arr(comb)>mdd_arr(s)).mean():.4f}")
# diversification check: combo daily sd vs weighted avg sd (median curves, 0.5)
med={nm:np.median(LINES[cost][nm],axis=0) for nm in ["62","W4","PANIC"]}
dr={nm:drets(med[nm])[1:] for nm in med}
rc=np.mean([dr[nm] for nm in med],axis=0)
print(f"DIV05 medcurve combo_daily_sd={rc.std(ddof=1):.4f} avg_single_sd={np.mean([dr[nm].std(ddof=1) for nm in med]):.4f} "
      f"sd_ratio={rc.std(ddof=1)/np.mean([dr[nm].std(ddof=1) for nm in med]):.4f} combo_medcurve_term={np.prod(1+np.mean([drets(med[nm]) for nm in med],axis=0)):.4f}")
print("TRIALS1856 lines=3 frozen (62/W4/PANIC) x costs(0.25/0.5/1%)=9 single cells + combos(3-line RB/BH + 3 pairs RB)=5x3=15 cells, x30 seeds (panic deterministic); new_param_search=0; weights fixed equal, no weight scan; descriptive only, no split-half, no passing verdict, combo not claimed as new strategy (292)")
print("NOTE1856 seed pairing 62_k with W4_k is arbitrary (independent rng streams); panic identical across seeds so combo seed dispersion comes only from 62/W4. Median-curve daily ret is not a tradable curve (median across seeds per day). Cash days give zero daily ret and dilute correlation; active/both-nonzero/weekly corrs printed alongside. 62 flat full-position, W4 1w-lot fraction, PANIC 3x1/3 slots: position sizing differs across lines, EW combo mixes these conventions as-is.")
