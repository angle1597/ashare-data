#!/usr/bin/env python3
"""414 Position size: fixed 10k vs vol-adjusted (W4 single-ticket). Frozen:
Window 2021-01-04..2026-11-30, 30 seeds, costs .25/.5/1% roundtrip at exit, T+1 exec.
W4 definition as 396/413 (LU[t-1]&~LU[t-2], rp60<=.5, PIT nonST, price>=3, open[.96,.97],
sell en+1 close defer, sequential). Arms (8, frozen, no search): fixed10k nominal additive,
compound_full f=lotfrac, vol20_t2/t15 f*clip(target/sig20,.25,1), vol60_t2, half,
kelly_half_expanding (prior trades only, >=20 else .5, clip[0,1]), vol20_t2_nolot diagnostic.
sig20/60 = std of stock Rc over [t-20,t-1]/[t-60,t-1] PIT. Paper only, no orders."""
import os, datetime as dt, hashlib
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
for fp in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT {fp} sha256={hashlib.sha256(open(fp,'rb').read()).hexdigest()} bytes={os.path.getsize(fp)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} latest={days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# W4 signals (345 verbatim)
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60b)/(H60b-L60b)
w4_sig, w4_pre = {}, {}
for t in range(2, T):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        w4_pre[t] = cand
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): w4_sig[t] = [int(i) for i in keep]
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig):
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i]) and O[en, i] > 0]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1)))
        free2 = x+1
    return taken
def w4_curve(trades, s, e, cost):
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else:
                eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else:
            eq[t-s] = cur
    return eq

S = days.index(next(x for x in days if x >= "2021-01-01")); E = days.index("2026-11-30")
dts=days[S:E+1]
print(f"WINDOW base={days[S-1]} {dts[0]}..{dts[-1]} ndays={len(dts)} main={int(main.sum())}/{N}")
print(f"FUNNEL W4_preopen={sum(len(v) for t,v in w4_pre.items() if S<=t<E)} W4_signals={sum(len(v) for t,v in w4_sig.items() if S<=t<E)} W4_sigdays={sum(1 for t in w4_sig if S<=t<E)}")
# PIT vol: sigma20 of stock daily returns over [t-20,t-1] (signal known pre-entry; entry open t)
# precompute rolling std of Rc (clipped) using cumsum
def roll_std(x,w):
    cs=np.cumsum(np.vstack([np.zeros((1,x.shape[1])),x]),0); cs2=np.cumsum(np.vstack([np.zeros((1,x.shape[1])),x*x]),0)
    out=np.full_like(x,np.nan); s=cs[w:]-cs[:-w]; s2=cs2[w:]-cs2[:-w]
    var=np.maximum(s2/w-(s/w)**2,0); out[w-1:]=np.sqrt(var); return out
SIG20=roll_std(Rc,20)  # SIG20[t-1] uses returns t-20..t-1
SIG60=roll_std(Rc,60)
w4tr=[w4_trades(S,E,k,w4_sig) for k in range(30)]
print(f"W4 trades_med={int(np.median([len(t) for t in w4tr]))} range={min(len(t) for t in w4tr)}..{max(len(t) for t in w4tr)}")
# enrich
for trades in w4tr:
    for tr in trades:
        tr['sig20']=float(SIG20[tr['en']-1,tr['i']]); tr['sig60']=float(SIG60[tr['en']-1,tr['i']])
        tr['price']=float(O[tr['en'],tr['i']])
alltr=[tr for trades in w4tr for tr in trades]
for nm,key in [("lotfrac","f"),("sig20","sig20"),("sig60","sig60"),("price","price"),("gross_r","r")]:
    v=np.array([tr[key] for tr in alltr]); v=v[np.isfinite(v)]
    print(f"DIST {nm} n={len(v)} mean={v.mean():.4f} p10={np.percentile(v,10):.4f} med={np.median(v):.4f} p90={np.percentile(v,90):.4f}")
