#!/usr/bin/env python3
"""1661: 62 single-slot (K=1) odd/even split-half, 1655 caliber
real-fee + 100-share lot + ONE-SIDED slippage 0.2% (both sides), judged
per half with 1645 five lines. 292 gate.
Only combination: 1645/1656 split-half (last digit parity, everything
half-local: elig/pct percentiles/gate/EQW/random pool) + 1655 accounting
(real fees, 100-share lot, skip if <1 lot, no same-day replacement,
principals 10k/100k, fixed one-sided slip s=0.002 pre-fixed, no scan).
Slippage model = 1655 verbatim (price-worsening, both sides): buy
effective notional = shares*100*RAW*(1+s), lot sizing requires
effective+buy_fees(effective) <= cash; sell gross =
base_notional*(1+r_qfq)*(1-s), sell fees on slipped gross. Equity marked
gross on base notional. Total-cost rate = (buy_fees+sell_fees+
s*base_notional+s*base_notional*(1+r))/base_notional. slip=0 reduces
exactly to 1656 real_lot.
Anchors FIRST, must reproduce before halves are read:
 full flat 0.25/0.5/1% med 2.9899/2.3442/1.4380 (1641/1650),
 full real_lot slip0 10k/100k med 2.9601/3.3382 (1650),
 full slip02 10k/100k med 1.9305/2.2613 (1655, task anchor),
 half flat05 odd/even med 2.0377/1.5890 (1645; flat025/1 also rerun).
Five lines per half PER PRINCIPAL (1645 definitions, slip02 strat/rand/
resample all same caliber): L1 med>1.44; L2 both segs 2021-23 & 2024-26
>1; L3 p10>1; L4 med(strat)-med(same-half same-principal slip02
random)>0.2; L5 resample seeds1000-1029 p10>1. Plus >=2 target reported.
Both halves 5/5 (per principal) => passing candidate WITH downgrade
label (fixed 0.2% slip is assumed sensitivity, real slip/impact/queue
unverified). Any half fails => downgrade observation, file only.
No split change, no threshold scan, no slip-tier scan.
Cells (each 30 seeds): full anchors 7 (flat x3 + real_lot x2 + slip02 x2)
+ half flat strategy 2 halves x3 costs + half slip02 2 halves x2
principals x (strat+random+resample) = 25 cells; 0 parameter search.
Fees = 1601/1650/1655: commission 0.025%/side min 5 CNY/side (per-account
unverified); stamp sell-only 0.1% before 2023-08-28 else 0.05%; transfer
both sides 0.002% before 2022-04-29 else 0.001%.
Panel: cache_full5_v2 + bs_aligned_v2, same as 1625/1645/1650/1655/1656.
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
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
last_digit = np.array([int(s[-1]) for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"SPLIT odd_lastdigit_main={int((main & (last_digit % 2 == 1)).sum())} "
      f"even_lastdigit_main={int((main & (last_digit % 2 == 0)).sum())}")

# ---------- shared features (1645/1650 verbatim) ----------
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
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)

def half_setup(half_mask):
    """1645 verbatim: all half-local. half_mask=None => full universe."""
    hm = np.ones(N, bool) if half_mask is None else half_mask
    m = main & hm & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
    above = lvl > ma
    elig = elig_b & hm
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    return mret, above, elig, mask

def cold_cands(mask_, elig_, above_):
    cands = [None]*T
    for t in range(s0, e0):
        if not above_[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig_[t])[0]
        if len(idx): cands[t] = idx
    return cands

def buy_fees(notional, day):
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, notional*0.00025) + notional*tr
def sell_fees(sn, day):
    stamp = 0.001 if day < "2023-08-28" else 0.0005
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, sn*0.00025) + sn*(stamp+tr)

def run_one(k, cands, kind, param, seed_off=0, Hd=10, slip=0.0):
    """K=1 engine: 1645 selection/pend/exit + 1655 accounting.
    kind='flat' param=roundtrip cost; kind='real_lot' param=principal CNY,
    slip=one-sided slippage (0 or 0.002). Curve normalized to start 1.
    rng(seed_off+k, t) shuffle, take first."""
    cash = 1.0 if kind == "flat" else float(param)
    hold = -1; ent = 0; exd = 0; pend = -1
    notional = 0.0; leftover = 0.0; buyfee = 0.0
    eq = np.zeros(e0-s0+1); fees = []
    ntr = att = blk = sub = nosub = decide = skip = skip_noprice = entries = 0
    hold_days = pend_days = 0
    def try_buy(i, t):
        nonlocal decide, skip, skip_noprice, hold, ent, exd
        nonlocal notional, leftover, buyfee, entries
        decide += 1
        if kind == "flat":
            hold = i; ent = t; exd = t+Hd; entries += 1; return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0):
            skip += 1; skip_noprice += 1; return False
        sh = int(cash // (100*px*(1+slip)))
        while sh > 0 and sh*100*px*(1+slip) + buy_fees(sh*100*px*(1+slip), days[t]) > cash: sh -= 1
        if sh == 0:
            skip += 1; return False
        notional = sh*100*px  # base notional (return engine, 1655)
        buyfee = buy_fees(notional*(1+slip), days[t])
        leftover = cash - notional*(1+slip) - buyfee
        hold = i; ent = t; exd = t+Hd; entries += 1; return True
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1
            if kind == "flat":
                cash *= (1+r-param)
            else:
                sn_gross = notional*(1+r); sn = sn_gross*(1-slip)
                sf = sell_fees(sn, days[t])
                fees.append((notional,
                             (buyfee+sf+slip*notional+slip*sn_gross)/notional,
                             notional*(1+slip)*0.00025 < 5.0, sn*0.00025 < 5.0,
                             notional/cash if cash > 0 else np.nan, RAW[ent, hold]))
                cash = leftover + sn - sf
            hold = -1; ntr += 1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t)
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k+seed_off, t)); rng.shuffle(cl)
                att += 1; i = cl[0]
                if luS[t, i]:
                    blk += 1
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]; sub += 1
                    else: nosub += 1
                else:
                    try_buy(i, t)
        hold_days += 1 if hold >= 0 else 0
        pend_days += 1 if pend >= 0 else 0
        if hold >= 0:
            v = cash*P[t, hold]/P[ent, hold] if kind == "flat" \
                else leftover + notional*P[t, hold]/P[ent, hold]
        else:
            v = cash
        eq[t-s0] = v if kind == "flat" else v/float(param)
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                    decide=decide, skip=skip, skip_noprice=skip_noprice,
                    entries=entries, hold_days=hold_days, pend_days=pend_days), fees

def run_cell(cands, kind, param, seed_off=0, slip=0.0):
    curves, sts, allfees = [], [], []
    for k in range(30):
        eq, st, fees = run_one(k, cands, kind, param, seed_off=seed_off, slip=slip)
        curves.append(eq); sts.append(st); allfees += fees
    return np.array(curves), sts, allfees

# ---------- stats (1645 verbatim definitions) ----------
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS = wk_groups()
def weekly_from(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def seg_medians(cur):
    segs, yrs = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs

def report(name, curves, mret_, sts):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    eqw = np.cumprod(1+mret_[s0:e0+1]); we = weekly_from(eqw[None, :])[0]
    w = weekly_from(curves)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    segs, yrs = seg_medians(curves)
    out = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
               p90=float(np.percentile(fin, 90)), mn=float(fin.min()), mx=float(fin.max()),
               frac_below1=float((fin < 1).mean()), frac_ge2=float((fin >= 2).mean()),
               mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
               segs=segs, yrs=yrs, eqw_term=float(eqw[-1]),
               eqw_mdd=float((np.concatenate([[1.0], eqw]) /
                              np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min()),
               t_eqw_med=float(np.median(te)), t_eqw_p10=float(np.percentile(te, 10)),
               t_eqw_p90=float(np.percentile(te, 90)), t0_med=float(np.median(t0)),
               nwk=len(GROUPS))
    print(f"{name} med={out['med']:.4f} p10={out['p10']:.4f} p90={out['p90']:.4f} "
          f"min={out['mn']:.4f} max={out['mx']:.4f} frac_below1={out['frac_below1']:.4f} "
          f"frac_ge2={out['frac_ge2']:.4f} mdd_med={out['mdd_med']:.4f} mdd_worst={out['mdd_worst']:.4f} "
          f"trades_med={np.median([x['ntr'] for x in sts]):.0f} "
          f"wk_t_vs0_med={out['t0_med']:.3f} wk_t_vsEQW_med={out['t_eqw_med']:.3f} "
          f"wk_t_vsEQW_p10={out['t_eqw_p10']:.3f} wk_t_vsEQW_p90={out['t_eqw_p90']:.3f} nweeks={out['nwk']}")
    print(f"SEG {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
          + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)))
    print(f"EQW_LOCAL {name} terminal={out['eqw_term']:.4f} mdd={out['eqw_mdd']:.4f}")
    print(f"FUNNEL {name} att_med={np.median([x['att'] for x in sts]):.0f} "
          f"blk_med={np.median([x['blk'] for x in sts]):.0f} sub_med={np.median([x['sub'] for x in sts]):.0f} "
          f"nosub_med={np.median([x['nosub'] for x in sts]):.0f} "
          f"decide_med={np.median([x['decide'] for x in sts]):.0f} "
          f"skip_med={np.median([x['skip'] for x in sts]):.0f} "
          f"skip_range={min(x['skip'] for x in sts)}-{max(x['skip'] for x in sts)} "
          f"skip_noprice_med={np.median([x['skip_noprice'] for x in sts]):.0f} "
          f"skiprate_pooled={sum(x['skip'] for x in sts)/max(sum(x['decide'] for x in sts),1):.4f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} "
          f"trades_med={np.median([x['ntr'] for x in sts]):.0f} "
          f"hold_days_med={np.median([x['hold_days'] for x in sts]):.0f} "
          f"pend_days_med={np.median([x['pend_days'] for x in sts]):.0f}")
    return out

def fee_report(name, fees):
    if not fees:
        print(f"FEE {name} n_pooled=0"); return
    f = np.array(fees, dtype=float)
    print(f"FEE {name} n_pooled={len(f)} notional_med={np.median(f[:,0]):.1f} "
          f"p10={np.percentile(f[:,0],10):.1f} p90={np.percentile(f[:,0],90):.1f} "
          f"eff_med={np.median(f[:,1]):.6f} eff_p10={np.percentile(f[:,1],10):.6f} "
          f"eff_p90={np.percentile(f[:,1],90):.6f} eff_mean={f[:,1].mean():.6f} "
          f"gt05_share={(f[:,1]>0.005).mean():.4f} buybind={f[:,2].mean():.4f} "
          f"sellbind={f[:,3].mean():.4f} invested_frac_med={np.median(f[:,4]):.4f} "
          f"invested_p10={np.percentile(f[:,4],10):.4f} "
          f"entry_px_med={np.median(f[:,5]):.2f} entry_px_p90={np.percentile(f[:,5],90):.2f}")

# ---------- anchors: full universe (1650) ----------
mret_f, above_f, elig_f, mask_f = half_setup(None)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")
cands_f = cold_cands(mask_f, elig_f, above_f)
anchor_ok = True
for cost, must in [(0.0025, 2.9899), (0.005, 2.3442), (0.01, 1.4380)]:
    cur, sts, _ = run_cell(cands_f, "flat", cost)
    o = report(f"ANCHOR_FULL flat{cost}", cur, mret_f, sts)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_flat{cost} med={o['med']:.4f} must={must:.4f} match={ok}")
for prin, must in [(10000.0, 2.9601), (100000.0, 3.3382)]:
    cur, sts, fees = run_cell(cands_f, "real_lot", prin)
    o = report(f"ANCHOR_FULL real_lot_{int(prin)}", cur, mret_f, sts)
    fee_report(f"ANCHOR_FULL real_lot_{int(prin)}", fees)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_real_lot_{int(prin)} med={o['med']:.4f} must={must:.4f} match={ok}")

for prin, must in [(10000.0, 1.9305), (100000.0, 2.2613)]:
    cur, sts, fees = run_cell(cands_f, "real_lot", prin, slip=0.002)
    o = report(f"ANCHOR_FULL slip02_lot_{int(prin)}", cur, mret_f, sts)
    fee_report(f"ANCHOR_FULL slip02_lot_{int(prin)}", fees)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_slip02_lot_{int(prin)} med={o['med']:.4f} must={must:.4f} match={ok} (1655)")

# ---------- halves ----------
results = {}   # (label, principal) -> npass
half_flat05 = {}
for label, hm, must05 in [("ODD", last_digit % 2 == 1, 2.0377),
                          ("EVEN", last_digit % 2 == 0, 1.5890)]:
    mret_h, above_h, elig_h, mask_h = half_setup(hm)
    print(f"FUNNEL_POOL {label} stocks_main={int((main & hm).sum())} "
          f"elig_days_med={np.median(elig_h[s0:e0].sum(1)):.0f} "
          f"elig_days_min={int(elig_h[s0:e0].sum(1).min())} "
          f"mask_days_med={np.median(mask_h[s0:e0].sum(1)):.0f} "
          f"gate_days={int(above_h[s0:e0].sum())}/{e0-s0}")
    cands_s = cold_cands(mask_h, elig_h, above_h)
    cands_r = cold_cands(elig_h, elig_h, above_h)
    for cost in (0.0025, 0.005, 0.01):
        cur, sts, _ = run_cell(cands_s, "flat", cost)
        o = report(f"{label} flat{cost}", cur, mret_h, sts)
        if cost == 0.005:
            half_flat05[label] = o
            ok = abs(o["med"]-must05) < 0.00005; anchor_ok &= ok
            print(f"ANCHOR_CHECK {label}_flat0.005 med={o['med']:.4f} must={must05:.4f} match={ok} (1645)")
    for prin in (10000.0, 100000.0):
        tag = f"{label} slip02_lot_{int(prin)}"
        cur, sts, fees = run_cell(cands_s, "real_lot", prin, slip=0.002)
        strat = report(tag, cur, mret_h, sts); fee_report(tag, fees)
        rcur, rsts, rfees = run_cell(cands_r, "real_lot", prin, slip=0.002)
        rand = report(f"{label} rand_slip02_lot_{int(prin)}", rcur, mret_h, rsts)
        fee_report(f"{label} rand_slip02_lot_{int(prin)}", rfees)
        xcur, xsts, xfees = run_cell(cands_s, "real_lot", prin, seed_off=1000, slip=0.002)
        res = report(f"{label} slip02_lot_{int(prin)}_resample_seeds1000-1029", xcur, mret_h, xsts)
        fee_report(f"{label} slip02_lot_{int(prin)}_resample", xfees)
        incr = strat["med"] - rand["med"]
        lines = [
            ("L1_med>1.44", strat["med"] > 1.44, f"med={strat['med']:.4f}"),
            ("L2_both_segs>1", strat["segs"][0] > 1 and strat["segs"][1] > 1,
             f"2021-23={strat['segs'][0]:.4f} 2024-26={strat['segs'][1]:.4f}"),
            ("L3_p10>1", strat["p10"] > 1, f"p10={strat['p10']:.4f}"),
            ("L4_rand_incr>0.2", incr > 0.2,
             f"incr={incr:.4f} strat_med={strat['med']:.4f} rand_med={rand['med']:.4f} "
             f"ratio={strat['med']/rand['med']:.4f}"),
            ("L5_resample_p10>1", res["p10"] > 1,
             f"resample_p10={res['p10']:.4f} resample_med={res['med']:.4f}"),
        ]
        npass = sum(1 for _, ok, _ in lines if ok)
        for nm, ok, detail in lines:
            print(f"FIVELINE {label} principal={int(prin)} {nm} {'PASS' if ok else 'FAIL'} {detail}")
        print(f"FIVELINE {label} principal={int(prin)} TOTAL {npass}/5 "
              f"ge2_target_med>=2: {'YES' if strat['med'] >= 2 else 'NO'} med={strat['med']:.4f} "
              f"mdd_med={strat['mdd_med']:.4f}")
        results[(label, int(prin))] = npass

print(f"ANCHOR_ALL match={anchor_ok}")
for prin in (10000, 100000):
    both = results[("ODD", prin)] == 5 and results[("EVEN", prin)] == 5
    print(f"VERDICT principal={prin} odd={results[('ODD',prin)]}/5 even={results[('EVEN',prin)]}/5 "
          f"both_halves_5of5={both} "
          + ("PASSING_CANDIDATE_WITH_DOWNGRADE_LABEL_FIXED_SLIP02_ASSUMED_REAL_SLIP_UNVERIFIED" if both
             else "DOWNGRADE_OBSERVATION"))
print("NOTE fixed one-sided slip 0.2% both sides (1655 caliber) included; real slip/impact beyond "
      "fixed s / queue-fill unverified; total-cost eff includes fees+double-sided slip")
print("NOTE gate/EQW/percentiles/random all half-local; split=last-digit parity only, no threshold scan")
print("NOTE L5=fresh seeds 1000-1029 rerun p10; L4 random=same half/principal slip02 elig pool, same gate")
print("DONE")
