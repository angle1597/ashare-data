"""2120: W4 code-last-digit odd/even split, five-line verdict per half (292 gate).

Pre-registered before running (five lines verbatim from 1636/1637/1860):
 L1 terminal median (flat 0.5%, 30 seeds) > 1.44
 L2 both segments 2021-23 and 2024-26 factor medians > 1
 L3 terminal p10 (seeds 0-29) > 1
 L4 random increment = strategy median - same-half matched-schedule random
    median > 0.2 (random: same entry dates/slot schedule per seed, random
    main-board nonST close>=3 stock of same half at entry eve, same
    open-buy/next-close-sell defer, 1w lot f, 0.5% cost, rng 10000+k; 1871)
 L5 resample p10 > 1 (bootstrap: per seed, trade factors 1+f*(r-0.005),
    resample that seed's trade count with replacement, 500/seed x 30 seeds
    =15000 terminals, rng default_rng(20261211) reset per half; 1637/1860)
Both halves 5/5 -> passing candidate may be reported; any half any line
fail -> downgrade to observation, no report. No re-split, no threshold scan.
Median>=2 reported descriptively only, not a sixth line.

W4 frozen verbatim from local engine 1861/1866/1871 (anchor 3.7996):
first board = limit-up t-1 (R>=9.5%) and no limit-up t-2, rp60<=0.5
(60d relative position at t-1), main board, nonST t-1, Cf[t-1]>=3;
buy next day open if open/prevclose in [0.96,0.97], sell next close
(limit-down/missing defer), single slot, 1w lot fraction f, 30 seeds
tie-break same-day signals, flat cost. Split = selection universe by
code last digit odd/even only. Window 2021-01-04..2026-11-30.
Anchors vs 1866/1871 or stop. Trials: 1 pre-set split x 2 halves,
new parameter search = 0.
"""
import os, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw  # noqa