# arms: fraction of equity (compound) except fixed10k nominal
# A fixed10k: pnl each =10000*f*(r-cost), equity=10000+cum (MTM intra-trade), terminal multiple
# B compound_full: f_equity=f (lotfrac, ~full) sequential multiplicative (==413 W4 leg)
# C vol20_t2: f*clip(0.02/sig20,0.25,1); D vol20_t15: clip(0.015/sig,0.25,1); E vol60_t2
# F half: 0.5*f ; G kelly_expanding: f*clip(0.5*mu_prior/var_prior,0,1) mu/var of prior gross-cost? use prior net r-0.005, need >=20 prior else 0.5; PIT per seed sequence
# H vol20_t2_nolot: clip(0.02/sig,0.25,1) ignoring lotfrac (diagnostic, lot rounding unverified at larger capital)
ARMS=["fixed10k","compound_full","vol20_t2","vol20_t15","vol60_t2","half","kelly_half_exp","vol20_t2_nolot"]
COSTS=(0.0025,0.005,0.01)
def frac(tr,arm,prior_net):
    f=tr['f']
    if arm in ("fixed10k","compound_full"): return f
    if arm=="half": return 0.5*f
    if arm=="vol20_t2": return f*float(np.clip(0.02/tr['sig20'],0.25,1.0)) if np.isfinite(tr['sig20']) and tr['sig20']>0 else 0.25*f
    if arm=="vol20_t15": return f*float(np.clip(0.015/tr['sig20'],0.25,1.0)) if np.isfinite(tr['sig20']) and tr['sig20']>0 else 0.25*f
    if arm=="vol60_t2": return f*float(np.clip(0.02/tr['sig60'],0.25,1.0)) if np.isfinite(tr['sig60']) and tr['sig60']>0 else 0.25*f
    if arm=="vol20_t2_nolot": return float(np.clip(0.02/tr['sig20'],0.25,1.0)) if np.isfinite(tr['sig20']) and tr['sig20']>0 else 0.25
    if arm=="kelly_half_exp":
        if len(prior_net)<20: return 0.5*f
        mu=np.mean(prior_net); var=np.var(prior_net)
        return f*float(np.clip(0.5*mu/var,0,1.0)) if var>0 else 0.0
    raise ValueError(arm)
def curve_arm(trades,arm,cost):
    eq=np.ones(E-S+1); cur=1.0; ti=0; prior=[]; fr=[]
    # precompute fractions in trade order (kelly prior sequential)
    fracs=[]
    for tr in trades:
        fracs.append(frac(tr,arm,prior)); prior.append(tr['r']-cost)
    for t in range(S,E+1):
        while ti<len(trades) and trades[ti]['ex']<t: ti+=1
        if ti<len(trades) and trades[ti]['en']<=t<=trades[ti]['ex']:
            tr=trades[ti]; f=fracs[ti]
            if t==tr['ex']:
                if arm=="fixed10k": cur=cur+f*(tr['r']-cost)  # cur in units of 10k, additive
                else: cur=cur*(1+f*(tr['r']-cost))
                eq[t-S]=cur; ti+=1
            else:
                mtm=Cf[t,tr['i']]/O[tr['en'],tr['i']]-1
                eq[t-S]=cur+f*mtm if arm=="fixed10k" else cur*(1+f*mtm)
        else: eq[t-S]=cur
    return eq,np.array(fracs)
def st(curves):
    fin=curves[:,-1]; ext=np.column_stack([np.ones(len(curves)),curves]); pk=np.maximum.accumulate(ext,1); mdd=(ext/pk-1).min(1)
    return fin,mdd
res={}
for cost in COSTS:
    for arm in ARMS:
        curves=[]; frall=[]
        for k in range(30):
            c,fr=curve_arm(w4tr[k],arm,cost); curves.append(c); frall.append(fr)
        curves=np.array(curves); res[(cost,arm)]=curves
        fin,mdd=st(curves); fr=np.concatenate(frall)
        print(f"ARM cost={cost} {arm} term_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} frac_mean={fr.mean():.4f} frac_med={np.median(fr):.4f} frac_p10={np.percentile(fr,10):.4f} frac_p90={np.percentile(fr,90):.4f}")
