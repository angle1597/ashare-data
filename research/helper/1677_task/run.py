"""1677: candidate-day-zero months (10 from 1670) layer decomposition,
description only. Gate/mask/elig caliber verbatim from 1660/1667/1670
(engine copied from 1670 run.py): gate for trading day t is equal-weight
above[t-1] (lvl>20d MA), mask = elig & r20 pct>0.6 & amt_raw pct<=0.2 &
off60 pct<=0.2 (within elig), elig = main-board, real isST excluded,
RAW>=3, hist>=120, no |r|>25% in 61d, amt_raw>0. Candidate day t (1670
cand_days) = gate[t] AND (mask[t-1] & traded[t] & elig[t]) nonempty;
t-1 may be the prior month's last trading day. No rule change, no
threshold sweep, no passing verdict.
Anchors FIRST (stop if mismatch): full flat 0.25/0.5/1% medians
2.9899/2.3442/1.4380; slip0.1% lot 10k/100k medians 2.4260/2.7549;
2026-06/07 gate 0/21,0/23 cand 0, 2026-11 gate 3/21 cand 0/21 (1667/1670);
zero-cand month list and per-month ndays/gate/mask_same/elig_med/
mask_count_med vs 1670 MONTH lines.
Layer pass days per zero month (denominator = trading days in month):
elig_pass=#{t: elig[t] any}; mask_prev_pass=#{t: mask[t-1] any} (signal
aligned; mask_same_pass=#{t: mask[t] any} is the 1670 anchor column);
gate_pass=#{t: above[t-1]}; pre_days=#{t: mask[t-1]&traded[t]&elig[t]
nonempty} (candidate before gate); cand_days=#{t: gate and pre}.
Stock-day counts sum the daily counts. Press-zero layer = a layer whose
pass days are 0 (each alone sufficient for cand=0), or, when every layer
passes on some day, the alignment that never coincides: pre_days=0 with
mask/elig passing => mask x elig/traded alignment; pre_days>0 and
gate_pass>0 but cand=0 => gate x pre-candidate alignment. Multiple
sufficient layers are all listed. Data cache_full5_v2+bs_aligned_v2,
ends 2026-11-30.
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

def run_one(k, cands, kind, param, seed_off=0, Hd=10):
    """K=1 engine: 1645 selection/pend/exit + 1650 accounting.
    kind='flat' param=roundtrip cost; kind='real_lot' param=(principal, slip).
    Curve normalized to start 1. rng(seed_off+k, t) shuffle, take first."""
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold = -1; ent = 0; exd = 0; pend = -1
    entry_dates = []; exit_dates = []
    notional = 0.0; leftover = 0.0; buyfee = 0.0
    eq = np.zeros(e0-s0+1); fees = []
    ntr = att = blk = sub = nosub = decide = skip = skip_noprice = entries = 0
    hold_days = pend_days = 0
    def try_buy(i, t):
        nonlocal decide, skip, skip_noprice, hold, ent, exd
        nonlocal notional, leftover, buyfee, entries
        decide += 1
        if kind == "flat":
            hold = i; ent = t; exd = t+Hd; entries += 1; entry_dates.append(days[t]); return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0):
            skip += 1; skip_noprice += 1; return False
        sh = int(cash // (100*px*(1+slip)))
        while sh > 0 and sh*100*px*(1+slip) + buy_fees(sh*100*px*(1+slip), days[t]) > cash: sh -= 1
        if sh == 0:
            skip += 1; return False
        notional = sh*100*px  # base notional (return engine)
        buyfee = buy_fees(notional*(1+slip), days[t])
        leftover = cash - notional*(1+slip) - buyfee
        hold = i; ent = t; exd = t+Hd; entries += 1; entry_dates.append(days[t]); return True
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1
            if kind == "flat":
                cash *= (1+r-param)
            else:
                sn_gross = notional*(1+r); sn = sn_gross*(1-slip); sf = sell_fees(sn, days[t])
                fees.append((notional, (buyfee+sf+slip*notional+slip*sn_gross)/notional,
                             notional*(1+slip)*0.00025 < 5.0, sn*0.00025 < 5.0,
                             notional/cash if cash > 0 else np.nan, RAW[ent, hold]))
                cash = leftover + sn - sf
            hold = -1; ntr += 1; exit_dates.append(days[t])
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
        eq[t-s0] = v if kind == "flat" else v/float(param[0])
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                    decide=decide, skip=skip, skip_noprice=skip_noprice,
                    entries=entries, hold_days=hold_days, pend_days=pend_days,
                    entry_dates=entry_dates, exit_dates=exit_dates), fees

def run_cell(cands, kind, param, seed_off=0):
    curves, sts, allfees = [], [], []
    for k in range(30):
        eq, st, fees = run_one(k, cands, kind, param, seed_off=seed_off)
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


# ---------- anchors (1667 caliber, must reproduce first) ----------
mret_f, above_f, elig_f, mask_f = half_setup(None)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")
cands_f = cold_cands(mask_f, elig_f, above_f)
cands_r = cold_cands(elig_f, elig_f, above_f)
anchor_ok = True
for cost, must in [(0.0025, 2.9899), (0.005, 2.3442), (0.01, 1.4380)]:
    cur, sts, _ = run_cell(cands_f, "flat", cost)
    o = report(f"ANCHOR_FULL flat{cost}", cur, mret_f, sts)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_flat{cost} med={o['med']:.4f} must={must:.4f} match={ok}")
for prin, must in [(10000.0, 2.4260), (100000.0, 2.7549)]:
    tag = f"slip01_lot_{int(prin)}"
    cur, sts, fees = run_cell(cands_f, "real_lot", (prin, 0.001))
    o = report(tag, cur, mret_f, sts); fee_report(tag, fees)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_{tag} med={o['med']:.4f} must={must:.4f} match={ok}")
    rcur, rsts, rfees = run_cell(cands_r, "real_lot", (prin, 0.001))
    rand = report(f"rand_slip01_lot_{int(prin)}", rcur, mret_f, rsts)
    fee_report(f"rand_slip01_lot_{int(prin)}", rfees)
    print(f"RAND_INCR principal={int(prin)} incr={o['med']-rand['med']:.4f} "
          f"ratio={o['med']/rand['med']:.4f} strat_med={o['med']:.4f} rand_med={rand['med']:.4f}")
# 1667 zero-trade month anchor: 2026-06/07 gate all off, 2026-11 cand 0
for mo, g_must, c_must in [("2026-06", 0, 0), ("2026-07", 0, 0), ("2026-11", 3, 0)]:
    idx = [i for i, x in enumerate(dts) if x[:7] == mo]
    g = int(sum(1 for i in idx if above_f[s0+i-1]))
    c = int(sum(1 for i in idx if cands_f[s0+i] is not None))
    ok = (g == g_must and c == c_must); anchor_ok &= ok
    print(f"ANCHOR_CHECK zero_month {mo} gate_open={g}/{len(idx)} must_gate={g_must} "
          f"cand_days={c}/{len(idx)} must_cand={c_must} match={ok}")
print(f"ANCHOR_ALL match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; monthly NOT read"); raise SystemExit(1)

# ---------- 1677: ten zero-cand months, mask/gate/elig layers ----------
print("LAYER_DEF elig_pass=#{t in month: elig[t] any}; mask_prev_pass=#{t: mask[t-1] any} "
      "(signal-aligned, t-1 may be prior month last day); mask_same_pass=#{t: mask[t] any} "
      "(1670 anchor); gate_pass=#{t: above[t-1]}; pre_days=#{t: mask[t-1]&traded[t]&elig[t] "
      "nonempty}; cand_days=#{t: gate and pre}; stockdays=sum of daily counts; "
      "press=sufficient zero layer(s), alignment listed when layers pass separately but never coincide")
months = sorted({x[:7] for x in dts})
def month_stats(mo):
    tt = [s0+i for i, x in enumerate(dts) if x[:7] == mo]
    elig_c = elig_f[tt].sum(1); elig_prev_c = elig_f[[t-1 for t in tt]].sum(1)
    mask_prev_c = mask_f[[t-1 for t in tt]].sum(1); mask_same_c = mask_f[tt].sum(1)
    gate = np.array([bool(above_f[t-1]) for t in tt])
    pre_c = np.array([int((mask_f[t-1] & traded[t] & elig_f[t]).sum()) for t in tt])
    cand_c = np.where(gate, pre_c, 0)
    hist_c = np.array([int((traded[t] & (nhist[t] >= 120) & main).sum()) for t in tt])
    r = dict(mo=mo, nd=len(tt),
             elig_pass=int((elig_c > 0).sum()), elig_med=float(np.median(elig_c)),
             elig_min=int(elig_c.min()), elig_max=int(elig_c.max()),
             elig_stockdays=int(elig_c.sum()),
             elig_prev_pass=int((elig_prev_c > 0).sum()),
             elig_prev_med=float(np.median(elig_prev_c)),
             mask_prev_pass=int((mask_prev_c > 0).sum()),
             mask_prev_med=float(np.median(mask_prev_c)),
             mask_prev_stockdays=int(mask_prev_c.sum()),
             mask_same_pass=int((mask_same_c > 0).sum()),
             mask_same_med=float(np.median(mask_same_c)),
             gate_pass=int(gate.sum()),
             gate_maskprev_days=int((gate & (mask_prev_c > 0)).sum()),
             pre_days=int((pre_c > 0).sum()), pre_stockdays=int(pre_c.sum()),
             cand_days=int((cand_c > 0).sum()), cand_stockdays=int(cand_c.sum()),
             hist120_main_med=float(np.median(hist_c)))
    press = []
    if r["elig_pass"] == 0: press.append("elig")
    if r["mask_prev_pass"] == 0: press.append("mask")
    if r["gate_pass"] == 0: press.append("gate")
    if r["pre_days"] == 0 and r["mask_prev_pass"] > 0 and r["elig_pass"] > 0:
        press.append("mask_x_elig_traded_alignment")
    if r["cand_days"] == 0 and r["pre_days"] > 0 and r["gate_pass"] > 0:
        press.append("gate_x_precand_alignment")
    r["press"] = press
    return r
all_rows = [month_stats(mo) for mo in months]
zero = [r for r in all_rows if r["cand_days"] == 0]
expected_zero = ["2021-01", "2021-02", "2021-10", "2024-02", "2024-06",
                 "2024-07", "2026-06", "2026-07", "2026-10", "2026-11"]
# 1670 MONTH anchors: ndays, gate_open, mask_nonempty(mask[t]), elig_med, mask_count_med(mask[t])
anchor1670 = {"2021-01": (20, 4, 0, 0, 0), "2021-02": (15, 6, 0, 0, 0),
              "2021-10": (16, 0, 16, 2763, 5), "2024-02": (15, 5, 0, 2798, 0),
              "2024-06": (19, 0, 19, 2732, 3), "2024-07": (23, 0, 23, 2718, 11),
              "2026-06": (21, 0, 17, 2869, 2), "2026-07": (23, 0, 16, 2856, 1),
              "2026-10": (17, 0, 10, 2882, 1), "2026-11": (21, 3, 4, 2849, 0)}
ok = [r["mo"] for r in zero] == expected_zero
print(f"ZERO_CAND n={len(zero)} months={','.join(r['mo'] for r in zero)} "
      f"must={','.join(expected_zero)} match={ok}")
for r in zero:
    got = (r["nd"], r["gate_pass"], r["mask_same_pass"], int(r["elig_med"]), int(r["mask_same_med"]))
    mok = got == anchor1670[r["mo"]]; ok &= mok
    print(f"ANCHOR1670 {r['mo']} ndays/gate/mask_same/elig_med/mask_med={got} "
          f"must={anchor1670[r['mo']]} match={mok}")
print(f"ANCHOR1677_ALL match={ok}")
if not ok:
    print("STOP 1670 zero-month anchor mismatch; layers NOT read"); raise SystemExit(1)
for r in zero:
    print(f"MONTH1677 {r['mo']} ndays={r['nd']} elig_pass={r['elig_pass']} "
          f"elig_med={r['elig_med']:.0f} elig_min={r['elig_min']} elig_max={r['elig_max']} "
          f"elig_stockdays={r['elig_stockdays']} elig_prev_pass={r['elig_prev_pass']} "
          f"elig_prev_med={r['elig_prev_med']:.0f} hist120_main_med={r['hist120_main_med']:.0f} "
          f"mask_prev_pass={r['mask_prev_pass']} mask_prev_med={r['mask_prev_med']:.0f} "
          f"mask_prev_stockdays={r['mask_prev_stockdays']} mask_same_pass={r['mask_same_pass']} "
          f"gate_pass={r['gate_pass']} gate_maskprev_days={r['gate_maskprev_days']} "
          f"pre_days={r['pre_days']} pre_stockdays={r['pre_stockdays']} "
          f"cand_days={r['cand_days']} cand_stockdays={r['cand_stockdays']} "
          f"press={'+'.join(r['press'])}")
from collections import Counter
cnt = Counter(p for r in zero for p in r["press"])
for layer in ["elig", "mask", "gate", "mask_x_elig_traded_alignment", "gate_x_precand_alignment"]:
    ms = [r["mo"] for r in zero if layer in r["press"]]
    print(f"PRESS_COUNT {layer} n={cnt.get(layer, 0)} months={','.join(ms) if ms else '-'}")
combo = Counter("+".join(r["press"]) for r in zero)
for k in sorted(combo):
    ms = [r["mo"] for r in zero if "+".join(r["press"]) == k]
    print(f"PRESS_COMBO {k} n={combo[k]} months={','.join(ms)}")
print(f"TOTAL1677 zero_months={len(zero)} ndays={sum(r['nd'] for r in zero)} "
      f"elig_pass_days={sum(r['elig_pass'] for r in zero)} "
      f"mask_prev_pass_days={sum(r['mask_prev_pass'] for r in zero)} "
      f"gate_pass_days={sum(r['gate_pass'] for r in zero)} "
      f"pre_days={sum(r['pre_days'] for r in zero)} pre_stockdays={sum(r['pre_stockdays'] for r in zero)} "
      f"cand_days={sum(r['cand_days'] for r in zero)} cand_stockdays={sum(r['cand_stockdays'] for r in zero)}")
print("NOTE description only: no rule change, no threshold sweep, no passing verdict; "
      "2026-12 not in data; cand on 2026-11-30 undefined counted no-cand (1667/1670 caliber)")
print("DONE")