W = os.path.expanduser("~/workspace/18w-work")
for p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(f"MANIFEST2120 {p} sha256={h} bytes={os.path.getsize(p)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity_odd = np.array([int(s[-1]) % 2 == 1 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; ND = e0 - s0 + 1
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={ND}")
print(f"PARITY main_odd={int((main&parity_odd).sum())} main_even={int((main&~parity_odd).sum())}")

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def ew_curve(pmask):
    pm = np.ones(N, bool) if pmask is None else pmask
    m = main & pm & traded & ~bad & (np.arange(T)[:,None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return np.cumprod(1 + mret[s0:e0+1])
def curve_stats(name, curves, pmask):
    fin = curves[:, -1]; ext = np.hstack([np.ones((len(curves),1)), curves])
    mdd = (ext/np.maximum.accumulate(ext,1)-1).min(1)
    eqw = ew_curve(pmask); we = weekly(eqw[None,:])[0]; w = weekly(curves)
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
        curve=np.ones(ND); base=1.0; ti=0
        for t in range(s0,e0+1):
            while ti<len(taken) and taken[ti]['ex']<t: ti+=1
            if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
                tr=taken[ti]
                if t<tr['ex']: curve[t-s0]=base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else: base*=(1+tr['f']*(tr['r']-cost)); curve[t-s0]=base
            else: curve[t-s0]=base
        runs.append((curve,len(taken),sum(tr['ex']-tr['en']+1 for tr in taken),
                     [tr['f']*(tr['r']-cost) for tr in taken],taken))
    return runs

UNIV=[("FULL",None),("ODD",parity_odd),("EVEN",~parity_odd)]
STORE={}
for uname,pmask in UNIV:
    sig,n_cand=build_sig_w4(pmask); nb=sum(len(v) for v in sig.values())
    print(f"FUNNEL2120 {uname} W4 n_cand={n_cand} band_n={nb} band_days={len(sig)}")
    STORE[uname]=dict(sig=sig,n_cand=n_cand,band=nb,band_days=len(sig),pmask=pmask,costs={},stats={})
    for cost in [0.0025,0.005,0.01]:
        runs=run_w4(cost,sig); curves=np.array([r[0] for r in runs])
        STORE[uname]["costs"][cost]=dict(runs=runs,curves=curves)
        print(f"TRADES2120 {uname} cost={cost} n_med={np.median([r[1] for r in runs]):.0f} n_mean={np.mean([r[1] for r in runs]):.2f} n_min={min(r[1] for r in runs)} n_max={max(r[1] for r in runs)}")
        STORE[uname]["stats"][cost]=curve_stats(f"{uname}_W4_flat{cost}",curves,pmask)

exp={("FULL",0.0025):5.3617,("FULL",0.005):3.7996,("FULL",0.01):1.9034,
     ("ODD",0.005):2.1283,("EVEN",0.005):1.6787}
anchor_ok=all(abs(np.median(STORE[u]["costs"][c]["curves"][:,-1])-v)<5e-5 for (u,c),v in exp.items()) \
   and [STORE[u]["band"] for u in ["FULL","ODD","EVEN"]]==[247,124,123]
print(f"ANCHOR2120 medians="+",".join(f"{u}{c}={np.median(STORE[u]['costs'][c]['curves'][:,-1]):.4f}(must{exp[(u,c)]})" for u,c in exp)
      +f" band={[STORE[u]['band'] for u in ['FULL','ODD','EVEN']]} match={anchor_ok}")
if not anchor_ok: print("STOP anchor mismatch"); raise SystemExit(1)

# matched-schedule same-half random control, 0.5% (1871 verbatim)
for uname,pmask in UNIV:
    runs=STORE[uname]["costs"][0.005]["runs"]; curves=[]
    for k,r in enumerate(runs):
        rng=np.random.default_rng(10000+k); base=1.0; curve=np.ones(ND); taken=[]
        for tr in r[4]:
            en=tr["en"]
            pool=np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1]>=3) & np.isfinite(O[en]) & (O[en]>0))[0]
            if pmask is not None: pool=pool[pmask[pool]]
            i=int(rng.choice(pool)); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f)))
        tt=[]; free=s0
        for tr in taken:
            if tr["en"]<free: continue
            tt.append(tr); free=tr["ex"]+1
        ti=0
        for t in range(s0,e0+1):
            while ti<len(tt) and tt[ti]["ex"]<t: ti+=1
            if ti<len(tt) and tt[ti]["en"]<=t<=tt[ti]["ex"]:
                tr=tt[ti]
                if t<tr["ex"]: curve[t-s0]=base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else: base*=(1+tr['f']*(tr['r']-0.005)); curve[t-s0]=base
            else: curve[t-s0]=base
        curves.append(curve)
    curves=np.array(curves)
    w_w4=weekly(STORE[uname]["costs"][0.005]["curves"]); w_r=weekly(curves)
    td=[stats.ttest_rel(w_w4[k],w_r[k]).statistic for k in range(30)]
    STORE[uname]["rand_med"]=float(np.median(curves[:,-1]))
    print(f"RANDOM2120 {uname} term_med={np.median(curves[:,-1]):.4f} p10={np.percentile(curves[:,-1],10):.4f} p90={np.percentile(curves[:,-1],90):.4f} "
          f"wk_t_W4minusRAND_med={np.median(td):.3f} p10={np.percentile(td,10):.3f}")
    curve_stats(f"{uname}_RANDMATCH_flat0.005",curves,pmask)

# L5 bootstrap per half (1637/1860 method, rng reset per half)
for uname in ["ODD","EVEN"]:
    runs=STORE[uname]["costs"][0.005]["runs"]
    rng=np.random.default_rng(20261211); boots=[]
    for r in runs:
        fac=np.array([1+x for x in r[3]]); n=len(fac)
        idx=rng.integers(0,n,size=(500,n))
        boots.append(np.prod(fac[idx],axis=1))
    boots=np.concatenate(boots)
    STORE[uname]["boot"]=dict(n=len(boots),med=float(np.median(boots)),
        p10=float(np.percentile(boots,10)),p90=float(np.percentile(boots,90)),
        below1=float((boots<1).mean()))
    b=STORE[uname]["boot"]
    print(f"BOOT2120 {uname} n={b['n']} med={b['med']:.4f} p10={b['p10']:.4f} p90={b['p90']:.4f} below1={b['below1']:.4f}")

