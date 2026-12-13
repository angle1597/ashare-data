#!/usr/bin/env python3
"""1655: 62 single-slot (K=1, 1641) real-fee + 100-share lot (1650 caliber) + one-sided slippage 0.1%/0.2%.
Rule = 1641 single-slot verbatim (gate lag, raw price/real amt, NEXT substitute,
K=1 full capital one stock, hold 10d, seeds 0-29, per-(k,t) shuffle); only
accounting from 1642 (real fees/lot/skip, slot cash = principal/1).
Anchor flat05 must reproduce 1641 single med 2.3442 (flat025/1: 2.9899/1.4380)
before real-fee variants are read. No parameter scan, no passing claim:
split-half passed for hypothetical-cost single (per task note) but real-cost
version NOT split-half tested here.
Variants (9): flat 0.25/0.5/1% fractional (anchor 2.9899/2.3442/1.4380);
real-fee + 100-share lot at 10k/100k, slip=0 (1650 anchor 2.9601/3.3382,
must reproduce before slip variants are read); same + one-sided slippage
0.1%/0.2% at 10k/100k (main, 4 variants, pre-fixed tiers, 0 param search).
Slippage model (price-worsening, both sides): buy effective notional =
shares*100*RAW*(1+s), lot sizing requires effective+buy_fees(effective)
<= cash; sell gross = base_notional*(1+r_qfq)*(1-s), sell fees on slipped
gross. Equity marked gross on base notional (1650 caliber). Total-cost
rate reported = (buy_fees+sell_fees+s*base_notional+s*base_notional*(1+r))
/ base_notional.
Fees = 1601 hist caliber: commission 0.025%/side min 5 CNY/side;
stamp sell-only 0.1% before 2023-08-28 else 0.05%; transfer both sides
0.002% before 2022-04-29 else 0.001%. Slippage added per variant above;
impact beyond fixed s / queue-fill NOT included.
Lot accounting: slot cash = whole principal (principal/1 start, compounds in
slot, leftover cash idle). Shares=floor to 100 such that
notional+buy_fees<=slot cash, notional=shares*RAW close_bs entry price.
Gross sell notional=buy_notional*(1+r_qfq) (return engine unchanged;
raw price only sizes lots). If <100 shares affordable (or RAW invalid
on NEXT buy day): pick skipped, slot stays free, no same-day
replacement (path then diverges from anchor; that is the executable
reality). Sell fees deducted from proceeds at exit (LD/halt defer,
forced at window end as 1625). Equity marked gross (1625 caliber)."""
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
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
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
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_b[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask_b = elig_b & (pct(r20) > 0.6) & (pct(amt_raw) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"POOL elig_both={int(elig_b[s0:e0].sum())} mask_both={int(mask_b[s0:e0].sum())}")
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    idx = np.where(mask_b[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t] = idx
tot = sum(len(c) for c in cands[s0:e0] if c is not None)
nseal = sum(int(luS[t, c].sum()) for t, c in enumerate(cands) if c is not None)
print(f"CAND full cand_stockdays={tot} sealed={nseal} ({nseal/max(tot,1):.6f})")

def buy_fees(notional, day):
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, notional*0.00025) + notional*tr
def sell_fees(sn, day):
    stamp = 0.001 if day < "2023-08-28" else 0.0005
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, sn*0.00025) + sn*(stamp+tr)

# variant: (name, kind, param) flat cost | real (principal, lot100 bool, slip one-sided)
VARIANTS = [("flat025", "flat", 0.0025), ("flat05", "flat", 0.005), ("flat1", "flat", 0.01),
            ("real_lot_10k", "real", (10000.0, True, 0.0)),
            ("slip01_lot_10k", "real", (10000.0, True, 0.001)),
            ("slip02_lot_10k", "real", (10000.0, True, 0.002)),
            ("real_lot_100k", "real", (100000.0, True, 0.0)),
            ("slip01_lot_100k", "real", (100000.0, True, 0.001)),
            ("slip02_lot_100k", "real", (100000.0, True, 0.002))]