# paired diffs vs compound_full and fixed10k at 0.5%
for arm in ARMS:
    fin,_=st(res[(0.005,arm)]); fb,mb=st(res[(0.005,"compound_full")]); ff,mf=st(res[(0.005,"fixed10k")]); _,ma=st(res[(0.005,arm)])
    print(f"PAIRED005 {arm} term_minus_full_med={np.median(fin-fb):.4f} share_beat_full={np.mean(fin>fb):.3f} mdd_minus_full_med={np.median(ma-mb):.4f} share_mdd_shallower={np.mean(ma>mb):.3f} term_minus_fixed_med={np.median(fin-ff):.4f}")
# segments/yearly 0.5%
def seg(curves,d0,d1):
    idx=[i for i,x in enumerate(dts) if d0<=x<=d1]
    base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
    segm=np.column_stack([base,curves[:,idx]]); pk=np.maximum.accumulate(segm,1)
    return curves[:,idx[-1]]/base,(segm/pk-1).min(1)
for arm in ARMS:
    cur=res[(0.005,arm)]
    parts=[]
    for lab,d0,d1 in [("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-11-30")]+[(y,y+"-01-01",y+"-12-31") for y in map(str,range(2021,2027))]:
        f,m=seg(cur,d0,d1); parts.append(f"{lab}:{np.median(f):.4f}/{np.median(m):.4f}")
    print(f"SEG005 {arm} "+" ".join(parts))
# per-trade net stats & vol bucket diagnostic (event, all seed trades, 0.5%)
net=np.array([tr['r']-0.005 for tr in alltr]); sig=np.array([tr['sig20'] for tr in alltr])
print(f"TRADE net005 n_seedtrades={len(net)} mean={net.mean():.4f} med={np.median(net):.4f} win={np.mean(net>0):.4f} std={net.std(ddof=1):.4f} kelly_full_mu_var={net.mean()/net.var(ddof=1):.4f} half={0.5*net.mean()/net.var(ddof=1):.4f} (full-sample diagnostic only, NOT used in kelly_exp arm)")
qs=np.nanpercentile(sig,[0,25,50,75,100])
for j in range(4):
    m=(sig>=qs[j])&(sig<=qs[j+1] if j==3 else sig<qs[j+1])
    print(f"VOLBUCKET Q{j+1} sig20[{qs[j]:.4f},{qs[j+1]:.4f}] n={int(m.sum())} net_mean={net[m].mean():.4f} net_med={np.median(net[m]):.4f} win={np.mean(net[m]>0):.4f} net_std={net[m].std(ddof=1):.4f}")
# weekly t vs EW / vs full (median curve)
ew=lvl[S:E+1]/lvl[S-1]; ewb=np.concatenate([[1.0],ew])
print(f"BENCH mainEW term={ew[-1]:.4f} mdd={(ewb/np.maximum.accumulate(ewb)-1).min():.4f} (no cost)")
def weekly_nav(nav):
    lr=np.diff(np.log(np.maximum(np.concatenate([[1.0],nav]),1e-9))); out={}
    for j,x in enumerate(dts):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+lr[j]
    return np.array([out[kk] for kk in sorted(out)])
web=weekly_nav(ew); wfull=weekly_nav(np.median(res[(0.005,"compound_full")],0))
for arm in ARMS:
    w=weekly_nav(np.median(res[(0.005,arm)],0))
    t1,p1=stats.ttest_1samp(w-web,0); t2,p2=stats.ttest_1samp(w-wfull,0)
    print(f"WEEKLYT005 {arm} weeks={len(w)} vsEW t={t1:.2f} p={p1:.4f} vsFULL t={t2:.2f} p={p2:.4f} annvol_medcurve={np.std(np.diff(np.log(np.maximum(np.median(res[(0.005,arm)],0),1e-9))),ddof=1)*np.sqrt(252):.4f}")
print("TRIALS 414: 8 arms x 3 costs = 24 sets, 30 seeds; vol targets 1.5%/2% & clip[.25,1] & kelly-half frozen pre-run, no target search. Vol bucket/full-sample Kelly diagnostic only.")
print("NOTE fixed10k terminal is 1+sum f*(r-cost) (no compounding, capital idle profit not reinvested) vs compound arms reinvest; comparison mixes compounding+sizing, labelled. Single-ticket W4 only; cold 8-slot sizing not tested here. Lot rounding at scaled capital unverified.")
print("DONE 414")
