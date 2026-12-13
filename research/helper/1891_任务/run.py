"""1891: multiplicity-return correlation universality -- all W4 filled
trades (FULL/ODD/EVEN) nseed vs per-trade net return, unique-equal vs
seed-weighted mean gap, fixed subgroups; descriptive only, appended at
file end (DEF1891). Reuses 1886 verbatim below.
1886: source of the three-caliber sign flip in 1881 (seed-weighted /
unique-equal / trimmed) -- extreme-signal composition, descriptive only.
Reuses 1881 engine/classification/calibers verbatim (anchors vs 1866 and
1881 caliber values or stop), appends exact accounting bridges at file end.
1881 original: tie-relieved vs blocked-relieved per-trade difference composition.
Reuses 1876 engine/classification verbatim; adds pre-stated year/strength
composition and Oaxaca-Blinder twofold decomposition of the mean/logc gap.
Strength (ex-ante, frozen bins, no scan): rp60 at t-1 in [0,0.25]/(0.25,0.5];
open gap O/Cf[t-1]-1 in [-4%,-3.5%)/[-3.5%,-3%]; same-day band count 1 vs >=2;
parity half. Year = entry year. Decomposition: diff=sum_g (wT-wB)*rB [composition]
+ sum_g wT*(rT-rB) [within], exact identity, checked.
Reuses 1871 frozen W4/split verbatim (anchors vs 1866 or stop), then per-seed
signal-level transition FULL filled/blocked/tie -> half outcome.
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



# ---------- 1876 blocking-relief composition (descriptive only) ----------
# Per seed sd (same sd in FULL/ODD/EVEN as 1871), classify every FULL band
# signal (en,i): filled / slot-blocked (a FULL trade with en_b<en<=ex_b) /
# same-day tie loser (FULL trade en_b==en, other stock) / other.
# Half outcome of the identical signal in its own parity half, same seed:
# filled (relieved if FULL-unfilled; retained if FULL-filled) /
# half-blocked / half tie loser / other. Hypothetical return of an unfilled
# signal = same frozen rule (buy open en, sell exit_defer close) - cost;
# for a relieved signal this equals its half-sample trade return exactly.
COST = 0.005
def classify(sig, taken):
    """sig: dict en->[i]; taken: list of trade dicts. Returns dict (en,i)->(cat, blocker_trade_or_None)"""
    tset = {(tr["en"], tr["i"]): tr for tr in taken}
    by_en = {tr["en"]: tr for tr in taken}
    out = {}
    for en, idxs in sig.items():
        for i in idxs:
            if (en, i) in tset:
                out[(en, i)] = ("filled", tset[(en, i)])
                continue
            blk = None
            for tr in taken:
                if tr["en"] < en <= tr["ex"]:
                    blk = tr; break
            if blk is not None:
                out[(en, i)] = ("blocked", blk)
            elif en in by_en:
                out[(en, i)] = ("tie", by_en[en])
            else:
                out[(en, i)] = ("other", None)
    return out

def hypo(en, i):
    x = exit_defer(en, i, en + 1)
    if x is None or x <= en or not np.isfinite(O[en, i]) or O[en, i] <= 0:
        return None
    f = lot_fraction(O[en, i])
    r = float(C[x, i] / O[en, i] - 1)
    return dict(ex=x, r=r - COST, f=float(f), logc=float(np.log1p(f * (r - COST))) if f > 0 else 0.0)

sig_full = STORE["FULL"]["sig"]
rows = []  # one per seed x FULL band signal
for sd in range(30):
    taken_f = STORE["FULL"]["costs"][COST]["runs"][sd][6]
    cls_f = classify(sig_full, taken_f)
    cls_h = {}
    for uname in ["ODD", "EVEN"]:
        cls_h[uname] = classify(STORE[uname]["sig"], STORE[uname]["costs"][COST]["runs"][sd][6])
    for (en, i), (cat, blk) in cls_f.items():
        half = "ODD" if parity_odd[i] else "EVEN"
        hcat, hblk = cls_h[half][(en, i)]
        h = hypo(en, i)
        rows.append(dict(sd=sd, en=en, i=i, half=half, cat=cat, hcat=hcat,
                         year=int(days[en][:4]),
                         blk_parity=("same" if (blk is not None and parity_odd[blk["i"]] == parity_odd[i]) else
                                     "cross" if blk is not None else "none"),
                         blk_en=blk["en"] if blk else -1, blk_ex=blk["ex"] if blk else -1,
                         blk_hold=(blk["ex"] - blk["en"] + 1) if blk else 0,
                         offset=(en - blk["en"]) if blk else 0,
                         blk_r=(blk["r"] - COST) if blk else np.nan,
                         nsig_day=len(sig_full[en]),
                         rp60=float(rp60[en-1,i]), gap=float(O[en,i]/Cf[en-1,i]-1),
                         prev_r=float(R[en-1,i]), prev_close=float(Cf[en-1,i]),
                         r=h["r"] if h else np.nan, f=h["f"] if h else 0.0,
                         logc=h["logc"] if h else np.nan, hypo_ok=h is not None))
DF = pd.DataFrame(rows)
print(f"ROWS1876 seed_signal={len(DF)} expect={30*247} hypo_fail={int((~DF.hypo_ok).sum())} "
      f"lot_f0={int((DF.f<=0).sum())} other_full={int((DF.cat=='other').sum())} other_half={int((DF.hcat=='other').sum())}")

def agg(df, label):
    """count per seed, share, return stats (net of 0.5% cost)"""
    n = len(df) / 30
    if len(df) == 0:
        print(f"AGG {label} n_per_seed=0.00"); return
    print(f"AGG {label} n_per_seed={n:.2f} pooled={len(df)} r_mean={df.r.mean():+.4f} r_med={df.r.median():+.4f} "
          f"win={(df.r>0).mean():.4f} f_mean={df.f.mean():.4f} fr_mean={(df.f*df.r).mean():+.4f} "
          f"logc_mean={df.logc.mean():+.5f} logc_sum_per_seed={df.logc.sum()/30:+.4f}")

# transition matrix FULL cat x half outcome, overall and by half
for scope, sub in [("ALL", DF), ("ODD", DF[DF.half=="ODD"]), ("EVEN", DF[DF.half=="EVEN"])]:
    band = 247 if scope == "ALL" else (124 if scope == "ODD" else 123)
    for cat in ["filled", "blocked", "tie", "other"]:
        s = sub[sub.cat == cat]
        if len(s) == 0:
            print(f"TRANS {scope} full_{cat} n_per_seed=0.00"); continue
        hc = {h: (s.hcat == h).sum() / 30 for h in ["filled", "blocked", "tie", "other"]}
        print(f"TRANS {scope} full_{cat} n_per_seed={len(s)/30:.2f} share_of_band={len(s)/30/band:.4f} "
              f"half_filled={hc['filled']:.2f} half_blocked={hc['blocked']:.2f} half_tie={hc['tie']:.2f} half_other={hc['other']:.2f} "
              f"half_fill_rate={hc['filled']/(len(s)/30):.4f}")
    # fill accounting within scope
    full_filled = (sub.cat == "filled").sum() / 30
    half_filled = (sub.hcat == "filled").sum() / 30
    relieved = ((sub.cat != "filled") & (sub.hcat == "filled")).sum() / 30
    displaced = ((sub.cat == "filled") & (sub.hcat != "filled")).sum() / 30
    print(f"ACCOUNT {scope} band={band} full_filled_per_seed={full_filled:.2f} half_filled_per_seed={half_filled:.2f} "
          f"net={half_filled-full_filled:+.2f} relieved={relieved:.2f} displaced={displaced:.2f} "
          f"check_net={relieved-displaced:+.2f} fill_full={full_filled/band:.4f} fill_half={half_filled/band:.4f}")

# blocked composition: blocker parity / offset / blocker hold / same-day multiplicity
B = DF[DF.cat == "blocked"]
agg(B, "blocked_all_hypo")
agg(B[B.hcat == "filled"], "blocked_relieved")
agg(B[B.hcat != "filled"], "blocked_still_unfilled_hypo")
agg(DF[DF.cat == "filled"], "full_filled")
agg(DF[(DF.cat == "filled") & (DF.hcat == "filled")], "full_filled_retained")
agg(DF[(DF.cat == "filled") & (DF.hcat != "filled")], "full_filled_displaced_fullret")
agg(DF[DF.cat == "tie"], "tie_loser_all_hypo")
agg(DF[(DF.cat == "tie") & (DF.hcat == "filled")], "tie_loser_relieved")
agg(DF[(DF.cat == "tie") & (DF.hcat != "filled")], "tie_loser_still_unfilled_hypo")
agg(DF[DF.hcat == "filled"], "half_filled_all")
for half in ["ODD", "EVEN"]:
    agg(B[(B.half == half)], f"blocked_{half}_hypo")
    agg(B[(B.half == half) & (B.hcat == "filled")], f"blocked_{half}_relieved")
    agg(DF[(DF.half == half) & (DF.cat == "filled")], f"full_filled_{half}")
    agg(DF[(DF.half == half) & (DF.hcat == "filled")], f"half_filled_{half}")
for bp in ["same", "cross"]:
    s = B[B.blk_parity == bp]
    print(f"BLOCKER_PARITY {bp} n_per_seed={len(s)/30:.2f} share_of_blocked={len(s)/len(B):.4f} "
          f"relieved_per_seed={(s.hcat=='filled').sum()/30:.2f} relief_rate={(s.hcat=='filled').mean():.4f} "
          f"half_blocked={(s.hcat=='blocked').sum()/30:.2f} half_tie={(s.hcat=='tie').sum()/30:.2f}")
    agg(s, f"blocked_blocker_{bp}_hypo")
    agg(s[s.hcat == "filled"], f"blocked_blocker_{bp}_relieved")
    agg(s[s.hcat != "filled"], f"blocked_blocker_{bp}_still_hypo")
    for half in ["ODD", "EVEN"]:
        ss = s[s.half == half]
        print(f"BLOCKER_PARITY {bp} {half} n_per_seed={len(ss)/30:.2f} relief_rate={(ss.hcat=='filled').mean() if len(ss) else float('nan'):.4f} "
              f"relieved_r_mean={ss[ss.hcat=='filled'].r.mean() if (ss.hcat=='filled').any() else float('nan'):+.4f}")
for off in sorted(B.offset.unique()):
    s = B[B.offset == off]
    print(f"OFFSET en_minus_blocker_en={off} n_per_seed={len(s)/30:.2f} share={len(s)/len(B):.4f} relief_rate={(s.hcat=='filled').mean():.4f} "
          f"same_blocker_share={(s.blk_parity=='same').mean():.4f} r_mean={s.r.mean():+.4f} relieved_r_mean={s[s.hcat=='filled'].r.mean() if (s.hcat=='filled').any() else float('nan'):+.4f}")
for hold in sorted(B.blk_hold.unique()):
    s = B[B.blk_hold == hold]
    print(f"BLOCKER_HOLD days={hold} n_per_seed={len(s)/30:.2f} share={len(s)/len(B):.4f} relief_rate={(s.hcat=='filled').mean():.4f} r_mean={s.r.mean():+.4f}")
# blocker trade return vs blocked signal hypo return (descriptive pairing)
print(f"BLOCKER_RET blocked_rows blk_r_mean={B.blk_r.mean():+.4f} blk_r_med={B.blk_r.median():+.4f} blk_win={(B.blk_r>0).mean():.4f} "
      f"corr_blk_r_vs_blocked_hypo_r={B.blk_r.corr(B.r):+.4f} corr_same={B[B.blk_parity=='same'].blk_r.corr(B[B.blk_parity=='same'].r):+.4f} "
      f"corr_cross={B[B.blk_parity=='cross'].blk_r.corr(B[B.blk_parity=='cross'].r):+.4f}")
for ns in sorted(DF.nsig_day.unique()):
    s = DF[DF.nsig_day == ns]
    print(f"NSIGDAY {ns} signals_per_seed={len(s)/30:.2f} filled={(s.cat=='filled').sum()/30:.2f} blocked={(s.cat=='blocked').sum()/30:.2f} "
          f"tie={(s.cat=='tie').sum()/30:.2f} blocked_relief_rate={(s[(s.cat=='blocked')].hcat=='filled').mean() if (s.cat=='blocked').any() else float('nan'):.4f}")

# by year
for y in range(2021, 2027):
    s = DF[DF.year == y]; b = s[s.cat == "blocked"]; t = s[s.cat == "tie"]; fl = s[s.cat == "filled"]
    print(f"YEAR {y} band_per_seed={len(s)/30:.2f} full_filled={len(fl)/30:.2f} blocked={len(b)/30:.2f} tie={len(t)/30:.2f} "
          f"blocked_relief_rate={(b.hcat=='filled').mean() if len(b) else float('nan'):.4f} relieved_blocked={(b.hcat=='filled').sum()/30:.2f} "
          f"relieved_tie={(t.hcat=='filled').sum()/30:.2f} displaced={((fl.hcat!='filled')).sum()/30:.2f} "
          f"cross_blocker_share={(b.blk_parity=='cross').mean() if len(b) else float('nan'):.4f} "
          f"full_filled_r_mean={fl.r.mean():+.4f} blocked_hypo_r_mean={b.r.mean() if len(b) else float('nan'):+.4f} "
          f"relieved_blocked_r_mean={b[b.hcat=='filled'].r.mean() if (b.hcat=='filled').any() else float('nan'):+.4f} "
          f"half_filled={(s.hcat=='filled').sum()/30:.2f}")

# seed variation of key counts
for label, mask in [("blocked", DF.cat == "blocked"), ("blocked_relieved", (DF.cat == "blocked") & (DF.hcat == "filled")),
                    ("tie", DF.cat == "tie"), ("tie_relieved", (DF.cat == "tie") & (DF.hcat == "filled")),
                    ("displaced", (DF.cat == "filled") & (DF.hcat != "filled")),
                    ("cross_blocked", (DF.cat == "blocked") & (DF.blk_parity == "cross"))]:
    per = DF[mask].groupby("sd").size().reindex(range(30), fill_value=0)
    print(f"SEEDVAR {label} mean={per.mean():.2f} sd={per.std(ddof=1):.2f} min={per.min()} max={per.max()}")

# unique-signal view (247 distinct signals; seed variation only from tie-breaks)
g = DF.groupby(["en", "i"]).agg(cat_mode=("cat", lambda x: x.mode().iloc[0]),
                                 n_blocked=("cat", lambda x: (x == "blocked").sum()),
                                 n_filled=("cat", lambda x: (x == "filled").sum()),
                                 n_relieved=("hcat", lambda x: ((DF.loc[x.index, "cat"] != "filled") & (x == "filled")).sum()))
print(f"UNIQUE signals={len(g)} ever_blocked={int((g.n_blocked>0).sum())} always_blocked={int((g.n_blocked==30).sum())} "
      f"ever_filled_full={int((g.n_filled>0).sum())} always_filled_full={int((g.n_filled==30).sum())} "
      f"ever_relieved={int((g.n_relieved>0).sum())} cat_mode_counts={g.cat_mode.value_counts().to_dict()}")

# return distribution quantiles for main groups
for label, s in [("full_filled", DF[DF.cat == "filled"]), ("blocked_relieved", B[B.hcat == "filled"]),
                 ("blocked_still", B[B.hcat != "filled"]), ("tie_relieved", DF[(DF.cat == "tie") & (DF.hcat == "filled")]),
                 ("displaced", DF[(DF.cat == "filled") & (DF.hcat != "filled")])]:
    q = s.r.quantile([0.1, 0.25, 0.5, 0.75, 0.9])
    print(f"RQUANT {label} p10={q.iloc[0]:+.4f} p25={q.iloc[1]:+.4f} p50={q.iloc[2]:+.4f} p75={q.iloc[3]:+.4f} p90={q.iloc[4]:+.4f} "
          f"share_r_le_m5pct={(s.r<=-0.05).mean():.4f} share_r_ge_p5pct={(s.r>=0.05).mean():.4f}")

# lot-f0 / other diagnostics + concentration + log accounting identity
f0 = DF[DF.f <= 0]
for (en, i), s in f0.groupby(["en", "i"]):
    print(f"LOTF0 date={days[en]} code={syms[i]} half={s.half.iloc[0]} open={O[en,i]:.2f} seeds={len(s)} "
          f"full_cats={s.cat.value_counts().to_dict()} half_cats={s.hcat.value_counts().to_dict()} hypo_r={s.r.iloc[0]:+.4f}")
ho = DF[DF.hcat == "other"]
print(f"HALFOTHER n_per_seed={len(ho)/30:.2f} by_full_cat={ {k: round(v/30,2) for k,v in ho.cat.value_counts().items()} } "
      f"unique_signals={ho.groupby(['en','i']).ngroups}")
for (en, i), s in ho[ho.cat != "other"].groupby(["en", "i"]):
    print(f"HALFOTHER_CASE date={days[en]} code={syms[i]} half={s.half.iloc[0]} full_cat={s.cat.iloc[0]} seeds={len(s)} f={s.f.iloc[0]:.4f}")
for label, mask in [("blocked_relieved", (DF.cat == "blocked") & (DF.hcat == "filled")),
                    ("tie_relieved", (DF.cat == "tie") & (DF.hcat == "filled")),
                    ("displaced", (DF.cat == "filled") & (DF.hcat != "filled"))]:
    s = DF[mask]
    per_sig = s.groupby(["en", "i"]).agg(nseed=("sd", "count"), r=("r", "first"), logc=("logc", "first"))
    per_sig["contrib_per_seed"] = per_sig.nseed / 30 * per_sig.logc
    per_sig = per_sig.sort_values("contrib_per_seed", ascending=False)
    tot = per_sig.contrib_per_seed.sum()
    print(f"CONC {label} unique_signals={len(per_sig)} logc_sum_per_seed={tot:+.4f} "
          f"top1_share_of_net={per_sig.contrib_per_seed.iloc[0]/tot if tot!=0 else float('nan'):.4f} "
          f"top5_share_of_net={per_sig.contrib_per_seed.head(5).sum()/tot if tot!=0 else float('nan'):.4f} "
          f"pos_signals={int((per_sig.r>0).sum())} neg_signals={int((per_sig.r<=0).sum())}")
    for (en, i), r_ in per_sig.head(5).iterrows():
        print(f"CONC_TOP {label} date={days[en]} code={syms[i]} seeds={int(r_.nseed)} r={r_.r:+.4f} contrib_per_seed={r_.contrib_per_seed:+.4f}")
log_full = DF[DF.cat == "filled"].logc.sum() / 30
log_half = DF[DF.hcat == "filled"].logc.sum() / 30
log_rel_b = B[B.hcat == "filled"].logc.sum() / 30
log_rel_t = DF[(DF.cat == "tie") & (DF.hcat == "filled")].logc.sum() / 30
log_disp = DF[(DF.cat == "filled") & (DF.hcat != "filled")].logc.sum() / 30
print(f"LOGACCOUNT full_mean_log={log_full:.4f} half_sum_mean_log={log_half:.4f} diff={log_half-log_full:+.4f} "
      f"relieved_blocked={log_rel_b:+.4f} relieved_tie={log_rel_t:+.4f} displaced={-log_disp:+.4f} "
      f"identity_check={log_full+log_rel_b+log_rel_t-log_disp-log_half:+.2e} "
      f"note=half_sum is odd+even mean_log, not a tradable single-slot terminal")

for (en, i), s in DF[DF.cat == "other"].groupby(["en", "i"]):
    print(f"FULLOTHER date={days[en]} code={syms[i]} half={s.half.iloc[0]} seeds={len(s)} f={s.f.iloc[0]:.4f} open={O[en,i]:.2f} nsig_day={int(s.nsig_day.iloc[0])}")
print(f"FILL_EXF0 full={150/242:.4f} (150/242) odd={97/124:.4f} (97/124) even={84.63/118:.4f} (84.63/118, 5 f0 signals all EVEN) "
      f"blocked_exf0_per_seed={(B.f>0).sum()/30:.2f} relief_rate_exf0={(B[B.f>0].hcat=='filled').mean():.4f}")
for bp in ["same", "cross"]:
    s = B[(B.blk_parity == bp) & (B.hcat == "filled")]
    print(f"RELIEVED_UNIQUE blocker_{bp} unique_signals={s.groupby(['en','i']).ngroups} pooled={len(s)}")


# ---------- 1881 tie-relieved vs blocked-relieved difference composition ----------
# Definitions pre-stated in docstring. Groups: B=blocked->half filled,
# T=tie loser->half filled. All returns net 0.5% cost, pooled seed-rows
# (non-independent) plus unique-signal view. Oaxaca-Blinder twofold with
# B as reference; also reverse reference printed for symmetry check.
RB = DF[(DF.cat=="blocked")&(DF.hcat=="filled")].copy()
RT = DF[(DF.cat=="tie")&(DF.hcat=="filled")].copy()
print(f"CHK1881 nB_per_seed={len(RB)/30:.2f} nT_per_seed={len(RT)/30:.2f} "
      f"rB_mean={RB.r.mean():+.4f} rT_mean={RT.r.mean():+.4f} diff_TminusB={RT.r.mean()-RB.r.mean():+.4f} "
      f"rB_med={RB.r.median():+.4f} rT_med={RT.r.median():+.4f} winB={(RB.r>0).mean():.4f} winT={(RT.r>0).mean():.4f} "
      f"logcB={RB.logc.mean():+.5f} logcT={RT.logc.mean():+.5f} logc_diff={RT.logc.mean()-RB.logc.mean():+.5f} "
      f"uniqB={RB.groupby(['en','i']).ngroups} uniqT={RT.groupby(['en','i']).ngroups}")
for lbl,df_ in [("B_blocked_relieved",RB),("T_tie_relieved",RT)]:
    q=df_.r.quantile([0.1,0.25,0.5,0.75,0.9])
    print(f"DIST1881 {lbl} pooled={len(df_)} mean={df_.r.mean():+.4f} sd={df_.r.std(ddof=1):.4f} "
          f"p10={q.iloc[0]:+.4f} p25={q.iloc[1]:+.4f} p50={q.iloc[2]:+.4f} p75={q.iloc[3]:+.4f} p90={q.iloc[4]:+.4f} "
          f"trim_mean_drop_topbot5pct={df_.r[(df_.r>=df_.r.quantile(0.05))&(df_.r<=df_.r.quantile(0.95))].mean():+.4f} "
          f"share_ge5={(df_.r>=0.05).mean():.4f} share_le_m5={(df_.r<=-0.05).mean():.4f} f_mean={df_.f.mean():.4f}")
    # unique-signal equal weight (each distinct signal once)
    u=df_.groupby(["en","i"]).agg(r=("r","first"),logc=("logc","first"),year=("year","first"))
    print(f"UNIQ1881 {lbl} uniq={len(u)} r_mean_uniq={u.r.mean():+.4f} r_med_uniq={u.r.median():+.4f} "
          f"win_uniq={(u.r>0).mean():.4f} logc_mean_uniq={u.logc.mean():+.5f}")

def ob(dfB,dfT,key,label,val="r"):
    """Oaxaca-Blinder twofold, B reference; prints per-group and identity."""
    groups=sorted(set(dfB[key].unique())|set(dfT[key].unique()),key=str)
    diff=dfT[val].mean()-dfB[val].mean(); comp=0.0; within=0.0
    for g in groups:
        b=dfB[dfB[key]==g]; t=dfT[dfT[key]==g]
        wB=len(b)/len(dfB) if len(dfB) else 0; wT=len(t)/len(dfT) if len(dfT) else 0
        rB=b[val].mean() if len(b) else np.nan; rT=t[val].mean() if len(t) else np.nan
        # empty cell: contribution folded via rB:=rT (composition only) or rT:=rB
        rB_eff=rB if len(b) else rT; rT_eff=rT if len(t) else rB
        c=(wT-wB)*rB_eff; w=wT*(rT_eff-rB_eff); comp+=c; within+=w
        print(f"OB1881 {label} val={val} group={g} nB_per_seed={len(b)/30:.2f} nT_per_seed={len(t)/30:.2f} "
              f"wB={wB:.4f} wT={wT:.4f} rB={rB:+.4f} rT={rT:+.4f} comp={c:+.5f} within={w:+.5f} "
              f"uniqB={b.groupby(['en','i']).ngroups if len(b) else 0} uniqT={t.groupby(['en','i']).ngroups if len(t) else 0} "
              f"winB={(b.r>0).mean() if len(b) else float('nan'):.4f} winT={(t.r>0).mean() if len(t) else float('nan'):.4f}")
    print(f"OBSUM1881 {label} val={val} diff={diff:+.5f} composition={comp:+.5f} within={within:+.5f} "
          f"identity_resid={comp+within-diff:+.2e}")
    return diff,comp,within

for df_ in (RB,RT):
    df_["rp_bin"]=np.where(df_.rp60<=0.25,"rp_le0.25","rp_gt0.25")
    df_["gap_bin"]=np.where(df_.gap<-0.035,"gap_-4_-3.5","gap_-3.5_-3")
    df_["nsig_bin"]=np.where(df_.nsig_day==1,"nsig1","nsig_ge2")
    df_["yr_bin"]=np.where(df_.year<=2023,"2021-23","2024-26")
for key,label in [("year","year"),("yr_bin","segment"),("rp_bin","rp60"),("gap_bin","gap"),
                  ("nsig_bin","nsigday"),("half","half")]:
    ob(RB,RT,key,label,"r")
    ob(RB,RT,key,label,"logc")
# strength continuous means
for col in ["rp60","gap","prev_r","prev_close","nsig_day","f"]:
    print(f"STR1881 {col} B_mean={RB[col].mean():.4f} B_med={RB[col].median():.4f} "
          f"T_mean={RT[col].mean():.4f} T_med={RT[col].median():.4f} diff_mean={RT[col].mean()-RB[col].mean():+.4f}")
# seed-level paired diff (same seed B mean vs T mean)
sd_rows=[]
for sd in range(30):
    b=RB[RB.sd==sd]; t=RT[RT.sd==sd]
    sd_rows.append((len(b),len(t),b.r.mean(),t.r.mean(),t.r.mean()-b.r.mean()))
sd_rows=np.array(sd_rows,float)
print(f"SEED1881 nB_range={sd_rows[:,0].min():.0f}-{sd_rows[:,0].max():.0f} nT_range={sd_rows[:,1].min():.0f}-{sd_rows[:,1].max():.0f} "
      f"seed_diff_mean={sd_rows[:,4].mean():+.4f} seed_diff_med={np.median(sd_rows[:,4]):+.4f} "
      f"seed_diff_sd={sd_rows[:,4].std(ddof=1):.4f} share_seeds_T_gt_B={(sd_rows[:,4]>0).mean():.4f}")
# concentration of the gap: drop top-k unique signals each side (descriptive)
for lbl,df_ in [("B",RB),("T",RT)]:
    u=df_.groupby(["en","i"]).agg(n=("sd","count"),r=("r","first")).sort_values("r",ascending=False)
    print(f"TOP1881 {lbl} top3uniq="+" ".join(f"{days[en]}/{syms[i]}:r={row.r:+.4f},seeds={int(row.n)}" for (en,i),row in u.head(3).iterrows())+
          f" bot3uniq="+" ".join(f"{days[en]}/{syms[i]}:r={row.r:+.4f},seeds={int(row.n)}" for (en,i),row in u.tail(3).iterrows()))
print("TRIALS1881 reuse 1876 frozen engine/classification; new_param_search=0; strength bins pre-stated frozen, no scan, "
      "no re-split, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1881 pooled seed-rows resample same signals (B uniq vs T uniq printed), not independent; "
      "Oaxaca-Blinder is accounting identity, reference-dependent, not causal; empty year cells (2023 B=0) folded as stated; "
      "delisting coverage unverified; 2026 is Jan-Nov.")

print("TRIALS1876_REUSED universes=3(FULL/ODD/EVEN) x W4 frozen (1861/1866/1871) x internal costs 3 tiers for P2 cells; "
      "blocking classification at 0.5% only, same seed across universes; new_param_search=0; parity split fixed, "
      "no re-split, no threshold scan, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1876_REUSED pooled seed-signal rows (7410) resample same 247 signals via same-day tie-breaks only, not independent; "
      "hypothetical unfilled returns assume open fill at band price and next-close/defer exit, unverified vs real queue/slippage; "
      "relief is mechanical slot arithmetic of splitting one slot into two, not evidence of edge; halves share calendar/regime; "
      "delisting coverage as prior lines, unverified.")

# ---------- 1886 three-caliber sign-flip source: extreme-signal composition ----------
# Pre-stated, descriptive only, no scan: calibers exactly as 1881 --
# (1) seed-weighted = pooled seed-row mean; (2) unique equal = each distinct
# signal once; (3) trimmed = pooled rows with q05<=r<=q95 (1881 definition,
# inclusive ties). Groups B=blocked-relieved, T=tie-relieved, net 0.5% cost.
# Accounting identities (exact, checked): pooled-unique =
# sum_i (nseed_i/Npool - 1/U)*r_i = cov_pop(nseed,r)/mean(nseed);
# pooled = w_low*mean_low + w_mid*trim + w_high*mean_high for dropped tails.
# Extreme composition uses only 1881 cutoffs (r>=+5%, r<=-5%) and the
# trimmed-out tails themselves; nseed bins =30 / 20-29 / 10-19 / <10 frozen.
print("DEF1886 calibers=seed_weighted_pooled/unique_equal/trimmed_q05_q95_inclusive(1881); "
      "extreme=r>=+5pct_or_r<=-5pct(1881) plus trimmed-out tails; nseed_bins=30,20-29,10-19,<10 frozen; descriptive only")
CAL = {}
for lbl, df_ in [("B", RB), ("T", RT)]:
    u = df_.groupby(["en", "i"]).agg(nseed=("sd", "count"), r=("r", "first"), logc=("logc", "first"),
                                     year=("year", "first"), half=("half", "first"),
                                     rp60=("rp60", "first"), gap=("gap", "first"),
                                     nsig_day=("nsig_day", "first")).reset_index()
    u["w_pool"] = u.nseed / len(df_); u["w_uniq"] = 1.0 / len(u)
    u["shift_contrib"] = (u.w_pool - u.w_uniq) * u.r
    pooled = df_.r.mean(); uniq = u.r.mean()
    q05, q95 = df_.r.quantile(0.05), df_.r.quantile(0.95)
    low = df_[df_.r < q05]; mid = df_[(df_.r >= q05) & (df_.r <= q95)]; high = df_[df_.r > q95]
    trim = mid.r.mean()
    cov_term = np.cov(u.nseed, u.r, ddof=0)[0, 1] / u.nseed.mean()
    CAL[lbl] = dict(df=df_, u=u, pooled=pooled, uniq=uniq, trim=trim, q05=q05, q95=q95,
                    low=low, mid=mid, high=high)
    print(f"CAL1886 {lbl} pooled_rows={len(df_)} uniq={len(u)} pooled_mean={pooled:+.5f} uniq_mean={uniq:+.5f} "
          f"trim_mean={trim:+.5f} pooled_minus_uniq={pooled-uniq:+.5f} trim_minus_pooled={trim-pooled:+.5f} "
          f"shift_identity_resid={u.shift_contrib.sum()-(pooled-uniq):+.2e} cov_term={cov_term:+.5f} "
          f"cov_resid={cov_term-(pooled-uniq):+.2e} corr_nseed_r={u.nseed.corr(u.r):+.4f} "
          f"nseed_mean={u.nseed.mean():.2f} nseed_med={u.nseed.median():.1f} nseed_min={u.nseed.min()} nseed_max={u.nseed.max()} "
          f"logc_pooled={df_.logc.mean():+.5f} logc_uniq={u.logc.mean():+.5f} logc_trim={mid.logc.mean():+.5f}")
    # nseed bins: unique count, unique-equal mean, pooled weight/mean
    for blo, bhi, blab in [(30, 30, "30"), (20, 29, "20-29"), (10, 19, "10-19"), (1, 9, "<10")]:
        s = u[(u.nseed >= blo) & (u.nseed <= bhi)]
        if len(s) == 0:
            print(f"NSEED1886 {lbl} bin={blab} uniq=0"); continue
        print(f"NSEED1886 {lbl} bin={blab} uniq={len(s)} uniq_share={len(s)/len(u):.4f} pooled_rows={int(s.nseed.sum())} "
              f"pooled_share={s.nseed.sum()/len(df_):.4f} r_uniq_mean={s.r.mean():+.4f} "
              f"r_pool_mean={np.average(s.r, weights=s.nseed):+.4f} win_uniq={(s.r>0).mean():.4f}")
    # top/bottom contributors to pooled-minus-unique shift
    us = u.sort_values("shift_contrib", ascending=False)
    for tag, part in [("top", us.head(5)), ("bot", us.tail(5).iloc[::-1])]:
        for _, row in part.iterrows():
            print(f"SHIFT1886 {lbl} {tag} date={days[int(row.en)]} code={syms[int(row.i)]} year={int(row.year)} half={row.half} "
                  f"r={row.r:+.4f} nseed={int(row.nseed)} w_pool={row.w_pool:.4f} w_uniq={row.w_uniq:.4f} "
                  f"shift_contrib={row.shift_contrib:+.5f}")
    print(f"SHIFT1886 {lbl} top5_sum={us.head(5).shift_contrib.sum():+.5f} bot5_sum={us.tail(5).shift_contrib.sum():+.5f} "
          f"pos_contrib_sum={u.loc[u.shift_contrib>0,'shift_contrib'].sum():+.5f} "
          f"neg_contrib_sum={u.loc[u.shift_contrib<0,'shift_contrib'].sum():+.5f} total={pooled-uniq:+.5f}")
    # trimmed tails: dropped low/high accounting + unique signals dropped
    print(f"TRIM1886 {lbl} q05={q05:+.4f} q95={q95:+.4f} low_rows={len(low)} low_share={len(low)/len(df_):.4f} "
          f"low_mean={low.r.mean() if len(low) else float('nan'):+.4f} mid_rows={len(mid)} mid_mean={trim:+.4f} "
          f"high_rows={len(high)} high_share={len(high)/len(df_):.4f} high_mean={high.r.mean() if len(high) else float('nan'):+.4f} "
          f"identity_resid={(low.r.sum()+mid.r.sum()+high.r.sum())/len(df_)-pooled:+.2e} "
          f"drop_low_only_mean={df_[df_.r>=q05].r.mean():+.5f} drop_high_only_mean={df_[df_.r<=q95].r.mean():+.5f}")
    for tag, part in [("low", low), ("high", high)]:
        pu = part.groupby(["en", "i"]).agg(rows=("sd", "count"), r=("r", "first"),
                                           year=("year", "first"), half=("half", "first")).reset_index()
        # nseed of each dropped unique signal in the full group
        nmap = {(int(a), int(b)): int(c) for a, b, c in zip(u.en, u.i, u.nseed)}
        for _, row in pu.sort_values("r").iterrows():
            print(f"TRIMDROP1886 {lbl} {tag} date={days[int(row.en)]} code={syms[int(row.i)]} year={int(row.year)} half={row.half} "
                  f"r={row.r:+.4f} dropped_rows={int(row.rows)} nseed={nmap[(int(row.en), int(row.i))]}")
        print(f"TRIMDROP1886 {lbl} {tag} uniq_dropped={len(pu)} rows={len(part)}")
    # extreme |r|>=5% composition (1881 cutoffs), unique vs pooled weight
    for tag, mask in [("ge_p5", u.r >= 0.05), ("le_m5", u.r <= -0.05), ("mid_abs_lt5", u.r.abs() < 0.05)]:
        s = u[mask]
        print(f"EXT1886 {lbl} {tag} uniq={len(s)} uniq_share={len(s)/len(u):.4f} pooled_rows={int(s.nseed.sum())} "
              f"pooled_share={s.nseed.sum()/len(df_):.4f} r_uniq_mean={s.r.mean() if len(s) else float('nan'):+.4f} "
              f"r_pool_mean={np.average(s.r, weights=s.nseed) if len(s) else float('nan'):+.4f} "
              f"nseed_mean={s.nseed.mean() if len(s) else float('nan'):.2f} "
              f"contrib_uniq={s.r.sum()/len(u):+.5f} contrib_pool={(s.nseed*s.r).sum()/len(df_):+.5f}")
    # extreme unique signals listed (r>=+10% or r<=-10% is NOT used; list ge5/le-5 extremes sorted, cap print by all)
    ex = u[(u.r >= 0.05) | (u.r <= -0.05)].sort_values("r", ascending=False)
    for _, row in ex.iterrows():
        print(f"EXTLIST1886 {lbl} date={days[int(row.en)]} code={syms[int(row.i)]} year={int(row.year)} half={row.half} "
              f"r={row.r:+.4f} nseed={int(row.nseed)} w_pool={row.w_pool:.4f} w_uniq={row.w_uniq:.4f} "
              f"shift_contrib={row.shift_contrib:+.5f} nsig_day={int(row.nsig_day)}")
# gap across calibers + exact bridge decomposition
for cal in ["pooled", "uniq", "trim"]:
    print(f"GAP1886 caliber={cal} B={CAL['B'][cal]:+.5f} T={CAL['T'][cal]:+.5f} diff_TminusB={CAL['T'][cal]-CAL['B'][cal]:+.5f}")
print(f"BRIDGE1886 uniq_minus_pooled_gap={(CAL['T']['uniq']-CAL['B']['uniq'])-(CAL['T']['pooled']-CAL['B']['pooled']):+.5f} "
      f"=T_shift_uniq_minus_pool({CAL['T']['uniq']-CAL['T']['pooled']:+.5f})-B_shift_uniq_minus_pool({CAL['B']['uniq']-CAL['B']['pooled']:+.5f}) "
      f"resid={(CAL['T']['uniq']-CAL['T']['pooled'])-(CAL['B']['uniq']-CAL['B']['pooled'])-((CAL['T']['uniq']-CAL['B']['uniq'])-(CAL['T']['pooled']-CAL['B']['pooled'])):+.2e}")
print(f"BRIDGE1886 trim_minus_pooled_gap={(CAL['T']['trim']-CAL['B']['trim'])-(CAL['T']['pooled']-CAL['B']['pooled']):+.5f} "
      f"=T_shift_trim_minus_pool({CAL['T']['trim']-CAL['T']['pooled']:+.5f})-B_shift_trim_minus_pool({CAL['B']['trim']-CAL['B']['pooled']:+.5f}) "
      f"resid={(CAL['T']['trim']-CAL['T']['pooled'])-(CAL['B']['trim']-CAL['B']['pooled'])-((CAL['T']['trim']-CAL['B']['trim'])-(CAL['T']['pooled']-CAL['B']['pooled'])):+.2e}")
# 1881 caliber values reproduction check (rounded in 1881 report/output)
chk = dict(diff_pool=CAL['T']['pooled']-CAL['B']['pooled'], diff_uniq=CAL['T']['uniq']-CAL['B']['uniq'],
            diff_trim=CAL['T']['trim']-CAL['B']['trim'],
            B_pool=CAL['B']['pooled'], T_pool=CAL['T']['pooled'],
            B_uniq=CAL['B']['uniq'], T_uniq=CAL['T']['uniq'],
            B_trim=CAL['B']['trim'], T_trim=CAL['T']['trim'])
print("CHK1886 " + " ".join(f"{k}={v:+.5f}" for k, v in chk.items()) +
      " must_match_1881 B_pool+0.0043 T_pool+0.0052 B_uniq-0.0022 T_uniq+0.0090 B_trim+0.0098 T_trim+0.0005")
assert abs(chk['B_pool']-0.0043) < 5e-5 and abs(chk['T_pool']-0.0052) < 5e-5
assert abs(chk['B_uniq']+0.0022) < 5e-5 and abs(chk['T_uniq']-0.0090) < 5e-5
assert abs(chk['B_trim']-0.0098) < 5e-5 and abs(chk['T_trim']-0.0005) < 5e-5
print("CHK1886 match1881=True")
print("TRIALS1886 reuse 1881/1876 frozen engine/classification/calibers; new_param_search=0; no threshold scan, "
      "no re-split, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1886 pooled seed-rows resample same signals (B uniq=22, T uniq=71), not independent; trimmed caliber drops "
      "pooled rows outside q05-q95 inclusive (1881), so a 30-seed signal is dropped/kept as a block; "
      "accounting bridges are identities, not causal; delisting coverage unverified; 2026 is Jan-Nov.")

# ---------- 1891 multiplicity-return correlation universality (descriptive) ----------
# Pre-stated before running this section, no scan / no re-split / no verdict:
# Question: does the 1886 B(+0.2766)/T(-0.0997) nseed-return correlation sign
# pattern generalize to ALL W4 filled trades? Scopes fixed: FULL_FILLED,
# ODD_FILLED, EVEN_FILLED (unique filled signal (en,i) per universe, nseed =
# # of 30 seeds filling it, r = net per-trade return at flat 0.5% cost;
# constant cost shifts neither corr nor pooled-minus-unique), B/T relieved
# as 1886 anchors. Universality subgroups fixed within FULL_FILLED: signal
# parity half, segment 2021-23/2024-26, entry year, same-day FULL band
# count 1 vs >=2. nseed bins 30/20-29/10-19/<10 and extreme r>=+5%/r<=-5%
# frozen from 1886/1881. Calibers: seed-weighted = pooled seed-row mean
# (= sum nseed*r/sum nseed), unique-equal = each unique signal once;
# identity pooled-unique = cov_pop(nseed,r)/mean(nseed), checked.
# Pearson + Spearman corr(nseed,r), corr(nseed,logc), OLS slope per +10
# seeds reported descriptively only (unique signals cluster by day/regime,
# not independent; no p-values, no causal claim).
print("DEF1891 scopes=FULL/ODD/EVEN_FILLED+B/T_1886anchors; subgroups_FULL=half,segment2021-23/2024-26,year,nsigday1_vs_ge2; "
      "nseed_bins=30,20-29,10-19,<10; extreme=r>=+5pct/r<=-5pct; r_net_flat0.5pct; descriptive only")

def uniq_filled1891(uname):
    rows = []
    sig = STORE[uname]["sig"]
    for sd, run in enumerate(STORE[uname]["costs"][0.005]["runs"]):
        for tr in run[6]:
            en, i = tr["en"], tr["i"]
            r = tr["r"] - 0.005
            rows.append(dict(sd=sd, en=en, i=i, r=r, f=tr["f"],
                             logc=float(np.log1p(tr["f"] * r)),
                             year=int(days[en][:4]),
                             half="ODD" if parity_odd[i] else "EVEN",
                             nsig_day=len(sig[en]),
                             rp60=float(rp60[en-1, i]),
                             gap=float(O[en, i] / Cf[en-1, i] - 1)))
    df_ = pd.DataFrame(rows)
    g = df_.groupby(["en", "i"])
    assert (g.r.max() - g.r.min()).max() < 1e-12, "r not constant within unique signal"
    u = g.agg(nseed=("sd", "count"), r=("r", "first"), f=("f", "first"),
              logc=("logc", "first"), year=("year", "first"), half=("half", "first"),
              nsig_day=("nsig_day", "first"), rp60=("rp60", "first"),
              gap=("gap", "first")).reset_index()
    seed_means = df_.groupby("sd").r.mean()
    return df_, u, seed_means

def describe1891(label, u, pooled_rows=None, seed_means=None):
    if len(u) == 0:
        print(f"SCOPE1891 {label} uniq=0"); return None
    npool = int(u.nseed.sum()) if pooled_rows is None else int(pooled_rows)
    assert npool == int(u.nseed.sum())
    pooled = float(np.average(u.r, weights=u.nseed)); uniq = float(u.r.mean())
    pooled_logc = float(np.average(u.logc, weights=u.nseed)); uniq_logc = float(u.logc.mean())
    cov_term = float(np.cov(u.nseed, u.r, ddof=0)[0, 1] / u.nseed.mean())
    pear = float(u.nseed.corr(u.r)) if u.nseed.nunique() > 1 else float("nan")
    spear = float(stats.spearmanr(u.nseed, u.r).statistic) if u.nseed.nunique() > 1 else float("nan")
    pear_logc = float(u.nseed.corr(u.logc)) if u.nseed.nunique() > 1 else float("nan")
    slope10 = float(np.cov(u.nseed, u.r, ddof=0)[0, 1] / np.var(u.nseed) * 10) if np.var(u.nseed) > 0 else float("nan")
    extra = ""
    if seed_means is not None:
        extra = f" mean_of_seed_means={seed_means.mean():+.5f} seed_mean_min={seed_means.min():+.5f} seed_mean_max={seed_means.max():+.5f}"
    print(f"SCOPE1891 {label} uniq={len(u)} pooled_rows={npool} rows_per_seed={npool/30:.2f} "
          f"nseed_mean={u.nseed.mean():.2f} nseed_med={u.nseed.median():.1f} nseed_min={int(u.nseed.min())} nseed_max={int(u.nseed.max())} "
          f"nseed30_uniq={int((u.nseed==30).sum())} nseed30_share_uniq={(u.nseed==30).mean():.4f} "
          f"nseed30_share_pooled={u.loc[u.nseed==30,'nseed'].sum()/npool:.4f} "
          f"seed_weighted_mean={pooled:+.5f} uniq_equal_mean={uniq:+.5f} pooled_minus_uniq={pooled-uniq:+.5f} "
          f"uniq_minus_pooled={uniq-pooled:+.5f} cov_identity_resid={cov_term-(pooled-uniq):+.2e} "
          f"corr_pearson={pear:+.4f} corr_spearman={spear:+.4f} corr_pearson_logc={pear_logc:+.4f} "
          f"slope_r_per_plus10seeds={slope10:+.5f} "
          f"logc_seed_weighted={pooled_logc:+.5f} logc_uniq_equal={uniq_logc:+.5f} logc_pooled_minus_uniq={pooled_logc-uniq_logc:+.5f} "
          f"win_uniq={(u.r>0).mean():.4f} win_pooled={np.average(u.r>0, weights=u.nseed):.4f} "
          f"r_med_uniq={u.r.median():+.4f} r_sd_uniq={u.r.std(ddof=1):.4f}" + extra)
    return dict(pooled=pooled, uniq=uniq, pear=pear, spear=spear)

U1891 = {}
for uname in ["FULL", "ODD", "EVEN"]:
    df_, u, sm = uniq_filled1891(uname)
    U1891[uname] = u
    describe1891(f"{uname}_FILLED", u, pooled_rows=len(df_), seed_means=sm)
    for blo, bhi, blab in [(30, 30, "30"), (20, 29, "20-29"), (10, 19, "10-19"), (1, 9, "<10")]:
        s = u[(u.nseed >= blo) & (u.nseed <= bhi)]
        if len(s) == 0:
            print(f"NSEED1891 {uname}_FILLED bin={blab} uniq=0"); continue
        print(f"NSEED1891 {uname}_FILLED bin={blab} uniq={len(s)} uniq_share={len(s)/len(u):.4f} "
              f"pooled_rows={int(s.nseed.sum())} pooled_share={s.nseed.sum()/u.nseed.sum():.4f} "
              f"r_uniq_mean={s.r.mean():+.4f} r_pool_mean={np.average(s.r, weights=s.nseed):+.4f} "
              f"win_uniq={(s.r>0).mean():.4f} nseed_mean={s.nseed.mean():.2f}")
    for tag, mask in [("ge_p5", u.r >= 0.05), ("le_m5", u.r <= -0.05), ("mid_abs_lt5", u.r.abs() < 0.05)]:
        s = u[mask]
        print(f"EXT1891 {uname}_FILLED {tag} uniq={len(s)} uniq_share={len(s)/len(u):.4f} "
              f"pooled_rows={int(s.nseed.sum())} pooled_share={s.nseed.sum()/u.nseed.sum():.4f} "
              f"r_uniq_mean={s.r.mean() if len(s) else float('nan'):+.4f} "
              f"nseed_mean={s.nseed.mean() if len(s) else float('nan'):.2f} "
              f"contrib_uniq={s.r.sum()/len(u):+.5f} contrib_pool={(s.nseed*s.r).sum()/u.nseed.sum():+.5f}")

# 1886 anchors B/T reproduced through same describe path
for lbl, df_ in [("B_blocked_relieved_REF1886", RB), ("T_tie_relieved_REF1886", RT)]:
    u = df_.groupby(["en", "i"]).agg(nseed=("sd", "count"), r=("r", "first"),
                                     logc=("logc", "first")).reset_index()
    out = describe1891(lbl, u, pooled_rows=len(df_))
    must = 0.2766 if lbl.startswith("B_") else -0.0997
    print(f"ANCHOR1891 {lbl} corr_pearson={out['pear']:+.4f} must1886={must:+.4f} match={abs(out['pear']-must)<5e-5}")
    assert abs(out["pear"] - must) < 5e-5

# universality subgroups within FULL_FILLED (fixed list, all reported)
uf = U1891["FULL"].copy()
uf["segment"] = np.where(uf.year <= 2023, "2021-23", "2024-26")
uf["nsig_bin"] = np.where(uf.nsig_day == 1, "nsig1", "nsig_ge2")
for key in ["half", "segment", "year", "nsig_bin"]:
    for gval in sorted(uf[key].unique(), key=str):
        describe1891(f"FULL_FILLED_{key}={gval}", uf[uf[key] == gval])
# half x segment (fixed cross, all four cells)
for half in ["ODD", "EVEN"]:
    for seg in ["2021-23", "2024-26"]:
        describe1891(f"FULL_FILLED_half={half}_segment={seg}",
                     uf[(uf.half == half) & (uf.segment == seg)])
# sign tally across the fixed subgroup cells above (descriptive count only)
cells = []
for key in ["half", "segment", "year", "nsig_bin"]:
    for gval in sorted(uf[key].unique(), key=str):
        s = uf[uf[key] == gval]
        if len(s) > 2 and s.nseed.nunique() > 1:
            cells.append((f"{key}={gval}", float(s.nseed.corr(s.r)),
                          float(np.average(s.r, weights=s.nseed) - s.r.mean())))
pos = sum(1 for _, c, _ in cells if c > 0); neg = sum(1 for _, c, _ in cells if c < 0)
print(f"SIGN1891 FULL_subgroup_cells={len(cells)} corr_pos={pos} corr_neg={neg} "
      f"pooled_minus_uniq_pos={sum(1 for _,_,d in cells if d>0)} pooled_minus_uniq_neg={sum(1 for _,_,d in cells if d<0)} "
      f"cells=" + " ".join(f"{k}:{c:+.4f}/{d:+.5f}" for k, c, d in cells))

# top/bottom shift contributors FULL_FILLED: (w_pool-w_uniq)*r
uf["shift_contrib"] = (uf.nseed / uf.nseed.sum() - 1.0 / len(uf)) * uf.r
us = uf.sort_values("shift_contrib", ascending=False)
for tag, part in [("top", us.head(5)), ("bot", us.tail(5).iloc[::-1])]:
    for _, row in part.iterrows():
        print(f"SHIFT1891 FULL_FILLED {tag} date={days[int(row.en)]} code={syms[int(row.i)]} year={int(row.year)} "
              f"half={row.half} r={row.r:+.4f} nseed={int(row.nseed)} nsig_day={int(row.nsig_day)} "
              f"shift_contrib={row.shift_contrib:+.5f}")
print(f"SHIFT1891 FULL_FILLED top5_sum={us.head(5).shift_contrib.sum():+.5f} bot5_sum={us.tail(5).shift_contrib.sum():+.5f} "
      f"pos_sum={uf.loc[uf.shift_contrib>0,'shift_contrib'].sum():+.5f} neg_sum={uf.loc[uf.shift_contrib<0,'shift_contrib'].sum():+.5f} "
      f"total_pooled_minus_uniq={uf.shift_contrib.sum():+.5f}")
print("TRIALS1891 reuse 1886/1881/1876 frozen engine/classification; scopes/subgroups/bins pre-stated above; "
      "new_param_search=0; no threshold scan, no re-split, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1891 nseed is mechanical fill multiplicity across 30 same-day tie-break seeds (single slot), not an ex-ante signal; "
      "unique filled signals cluster by day/regime and pooled rows resample them, neither is independent; "
      "corr/mean-gap are accounting descriptions, not causal and not a tradable weighting; "
      "delisting coverage unverified; 2026 is Jan-Nov (data to 2026-11-30).")
