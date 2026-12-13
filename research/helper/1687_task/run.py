"""1687: subsequent performance after pre-only days (1683 blocked 479d).
Next-day (t+1/t) and five-day (t+5/t) equal-weight and pre-candidate
returns after pre-only days; overlap/gate-only/neither as reference.
Description only: no rule, no threshold sweep, no passing verdict.
1683 overlap section retained verbatim as anchor reproduction.
Engine/caliber verbatim from 1670/1677 (copied from 1677 run.py):
gate for trading day t is equal-weight above[t-1] (lvl>20d MA),
mask = elig & r20 pct>0.6 & amt_raw pct<=0.2 & off60 pct<=0.2 (within
elig), elig = main-board, real isST excluded, RAW>=3, hist>=120,
no |r|>25% in 61d, amt_raw>0. pre day t = (mask[t-1] & traded[t] &
elig[t]) nonempty (candidate before gate); overlap/cand day t =
gate[t] AND pre[t] (1670 cand_days; t-1 may be prior month/year last
trading day; last day 2026-11-30 counted in ndays, cand undefined =
no-cand, 1667/1670 caliber). Description only: no rule change, no
threshold sweep, no passing verdict.
Anchors FIRST (stop if mismatch): full flat 0.25/0.5/1% medians
2.9899/2.3442/1.4380; slip0.1% lot 10k/100k medians 2.4260/2.7549;
2026-06/07 gate 0 cand 0, 2026-11 gate 3 cand 0; then yearly
ndays/gate/cand vs 1670 YEAR lines, zero-cand month list vs 1677,
zero-month pre/cand totals 107/0 vs 1677 TOTAL1677.
Yearly overlap table: ndays, gate_pass, pre_days, overlap_days,
pre_only, gate_only, neither, overlap/pre (headline), overlap/gate,
jaccard=overlap/(pre+gate-overlap), pre/gate/cand shares of ndays,
pre/cand stock-days and their ratio, mechanical independence
benchmark expected_overlap=pre*gate/ndays and actual/expected
(description only, no test), zero-cand months split by press type.
Data cache_full5_v2+bs_aligned_v2, ends 2026-11-30.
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

# ---------- 1683: pre-candidate x gate overlap by year, full period ----------
print("OVERLAP_DEF pre_day=#{t: mask[t-1]&traded[t]&elig[t] nonempty} (candidate before gate); "
      "gate_day=#{t: above[t-1]}; overlap_day=cand_day=#{t: gate and pre}; "
      "headline overlap_rate=overlap/pre; also overlap/gate, jaccard=overlap/(pre+gate-overlap); "
      "stockdays=sum of daily pre counts, cand_stockdays=sum over overlap days only; "
      "expected_overlap=pre*gate/ndays (mechanical independence benchmark, description only); "
      "t-1 may be prior month/year last day; 2026-11-30 in ndays, cand undefined=no-cand")
def period_stats(tt):
    gate = np.array([bool(above_f[t-1]) for t in tt])
    pre_c = np.array([int((mask_f[t-1] & traded[t] & elig_f[t]).sum()) for t in tt])
    pre = pre_c > 0
    cand_c = np.where(gate, pre_c, 0)
    nd = len(tt); g = int(gate.sum()); pr = int(pre.sum()); ov = int((gate & pre).sum())
    return dict(nd=nd, gate=g, pre=pr, overlap=ov,
                pre_only=int((pre & ~gate).sum()), gate_only=int((gate & ~pre).sum()),
                neither=int((~gate & ~pre).sum()),
                pre_stockdays=int(pre_c.sum()), cand_stockdays=int(cand_c.sum()),
                overlap_rate=(ov/pr if pr else float("nan")),
                overlap_gate=(ov/g if g else float("nan")),
                jaccard=(ov/(pr+g-ov) if pr+g-ov else float("nan")),
                expected=(pr*g/nd if nd else float("nan")))
months = sorted({x[:7] for x in dts})
mrows = []
for mo in months:
    tt = [s0+i for i, x in enumerate(dts) if x[:7] == mo]
    r = period_stats(tt); r["mo"] = mo
    # cand via engine cands (excludes e0) must equal overlap (e0 no-cand)
    r["cand_engine"] = int(sum(1 for t in tt if cands_f[t] is not None))
    mrows.append(r)
zero = [r for r in mrows if r["overlap"] == 0]
expected_zero = ["2021-01", "2021-02", "2021-10", "2024-02", "2024-06",
                 "2024-07", "2026-06", "2026-07", "2026-10", "2026-11"]
ok = [r["mo"] for r in zero] == expected_zero
print(f"ZERO_CAND n={len(zero)} months={','.join(r['mo'] for r in zero)} "
      f"must={','.join(expected_zero)} match={ok}")
zpre = sum(r["pre"] for r in zero); zov = sum(r["overlap"] for r in zero)
zsd = sum(r["pre_stockdays"] for r in zero)
ok2 = (zpre == 107 and zov == 0 and zsd == 599)
ok &= ok2
print(f"ANCHOR1677 zero_months pre_days={zpre} must=107 overlap={zov} must=0 "
      f"pre_stockdays={zsd} must=599 match={ok2}")
eng_ok = all(r["cand_engine"] == r["overlap"] for r in mrows)
ok &= eng_ok
print(f"ANCHOR_ENGINE cand_engine_eq_overlap_all_months={eng_ok}")
# 1670 YEAR anchors: ndays, gate_open, cand_days
anchor1670y = {2021: (243, 168, 122), 2022: (242, 140, 131), 2023: (242, 113, 109),
               2024: (242, 119, 105), 2025: (243, 178, 175), 2026: (219, 99, 94)}
yrows = []
for y in range(2021, 2027):
    tt = [s0+i for i, x in enumerate(dts) if int(x[:4]) == y]
    r = period_stats(tt); r["year"] = y
    r["months"] = len({dts[t-s0][:7] for t in tt})
    got = (r["nd"], r["gate"], r["overlap"]); mok = got == anchor1670y[y]; ok &= mok
    print(f"ANCHOR1670_YEAR {y} ndays/gate/cand={got} must={anchor1670y[y]} match={mok}")
    yrows.append(r)
print(f"ANCHOR1683_ALL match={ok}")
if not ok:
    print("STOP anchor mismatch; yearly overlap NOT read"); raise SystemExit(1)

# ---------- 1687: subsequent performance after pre-only days ----------
# Anchor re-check specific to 1683 headline numbers before reading returns.
tt_all = list(range(s0, e0+1)); tot = period_stats(tt_all)
must1683 = dict(nd=1431, gate=817, pre=1215, overlap=736, pre_only=479,
                gate_only=81, neither=135, pre_stockdays=8277, cand_stockdays=5766)
got1683 = {k: tot[k] for k in must1683}
ok1683 = (got1683 == must1683 and abs(tot["overlap_rate"]-0.6058) < 0.00005
          and [r["pre_only"] for r in yrows] == [42, 82, 111, 103, 58, 83])
print(f"ANCHOR1683_HEADLINE got={got1683} must={must1683} "
      f"overlap_rate={tot['overlap_rate']:.4f} must=0.6058 "
      f"pre_only_by_year={[r['pre_only'] for r in yrows]} must=[42,82,111,103,58,83] match={ok1683}")
if not ok1683:
    print("STOP 1683 headline anchor mismatch; subsequent returns NOT read"); raise SystemExit(1)

print("DEF1687 pre_only_day t: pre candidates nonempty (mask[t-1]&traded[t]&elig[t]) "
      "AND gate off (not above[t-1]); overlap_day t: pre nonempty AND gate on (reference only); "
      "gate_only/neither reference only. Entry reference = t close (engine caliber, T+1-executable: "
      "signal t-1, buy t close); next_day return = t+1 close/t close-1; five_day = t+5 close/t close-1 "
      "(sell t+5 close). Days with t+h>e0 (2026-11-30) dropped per horizon, count printed. "
      "EQW = mret_f (main-board equal weight, bad |r|>25% zeroed); candidate return per stock = "
      "P[t+h]/P[t]-1 with P=cumprod(1+Rc) (engine caliber, suspension forward-filled close => 0 while "
      "suspended). Candidate day-mean = equal weight of that day's pre candidates; pooled = all "
      "candidate stock-days. Gross returns, no fees/slippage (description, not a trade). "
      "Sealed limit-up at t close (luS) candidates cannot be bought at t close: counted, and "
      "ex-lu day-mean also printed. Overlapping horizons/consecutive days are NOT independent.")

# classify every window day
gate_arr = np.array([bool(above_f[t-1]) for t in tt_all])
pre_idx = [np.where(mask_f[t-1] & traded[t] & elig_f[t])[0] for t in tt_all]
pre_arr = np.array([len(x) > 0 for x in pre_idx])
groups = {
    "pre_only": pre_arr & ~gate_arr,
    "overlap": pre_arr & gate_arr,
    "gate_only": ~pre_arr & gate_arr,
    "neither": ~pre_arr & ~gate_arr,
}
print("FUNNEL1687 " + " ".join(f"{k}={int(v.sum())}" for k, v in groups.items())
      + f" pre_stockdays_pre_only={int(sum(len(pre_idx[i]) for i in range(len(tt_all)) if groups['pre_only'][i]))}"
      + f" pre_stockdays_overlap={int(sum(len(pre_idx[i]) for i in range(len(tt_all)) if groups['overlap'][i]))}")

def summ(a):
    a = np.asarray(a, dtype=float); a = a[np.isfinite(a)]
    if len(a) == 0: return "n=0"
    return (f"n={len(a)} mean={a.mean():.4f} med={np.median(a):.4f} "
            f"p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f} "
            f"frac_pos={(a>0).mean():.4f}")

def horizon_stats(sel, h, label):
    """sel: bool over tt_all. Returns dict of arrays for reuse (year split)."""
    eqw, cand_day, cand_day_exlu, excess, pooled, pooled_exlu = [], [], [], [], [], []
    n_drop = n_lu = n_cand = n_days_exlu_empty = 0
    years = []
    for i, t in enumerate(tt_all):
        if not sel[i]: continue
        if t + h > e0:
            n_drop += 1; continue
        e = float(np.prod(1 + mret_f[t+1:t+h+1]) - 1)
        eqw.append(e); years.append(int(days[t][:4]))
        idx = pre_idx[i]
        if len(idx):
            r = P[t+h, idx]/P[t, idx] - 1
            cand_day.append(float(r.mean())); excess.append(float(r.mean()) - e)
            pooled.extend(r.tolist()); n_cand += len(idx)
            lu = luS[t, idx]; n_lu += int(lu.sum())
            if (~lu).any():
                cand_day_exlu.append(float(r[~lu].mean())); pooled_exlu.extend(r[~lu].tolist())
            else:
                n_days_exlu_empty += 1
    print(f"H{h} {label} dropped_end={n_drop}")
    print(f"H{h} {label} EQW {summ(eqw)}")
    if cand_day:
        print(f"H{h} {label} CAND_DAYMEAN {summ(cand_day)} cand_per_day_mean={n_cand/len(cand_day):.2f}")
        print(f"H{h} {label} CAND_POOLED {summ(pooled)}")
        print(f"H{h} {label} EXCESS_daymean_minus_EQW {summ(excess)}")
        print(f"H{h} {label} LU_AT_ENTRY lu_stockdays={n_lu}/{n_cand} share={n_lu/max(n_cand,1):.4f} "
              f"days_all_lu={n_days_exlu_empty}")
        print(f"H{h} {label} CAND_DAYMEAN_EXLU {summ(cand_day_exlu)}")
        print(f"H{h} {label} CAND_POOLED_EXLU {summ(pooled_exlu)}")
    return dict(eqw=np.array(eqw), cand_day=np.array(cand_day),
                excess=np.array(excess), years=np.array(years))

res = {}
for h in (1, 5):
    for gname in ("pre_only", "overlap", "gate_only", "neither"):
        res[(h, gname)] = horizon_stats(groups[gname], h, gname)

# pre-only by year (description; small yearly n, overlapping windows)
for h in (1, 5):
    r = res[(h, "pre_only")]
    for y in range(2021, 2027):
        m = r["years"] == y
        print(f"H{h} pre_only YEAR {y} EQW {summ(r['eqw'][m])} "
              f"CAND_DAYMEAN {summ(r['cand_day'][m])} EXCESS {summ(r['excess'][m])}")

# run/cluster structure of pre-only days + first-day-of-run subset (non-independence gauge)
sel = groups["pre_only"]
runs = []; cur = 0
for v in sel:
    cur = cur + 1 if v else 0
    if v and (cur == 1): runs.append(1)
    elif v: runs[-1] += 1
first_of_run = np.zeros_like(sel)
for i, v in enumerate(sel):
    if v and (i == 0 or not sel[i-1]): first_of_run[i] = True
print(f"RUNS pre_only n_runs={len(runs)} run_len_mean={np.mean(runs):.2f} "
      f"run_len_med={np.median(runs):.0f} run_len_max={max(runs)} "
      f"days_in_runs_ge5={int(sum(x for x in runs if x >= 5))}/{int(sel.sum())}")
for h in (1, 5):
    horizon_stats(first_of_run, h, "pre_only_first_of_run")


# audit: worst/best pre-only H5 candidate day-means + count-vs-return weighting gauge
rows1687 = []
for i, t in enumerate(tt_all):
    if groups["pre_only"][i] and t + 5 <= e0:
        idx = pre_idx[i]; r = P[t+5, idx]/P[t, idx] - 1
        rows1687.append((days[t], len(idx), float(r.mean()), float(np.median(r))))
rows1687.sort(key=lambda x: x[2])
print("H5 pre_only WORST5_DAYMEAN " + " ".join(f"{d}:n={n},mean={m:.4f},med={md:.4f}" for d, n, m, md in rows1687[:5]))
print("H5 pre_only BEST5_DAYMEAN " + " ".join(f"{d}:n={n},mean={m:.4f},med={md:.4f}" for d, n, m, md in rows1687[-5:]))
cnt = np.array([x[1] for x in rows1687], float); dm = np.array([x[2] for x in rows1687])
print(f"H5 pre_only COUNT_VS_DAYMEAN corr={np.corrcoef(cnt, dm)[0,1]:.4f} "
      f"daymean_unweighted={dm.mean():.4f} pooled_count_weighted={float((cnt*dm).sum()/cnt.sum()):.4f} "
      f"(pooled mean must equal count-weighted day-mean; gap vs unweighted = weighting, not error)")

print("NOTE description only: no rule, no threshold sweep, no passing verdict; gross returns "
      "before fees/slippage; 5-day windows of consecutive pre-only days overlap and are not "
      "independent samples; candidate pooled stock-days share day shocks; 2026 Jan-Nov only")
print("DONE")