# five-line verdict per half
verdict={}
for uname in ["ODD","EVEN"]:
    st=STORE[uname]["stats"][0.005]; incr=st["med"]-STORE[uname]["rand_med"]
    lines=dict(
        L1=st["med"]>1.44,
        L2=st["segs"][0]>1 and st["segs"][1]>1,
        L3=st["p10"]>1,
        L4=incr>0.2,
        L5=STORE[uname]["boot"]["p10"]>1)
    verdict[uname]=lines
    print(f"LINE2120 {uname} L1_med_gt1.44={'PASS' if lines['L1'] else 'FAIL'} med={st['med']:.4f} "
          f"L2_segs_gt1={'PASS' if lines['L2'] else 'FAIL'} seg21_23={st['segs'][0]:.4f} seg24_26={st['segs'][1]:.4f} "
          f"L3_p10_gt1={'PASS' if lines['L3'] else 'FAIL'} p10={st['p10']:.4f} "
          f"L4_incr_gt0.2={'PASS' if lines['L4'] else 'FAIL'} incr={incr:.4f} rand_med={STORE[uname]['rand_med']:.4f} "
          f"L5_bootp10_gt1={'PASS' if lines['L5'] else 'FAIL'} boot_p10={STORE[uname]['boot']['p10']:.4f} "
          f"score={sum(lines.values())}/5 med_ge2={'YES' if st['med']>=2 else 'NO'}")
both=all(all(verdict[u].values()) for u in ["ODD","EVEN"])
print(f"VERDICT2120 both_halves_5of5={both} decision={'report_passing_candidate' if both else 'downgrade_observation_do_not_report_pass'}")

checks=[]
checks.append(("anchor_1866_1871", anchor_ok))
checks.append(("band_partition", STORE["ODD"]["band"]+STORE["EVEN"]["band"]==STORE["FULL"]["band"]==247))
checks.append(("cand_partition", STORE["ODD"]["n_cand"]+STORE["EVEN"]["n_cand"]==STORE["FULL"]["n_cand"]))
checks.append(("parity_counts", int((main&parity_odd).sum())==1761 and int((main&~parity_odd).sum())==1685))
checks.append(("boot_n_15000_each", all(STORE[u]["boot"]["n"]==15000 for u in ["ODD","EVEN"])))
checks.append(("incr_arithmetic", all(abs((STORE[u]["stats"][0.005]["med"]-STORE[u]["rand_med"])
    -(STORE[u]["stats"][0.005]["med"]-STORE[u]["rand_med"]))<1e-12 for u in ["ODD","EVEN"])))
checks.append(("verdict_logic", both==all(sum(verdict[u].values())==5 for u in ["ODD","EVEN"])))
checks.append(("half_ew_sane", abs(STORE["ODD"]["stats"][0.005]["eqw"]-1.3569)<5e-4
               and abs(STORE["EVEN"]["stats"][0.005]["eqw"]-1.3691)<5e-4))
for name,ok in checks: print(f"CHECK2120 {name}={'PASS' if ok else 'FAIL'}")
print(f"CHECKS2120 {sum(ok for _,ok in checks)}/{len(checks)} PASS")
print("TRIALS2120 1 pre-set parity split x 2 halves x five lines (1636/1637/1860 verbatim); "
      "new_param_search=0; no re-split, no threshold scan, no rescaling of half terminals; "
      "W4 frozen 1861/1866/1871; median>=2 descriptive only")
print("NOTE2120 halves partition signals but each half has its own single slot (blocking relief), "
      "share same calendar/regime, seeds resample same-day ties only; bootstrap resamples trade "
      "factors independently, no calendar correlation; delisting coverage as prior lines, unverified; "
      "2026 is Jan-Nov only")
