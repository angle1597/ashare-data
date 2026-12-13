"""1871: 1866 opportunity-halving mechanics, W4 only (descriptive only).
Frozen W4/split verbatim from 1861/1866: first-board (LU t-1, none t-2),
rp60<=0.5, main board, nonST t-1, close>=3; buy next open if open/prevclose
in [0.96,0.97], sell next close (LD/missing defer), single slot, 1w lot f,
30 seeds tie-break same-day signals, flat cost. Split: code last digit
odd/even selection universe (pre-committed, not changed). Window
2021-01-04..2026-11-30. Anchors vs 1866 W4 cells or stop.
Identity: mean_log = mean_n * g, g:=mean_log/mean_n.
 Three exact allocations of dlog (pre-stated, all reported, none chosen):
  Laspeyres(1866): dn*g_f + n_h*dg
  Paasche:         dn*g_h + n_f*dg
  Bennet midpoint: dn*(g_f+g_h)/2 + dg*(n_f+n_h)/2
 Interaction dn*dg is allocated wholly to per-trade (Laspeyres), wholly to
 count (Paasche), half/half (Bennet); shares are therefore reference-
 dependent, not a unique causal split. Counterfactual terminals
 exp(n_h*g_f) (count only) and exp(n_f*g_h) (per-trade only) descriptive.
Random control (P2): same entry dates/slot schedule per seed, random main
 nonST close>=3 stock at entry eve, same open-buy/next-close-sell defer,
 lot f, 0.5% cost; 30 seeds. Descriptive only, no verdict (292).
"""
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
parity_odd = np.array([int(s[-1]) % 2 == 1 for s in syms])  # last digit of code
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"PARITY main_odd={int((main&parity_odd).sum())} main_even={int((main&~parity_odd).sum())} "
      f"all_odd={int(parity_odd.sum())} all_even={int((~parity_odd).sum())}")
print("DEF1861 split=selection universe by code last digit odd/even; 62 gate + panic LD>=50 trigger are shared market-state, not split; "
      "62 percentiles and panic rank-sum recomputed within half; combo=daily-rebalanced EW per seed (1856); "
      "rebalance cost daily, main drag=c*oneway_turnover, appendix per-side drag=2*c*oneway; descriptive only")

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