def run(k, kind, param, K=1, Hd=10):
    """1625 full NEXT engine; accounting per variant. Returns curve (x principal), stats, fee rows."""
    if kind == "flat": cash = np.full(K, 1.0/K)
    else: cash = np.full(K, param[0]/K)
    hold = [-1]*K; ent = [0]*K; exd = [0]*K; pend = [-1]*K
    notional = np.zeros(K); leftover = np.zeros(K); buyfee = np.zeros(K)
    eq = np.zeros(e0-s0+1); fees = []
    ntr = att = blk = sub = nosub = decide = skip = skip_noprice = 0
    def try_buy(j, i, t):
        nonlocal decide, skip, skip_noprice
        decide += 1
        if kind == "flat":
            hold[j] = i; ent[j] = t; exd[j] = t+Hd; return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0):
            skip += 1; skip_noprice += 1; return False
        slip = param[2]
        if param[1]:  # 100-share lot; buy price worsened by slip
            sh = int(cash[j] // (100*px*(1+slip)))
            while sh > 0 and sh*100*px*(1+slip) + buy_fees(sh*100*px*(1+slip), days[t]) > cash[j]: sh -= 1
            if sh == 0:
                skip += 1; return False
            notional[j] = sh*100*px  # base notional (return engine)
        else:  # fractional: spend all slot cash incl buy fees (fixed-point)
            if cash[j] <= 10.0:  # cannot cover min commission both sides
                skip += 1; return False
            notional[j] = cash[j]
            for _ in range(50):
                notional[j] = (cash[j] - buy_fees(notional[j]*(1+slip), days[t]))/(1+slip)
        buyfee[j] = buy_fees(notional[j]*(1+slip), days[t])
        leftover[j] = cash[j] - notional[j]*(1+slip) - buyfee[j]
        hold[j] = i; ent[j] = t; exd[j] = t+Hd; return True
    for t in range(s0, e0+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                r = P[t, i]/P[ent[j], i]-1
                if kind == "flat":
                    cash[j] *= (1+r-param)
                else:
                    slip = param[2]
                    sn_gross = notional[j]*(1+r); sn = sn_gross*(1-slip); sf = sell_fees(sn, days[t])
                    fees.append((notional[j],
                                 (buyfee[j]+sf+slip*notional[j]+slip*sn_gross)/notional[j],
                                 notional[j]*(1+slip)*0.00025 < 5.0, sn*0.00025 < 5.0,
                                 notional[j]/cash[j] if cash[j] > 0 else np.nan, RAW[ent[j], i]))
                    cash[j] = leftover[j] + sn - sf
                hold[j] = -1; ntr += 1
        if t < e0:
            for j in range(K):
                i = pend[j]
                if i >= 0 and traded[t, i] and not luS[t, i]:
                    pend[j] = -1; try_buy(j, i, t)
            if cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0 and pend[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0) | set(p for p in pend if p >= 0)
                    cl = [int(i) for i in cands[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    picks = list(zip(free, cl))
                    rest = [i for i in cl[len(picks):] if not luS[t, i]]
                    for j, i in picks:
                        att += 1
                        if luS[t, i]:
                            blk += 1
                            if rest: pend[j] = rest.pop(0); sub += 1
                            else: nosub += 1
                        else:
                            try_buy(j, i, t)
        v = cash.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cash[j]*P[t, hold[j]]/P[ent[j], hold[j]] if kind == "flat" \
                    else leftover[j] + notional[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s0] = v.sum() if kind == "flat" else v.sum()/param[0]
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                    decide=decide, skip=skip, skip_noprice=skip_noprice), fees

res = {}
for name, kind, param in VARIANTS:
    curves, sts, allfees = [], [], []
    for k in range(30):
        eq, st, fees = run(k, kind, param)
        curves.append(eq); sts.append(st); allfees += fees
    res[name] = dict(curves=np.array(curves), st=sts, fees=allfees)
    fin = res[name]["curves"][:, -1]
    pk = np.maximum.accumulate(res[name]["curves"], 1)
    mdd = (res[name]["curves"]/pk-1).min(1)
    print(f"VAR {name} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
          f"trades_med={np.median([s['ntr'] for s in sts]):.0f} att_med={np.median([s['att'] for s in sts]):.0f} "
          f"blk_med={np.median([s['blk'] for s in sts]):.0f} sub_med={np.median([s['sub'] for s in sts]):.0f} "
          f"nosub_med={np.median([s['nosub'] for s in sts]):.0f} decide_med={np.median([s['decide'] for s in sts]):.0f} "
          f"skip_med={np.median([s['skip'] for s in sts]):.0f} skip_range={min(s['skip'] for s in sts)}-{max(s['skip'] for s in sts)} "
          f"skip_noprice_med={np.median([s['skip_noprice'] for s in sts]):.0f} "
          f"skiprate_pooled={sum(s['skip'] for s in sts)/max(sum(s['decide'] for s in sts),1):.4f} "
          f"skiprate_seedmed={np.median([s['skip']/max(s['decide'],1) for s in sts]):.4f}")
print("ANCHOR flat025/flat05/flat1 med must = 2.9899/2.3442/1.4380 (1641 single K=1); real_lot_10k/100k must = 2.9601/3.3382 (1650)")
for nm,must in [("flat025",2.9899),("flat05",2.3442),("flat1",1.4380),("real_lot_10k",2.9601),("real_lot_100k",3.3382)]:
    med=float(np.median(res[nm]["curves"][:,-1]))
    print(f"ANCHOR_CHECK {nm} med={med:.4f} must={must:.4f} match={abs(med-must)<0.00005}")
for name,_,_ in VARIANTS:
    fin=res[name]["curves"][:,-1]
    ext=np.hstack([np.ones((30,1)),res[name]["curves"]])
    mdd1=(ext/np.maximum.accumulate(ext,1)-1).min(1)
    print(f"DISP {name} min={fin.min():.4f} max={fin.max():.4f} frac_below1={(fin<1).mean():.4f} frac_ge2={(fin>=2).mean():.4f} mdd_prepend1_med={np.median(mdd1):.4f} mdd_prepend1_worst={mdd1.min():.4f}")

for name in ("real_lot_10k", "slip01_lot_10k", "slip02_lot_10k", "real_lot_100k", "slip01_lot_100k", "slip02_lot_100k"):
    f = np.array([(a, b, c, dd, e, g) for a, b, c, dd, e, g in res[name]["fees"]], dtype=float)
    print(f"FEE {name} n_pooled={len(f)} notional_med={np.median(f[:,0]):.1f} p10={np.percentile(f[:,0],10):.1f} "
          f"p90={np.percentile(f[:,0],90):.1f} eff_med={np.median(f[:,1]):.6f} eff_p10={np.percentile(f[:,1],10):.6f} "
          f"eff_p90={np.percentile(f[:,1],90):.6f} eff_mean={f[:,1].mean():.6f} gt05_share={(f[:,1]>0.005).mean():.4f} "
          f"buybind={f[:,2].mean():.4f} sellbind={f[:,3].mean():.4f} "
          f"invested_frac_med={np.median(f[:,4]):.4f} p10={np.percentile(f[:,4],10):.4f} "
          f"entry_px_med={np.median(f[:,5]):.2f} p90={np.percentile(f[:,5],90):.2f}")

def seg(cur, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base_ = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    return cur[:, idx[-1]]/base_
for name, _, _ in VARIANTS:
    c = res[name]["curves"]
    print(f"SEG {name} 2021-23 med={np.median(seg(c,2021,2023)):.4f} p10={np.percentile(seg(c,2021,2023),10):.4f} "
          f"2024-26 med={np.median(seg(c,2024,2026)):.4f} p10={np.percentile(seg(c,2024,2026),10):.4f}")
    print(f"YEAR {name} " + " ".join(f"{y}={np.median(seg(c,y,y)):.4f}" for y in range(2021, 2027)))
    pr = np.ones(30)
    for y in range(2023, 2027): pr *= seg(c, y, y)
    print(f"ROLL pseudoOOS {name} 2023-26 med={np.median(pr):.4f} p10={np.percentile(pr,10):.4f} p90={np.percentile(pr,90):.4f}")

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
groups = list(wk.groupby(wk).indices.values())
def weekly(curves):
    return np.array([[curves[k][idx[-1]]/(curves[k][idx[0]-1] if idx[0] > 0 else 1.0)-1
                      for idx in groups] for k in range(len(curves))])
print(f"EQW terminal={np.prod(1+mret[s0:e0+1]):.4f} nweeks={len(groups)}")
we = weekly(np.array([np.cumprod(1+mret[s0:e0+1])]))[0]
for name, _, _ in VARIANTS:
    w = weekly(res[name]["curves"])
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    print(f"WEEKT {name} vs0 t_med={np.median(t0):.3f} p10={np.percentile(t0,10):.3f} p90={np.percentile(t0,90):.3f} | "
          f"vsEQW t_med={np.median(te):.3f} p10={np.percentile(te,10):.3f} p90={np.percentile(te,90):.3f}")
for a, b in [("slip01_lot_10k", "real_lot_10k"), ("slip02_lot_10k", "real_lot_10k"),
             ("slip01_lot_100k", "real_lot_100k"), ("slip02_lot_100k", "real_lot_100k"),
             ("slip01_lot_10k", "flat05"), ("slip02_lot_10k", "flat05"),
             ("slip01_lot_100k", "flat05"), ("slip02_lot_100k", "flat05"),
             ("real_lot_10k", "flat05"), ("real_lot_100k", "flat05")]:
    fa, fb = res[a]["curves"][:, -1], res[b]["curves"][:, -1]
    print(f"PAIRED {a}-{b} med={np.median(fa-fb):+.4f} ratio_med={np.median(fa/fb):.4f} "
          f"logdiff_med={np.median(np.log(fa/fb)):+.4f} wins={int((fa>fb).sum())}/30")
print("NOTE fixed one-sided slippage 0/0.1/0.2% both sides included per variant; impact beyond fixed s / queue-fill NOT included; commission 0.025% unverified per-account (1601 caliber)")
print("DONE")