# ---------- W4 ----------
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
def build_sig_w4(pmask):
    sig_band={}; n_cand=0
    pm = np.ones(N,bool) if pmask is None else pmask
    for t in range(s0+1,e0):
        cand=np.where(LU[t-1]&~LU[t-2]&main&pm&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
        if len(cand)==0: continue
        n_cand+=len(cand); op=O[t,cand]/Cf[t-1,cand]
        kb=cand[(op>=0.96)&(op<=0.97)]
        if len(kb): sig_band[t]=[int(i) for i in kb]
    return sig_band, n_cand
def run_w4(cost,sig_band):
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
        runs.append((curve,len(taken),sum(tr['ex']-tr['en']+1 for tr in taken),[tr['r']-cost for tr in taken],[tr['f']*(tr['r']-cost) for tr in taken],float(np.mean([tr['f'] for tr in taken])) if taken else 0.0,taken))
    return runs


UNIV=[("FULL",None),("ODD",parity_odd),("EVEN",~parity_odd)]
STORE={}
for uname,pmask in UNIV:
    sig,n_cand=build_sig_w4(pmask); nb=sum(len(v) for v in sig.values())
    print(f"FUNNEL {uname} W4 n_cand={n_cand} band_n={nb} band_days={len(sig)}")
    STORE[uname]=dict(sig=sig,n_cand=n_cand,band=nb,band_days=len(sig),costs={})
    for cost in [0.0025,0.005,0.01]:
        runs=run_w4(cost,sig); curves=np.array([r[0] for r in runs])
        STORE[uname]["costs"][cost]=dict(runs=runs,curves=curves)
        print(f"TRADES {uname} cost={cost} n_med={np.median([r[1] for r in runs]):.0f} n_mean={np.mean([r[1] for r in runs]):.2f} n_min={min(r[1] for r in runs)} n_max={max(r[1] for r in runs)} fill_mean_over_band={np.mean([r[1] for r in runs])/nb:.4f}")
        curve_stats(f"{uname}_W4_flat{cost}",curves)

# anchors vs 1866
exp={("FULL",0.0025):5.3617,("FULL",0.005):3.7996,("FULL",0.01):1.9034,
     ("ODD",0.005):2.1283,("EVEN",0.005):1.6787}
ok=all(abs(np.median(STORE[u]["costs"][c]["curves"][:,-1])-v)<5e-5 for (u,c),v in exp.items()) \
   and [STORE[u]["band"] for u in ["FULL","ODD","EVEN"]]==[247,124,123]
print(f"ANCHOR1866 W4 medians="+",".join(f"{u}{c}={np.median(STORE[u]['costs'][c]['curves'][:,-1]):.4f}(must{exp[(u,c)]})" for u,c in exp)
      +f" band={[STORE[u]['band'] for u in ['FULL','ODD','EVEN']]} match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

ND=e0-s0+1
def summ(uname,cost):
    runs=STORE[uname]["costs"][cost]["runs"]; curves=STORE[uname]["costs"][cost]["curves"]
    n=np.array([r[1] for r in runs],float); ml=np.log(curves[:,-1]).mean()
    tr=np.array([x for r in runs for x in r[3]]); trf=np.array([x for r in runs for x in r[4]])
    return dict(n=n,nmean=n.mean(),ml=ml,g=ml/n.mean(),term_med=float(np.median(curves[:,-1])),
                util=float(np.median([r[2] for r in runs])/ND),f=float(np.mean([r[5] for r in runs])),
                tr=tr,trf=trf,runs=runs,curves=curves)
for uname in ["FULL","ODD","EVEN"]:
    s=summ(uname,0.005)
    yrs={}
    for r in s["runs"]:
        for tr in r[6]: yrs[int(days[tr["en"]][:4])]=yrs.get(int(days[tr["en"]][:4]),0)+1
    print(f"UTIL05 {uname} band={STORE[uname]['band']} band_days={STORE[uname]['band_days']} n_mean={s['nmean']:.2f} n_med={np.median(s['n']):.0f} "
          f"fill={s['nmean']/STORE[uname]['band']:.4f} invested_frac_med={s['util']:.4f} lot_f_mean={s['f']:.4f} "
          f"pertrade_mean={s['tr'].mean():.4f} pertrade_med={np.median(s['tr']):.4f} win={(s['tr']>0).mean():.4f} "
          f"pertrade_f_mean={s['trf'].mean():.4f} mean_log={s['ml']:.4f} g={s['g']:.5f} pooled_n={len(s['tr'])} "
          f"trades_by_year_mean="+" ".join(f"{y}={yrs.get(y,0)/30:.2f}" for y in range(2021,2027)))
print(f"SUMHALVES band_odd+even={STORE['ODD']['band']+STORE['EVEN']['band']} band_full={STORE['FULL']['band']} "
      f"cand_odd+even={STORE['ODD']['n_cand']+STORE['EVEN']['n_cand']} cand_full={STORE['FULL']['n_cand']} "
      f"nmean_odd+even={summ('ODD',0.005)['nmean']+summ('EVEN',0.005)['nmean']:.2f} nmean_full={summ('FULL',0.005)['nmean']:.2f} "
      f"band_days_odd+even={STORE['ODD']['band_days']+STORE['EVEN']['band_days']} band_days_full={STORE['FULL']['band_days']}")

for cost in [0.0025,0.005,0.01]:
    sf=summ("FULL",cost)
    for half in ["ODD","EVEN"]:
        sh=summ(half,cost); dn=sh["nmean"]-sf["nmean"]; dg=sh["g"]-sf["g"]; dlog=sh["ml"]-sf["ml"]
        las_c=dn*sf["g"]; las_p=sh["nmean"]*dg
        paa_c=dn*sh["g"]; paa_p=sf["nmean"]*dg
        ben_c=dn*(sf["g"]+sh["g"])/2; ben_p=dg*(sf["nmean"]+sh["nmean"])/2
        inter=dn*dg
        print(f"IDENT {half} cost={cost} term_med_full={sf['term_med']:.4f} term_med_half={sh['term_med']:.4f} "
              f"mean_log_full={sf['ml']:.4f} mean_log_half={sh['ml']:.4f} dlog={dlog:+.4f} log_ratio_half_over_full={sh['ml']/sf['ml']:.4f} "
              f"n_full={sf['nmean']:.2f} n_half={sh['nmean']:.2f} dn={dn:+.2f} n_ratio={sh['nmean']/sf['nmean']:.4f} "
              f"g_full={sf['g']:.5f} g_half={sh['g']:.5f} dg={dg:+.5f} g_ratio={sh['g']/sf['g']:.4f} interaction_dn_dg={inter:+.4f}")
        print(f"IDENT {half} cost={cost} LASPEYRES count={las_c:+.4f} pertrade={las_p:+.4f} sum={las_c+las_p:+.4f} check={las_c+las_p-dlog:+.2e} count_share={las_c/dlog:.4f}")
        print(f"IDENT {half} cost={cost} PAASCHE count={paa_c:+.4f} pertrade={paa_p:+.4f} sum={paa_c+paa_p:+.4f} check={paa_c+paa_p-dlog:+.2e} count_share={paa_c/dlog:.4f}")
        print(f"IDENT {half} cost={cost} BENNET count={ben_c:+.4f} pertrade={ben_p:+.4f} sum={ben_c+ben_p:+.4f} check={ben_c+ben_p-dlog:+.2e} count_share={ben_c/dlog:.4f}")
        print(f"COUNTERFACT {half} cost={cost} count_only_log=n_half*g_full={sh['nmean']*sf['g']:.4f} count_only_term_exp={np.exp(sh['nmean']*sf['g']):.4f} "
              f"pertrade_only_log=n_full*g_half={sf['nmean']*sh['g']:.4f} pertrade_only_term_exp={np.exp(sf['nmean']*sh['g']):.4f} "
              f"actual_meanlog_exp={np.exp(sh['ml']):.4f} full_meanlog_exp={np.exp(sf['ml']):.4f} "
              f"note=exp(mean_log) is geometric-mean terminal, not median")

# random control, matched schedule, 0.5%
for uname,pmask in UNIV:
    runs=STORE[uname]["costs"][0.005]["runs"]; curves=[]
    for k,r in enumerate(runs):
        rng=np.random.default_rng(10000+k); base=1.0; curve=np.ones(ND); taken=[]
        for tr in r[6]:
            en=tr["en"]
            pool=np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1]>=3) & np.isfinite(O[en]) & (O[en]>0))[0]
            if pmask is not None: pool=pool[pmask[pool]]
            i=int(rng.choice(pool)); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f)))
        # enforce single slot in schedule order (defer may overlap next entry)
        tt=[]; free=s0
        for tr in taken:
            if tr["en"]<free: continue
            tt.append(tr); free=tr["ex"]+1
        ti=0
        for t in range(s0,e0+1):
            while ti<len(tt) and tt[ti]["ex"]<t: ti+=1
            if ti<len(tt) and tt[ti]["en"]<=t<=tt[ti]["ex"]:
                tr=tt[ti]
                if t<tr["ex"]: curve[t-s0]=base*(1+tr["f"]*(Cf[t,tr["i"]]/O[tr["en"],tr["i"]]-1))
                else: base*=(1+tr["f"]*(tr["r"]-0.005)); curve[t-s0]=base
            else: curve[t-s0]=base
        curves.append(curve)
    curves=np.array(curves)
    # paired weekly diff t vs W4 same seed
    w_w4=weekly(STORE[uname]["costs"][0.005]["curves"]); w_r=weekly(curves)
    from scipy import stats as _st
    td=[_st.ttest_rel(w_w4[k],w_r[k]).statistic for k in range(30)]
    print(f"RANDOM05 {uname} term_med={np.median(curves[:,-1]):.4f} p10={np.percentile(curves[:,-1],10):.4f} p90={np.percentile(curves[:,-1],90):.4f} "
          f"wk_t_W4minusRAND_med={np.median(td):.3f} p10={np.percentile(td,10):.3f}")
    curve_stats(f"{uname}_RANDMATCH_flat0.005",curves)

print("TRIALS1871 universes=3(FULL/ODD/EVEN) x W4 frozen (1861/1866) x internal costs 3 tiers; identity allocations 3 pre-stated (Laspeyres/Paasche/Bennet) all reported; "
      "new_param_search=0; parity split fixed, no re-split, no threshold scan, no rescaling of half terminals; descriptive only, no five-line verdict, no passing claim (292)")
print("NOTE1871 g=mean_log/mean_n is effective log growth per filled trade incl lot f, cost, log/Jensen and seed averaging; not raw per-trade mean. "
      "Halves partition signals but not trades: each half has its own single slot, blocking relief makes odd+even filled > full filled. "
      "Same market days/regime in both halves, seeds resample same-day ties only; pooled trades not independent. Delisting coverage as prior lines, unverified.")
