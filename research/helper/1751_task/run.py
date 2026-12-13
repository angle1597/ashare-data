"""1711 (extends 1706 verbatim): run-length/gap distribution of the 1701 236 stocks (29 large days).
1701: candidate composition of the 2024 pre-only large days.
1696: n>=11 large days = 45 days/1003 stock-days, of which 2024 = 29 days/
801 stock-days (share_of_big_pool 0.7986). This item only describes those
29 days' candidate stocks: repetition (unique stocks, appearance-frequency
distribution, top-repeat concentration), pairwise/adjacent-day overlap,
cumulative-new-stock path, by-month split, and code-prefix counts.
Industry: NOT verified -- neither panel file carries an industry field
(cache_full5_v2 keys OCHLV/days/syms; bs_aligned_v2 keys isST/amt/close_bs/
days/syms), so no industry claim is made; code prefix is not industry.
Description only: no rule, no threshold sweep (n>=11 inherited fixed from
1691/1696), no passing verdict. Engine/anchors verbatim from 1696 run.py;
1696 2024 date/n anchor re-checked before composition is read.
Data ends 2026-11-30.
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

# ---------- 1691: day-mean vs pooled sign-flip decomposition (pre-only) ----------
# Identity: pooled = sum_i n_i*dm_i / sum_i n_i ; daymean = mean_i dm_i ;
# gap = pooled-daymean = sum_i (n_i/Nstock - 1/ndays)*dm_i = Cov_pop(n,dm)/mean(n).
# Fixed descriptive count bins only (1,2,3-5,6-10,11-20,21+): not a rule,
# not a threshold sweep. Gross returns, 1687 caliber verbatim.
print("DEF1691 pre_only only (overlap headline as reference scale); dm_i=day-mean of "
      "pre candidates t->t+h close (h=1,5, 1687 caliber); daymean=mean_i dm_i (each day "
      "weight 1/ndays); pooled=sum n_i*dm_i/sum n_i (each stock-day equal, day weight "
      "n_i/Nstock); gap=pooled-daymean=sum_i (n_i/Nstock-1/ndays)*dm_i; per-day "
      "gap_contrib_i=(n_i/Nstock-1/ndays)*dm_i. Bins fixed descriptive 1/2/3-5/6-10/"
      "11-20/21+. Leave-top-k-out is accounting sensitivity, not a rule. Gross, no fees.")

def rows_for(sel, h):
    rows = []
    for i, t in enumerate(tt_all):
        if not sel[i] or t + h > e0:
            continue
        idx = pre_idx[i]
        r = P[t+h, idx]/P[t, idx] - 1
        rows.append(dict(date=days[t], year=int(days[t][:4]), n=len(idx),
                         dm=float(r.mean()), med=float(np.median(r))))
    return rows

def headline(rows, h, label):
    n = np.array([x["n"] for x in rows], float)
    dm = np.array([x["dm"] for x in rows], float)
    nd, ns = len(rows), n.sum()
    daymean, pooled = dm.mean(), float((n*dm).sum()/ns)
    gap = pooled - daymean
    cov_pop = float(((n-n.mean())*(dm-dm.mean())).mean())
    w_pool = n/ns; w_day = np.full(nd, 1.0/nd)
    gap_contrib = (w_pool-w_day)*dm
    print(f"H{h} {label} HEADLINE ndays={nd} stockdays={int(ns)} mean_n={n.mean():.4f} "
          f"med_n={np.median(n):.1f} p90_n={np.percentile(n,90):.1f} p95_n={np.percentile(n,95):.1f} "
          f"max_n={int(n.max())} sd_n={n.std():.4f} daymean={daymean:.6f} pooled={pooled:.6f} "
          f"gap={gap:.6f} sign_flip={bool(daymean>0>pooled)} corr_n_dm={np.corrcoef(n,dm)[0,1]:.4f} "
          f"cov_pop_over_mean_n={cov_pop/n.mean():.6f} identity_err={abs(cov_pop/n.mean()-gap):.2e} "
          f"sum_gap_contrib={gap_contrib.sum():.6f} eff_days_pooled={1.0/(w_pool**2).sum():.2f} "
          f"eff_days_daymean={nd:.2f}")
    return n, dm, daymean, pooled, gap, gap_contrib

# 1687 anchor values (rounded 4dp in 1687 output) must reproduce first
must1687 = {1: (478, 2509, 0.0014, -0.0009), 5: (477, 2507, 0.0047, -0.0032)}
data = {}
for h in (1, 5):
    rows = rows_for(groups["pre_only"], h)
    n, dm, daymean, pooled, gap, gc = headline(rows, h, "pre_only")
    must = must1687[h]
    ok = (len(rows) == must[0] and int(n.sum()) == must[1]
          and round(daymean, 4) == must[2] and round(pooled, 4) == must[3])
    print(f"ANCHOR1687_H{h} ndays={len(rows)} must={must[0]} stockdays={int(n.sum())} "
          f"must={must[1]} daymean4={daymean:.4f} must={must[2]:.4f} "
          f"pooled4={pooled:.4f} must={must[3]:.4f} match={ok}")
    if not ok:
        print("STOP 1687 headline mismatch; decomposition NOT read"); raise SystemExit(1)
    data[h] = (rows, n, dm, daymean, pooled, gap, gc)
    headline(rows_for(groups["overlap"], h), h, "overlap_ref")

BINS = [(1, 1, "n=1"), (2, 2, "n=2"), (3, 5, "n=3-5"), (6, 10, "n=6-10"),
        (11, 20, "n=11-20"), (21, 10**9, "n=21+")]
for h in (1, 5):
    rows, n, dm, daymean, pooled, gap, gc = data[h]
    nd, ns = len(rows), n.sum()
    print(f"H{h} pre_only COUNT_DIST " + " ".join(
        f"{lab}:days={int(((n>=lo)&(n<=hi)).sum())}" for lo, hi, lab in BINS))
    tot_gap_bin = 0.0
    for lo, hi, lab in BINS:
        m = (n >= lo) & (n <= hi)
        if not m.any():
            print(f"H{h} BIN {lab} days=0"); continue
        day_share = m.sum()/nd; pool_w = n[m].sum()/ns
        b_daymean = dm[m].mean(); b_pooled = float((n[m]*dm[m]).sum()/n[m].sum())
        c_day = day_share*b_daymean; c_pool = pool_w*b_pooled
        c_gap = c_pool - c_day
        between = (pool_w-day_share)*b_daymean
        within = pool_w*(b_pooled-b_daymean)
        tot_gap_bin += c_gap
        print(f"H{h} BIN {lab} days={int(m.sum())} day_share={day_share:.4f} "
              f"stockdays={int(n[m].sum())} pool_weight={pool_w:.4f} "
              f"excess_weight={pool_w-day_share:+.4f} bin_daymean={b_daymean:.6f} "
              f"bin_pooled={b_pooled:.6f} contrib_daymean={c_day:.6f} "
              f"contrib_pooled={c_pool:.6f} contrib_gap={c_gap:.6f} "
              f"gap_between_bin_weight={between:.6f} gap_within_bin_weight={within:.6f} "
              f"share_of_gap={c_gap/gap:.4f}")
    print(f"H{h} BIN_SUM contrib_gap={tot_gap_bin:.6f} gap={gap:.6f} "
          f"err={abs(tot_gap_bin-gap):.2e}")
    for lab, m in [("n<=5", n<=5), ("n=6-10", (n>=6)&(n<=10)), ("n>=11", n>=11)]:
        print(f"H{h} GROUP {lab} days={int(m.sum())} day_share={m.sum()/nd:.4f} "
              f"stockdays={int(n[m].sum())} pool_weight={n[m].sum()/ns:.4f} "
              f"bin_daymean={dm[m].mean():.6f} "
              f"bin_pooled={float((n[m]*dm[m]).sum()/n[m].sum()):.6f} "
              f"contrib_gap={gc[m].sum():.6f} share_of_gap={gc[m].sum()/gap:.4f}")
    # concentration: largest-n days (ties broken by date order in stable sort)
    order = np.argsort(-n, kind="stable")
    for k in (1, 5, 10, 20, 48):
        selk = order[:k]
        print(f"H{h} TOPK_LARGEST_N k={k} day_share={k/nd:.4f} "
              f"stockday_share={n[selk].sum()/ns:.4f} n_range={int(n[selk].min())}-{int(n[selk].max())} "
              f"their_daymean={dm[selk].mean():.6f} their_pooled={float((n[selk]*dm[selk]).sum()/n[selk].sum()):.6f} "
              f"their_gap_contrib={gc[selk].sum():.6f} share_of_gap={gc[selk].sum()/gap:.4f}")
        keep = np.ones(nd, bool); keep[selk] = False
        print(f"H{h} LEAVE_TOP{k}_OUT ndays={int(keep.sum())} stockdays={int(n[keep].sum())} "
              f"daymean={dm[keep].mean():.6f} pooled={float((n[keep]*dm[keep]).sum()/n[keep].sum()):.6f} "
              f"gap={float((n[keep]*dm[keep]).sum()/n[keep].sum()-dm[keep].mean()):.6f}")
    # largest-n day list + most negative/positive gap contributors
    print(f"H{h} LARGEST10 " + " ".join(
        f"{rows[i]['date']}:n={int(n[i])},dm={dm[i]:.4f},gapc={gc[i]:.6f}"
        for i in order[:10]))
    neg = np.argsort(gc)[:10]; pos = np.argsort(gc)[-5:][::-1]
    print(f"H{h} GAP_CONTRIB_NEG10 " + " ".join(
        f"{rows[i]['date']}:n={int(n[i])},dm={dm[i]:.4f},gapc={gc[i]:.6f}" for i in neg)
        + f" sum10={gc[neg].sum():.6f} share_of_gap={gc[neg].sum()/gap:.4f}")
    print(f"H{h} GAP_CONTRIB_POS5 " + " ".join(
        f"{rows[i]['date']}:n={int(n[i])},dm={dm[i]:.4f},gapc={gc[i]:.6f}" for i in pos)
        + f" sum5={gc[pos].sum():.6f}")
    # by year
    for y in range(2021, 2027):
        m = np.array([x["year"] == y for x in rows])
        if not m.any():
            continue
        yd, yp = dm[m].mean(), float((n[m]*dm[m]).sum()/n[m].sum())
        corr = np.corrcoef(n[m], dm[m])[0, 1] if m.sum() > 2 and n[m].std() > 0 else float("nan")
        print(f"H{h} YEAR {y} ndays={int(m.sum())} stockdays={int(n[m].sum())} "
              f"mean_n={n[m].mean():.4f} max_n={int(n[m].max())} daymean={yd:.6f} "
              f"pooled={yp:.6f} gap={yp-yd:.6f} corr_n_dm={corr:.4f} "
              f"gap_contrib_in_total={gc[m].sum():.6f} share_of_gap={gc[m].sum()/gap:.4f}")


# ---------- 1696: n>=11 large days by year (fixed group from 1691) ----------
print("DEF1696 big day = pre-only day with candidate count n>=11 (1691 fixed "
      "group, not a new threshold); per year: big_days, share of that year's "
      "pre-only days, share of all big days, big stockdays, pool_weight_total="
      "big_stockdays_year/all pre-only stockdays, pool_weight_within_year="
      "big_stockdays_year/that year's pre-only stockdays, share_of_big_pool="
      "big_stockdays_year/all big stockdays, contrib_gap=sum gap_contrib over "
      "that year's big days, share_of_gap=contrib_gap/total gap, "
      "share_of_big_contrib=contrib_gap/big-group contrib_gap. H1/H5 1687 "
      "caliber, gross, description only.")
must1691_group = {1: (45, 1003, 0.3998, 0.7324), 5: (45, 1003, 0.4001, 0.9839)}
for h in (1, 5):
    rows, n, dm, daymean, pooled, gap, gc = data[h]
    nd, ns = len(rows), n.sum()
    big = n >= 11
    big_days, big_stock = int(big.sum()), int(n[big].sum())
    big_pool, big_contrib = big_stock/ns, float(gc[big].sum())
    must = must1691_group[h]
    ok = (big_days == must[0] and big_stock == must[1]
          and round(big_pool, 4) == must[2] and round(big_contrib/gap, 4) == must[3])
    print(f"H{h} ANCHOR1691_GROUP_NGE11 days={big_days} must={must[0]} "
          f"stockdays={big_stock} must={must[1]} pool_weight={big_pool:.4f} "
          f"must={must[2]:.4f} contrib_gap={big_contrib:.6f} "
          f"share_of_gap={big_contrib/gap:.4f} must={must[3]:.4f} match={ok}")
    if not ok:
        print("STOP 1691 n>=11 group anchor mismatch; yearly split NOT read")
        raise SystemExit(1)
    years = np.array([x["year"] for x in rows])
    sum_days = sum_stock = 0; sum_pool = sum_contrib = 0.0
    sum_share_gap = sum_share_bigpool = 0.0
    for y in range(2021, 2027):
        ym = years == y; bm = ym & big
        yd, ys = int(ym.sum()), int(n[ym].sum())
        bd, bs = int(bm.sum()), int(n[bm].sum())
        pool_tot = bs/ns; pool_in = bs/ys if ys else float("nan")
        contrib = float(gc[bm].sum()) if bd else 0.0
        b_daymean = float(dm[bm].mean()) if bd else float("nan")
        b_pooled = float((n[bm]*dm[bm]).sum()/bs) if bs else float("nan")
        n11_20 = int((bm & (n <= 20)).sum()); n21p = int((bm & (n >= 21)).sum())
        s11_20 = int(n[bm & (n <= 20)].sum()); s21p = int(n[bm & (n >= 21)].sum())
        print(f"H{h} BIGYEAR {y} pre_days={yd} pre_stockdays={ys} "
              f"big_days={bd} big_day_share_of_year_pre={bd/yd if yd else float('nan'):.4f} "
              f"big_day_share_of_all_big={bd/big_days:.4f} big_stockdays={bs} "
              f"pool_weight_total={pool_tot:.4f} pool_weight_within_year={pool_in:.4f} "
              f"share_of_big_pool={bs/big_stock:.4f} "
              f"days_11_20={n11_20} stock_11_20={s11_20} days_21p={n21p} stock_21p={s21p} "
              f"max_n={int(n[bm].max()) if bd else 0} mean_n_big={n[bm].mean() if bd else float('nan'):.4f} "
              f"big_daymean={b_daymean:.6f} big_pooled={b_pooled:.6f} "
              f"contrib_gap={contrib:.6f} share_of_gap={contrib/gap:.4f} "
              f"share_of_big_contrib={contrib/big_contrib if big_contrib else float('nan'):.4f}")
        if bd:
            print(f"H{h} BIGYEAR_DATES {y} " + " ".join(
                f"{rows[i]['date']}:n={int(n[i])}" for i in np.where(bm)[0]))
        sum_days += bd; sum_stock += bs; sum_pool += pool_tot
        sum_contrib += contrib; sum_share_gap += contrib/gap
        sum_share_bigpool += bs/big_stock
    print(f"H{h} BIGYEAR_SUM big_days={sum_days} must={big_days} "
          f"big_stockdays={sum_stock} must={big_stock} "
          f"pool_weight_total={sum_pool:.4f} must={big_pool:.4f} "
          f"contrib_gap={sum_contrib:.6f} must={big_contrib:.6f} "
          f"share_of_gap={sum_share_gap:.4f} must={big_contrib/gap:.4f} "
          f"share_of_big_pool={sum_share_bigpool:.4f} must=1.0000 "
          f"err_pool={abs(sum_pool-big_pool):.2e} err_contrib={abs(sum_contrib-big_contrib):.2e}")

# ---------- 1701: 2024 large-day candidate composition / repetition ----------
from collections import Counter
print("DEF1701 set = 1696 fixed group restricted to 2024: pre-only days "
      "(pre candidates nonempty, gate off) with candidate count n>=11 in "
      "calendar 2024; candidate = mask[t-1]&traded[t]&elig[t] (1687 caliber). "
      "Repetition: appearances = number of the 29 days a stock is a candidate; "
      "unique = distinct stocks; stockdays = sum n_i. Pairwise overlap over all "
      "C(29,2) day pairs: jaccard=|A&B|/|A|B|, overlap_coef=|A&B|/min(|A|,|B|). "
      "Adjacent = consecutive in the 29-day sequence (calendar/trading gaps vary, "
      "printed). Cumulative-new = first appearance within this 29-day set in "
      "chronological order. Code prefix = sym[-6:][:3], NOT industry. Industry "
      "unverified: panel files carry no industry field (keys printed below). "
      "Description only, no rule/threshold/verdict.")
_keys_cache = sorted(np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True).files)
_keys_bs = sorted(np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True).files)
print(f"PANEL_KEYS cache={_keys_cache} bs={_keys_bs} "
      f"industry_field_present={any('ind' in k.lower() or 'sector' in k.lower() for k in _keys_cache+_keys_bs)}")
big24 = [(tt_all[i], days[tt_all[i]], pre_idx[i]) for i in range(len(tt_all))
         if groups["pre_only"][i] and days[tt_all[i]][:4] == "2024"
         and len(pre_idx[i]) >= 11]
must24 = [("2024-03-28",62),("2024-03-29",72),("2024-04-09",72),("2024-04-11",56),
          ("2024-04-12",36),("2024-04-15",30),("2024-05-24",35),("2024-05-27",19),
          ("2024-05-28",20),("2024-05-29",12),("2024-05-30",13),("2024-07-03",13),
          ("2024-07-04",35),("2024-07-05",31),("2024-07-08",55),("2024-07-09",23),
          ("2024-07-10",23),("2024-07-11",14),("2024-07-12",20),("2024-07-15",14),
          ("2024-07-16",12),("2024-07-23",16),("2024-08-06",15),("2024-08-15",23),
          ("2024-08-19",17),("2024-08-20",16),("2024-08-21",15),("2024-08-22",19),
          ("2024-08-23",13)]
got24 = [(dt, len(idx)) for _, dt, idx in big24]
ok24 = got24 == must24 and sum(n_ for _, n_ in got24) == 801
print(f"ANCHOR1696_2024_BIG days={len(big24)} must=29 stockdays="
      f"{sum(n_ for _, n_ in got24)} must=801 dates_n_match={got24 == must24} match={ok24}")
if not ok24:
    print("STOP 1696 2024 anchor mismatch; composition NOT read"); raise SystemExit(1)

sets24 = [set(int(x) for x in idx) for _, _, idx in big24]
cnt = Counter()
for s_ in sets24: cnt.update(s_)
stockdays = sum(cnt.values()); uniq = len(cnt)
app = np.array(sorted(cnt.values(), reverse=True), float)
print(f"REPETITION days=29 stockdays={stockdays} unique={uniq} "
      f"mean_n_per_day={stockdays/29:.4f} mean_appearances_per_unique={stockdays/uniq:.4f} "
      f"median_appearances={np.median(app):.1f} p90_appearances={np.percentile(app,90):.1f} "
      f"max_appearances={int(app.max())} unique_share_of_stockdays={uniq/stockdays:.4f} "
      f"eff_stocks_inv_hhi={1.0/((app/stockdays)**2).sum():.2f}")
freq = Counter(cnt.values())
print("APPEARANCE_FREQ " + " ".join(
    f"k={k}:stocks={freq[k]},stockdays={k*freq[k]},"
    f"stock_share={freq[k]/uniq:.4f},stockday_share={k*freq[k]/stockdays:.4f}"
    for k in sorted(freq)))
for lab, lo, hi in [("k=1",1,1),("k=2",2,2),("k=3-5",3,5),("k=6-10",6,10),("k=11+",11,10**9)]:
    m_ = (app >= lo) & (app <= hi)
    print(f"APPEARANCE_BIN {lab} stocks={int(m_.sum())} stock_share={m_.sum()/uniq:.4f} "
          f"stockdays={int(app[m_].sum())} stockday_share={app[m_].sum()/stockdays:.4f}")
for lab, m_ in [("singleton_k1", app == 1), ("repeat_kge2", app >= 2)]:
    print(f"REPETITION_SPLIT {lab} stocks={int(m_.sum())} stock_share={m_.sum()/uniq:.4f} "
          f"stockdays={int(app[m_].sum())} stockday_share={app[m_].sum()/stockdays:.4f}")
ranked = sorted(cnt.items(), key=lambda kv: (-kv[1], syms[kv[0]]))
for k_ in (5, 10, 20, 50):
    print(f"TOPK_REPEAT k={k_} stockdays={int(app[:k_].sum())} "
          f"stockday_share={app[:k_].sum()/stockdays:.4f} min_appearances_in_topk={int(app[k_-1])}")
print("TOP20_REPEAT " + " ".join(f"{syms[i]}:k={c}" for i, c in ranked[:20]))

# pairwise overlap, all day pairs
jac, inter, ocoef, pair_lab = [], [], [], []
for a in range(29):
    for b in range(a+1, 29):
        it = len(sets24[a] & sets24[b]); un = len(sets24[a] | sets24[b])
        jac.append(it/un); inter.append(it)
        ocoef.append(it/min(len(sets24[a]), len(sets24[b])))
        pair_lab.append((big24[a][1], big24[b][1]))
jac = np.array(jac); inter = np.array(inter, float); ocoef = np.array(ocoef)
imax = int(np.argmax(jac))
print(f"PAIRWISE pairs={len(jac)} inter_mean={inter.mean():.4f} inter_median={np.median(inter):.1f} "
      f"inter_max={int(inter.max())} jaccard_mean={jac.mean():.4f} jaccard_median={np.median(jac):.4f} "
      f"jaccard_p90={np.percentile(jac,90):.4f} jaccard_max={jac.max():.4f} "
      f"max_pair={pair_lab[imax][0]}~{pair_lab[imax][1]} "
      f"overlap_coef_mean={ocoef.mean():.4f} overlap_coef_median={np.median(ocoef):.4f} "
      f"zero_overlap_pairs={int((inter==0).sum())} zero_share={(inter==0).mean():.4f}")
# adjacent in sequence
adj = []
for a in range(28):
    it = len(sets24[a] & sets24[a+1]); un = len(sets24[a] | sets24[a+1])
    adj.append((big24[a][1], big24[a+1][1], big24[a+1][0]-big24[a][0],
                len(sets24[a]), len(sets24[a+1]), it, it/un,
                it/len(sets24[a]), it/len(sets24[a+1])))
aj = np.array([x[6] for x in adj]); ai = np.array([x[5] for x in adj], float)
print(f"ADJACENT pairs=28 inter_mean={ai.mean():.4f} inter_median={np.median(ai):.1f} "
      f"jaccard_mean={aj.mean():.4f} jaccard_median={np.median(aj):.4f} "
      f"jaccard_max={aj.max():.4f} jaccard_min={aj.min():.4f} "
      f"retention_prev_mean={np.mean([x[7] for x in adj]):.4f} "
      f"share_of_next_mean={np.mean([x[8] for x in adj]):.4f}")
for x in adj:
    print(f"ADJ {x[0]}->{x[1]} trading_gap={x[2]} n={x[3]}->{x[4]} inter={x[5]} "
          f"jaccard={x[6]:.4f} retention_prev={x[7]:.4f} share_of_next={x[8]:.4f}")
# cumulative new
seen, cum_rows = set(), []
for _, dt, idx in big24:
    s_ = set(int(x) for x in idx); new = len(s_ - seen); seen |= s_
    cum_rows.append((dt, len(s_), new, len(seen)))
    print(f"CUMNEW {dt} n={len(s_)} new_unique={new} new_share_of_day={new/len(s_):.4f} "
          f"cum_unique={len(seen)} cum_share_of_all_unique={len(seen)/uniq:.4f}")
print(f"CUMNEW_CHECK final_cum_unique={len(seen)} must={uniq} "
      f"sum_new={sum(r[2] for r in cum_rows)} match={len(seen)==uniq}")
# by month
for mo in sorted({dt[:7] for _, dt, _ in big24}):
    ms = [sets24[i] for i, (_, dt, _) in enumerate(big24) if dt[:7] == mo]
    mc = Counter()
    for s_ in ms: mc.update(s_)
    other = set()
    for i, (_, dt, _) in enumerate(big24):
        if dt[:7] != mo: other |= sets24[i]
    print(f"MONTH {mo} days={len(ms)} stockdays={sum(len(s_) for s_ in ms)} "
          f"unique_in_month={len(mc)} mean_appearances_in_month={sum(mc.values())/len(mc):.4f} "
          f"max_appearances_in_month={max(mc.values())} "
          f"unique_also_in_other_months={len(set(mc)&other)} "
          f"also_share={len(set(mc)&other)/len(mc):.4f}")
# code prefix (not industry)
pref_sd, pref_uq = Counter(), Counter()
for i, c in cnt.items():
    pref_sd[syms[i][-6:][:3]] += c; pref_uq[syms[i][-6:][:3]] += 1
print("CODE_PREFIX_NOT_INDUSTRY " + " ".join(
    f"{p}:unique={pref_uq[p]},stockdays={pref_sd[p]},stockday_share={pref_sd[p]/stockdays:.4f}"
    for p in sorted(pref_sd)))
print(f"SUM_CHECK appearance_stockdays={int(app.sum())} must=801 "
      f"freq_stocks={sum(freq.values())} must={uniq} match={int(app.sum())==801}")
print("NOTE1701 description only: no rule, no threshold sweep, no passing verdict; "
      "industry unverified (no industry field in panel, code prefix is not industry, "
      "no external industry mapping used); repetition/overlap are accounting "
      "description of the fixed 1696 2024 set, consecutive days not independent; "
      "gross-return anchors above are 1696 caliber, this item adds no return claim")

# ---------- 1706: run-length / gap distribution of the 236 repeat stocks ----------
import datetime as _dt
print("DEF1706 sequence = the same 29 large days in chronological order "
      "(positions 0..28); a run = maximal set of consecutive positions "
      "(pos diff 1) where the stock is a candidate; run length = positions "
      "in the run (large-day count, NOT calendar/trading days, gaps between "
      "large days vary). Gap between adjacent appearances of same stock: "
      "gap_big = pos diff (1=consecutive large days, 2=missed 1 large day, "
      "...), missed_big = gap_big-1, gap_cal = calendar days between the "
      "two large-day dates, gap_trading = panel trading-day index diff. "
      "Fixed descriptive buckets only (run 1/2/3/4/5/6+, gap_big 1/2/3/4/5/"
      "6-10/11+); n>=11 inherited fixed from 1691/1696, not swept. "
      "Industry unverified, no industry claim. Description only, no verdict.")
# 1701 anchor re-check specific to this item, stop if mismatch
_rep_share = float(app[app >= 2].sum()/stockdays)
_adj_med = float(np.median(aj))
_ok1701 = (len(big24) == 29 and stockdays == 801 and uniq == 236
           and round(_rep_share, 4) == 0.9189 and round(_adj_med, 4) == 0.4381)
print(f"ANCHOR1701 days={len(big24)} must=29 stockdays={stockdays} must=801 "
      f"unique={uniq} must=236 repeat_stockday_share={_rep_share:.4f} must=0.9189 "
      f"adjacent_jaccard_median={_adj_med:.4f} must=0.4381 match={_ok1701}")
if not _ok1701:
    print("STOP 1701 anchor mismatch; run/gap NOT read"); raise SystemExit(1)

pos_of = {}
for _p, _s in enumerate(sets24):
    for _i in _s:
        pos_of.setdefault(_i, []).append(_p)
assert len(pos_of) == 236 and sum(len(v) for v in pos_of.values()) == 801
_dates = [_dt.date.fromisoformat(dt) for _, dt, _ in big24]
_tidx = [t for t, _, _ in big24]
runs = []          # (stock, start_pos, end_pos, length)
gaps = []          # (stock, gap_big, gap_cal, gap_trading)
per_stock = []     # dict per stock
for _i, _ps in pos_of.items():
    _ps = sorted(_ps)
    _sruns = []
    _start = _prev = _ps[0]
    for _p in _ps[1:]:
        if _p == _prev + 1:
            _prev = _p
        else:
            _sruns.append((_start, _prev)); _start = _prev = _p
    _sruns.append((_start, _prev))
    for _a, _b in _sruns:
        runs.append((_i, _a, _b, _b - _a + 1))
    for _a, _b in zip(_ps, _ps[1:]):
        gaps.append((_i, _b - _a, (_dates[_b] - _dates[_a]).days,
                     _tidx[_b] - _tidx[_a]))
    per_stock.append(dict(stock=_i, k=len(_ps), nruns=len(_sruns),
                          maxrun=max(_b - _a + 1 for _a, _b in _sruns),
                          first=_ps[0], last=_ps[-1], span=_ps[-1] - _ps[0] + 1))
rl = np.array([r[3] for r in runs], float)
print(f"RUNS total_runs={len(runs)} sum_run_lengths={int(rl.sum())} must=801 "
      f"mean_run_length={rl.mean():.4f} median_run_length={np.median(rl):.1f} "
      f"p90_run_length={np.percentile(rl,90):.1f} max_run_length={int(rl.max())} "
      f"runs_per_stock_mean={len(runs)/uniq:.4f} "
      f"match={int(rl.sum())==801}")
_rfreq = Counter(int(x) for x in rl)
print("RUN_LENGTH_FREQ " + " ".join(
    f"L={L}:runs={_rfreq[L]},run_share={_rfreq[L]/len(runs):.4f},"
    f"stockdays={L*_rfreq[L]},stockday_share={L*_rfreq[L]/801:.4f}"
    for L in sorted(_rfreq)))
for _lab, _lo, _hi in [("L=1",1,1),("L=2",2,2),("L=3",3,3),("L=4",4,4),
                       ("L=5",5,5),("L=6+",6,10**9),("L>=2",2,10**9),
                       ("L>=3",3,10**9),("L>=5",5,10**9)]:
    _m = (rl >= _lo) & (rl <= _hi)
    print(f"RUN_BIN {_lab} runs={int(_m.sum())} run_share={_m.sum()/len(runs):.4f} "
          f"stockdays={int(rl[_m].sum())} stockday_share={rl[_m].sum()/801:.4f}")
# runs touching sequence boundaries (length censored by set definition)
_touch0 = [r for r in runs if r[1] == 0]; _touch28 = [r for r in runs if r[2] == 28]
print(f"RUN_BOUNDARY runs_starting_pos0={len(_touch0)} "
      f"stockdays={sum(r[3] for r in _touch0)} "
      f"runs_ending_pos28={len(_touch28)} stockdays={sum(r[3] for r in _touch28)}")
# per-stock: number of runs, max run
_nr = np.array([x["nruns"] for x in per_stock], float)
_mr = np.array([x["maxrun"] for x in per_stock], float)
_kk = np.array([x["k"] for x in per_stock], float)
print(f"PER_STOCK stocks=236 mean_k={_kk.mean():.4f} mean_nruns={_nr.mean():.4f} "
      f"median_nruns={np.median(_nr):.1f} max_nruns={int(_nr.max())} "
      f"mean_maxrun={_mr.mean():.4f} median_maxrun={np.median(_mr):.1f} "
      f"p90_maxrun={np.percentile(_mr,90):.1f} max_maxrun={int(_mr.max())}")
print("NRUNS_FREQ " + " ".join(
    f"nruns={v}:stocks={int((_nr==v).sum())},stock_share={(_nr==v).mean():.4f},"
    f"stockdays={int(_kk[_nr==v].sum())},stockday_share={_kk[_nr==v].sum()/801:.4f}"
    for v in sorted(set(int(x) for x in _nr))))
print("MAXRUN_FREQ " + " ".join(
    f"maxrun={v}:stocks={int((_mr==v).sum())},stock_share={(_mr==v).mean():.4f},"
    f"stockdays={int(_kk[_mr==v].sum())},stockday_share={_kk[_mr==v].sum()/801:.4f}"
    for v in sorted(set(int(x) for x in _mr))))
for _lab, _m in [("single_run_nruns1", _nr == 1), ("multi_run_nruns_ge2", _nr >= 2),
                 ("has_run_ge2", _mr >= 2), ("has_run_ge3", _mr >= 3),
                 ("has_run_ge5", _mr >= 5), ("no_run_ge2_all_isolated", _mr == 1)]:
    print(f"STOCK_SPLIT {_lab} stocks={int(_m.sum())} stock_share={_m.mean():.4f} "
          f"stockdays={int(_kk[_m].sum())} stockday_share={_kk[_m].sum()/801:.4f}")
# repeat stocks only (k>=2): how much of repetition is consecutive vs return
_rep = _kk >= 2
print(f"REPEAT_STOCKS kge2 stocks={int(_rep.sum())} stockdays={int(_kk[_rep].sum())} "
      f"mean_nruns={_nr[_rep].mean():.4f} single_run_stocks={int((_rep&(_nr==1)).sum())} "
      f"single_run_share_of_repeat={(_rep&(_nr==1)).sum()/_rep.sum():.4f} "
      f"has_run_ge3={int((_rep&(_mr>=3)).sum())} "
      f"has_run_ge3_share_of_repeat={(_rep&(_mr>=3)).sum()/_rep.sum():.4f}")
# longest runs list (ties by sym)
_long = sorted(runs, key=lambda r: (-r[3], syms[r[0]], r[1]))[:20]
print("LONGEST_RUNS20 " + " ".join(
    f"{syms[r[0]]}:L={r[3]},{big24[r[1]][1]}..{big24[r[2]][1]}" for r in _long))
# gaps
_gb = np.array([g[1] for g in gaps], float)
_gc = np.array([g[2] for g in gaps], float)
_gt = np.array([g[3] for g in gaps], float)
print(f"GAPS total_gaps={len(gaps)} must={801-236} "
      f"gap_big_mean={_gb.mean():.4f} gap_big_median={np.median(_gb):.1f} "
      f"gap_big_p90={np.percentile(_gb,90):.1f} gap_big_max={int(_gb.max())} "
      f"missed_big_mean={(_gb-1).mean():.4f} "
      f"gap_cal_mean={_gc.mean():.4f} gap_cal_median={np.median(_gc):.1f} "
      f"gap_cal_p90={np.percentile(_gc,90):.1f} gap_cal_max={int(_gc.max())} "
      f"gap_trading_mean={_gt.mean():.4f} gap_trading_median={np.median(_gt):.1f} "
      f"gap_trading_p90={np.percentile(_gt,90):.1f} gap_trading_max={int(_gt.max())} "
      f"match={len(gaps)==801-236}")
_gfreq = Counter(int(x) for x in _gb)
print("GAP_BIG_FREQ " + " ".join(
    f"gap={v}:count={_gfreq[v]},share={_gfreq[v]/len(gaps):.4f}"
    for v in sorted(_gfreq)))
for _lab, _lo, _hi in [("gap=1_consecutive",1,1),("gap=2_missed1",2,2),
                       ("gap=3",3,3),("gap=4",4,4),("gap=5",5,5),
                       ("gap=6-10",6,10),("gap=11+",11,10**9),
                       ("gap>=2_return_after_break",2,10**9)]:
    _m = (_gb >= _lo) & (_gb <= _hi)
    print(f"GAP_BIN {_lab} count={int(_m.sum())} share={_m.sum()/len(gaps):.4f} "
          f"gap_cal_median={np.median(_gc[_m]) if _m.any() else float('nan'):.1f} "
          f"gap_cal_mean={_gc[_m].mean() if _m.any() else float('nan'):.4f} "
          f"gap_trading_median={np.median(_gt[_m]) if _m.any() else float('nan'):.1f}")
# identity: consecutive gaps == sum of adjacent intersections (1701 ADJ)
_adj_inter = int(ai.sum())
print(f"GAP_IDENTITY gap1_count={int((_gb==1).sum())} "
      f"adjacent_intersection_sum={_adj_inter} "
      f"match={int((_gb==1).sum())==_adj_inter} "
      f"runs_identity total_runs={len(runs)} unique_plus_breaks="
      f"{uniq+int((_gb>=2).sum())} match={len(runs)==uniq+int((_gb>=2).sum())}")
# calendar/trading gap buckets for return-after-break only
_br = _gb >= 2
if _br.any():
    print(f"RETURN_AFTER_BREAK count={int(_br.sum())} share_of_gaps={_br.mean():.4f} "
          f"gap_big_mean={_gb[_br].mean():.4f} gap_big_median={np.median(_gb[_br]):.1f} "
          f"gap_cal_mean={_gc[_br].mean():.4f} gap_cal_median={np.median(_gc[_br]):.1f} "
          f"gap_cal_p90={np.percentile(_gc[_br],90):.1f} gap_cal_max={int(_gc[_br].max())} "
          f"gap_trading_mean={_gt[_br].mean():.4f} "
          f"gap_trading_median={np.median(_gt[_br]):.1f} "
          f"gap_trading_max={int(_gt[_br].max())}")
# span first..last
_span = np.array([x["span"] for x in per_stock], float)
print(f"SPAN first_to_last_positions mean={_span.mean():.4f} "
      f"median={np.median(_span):.1f} p90={np.percentile(_span,90):.1f} "
      f"max={int(_span.max())} density_k_over_span_mean="
      f"{np.mean(_kk/_span):.4f} density_median={np.median(_kk/_span):.4f}")
print("NOTE1706 description only: no rule, no threshold sweep (n>=11 inherited "
      "fixed), no passing verdict; industry unverified, no industry claim; "
      "run length counts large days in sequence, not calendar days, and runs "
      "at pos0/pos28 are truncated by the 29-day set definition")

# ---------- 1711: day-size n and within-run position for L>=3 runs ----------
print("DEF1711 subset = 1706 runs with length L>=3 (fixed bucket from 1706, "
      "not swept). For each of their stock-days: n_day = candidate count of "
      "that large day (observed 12..72, the day's full n), offset = 1-based position "
      "inside its run (1=first, L=last, else middle), from_end = L-offset+1. "
      "Per large day: c_ge3 = stock-days belonging to L>=3 runs, share=c_ge3/n. "
      "n bins 11-20/21+ inherited from 1691; finer 11-15/16-20/21-30/31+ are "
      "fixed descriptive bins only. Complement L<3 shown only as accounting "
      "decomposition. Description only, no rule/threshold/verdict; industry "
      "unverified.")
_rge3=[r for r in runs if r[3]>=3]; _rlt3=[r for r in runs if r[3]<3]
_sd_ge3=sum(r[3] for r in _rge3); _sd_lt3=sum(r[3] for r in _rlt3)
_ok1706=(len(runs)==348 and len(_rge3)==121 and _sd_ge3==502
         and round(_sd_ge3/801,4)==0.6267)
print(f"ANCHOR1706 total_runs={len(runs)} must=348 runs_ge3={len(_rge3)} must=121 "
      f"stockdays_ge3={_sd_ge3} must=502 share={_sd_ge3/801:.4f} must=0.6267 "
      f"runs_lt3={len(_rlt3)} stockdays_lt3={_sd_lt3} match={_ok1706}")
if not _ok1706:
    print("STOP 1706 anchor mismatch; 1711 NOT read"); raise SystemExit(1)
_n=[len(s) for s in sets24]
# stock-day records for ge3 and lt3
def _records(rr):
    rec=[]
    for _i,_a,_b,_L in rr:
        for _off,_p in enumerate(range(_a,_b+1),start=1):
            rec.append(dict(stock=_i,pos=_p,date=big24[_p][1],n=_n[_p],L=_L,
                            offset=_off,from_end=_L-_off+1,
                            cat=("first" if _off==1 else "last" if _off==_L else "middle")))
    return rec
_rec=_records(_rge3); _rec_lt=_records(_rlt3)
assert len(_rec)==502 and len(_rec_lt)==299
def _summ(lab,vals):
    v=np.array(vals,float)
    print(f"{lab} count={len(v)} mean={v.mean():.4f} median={np.median(v):.1f} "
          f"p10={np.percentile(v,10):.1f} p90={np.percentile(v,90):.1f} "
          f"min={int(v.min())} max={int(v.max())}")
    return v
_summ("NDAY_GE3_STOCKDAY_WEIGHTED",[r["n"] for r in _rec])
_summ("NDAY_LT3_STOCKDAY_WEIGHTED",[r["n"] for r in _rec_lt])
_summ("NDAY_ALL29_DAY_WEIGHTED",_n)
_summ("NDAY_ALL801_STOCKDAY_WEIGHTED",[r["n"] for r in _rec+_rec_lt])
# exact n freq among ge3 stock-days
_nf=Counter(r["n"] for r in _rec)
print("NDAY_GE3_FREQ "+" ".join(f"n={k}:sd={_nf[k]},share={_nf[k]/502:.4f}" for k in sorted(_nf)))
for _lab,_lo,_hi in [("n11-20_inherited",11,20),("n21+_inherited",21,10**9),
                     ("n11-15",11,15),("n16-20",16,20),("n21-30",21,30),("n31+",31,10**9)]:
    _g=[r for r in _rec if _lo<=r["n"]<=_hi]; _l=[r for r in _rec_lt if _lo<=r["n"]<=_hi]
    _days=[p for p in range(29) if _lo<=_n[p]<=_hi]
    print(f"NBIN {_lab} days={len(_days)} day_n_sum={sum(_n[p] for p in _days)} "
          f"ge3_sd={len(_g)} ge3_share={len(_g)/502:.4f} lt3_sd={len(_l)} "
          f"ge3_share_within_bin_sd={len(_g)/(len(_g)+len(_l)) if _g or _l else float('nan'):.4f}")
# per-day composition
_c=[0]*29; _cf=[0]*29; _cm=[0]*29; _cl=[0]*29
for r in _rec:
    _c[r["pos"]]+=1
    if r["cat"]=="first": _cf[r["pos"]]+=1
    elif r["cat"]=="last": _cl[r["pos"]]+=1
    else: _cm[r["pos"]]+=1
for p in range(29):
    print(f"DAY1711 pos={p} {big24[p][1]} n={_n[p]} c_ge3={_c[p]} share_ge3={_c[p]/_n[p]:.4f} "
          f"first={_cf[p]} middle={_cm[p]} last={_cl[p]} lt3={_n[p]-_c[p]}")
_sh=np.array([_c[p]/_n[p] for p in range(29)],float); _ca=np.array(_c,float); _na=np.array(_n,float)
print(f"PERDAY days_with_ge3={int((_ca>0).sum())}/29 c_ge3_mean={_ca.mean():.4f} "
      f"c_ge3_median={np.median(_ca):.1f} c_ge3_min={int(_ca.min())} c_ge3_max={int(_ca.max())} "
      f"share_ge3_mean_dayweighted={_sh.mean():.4f} share_ge3_median={np.median(_sh):.4f} "
      f"share_ge3_p10={np.percentile(_sh,10):.4f} share_ge3_p90={np.percentile(_sh,90):.4f} "
      f"share_ge3_min={_sh.min():.4f} share_ge3_max={_sh.max():.4f} "
      f"corr_n_share_pearson={np.corrcoef(_na,_sh)[0,1]:.4f} corr_n_c={np.corrcoef(_na,_ca)[0,1]:.4f}")
_top=sorted(range(29),key=lambda p:(-_c[p],big24[p][1]))
for k in (3,5,10):
    print(f"TOPDAYS_BY_CGE3 k={k} c_sum={sum(_c[p] for p in _top[:k])} "
          f"share_of_502={sum(_c[p] for p in _top[:k])/502:.4f} "
          f"days="+",".join(f"{big24[p][1]}:n={_n[p]},c={_c[p]}" for p in _top[:k]))
# within-run position
for _cat in ("first","middle","last"):
    _g=[r for r in _rec if r["cat"]==_cat]
    _v=np.array([r["n"] for r in _g],float)
    print(f"POSITION_CAT {_cat} sd={len(_g)} share={len(_g)/502:.4f} "
          f"n_day_mean={_v.mean():.4f} n_day_median={np.median(_v):.1f} "
          f"n_day_p10={np.percentile(_v,10):.1f} n_day_p90={np.percentile(_v,90):.1f}")
for _off in range(1,10):
    _g=[r for r in _rec if r["offset"]==_off]
    if _g:
        _v=np.array([r["n"] for r in _g],float)
        print(f"OFFSET offset={_off} sd={len(_g)} share={len(_g)/502:.4f} "
              f"n_day_mean={_v.mean():.4f} n_day_median={np.median(_v):.1f}")
for _fe in range(1,10):
    _g=[r for r in _rec if r["from_end"]==_fe]
    if _g:
        _v=np.array([r["n"] for r in _g],float)
        print(f"FROM_END from_end={_fe} sd={len(_g)} share={len(_g)/502:.4f} "
              f"n_day_mean={_v.mean():.4f} n_day_median={np.median(_v):.1f}")
_rel=np.array([(r["offset"]-1)/(r["L"]-1) for r in _rec],float)
print(f"REL_OFFSET (offset-1)/(L-1) mean={_rel.mean():.4f} median={np.median(_rel):.4f} "
      f"share_at_0={(_rel==0).mean():.4f} share_at_1={(_rel==1).mean():.4f} "
      f"share_middle_strict={((_rel>0)&(_rel<1)).mean():.4f}")
# by run length
for _lab,_lo,_hi in [("L=3",3,3),("L=4",4,4),("L=5",5,5),("L=6+",6,10**9)]:
    _rr=[r for r in _rge3 if _lo<=r[3]<=_hi]; _g=[r for r in _rec if _lo<=r["L"]<=_hi]
    _v=np.array([r["n"] for r in _g],float)
    print(f"BY_RUNLEN {_lab} runs={len(_rr)} sd={len(_g)} sd_share={len(_g)/502:.4f} "
          f"n_day_mean={_v.mean():.4f} n_day_median={np.median(_v):.1f} "
          f"start_n_mean={np.mean([_n[r[1]] for r in _rr]):.4f} "
          f"end_n_mean={np.mean([_n[r[2]] for r in _rr]):.4f}")
# run start vs end day size, max-n position inside run
_sn=np.array([_n[r[1]] for r in _rge3],float); _en=np.array([_n[r[2]] for r in _rge3],float)
_mx=[max(range(r[1],r[2]+1),key=lambda p:_n[p])-r[1]+1 for r in _rge3]
print(f"RUN_START_END runs=121 start_n_mean={_sn.mean():.4f} start_n_median={np.median(_sn):.1f} "
      f"end_n_mean={_en.mean():.4f} end_n_median={np.median(_en):.1f} "
      f"end_gt_start={int((_en>_sn).sum())} end_eq_start={int((_en==_sn).sum())} "
      f"end_lt_start={int((_en<_sn).sum())} maxn_at_first={sum(1 for r,m in zip(_rge3,_mx) if m==1)} "
      f"maxn_at_last={sum(1 for r,m in zip(_rge3,_mx) if m==r[3])} "
      f"maxn_middle={sum(1 for r,m in zip(_rge3,_mx) if 1<m<r[3])}")
print(f"IDENTITY1711 sum_c_ge3={sum(_c)} must=502 first={sum(_cf)} middle={sum(_cm)} "
      f"last={sum(_cl)} first_plus_mid_plus_last={sum(_cf)+sum(_cm)+sum(_cl)} "
      f"ge3_plus_lt3={502+299} must=801 match={sum(_c)==502 and sum(_cf)==121 and sum(_cl)==121}")
print("NOTE1711 description only: L>=3 and n>=11 inherited fixed, no threshold "
      "sweep, no rule, no passing verdict; n_day is the whole large day's "
      "candidate count, stock-days within a run/day are not independent; "
      "runs touching pos0/pos28 truncated by 29-day set; industry unverified")

# ---------- 1716: per-run first-minus-last large-day size gap ----------
print("DEF1716 subset = 1711 L>=3 runs (121 runs/502 stock-days, fixed bucket). "
      "Per run diff = n_day(first position) - n_day(last position); positive means "
      "first large day bigger than last. Distribution, sign shares, quantiles, "
      "by run length L (exact and inherited 3/4/5/6+), Pearson/Spearman corr(diff,L) "
      "description only. Fixed descriptive diff bins only; no rule/threshold/verdict; "
      "industry unverified.")
_sn16=np.array([_n[r[1]] for r in _rge3],float); _en16=np.array([_n[r[2]] for r in _rge3],float)
_L16=np.array([r[3] for r in _rge3],float); _diff=_sn16-_en16
_ok1711=(len(_rge3)==121 and _sd_ge3==502 and round(float(_sn16.mean()),4)==43.4215
         and round(float(_en16.mean()),4)==31.2149 and int((_en16<_sn16).sum())==93
         and int((_en16>_sn16).sum())==27 and int((_en16==_sn16).sum())==1)
print(f"ANCHOR1711 runs_ge3={len(_rge3)} must=121 stockdays_ge3={_sd_ge3} must=502 "
      f"first_n_mean={_sn16.mean():.4f} must=43.4215 last_n_mean={_en16.mean():.4f} must=31.2149 "
      f"first_gt_last={int((_diff>0).sum())} must=93 first_lt_last={int((_diff<0).sum())} must=27 "
      f"equal={int((_diff==0).sum())} must=1 match={_ok1711}")
if not _ok1711:
    print("STOP 1711 anchor mismatch; 1716 NOT read"); raise SystemExit(1)
def _q(v,qs=(0,10,25,50,75,90,100)):
    return " ".join(f"p{q}={np.percentile(v,q):.1f}" for q in qs)
print(f"DIFF_ALL runs={len(_diff)} mean={_diff.mean():.4f} median={np.median(_diff):.1f} "
      f"std_ddof1={_diff.std(ddof=1):.4f} {_q(_diff)} sum={int(_diff.sum())} "
      f"identity_mean_eq_first_minus_last={abs(_diff.mean()-(_sn16.mean()-_en16.mean()))<1e-12}")
print(f"DIFF_SIGN positive={int((_diff>0).sum())} share={(_diff>0).mean():.4f} "
      f"negative={int((_diff<0).sum())} share={(_diff<0).mean():.4f} "
      f"zero={int((_diff==0).sum())} share={(_diff==0).mean():.4f} "
      f"nonpositive={int((_diff<=0).sum())} share={(_diff<=0).mean():.4f}")
for _lab,_m in [("positive_only",_diff>0),("negative_only",_diff<0)]:
    _v=_diff[_m]
    print(f"DIFF_{_lab.upper()} runs={len(_v)} share={len(_v)/121:.4f} mean={_v.mean():.4f} "
          f"median={np.median(_v):.1f} {_q(_v)} sum={int(_v.sum())}")
_av=np.abs(_diff)
print(f"DIFF_ABS mean={_av.mean():.4f} median={np.median(_av):.1f} {_q(_av)}")
for _lab,_lo,_hi in [("diff<=-20",-10**9,-20),("diff-19..-1",-19,-1),("diff=0",0,0),
                     ("diff1..19",1,19),("diff20..39",20,39),("diff>=40",40,10**9)]:
    _m=(_diff>=_lo)&(_diff<=_hi)
    print(f"DIFF_BIN {_lab} runs={int(_m.sum())} share={_m.mean():.4f} "
          f"mean_diff_in_bin={_diff[_m].mean() if _m.any() else float('nan'):.4f}")
_df=Counter(int(x) for x in _diff)
print("DIFF_FREQ "+" ".join(f"diff={k}:runs={_df[k]},share={_df[k]/121:.4f}" for k in sorted(_df)))
# by run length: exact then inherited groups
for _L in sorted(set(int(x) for x in _L16)):
    _m=_L16==_L; _v=_diff[_m]
    print(f"DIFF_BY_L_EXACT L={_L} runs={int(_m.sum())} share={_m.mean():.4f} "
          f"diff_mean={_v.mean():.4f} diff_median={np.median(_v):.1f} {_q(_v,(10,25,75,90))} "
          f"min={int(_v.min())} max={int(_v.max())} positive={int((_v>0).sum())} "
          f"positive_share={(_v>0).mean():.4f} negative={int((_v<0).sum())} "
          f"negative_share={(_v<0).mean():.4f} zero={int((_v==0).sum())} "
          f"first_n_mean={_sn16[_m].mean():.4f} last_n_mean={_en16[_m].mean():.4f} "
          f"diff_per_step_mean={(_v/(_L-1)).mean():.4f}")
for _lab,_lo,_hi in [("L=3",3,3),("L=4",4,4),("L=5",5,5),("L=6+",6,10**9)]:
    _m=(_L16>=_lo)&(_L16<=_hi); _v=_diff[_m]
    print(f"DIFF_BY_L_GROUP {_lab} runs={int(_m.sum())} share={_m.mean():.4f} "
          f"diff_mean={_v.mean():.4f} diff_median={np.median(_v):.1f} {_q(_v,(10,25,75,90))} "
          f"min={int(_v.min())} max={int(_v.max())} positive={int((_v>0).sum())} "
          f"positive_share={(_v>0).mean():.4f} negative={int((_v<0).sum())} "
          f"negative_share={(_v<0).mean():.4f} zero={int((_v==0).sum())} "
          f"first_n_mean={_sn16[_m].mean():.4f} last_n_mean={_en16[_m].mean():.4f}")
from scipy.stats import spearmanr as _sp16
print(f"DIFF_CORR corr_diff_L_pearson={np.corrcoef(_diff,_L16)[0,1]:.4f} "
      f"corr_diff_L_spearman={_sp16(_diff,_L16).statistic:.4f} "
      f"corr_absdiff_L_pearson={np.corrcoef(_av,_L16)[0,1]:.4f} "
      f"corr_diff_firstn_pearson={np.corrcoef(_diff,_sn16)[0,1]:.4f} "
      f"corr_diff_lastn_pearson={np.corrcoef(_diff,_en16)[0,1]:.4f} "
      f"corr_firstn_lastn_pearson={np.corrcoef(_sn16,_en16)[0,1]:.4f} runs=121_nonindependent")
_step=_diff/(_L16-1)
print(f"DIFF_PER_STEP diff/(L-1) mean={_step.mean():.4f} median={np.median(_step):.4f} "
      f"p10={np.percentile(_step,10):.4f} p90={np.percentile(_step,90):.4f} "
      f"min={_step.min():.4f} max={_step.max():.4f}")
# boundary truncation split (1711 caveat quantified for diff)
_b0=np.array([r[1]==0 for r in _rge3]); _b28=np.array([r[2]==28 for r in _rge3])
for _lab,_m in [("starts_pos0",_b0),("ends_pos28",_b28),("starts_pos0_or_ends_pos28",_b0|_b28),
                ("neither_boundary",~(_b0|_b28)),("both_boundaries",_b0&_b28)]:
    _v=_diff[_m]
    if len(_v):
        print(f"DIFF_BOUNDARY {_lab} runs={len(_v)} share={len(_v)/121:.4f} diff_mean={_v.mean():.4f} "
              f"diff_median={np.median(_v):.1f} positive={int((_v>0).sum())} "
              f"negative={int((_v<0).sum())} zero={int((_v==0).sum())} "
              f"first_n_mean={_sn16[_m].mean():.4f} last_n_mean={_en16[_m].mean():.4f}")
    else:
        print(f"DIFF_BOUNDARY {_lab} runs=0")
# extremes (aggregate dates/L only)
_idx=sorted(range(121),key=lambda i:(_diff[i],_rge3[i][1],_rge3[i][2]))
print("DIFF_EXTREMES most_negative="+" ".join(
    f"diff={int(_diff[i])},L={int(_L16[i])},{big24[_rge3[i][1]][1]}(n={int(_sn16[i])})..{big24[_rge3[i][2]][1]}(n={int(_en16[i])})"
    for i in _idx[:5])+" most_positive="+" ".join(
    f"diff={int(_diff[i])},L={int(_L16[i])},{big24[_rge3[i][1]][1]}(n={int(_sn16[i])})..{big24[_rge3[i][2]][1]}(n={int(_en16[i])})"
    for i in _idx[-5:][::-1]))
print(f"IDENTITY1716 sign_counts_sum={int((_diff>0).sum()+(_diff<0).sum()+(_diff==0).sum())} must=121 "
      f"Lgroup_runs_sum={sum(int(((_L16>=lo)&(_L16<=hi)).sum()) for lo,hi in [(3,3),(4,4),(5,5),(6,10**9)])} must=121 "
      f"diff_sum={int(_diff.sum())} first_sum_minus_last_sum={int(_sn16.sum()-_en16.sum())} "
      f"match={int(_diff.sum())==int(_sn16.sum()-_en16.sum())}")
print("NOTE1716 description only: diff is whole-large-day candidate-count gap between a run's "
      "first and last large day, runs share days/stocks and are not independent; boundary runs "
      "truncated by 29-day set; no rule, no threshold sweep, no passing verdict; industry unverified")

# ---------- 1721: composition of the 27 negative-diff runs ----------
print("DEF1721 subset = 1716 negative runs (diff=first_n-last_n<0, 27 of 121 L>=3 runs). "
      "Composition only: run length L, first/last n, whole-large-day size n_day of all "
      "stock-days in these runs, start/end dates and positions, boundary truncation, "
      "unique stocks. Positive/zero/all shown only as accounting comparison. "
      "Fixed/inherited bins only (L=3/4/5/6+, n 11-15/16-20/21-30/31+); no rule, "
      "no threshold sweep, no passing verdict; industry unverified.")
from scipy.stats import spearmanr as _sp21
_ok1716=(len(_diff)==121 and round(float(_diff.mean()),4)==12.2066
         and float(np.median(_diff))==11.0
         and int((_diff>0).sum())==93 and round(float((_diff>0).mean()),4)==0.7686
         and int((_diff<0).sum())==27 and round(float((_diff<0).mean()),4)==0.2231
         and int((_diff==0).sum())==1
         and round(float(_diff[_L16==3].mean()),4)==4.9592
         and round(float((_diff[_L16==3]<0).mean()),4)==0.4490
         and round(float(_diff[(_L16==4)].mean()),4)==17.7742
         and round(float(_diff[(_L16==5)].mean()),4)==17.2174
         and round(float(_diff[(_L16>=6)].mean()),4)==15.9444
         and round(float(np.corrcoef(_diff,_L16)[0,1]),4)==0.1712
         and round(float(_sp21(_diff,_L16).statistic),4)==0.2519)
print(f"ANCHOR1716 runs={len(_diff)} must=121 diff_mean={_diff.mean():.4f} must=12.2066 "
      f"diff_median={np.median(_diff):.1f} must=11 positive={int((_diff>0).sum())} must=93 "
      f"positive_share={(_diff>0).mean():.4f} must=0.7686 negative={int((_diff<0).sum())} must=27 "
      f"negative_share={(_diff<0).mean():.4f} must=0.2231 zero={int((_diff==0).sum())} must=1 "
      f"L3_diff_mean={_diff[_L16==3].mean():.4f} must=4.9592 "
      f"L3_negative_share={(_diff[_L16==3]<0).mean():.4f} must=0.4490 "
      f"L4_diff_mean={_diff[_L16==4].mean():.4f} must=17.7742 "
      f"L5_diff_mean={_diff[_L16==5].mean():.4f} must=17.2174 "
      f"L6p_diff_mean={_diff[_L16>=6].mean():.4f} must=15.9444 "
      f"corr_diff_L_pearson={np.corrcoef(_diff,_L16)[0,1]:.4f} must=0.1712 "
      f"corr_diff_L_spearman={_sp21(_diff,_L16).statistic:.4f} must=0.2519 match={_ok1716}")
if not _ok1716:
    print("STOP 1716 anchor mismatch; 1721 NOT read"); raise SystemExit(1)
_neg=np.where(_diff<0)[0]; _pos=np.where(_diff>0)[0]; _zero=np.where(_diff==0)[0]
def _q21(v,qs=(0,10,25,50,75,90,100)):
    v=np.asarray(v,float); return " ".join(f"p{q}={np.percentile(v,q):.1f}" for q in qs)
def _grp21(lab,idx):
    idx=np.asarray(idx)
    if len(idx)==0:
        print(f"GROUP1721 {lab} runs=0"); return
    _sd=int(_L16[idx].sum())
    print(f"GROUP1721 {lab} runs={len(idx)} share_of_121={len(idx)/121:.4f} "
          f"stockdays={_sd} share_of_502={_sd/502:.4f} "
          f"L_mean={_L16[idx].mean():.4f} L_median={np.median(_L16[idx]):.1f} {_q21(_L16[idx])} "
          f"diff_mean={_diff[idx].mean():.4f} diff_median={np.median(_diff[idx]):.1f} "
          f"diff_min={int(_diff[idx].min())} diff_max={int(_diff[idx].max())} diff_sum={int(_diff[idx].sum())} "
          f"first_n_mean={_sn16[idx].mean():.4f} first_n_median={np.median(_sn16[idx]):.1f} {_q21(_sn16[idx])} "
          f"last_n_mean={_en16[idx].mean():.4f} last_n_median={np.median(_en16[idx]):.1f} {_q21(_en16[idx])} "
          f"first_n_sum={int(_sn16[idx].sum())} last_n_sum={int(_en16[idx].sum())} "
          f"start_pos_mean={np.mean([_rge3[i][1] for i in idx]):.4f} "
          f"start_pos_median={np.median([_rge3[i][1] for i in idx]):.1f} "
          f"end_pos_mean={np.mean([_rge3[i][2] for i in idx]):.4f} "
          f"end_pos_median={np.median([_rge3[i][2] for i in idx]):.1f} "
          f"starts_pos0={sum(1 for i in idx if _rge3[i][1]==0)} "
          f"ends_pos28={sum(1 for i in idx if _rge3[i][2]==28)} "
          f"unique_stocks={len(set(_rge3[i][0] for i in idx))}")
for _lab,_idx in [("negative",_neg),("positive",_pos),("zero",_zero),("all",np.arange(121))]:
    _grp21(_lab,_idx)
# length composition of negative runs
for _L in sorted(set(int(x) for x in _L16)):
    _all=np.where(_L16==_L)[0]; _idx=np.array([i for i in _neg if _L16[i]==_L])
    print(f"NEG_BY_L_EXACT L={_L} neg_runs={len(_idx)} share_of_neg27={len(_idx)/27:.4f} "
          f"all_runs_L={len(_all)} neg_share_within_L={len(_idx)/len(_all) if len(_all) else float('nan'):.4f} "
          f"neg_stockdays={int(_L16[_idx].sum()) if len(_idx) else 0} "
          + (f"diff_mean={_diff[_idx].mean():.4f} diff_median={np.median(_diff[_idx]):.1f} "
             f"diff_min={int(_diff[_idx].min())} diff_max={int(_diff[_idx].max())} "
             f"first_n_mean={_sn16[_idx].mean():.4f} first_n_median={np.median(_sn16[_idx]):.1f} "
             f"last_n_mean={_en16[_idx].mean():.4f} last_n_median={np.median(_en16[_idx]):.1f}"
             if len(_idx) else "diff_mean=nan"))
for _lab,_lo,_hi in [("L=3",3,3),("L=4",4,4),("L=5",5,5),("L=6+",6,10**9)]:
    _all=np.where((_L16>=_lo)&(_L16<=_hi))[0]
    _idx=np.array([i for i in _neg if _lo<=_L16[i]<=_hi])
    print(f"NEG_BY_L_GROUP {_lab} neg_runs={len(_idx)} share_of_neg27={len(_idx)/27:.4f} "
          f"all_runs_group={len(_all)} neg_share_within_group={len(_idx)/len(_all):.4f} "
          f"neg_stockdays={int(_L16[_idx].sum()) if len(_idx) else 0} "
          f"share_of_neg_stockdays={(int(_L16[_idx].sum())/int(_L16[_neg].sum())) if len(_idx) else 0:.4f} "
          + (f"diff_mean={_diff[_idx].mean():.4f} diff_median={np.median(_diff[_idx]):.1f} "
             f"first_n_mean={_sn16[_idx].mean():.4f} last_n_mean={_en16[_idx].mean():.4f}"
             if len(_idx) else "diff_mean=nan"))
# exact diff / first / last frequencies within negative
for _lab,_arr in [("diff",_diff),("first_n",_sn16),("last_n",_en16)]:
    _f=Counter(int(_arr[i]) for i in _neg)
    print(f"NEG_FREQ {_lab} "+" ".join(f"{_lab}={k}:runs={_f[k]},share_of_neg27={_f[k]/27:.4f}" for k in sorted(_f)))
_pair=Counter((int(_sn16[i]),int(_en16[i])) for i in _neg)
print("NEG_PAIR_FREQ "+" ".join(f"first={a},last={b}:runs={c},share_of_neg27={c/27:.4f}"
      for (a,b),c in sorted(_pair.items(),key=lambda kv:(-kv[1],kv[0]))))
# fixed n bins for first and last, neg vs all
for _which,_arr in [("first_n",_sn16),("last_n",_en16)]:
    for _lab,_lo,_hi in [("n11-15",11,15),("n16-20",16,20),("n21-30",21,30),("n31+",31,10**9),
                         ("n11-20_inherited",11,20),("n21+_inherited",21,10**9)]:
        _c=int(sum(1 for i in _neg if _lo<=_arr[i]<=_hi))
        _ca=int(sum(1 for i in range(121) if _lo<=_arr[i]<=_hi))
        print(f"NEG_NBIN {_which} {_lab} neg_runs={_c} share_of_neg27={_c/27:.4f} "
              f"all_runs={_ca} neg_share_within_bin={_c/_ca if _ca else float('nan'):.4f}")
# fixed diff-magnitude bins within negative (descriptive split of inherited negative bins)
for _lab,_lo,_hi in [("diff<=-20",-10**9,-20),("diff-19..-10",-19,-10),("diff-9..-1",-9,-1)]:
    _idx=np.array([i for i in _neg if _lo<=_diff[i]<=_hi])
    print(f"NEG_DIFF_BIN {_lab} runs={len(_idx)} share_of_neg27={len(_idx)/27:.4f} "
          + (f"diff_mean={_diff[_idx].mean():.4f} L_mean={_L16[_idx].mean():.4f} "
             f"first_n_mean={_sn16[_idx].mean():.4f} last_n_mean={_en16[_idx].mean():.4f}"
             if len(_idx) else "diff_mean=nan"))
# whole-day size over all stock-days inside negative runs, by within-run position
_negrec=[]
for i in _neg:
    _s,_a,_b,_L=_rge3[i]
    for _off,_p in enumerate(range(_a,_b+1),start=1):
        _negrec.append(dict(run=int(i),stock=_s,pos=_p,date=big24[_p][1],n=_n[_p],L=_L,offset=_off,
                            cat=("first" if _off==1 else "last" if _off==_L else "middle")))
_posrec=[]
for i in _pos:
    _s,_a,_b,_L=_rge3[i]
    for _off,_p in enumerate(range(_a,_b+1),start=1):
        _posrec.append(dict(run=int(i),stock=_s,pos=_p,date=big24[_p][1],n=_n[_p],L=_L,offset=_off,
                            cat=("first" if _off==1 else "last" if _off==_L else "middle")))
for _lab,_rr in [("negative",_negrec),("positive",_posrec),("all_ge3",_rec)]:
    _v=np.array([r["n"] for r in _rr],float)
    print(f"NDAY_STOCKDAY {_lab} sd={len(_rr)} n_day_mean={_v.mean():.4f} n_day_median={np.median(_v):.1f} "
          f"{_q21(_v)} n_day_sum={int(_v.sum())}")
    for _cat in ("first","middle","last"):
        _g=[r for r in _rr if r["cat"]==_cat]; _vv=np.array([r["n"] for r in _g],float)
        print(f"NDAY_POSITION {_lab} {_cat} sd={len(_g)} share={len(_g)/len(_rr):.4f} "
              f"n_day_mean={_vv.mean():.4f} n_day_median={np.median(_vv):.1f} {_q21(_vv)}")
# per-run inside-run day-size summary for negative runs
_mid=[]; _mxn=[]; _mnn=[]; _mxcat=Counter()
for i in _neg:
    _s,_a,_b,_L=_rge3[i]; _ns=[_n[p] for p in range(_a,_b+1)]
    _mid.append(np.mean(_ns[1:-1])); _mxn.append(max(_ns)); _mnn.append(min(_ns))
    _mp=int(np.argmax(_ns))+1
    _mxcat["first" if _mp==1 else "last" if _mp==_L else "middle"]+=1
print(f"NEG_INSIDE middle_n_mean_of_run_means={np.mean(_mid):.4f} middle_n_median={np.median(_mid):.4f} "
      f"max_n_inside_mean={np.mean(_mxn):.4f} max_n_inside_median={np.median(_mxn):.1f} "
      f"min_n_inside_mean={np.mean(_mnn):.4f} min_n_inside_median={np.median(_mnn):.1f} "
      f"maxn_at_first={_mxcat['first']} maxn_middle={_mxcat['middle']} maxn_at_last={_mxcat['last']} "
      f"(argmax first occurrence on ties)")
# distinct large days touched by negative runs (first / last / any position)
for _lab,_poss in [("first_day",[_rge3[i][1] for i in _neg]),
                   ("last_day",[_rge3[i][2] for i in _neg]),
                   ("any_position_day",[r["pos"] for r in _negrec])]:
    _f=Counter(_poss)
    print(f"NEG_DAYS {_lab} distinct_days={len(_f)}/29 total_touches={sum(_f.values())} "
          +" ".join(f"{big24[p][1]}(pos{p},n={_n[p]}):runs_or_sd={_f[p]}"
                     for p in sorted(_f,key=lambda p:(-_f[p],p))))
_spanpair=Counter((big24[_rge3[i][1]][1],big24[_rge3[i][2]][1]) for i in _neg)
print("NEG_SPAN_FREQ "+" ".join(f"{a}..{b}:runs={c},share_of_neg27={c/27:.4f}"
      for (a,b),c in sorted(_spanpair.items(),key=lambda kv:(-kv[1],kv[0]))))
# start/end month composition
for _lab,_poss in [("start",[_rge3[i][1] for i in _neg]),("end",[_rge3[i][2] for i in _neg])]:
    _f=Counter(big24[p][1][:7] for p in _poss)
    print(f"NEG_MONTH {_lab} "+" ".join(f"{k}:runs={_f[k]},share_of_neg27={_f[k]/27:.4f}" for k in sorted(_f)))
# boundary split within negative vs all
for _lab,_m in [("starts_pos0",np.array([_rge3[i][1]==0 for i in range(121)])),
                ("ends_pos28",np.array([_rge3[i][2]==28 for i in range(121)])),
                ("either_boundary",np.array([_rge3[i][1]==0 or _rge3[i][2]==28 for i in range(121)])),
                ("neither_boundary",np.array([not(_rge3[i][1]==0 or _rge3[i][2]==28) for i in range(121)]))]:
    _idx=np.where(_m&(_diff<0))[0]; _all=np.where(_m)[0]
    print(f"NEG_BOUNDARY {_lab} neg_runs={len(_idx)} share_of_neg27={len(_idx)/27:.4f} "
          f"all_runs={len(_all)} neg_share_within={len(_idx)/len(_all) if len(_all) else float('nan'):.4f}")
# stock overlap between sign groups
_ns=set(_rge3[i][0] for i in _neg); _ps=set(_rge3[i][0] for i in _pos); _zs=set(_rge3[i][0] for i in _zero)
print(f"NEG_STOCKS unique_neg={len(_ns)} unique_pos={len(_ps)} unique_zero={len(_zs)} "
      f"neg_and_pos={len(_ns&_ps)} neg_only={len(_ns-_ps-_zs)} "
      f"neg_runs_per_unique_stock={27/len(_ns):.4f} "
      f"max_neg_runs_one_stock={max(Counter(_rge3[i][0] for i in _neg).values())}")
print(f"IDENTITY1721 neg_plus_pos_plus_zero={len(_neg)+len(_pos)+len(_zero)} must=121 "
      f"neg_Lgroup_sum={sum(int(sum(1 for i in _neg if lo<=_L16[i]<=hi)) for lo,hi in [(3,3),(4,4),(5,5),(6,10**9)])} must=27 "
      f"neg_stockdays={len(_negrec)} pos_stockdays={len(_posrec)} "
      f"neg_plus_pos_plus_zero_stockdays={len(_negrec)+len(_posrec)+int(_L16[_zero].sum())} must=502 "
      f"neg_first_sum_minus_last_sum={int(_sn16[_neg].sum()-_en16[_neg].sum())} "
      f"neg_diff_sum={int(_diff[_neg].sum())} "
      f"match={len(_neg)+len(_pos)+len(_zero)==121 and len(_negrec)+len(_posrec)+int(_L16[_zero].sum())==502 and int(_diff[_neg].sum())==int(_sn16[_neg].sum()-_en16[_neg].sum())}")
print("NOTE1721 description only: negative runs share large days/stocks and are not independent; "
      "diff/first/last n are whole-large-day candidate counts, not within-run counts; "
      "boundary runs truncated by 29-day set, true length unverified; no rule, no threshold "
      "sweep, no passing verdict; industry unverified")

# ---------- 1726: the two large-day pairs inside 1721 negative runs ----------
print("DEF1726 subset = 1721 negative runs with (first_n,last_n) in {(35,55),(62,72)} "
      "(8+8 of 27). Composition only: start/end dates and positions, run length L, "
      "whole-day n path, boundary truncation, stock codes/prefix/last-digit parity, "
      "overlap between pairs and with other negative/positive/zero L>=3 runs and all "
      "348 runs / 801 stock-days. Rest-of-negative (11) shown only as accounting "
      "comparison. No rule, no threshold sweep, no passing verdict; industry unverified.")
_pair26=Counter((int(_sn16[i]),int(_en16[i])) for i in _neg)
_ok1721=(len(_neg)==27 and int(sum(1 for i in _neg if _L16[i]==3))==22
         and round(float(sum(1 for i in _neg if _L16[i]==3)/27),4)==0.8148
         and round(float(_sn16[_neg].mean()),4)==34.1852
         and round(float(_en16[_neg].mean()),4)==46.7037
         and _pair26[(35,55)]==8 and _pair26[(62,72)]==8
         and round((_pair26[(35,55)]+_pair26[(62,72)])/27,4)==0.5926
         and int(_L16[_neg].sum())==101)
print(f"ANCHOR1721 neg_runs={len(_neg)} must=27 neg_L3={int(sum(1 for i in _neg if _L16[i]==3))} must=22 "
      f"neg_L3_share={sum(1 for i in _neg if _L16[i]==3)/27:.4f} must=0.8148 "
      f"first_n_mean={_sn16[_neg].mean():.4f} must=34.1852 last_n_mean={_en16[_neg].mean():.4f} must=46.7037 "
      f"pair35_55={_pair26[(35,55)]} must=8 pair62_72={_pair26[(62,72)]} must=8 "
      f"two_pair_share={(_pair26[(35,55)]+_pair26[(62,72)])/27:.4f} must=0.5926 "
      f"neg_stockdays={int(_L16[_neg].sum())} must=101 match={_ok1721}")
if not _ok1721:
    print("STOP 1721 anchor mismatch; 1726 NOT read"); raise SystemExit(1)
_A26=[i for i in _neg if int(_sn16[i])==35 and int(_en16[i])==55]
_B26=[i for i in _neg if int(_sn16[i])==62 and int(_en16[i])==72]
_R26=[i for i in _neg if i not in set(_A26)|set(_B26)]
_U26=_A26+_B26
def _freq26(items):
    f=Counter(items); return " ".join(f"{k}:{f[k]}" for k in sorted(f,key=lambda k:(-f[k],str(k))))
def _grp26(lab,idx):
    idx=list(idx); sd=int(_L16[idx].sum()) if idx else 0
    stocks=[_rge3[i][0] for i in idx]
    print(f"PAIR1726 {lab} runs={len(idx)} share_of_neg27={len(idx)/27:.4f} share_of_121={len(idx)/121:.4f} "
          f"stockdays={sd} share_of_neg101={sd/101:.4f} share_of_502={sd/502:.4f} "
          f"L_mean={_L16[idx].mean():.4f} L_median={np.median(_L16[idx]):.1f} L_min={int(_L16[idx].min())} L_max={int(_L16[idx].max())} "
          f"diff_mean={_diff[idx].mean():.4f} diff_values={_freq26(int(_diff[i]) for i in idx)} "
          f"unique_stocks={len(set(stocks))} starts_pos0={sum(1 for i in idx if _rge3[i][1]==0)} "
          f"ends_pos28={sum(1 for i in idx if _rge3[i][2]==28)}")
    print(f"PAIR1726_L {lab} "+_freq26(f"L={int(_L16[i])}" for i in idx))
    print(f"PAIR1726_START {lab} "+_freq26(f"{big24[_rge3[i][1]][1]}(pos{_rge3[i][1]},n={_n[_rge3[i][1]]})" for i in idx))
    print(f"PAIR1726_END {lab} "+_freq26(f"{big24[_rge3[i][2]][1]}(pos{_rge3[i][2]},n={_n[_rge3[i][2]]})" for i in idx))
    print(f"PAIR1726_SPAN {lab} "+_freq26(f"{big24[_rge3[i][1]][1]}..{big24[_rge3[i][2]][1]}(pos{_rge3[i][1]}-{_rge3[i][2]},L={int(_L16[i])})" for i in idx))
    print(f"PAIR1726_NPATH {lab} "+_freq26("-".join(str(_n[p]) for p in range(_rge3[i][1],_rge3[i][2]+1)) for i in idx))
    print(f"PAIR1726_DATEPATH {lab} "+_freq26(">".join(big24[p][1] for p in range(_rge3[i][1],_rge3[i][2]+1)) for i in idx))
    codes=sorted(syms[s] for s in set(stocks))
    print(f"PAIR1726_STOCKS {lab} unique={len(codes)} codes={','.join(codes)}")
    print(f"PAIR1726_PREFIX {lab} exchange="+_freq26(c[:2] for c in codes)
          +" code3="+_freq26(c[-6:][:3] for c in codes)
          +" lastdigit_parity="+_freq26("odd" if int(c[-1])%2 else "even" for c in codes)
          +" lastdigit="+_freq26(c[-1] for c in codes))
    # share of each touched large day's whole candidate count contributed by these runs
    touch=Counter()
    for i in idx:
        for p in range(_rge3[i][1],_rge3[i][2]+1): touch[p]+=1
    print(f"PAIR1726_DAYSHARE {lab} distinct_days={len(touch)}/29 "+" ".join(
        f"{big24[p][1]}(pos{p},n={_n[p]}):runs_sd={touch[p]},share_of_day={touch[p]/_n[p]:.4f}"
        for p in sorted(touch)))
    # maximality check: presence in adjacent large day (0 expected except boundary)
    prev_in=sum(1 for i in idx if _rge3[i][1]>0 and _rge3[i][0] in sets24[_rge3[i][1]-1])
    next_in=sum(1 for i in idx if _rge3[i][2]<28 and _rge3[i][0] in sets24[_rge3[i][2]+1])
    print(f"PAIR1726_ADJACENT {lab} in_prev_large_day={prev_in} in_next_large_day={next_in} "
          f"(maximal-run definition; pos0/pos28 side unverified outside 29-day set)")
for _lab,_idx in [("A_first35_last55",_A26),("B_first62_last72",_B26),
                  ("union_two_pairs",_U26),("rest_negative11",_R26)]:
    _grp26(_lab,_idx)
# overlaps
_sA=set(_rge3[i][0] for i in _A26); _sB=set(_rge3[i][0] for i in _B26)
_sR=set(_rge3[i][0] for i in _R26); _sPos=set(_rge3[i][0] for i in _pos); _sZero=set(_rge3[i][0] for i in _zero)
for _lab,_ss,_other in [("A",_sA,_sB|_sR|_sPos|_sZero),("B",_sB,_sA|_sR|_sPos|_sZero),
                        ("union",_sA|_sB,_sR|_sPos|_sZero),("rest",_sR,_sA|_sB|_sPos|_sZero)]:
    print(f"OVERLAP1726 {_lab} unique={len(_ss)} also_in_other_pair={len(_ss&(_sB if _lab=='A' else _sA if _lab=='B' else set()))} "
          f"also_in_rest_neg={len(_ss&_sR) if _lab in ('A','B','union') else 0} also_in_positive={len(_ss&_sPos)} "
          f"also_in_zero={len(_ss&_sZero)} only_in_this_group_among_ge3={len(_ss-_other)} "
          f"codes_also_positive={','.join(sorted(syms[s] for s in _ss&_sPos)) or 'none'} "
          f"codes_also_rest_neg={(','.join(sorted(syms[s] for s in (_ss&_sR))) or 'none') if _lab in ('A','B','union') else 'none'}")
print(f"OVERLAP1726 A_intersect_B={len(_sA&_sB)} codes={','.join(sorted(syms[s] for s in _sA&_sB)) or 'none'} "
      f"union_unique={len(_sA|_sB)} neg_unique_total={len(_sA|_sB|_sR)}")
# per-stock detail for the 16 runs: other runs / total presence in 29 large days
_ge3_by_stock=Counter(_rge3[i][0] for i in range(121))
_neg_by_stock=Counter(_rge3[i][0] for i in _neg)
_pos_by_stock=Counter(_rge3[i][0] for i in _pos)
_allrun_by_stock=Counter(r[0] for r in runs)
_k_by_stock={s:sum(1 for st in sets24 if s in st) for s in _sA|_sB|_sR}
for _lab,_idx in [("A_first35_last55",_A26),("B_first62_last72",_B26)]:
    for i in sorted(_idx,key=lambda i:syms[_rge3[i][0]]):
        s,a,b,L=_rge3[i]
        print(f"RUN1726 {_lab} {syms[s]} L={L} {big24[a][1]}(pos{a},n={_n[a]})..{big24[b][1]}(pos{b},n={_n[b]}) "
              f"npath={'-'.join(str(_n[p]) for p in range(a,b+1))} "
              f"ge3_runs_this_stock={_ge3_by_stock[s]} neg_runs_this_stock={_neg_by_stock[s]} "
              f"pos_runs_this_stock={_pos_by_stock[s]} all348_runs_this_stock={_allrun_by_stock[s]} "
              f"big29_stockdays_this_stock={_k_by_stock[s]}")
    _ks=[_k_by_stock[_rge3[i][0]] for i in _idx]
    _gr=[_ge3_by_stock[_rge3[i][0]] for i in _idx]
    print(f"STOCKHIST1726 {_lab} big29_stockdays_per_stock mean={np.mean(_ks):.4f} median={np.median(_ks):.1f} "
          f"values={_freq26(_ks)} ge3_runs_per_stock mean={np.mean(_gr):.4f} values={_freq26(_gr)} "
          f"stocks_with_other_ge3_run={sum(1 for i in _idx if _ge3_by_stock[_rge3[i][0]]>1)}/{len(_idx)}")
_id26=(len(_A26)==8 and len(_B26)==8 and len(_R26)==11
       and len(_A26)+len(_B26)+len(_R26)==27
       and int(_L16[_A26].sum()+_L16[_B26].sum()+_L16[_R26].sum())==101
       and len(set(_A26)&set(_B26))==0)
print(f"IDENTITY1726 A={len(_A26)} B={len(_B26)} rest={len(_R26)} sum={len(_A26)+len(_B26)+len(_R26)} must=27 "
      f"stockdays A={int(_L16[_A26].sum())} B={int(_L16[_B26].sum())} rest={int(_L16[_R26].sum())} "
      f"sum={int(_L16[_A26].sum()+_L16[_B26].sum()+_L16[_R26].sum())} must=101 "
      f"A_B_run_overlap={len(set(_A26)&set(_B26))} match={_id26}")
print("NOTE1726 description only: two pairs share large days (and possibly stocks), not independent; "
      "first/last n are whole-large-day candidate counts, not within-run counts; pos0 runs truncated "
      "by 29-day set, true length unverified; code prefix/parity are not industry; industry unverified; "
      "no rule, no threshold sweep, no passing verdict")

# ---------- 1731: shared-stock composition of the two 1726 pairs ----------
print("DEF1731 subset = 1726 two pairs (A first35->last55 8 runs, B first62->"
      "last72 8 runs; 16 runs / 15 unique stocks). Shared stock = the single "
      "stock in both pairs; this item describes only its appearances in the "
      "29 large days (positions/dates/whole-day n, run assignment among all "
      "348 runs, gaps between appearances and between its two pair runs, "
      "co-presence with the other 14 pair stocks), plus accounting contrast "
      "with the 14 single-pair stocks. Description only, no rule, no "
      "threshold sweep, no passing verdict; industry unverified.")
_sh31 = _sA & _sB
_sh_code31 = sorted(syms[s] for s in _sh31)
_aL31 = Counter(int(_L16[i]) for i in _A26); _bL31 = Counter(int(_L16[i]) for i in _B26)
_sh_stock31 = next(iter(_sh31)) if len(_sh31) == 1 else None
_ok1726 = (len(_A26) == 8 and len(_B26) == 8 and len(_U26) == 16
           and len(_sA | _sB) == 15 and _sh_code31 == ["sz002789"]
           and _aL31 == Counter({3: 7, 9: 1}) and _bL31 == Counter({3: 8})
           and all(big24[_rge3[i][1]][1] == "2024-03-28"
                   and big24[_rge3[i][2]][1] == "2024-04-09" for i in _B26)
           and syms[_rge3[[i for i in _A26 if int(_L16[i]) == 9][0]][0]] == "sh600193"
           and int(_L16[_U26].sum()) == 54
           and _ge3_by_stock[_sh_stock31] == 2 and _neg_by_stock[_sh_stock31] == 2
           and _allrun_by_stock[_sh_stock31] == 3 and _k_by_stock[_sh_stock31] == 7)
print(f"ANCHOR1726 A_runs={len(_A26)} B_runs={len(_B26)} union_runs={len(_U26)} "
      f"union_unique={len(_sA|_sB)} must=15 intersect={len(_sh31)} codes={','.join(_sh_code31)} "
      f"must=sz002789 A_L={dict(sorted(_aL31.items()))} must={{3:7,9:1}} "
      f"B_L={dict(sorted(_bL31.items()))} must={{3:8}} B_span=2024-03-28..2024-04-09 "
      f"A_L9_stock=sh600193 union_stockdays={int(_L16[_U26].sum())} must=54 "
      f"shared_ge3_runs={_ge3_by_stock[_sh_stock31]} shared_neg_runs={_neg_by_stock[_sh_stock31]} "
      f"shared_all348_runs={_allrun_by_stock[_sh_stock31]} shared_big29_stockdays={_k_by_stock[_sh_stock31]} "
      f"match={_ok1726}")
if not _ok1726:
    print("STOP 1726 anchor mismatch; 1731 NOT read"); raise SystemExit(1)

_s31 = _sh_stock31
_pos31 = sorted(pos_of[_s31])
_runs31 = sorted([r for r in runs if r[0] == _s31], key=lambda r: r[1])
# which pair (if any) each of its runs belongs to, by (start,end) of pair runs
_pair_span31 = {}
for _lab, _idx in [("A", _A26), ("B", _B26)]:
    for _i in _idx:
        if _rge3[_i][0] == _s31:
            _pair_span31[(_rge3[_i][1], _rge3[_i][2])] = _lab
print(f"SHARED1731 code={syms[_s31]} exchange={syms[_s31][:2]} code3={syms[_s31][-6:][:3]} "
      f"lastdigit={syms[_s31][-1]} parity={'odd' if int(syms[_s31][-1])%2 else 'even'} "
      f"pair_runs=2/16 share_of_pair_runs={2/16:.4f} pair_stockdays=6/54 "
      f"share_of_pair_stockdays={6/54:.4f} big29_stockdays={len(_pos31)}/801 "
      f"share_of_801={len(_pos31)/801:.4f} present_days={len(_pos31)}/29 "
      f"present_share={len(_pos31)/29:.4f} all348_runs={len(_runs31)} "
      f"ge3_runs={_ge3_by_stock[_s31]} neg_runs={_neg_by_stock[_s31]} "
      f"pos_runs={_pos_by_stock[_s31]} presence_vector29="
      + "".join("1" if p in _pos31 else "0" for p in range(29)))
# accounting: 16 runs -> 15 unique, the duplicate is exactly this stock
_aonly31, _bonly31 = _sA - _sB, _sB - _sA
print(f"ACCOUNT1731 A_only_stocks={len(_aonly31)} B_only_stocks={len(_bonly31)} "
      f"shared_stocks={len(_sh31)} unique_total={len(_aonly31)+len(_bonly31)+len(_sh31)} must=15 "
      f"runs_per_unique_mean={16/15:.4f} duplicate_extra_runs={16-15} "
      f"shared_share_of_unique={1/15:.4f} aonly_codes={','.join(sorted(syms[s] for s in _aonly31))} "
      f"bonly_codes={','.join(sorted(syms[s] for s in _bonly31))}")
# its runs, chronological
for _j, (_st, _a, _b, _L) in enumerate(_runs31):
    _lab = _pair_span31.get((_a, _b), "other")
    print(f"SHARED_RUN1731 idx={_j} group={_lab} L={_L} {big24[_a][1]}(pos{_a},n={_n[_a]}).."
          f"{big24[_b][1]}(pos{_b},n={_n[_b]}) npath={'-'.join(str(_n[p]) for p in range(_a,_b+1))} "
          f"first_minus_last_n={_n[_a]-_n[_b]} cal_days_span={(_dates[_b]-_dates[_a]).days} "
          f"trading_days_span={_tidx[_b]-_tidx[_a]} touches_pos0={_a==0} touches_pos28={_b==28}")
# each appearance
_run_of_pos31 = {}
for _j, (_st, _a, _b, _L) in enumerate(_runs31):
    for _p in range(_a, _b+1):
        _run_of_pos31[_p] = (_j, _pair_span31.get((_a, _b), "other"), _p-_a+1, _L)
_others31 = (_sA | _sB) - {_s31}
for _p in _pos31:
    _j, _lab, _off, _L = _run_of_pos31[_p]
    _co = sorted(syms[s] for s in _others31 if s in sets24[_p])
    print(f"SHARED_APPEAR1731 pos={_p} date={big24[_p][1]} n_day={_n[_p]} "
          f"share_of_day={1/_n[_p]:.4f} run_idx={_j} group={_lab} offset={_off}/{_L} "
          f"other_pair_stocks_present={len(_co)}/14 co_codes={','.join(_co) or 'none'}")
# gaps between consecutive appearances
for _a, _b in zip(_pos31, _pos31[1:]):
    print(f"SHARED_GAP1731 pos{_a}({big24[_a][1]})->pos{_b}({big24[_b][1]}) "
          f"gap_big={_b-_a} missed_big={_b-_a-1} gap_cal_days={(_dates[_b]-_dates[_a]).days} "
          f"gap_trading_days={_tidx[_b]-_tidx[_a]} same_run={_run_of_pos31[_a][0]==_run_of_pos31[_b][0]}")
# between its two pair runs specifically
_pr31 = sorted([r for r in _runs31 if (r[1], r[2]) in _pair_span31], key=lambda r: r[1])
_between31 = [p for p in range(_pr31[0][2]+1, _pr31[1][1])]
print(f"SHARED_BETWEEN_PAIRS1731 first_pair={_pair_span31[(_pr31[0][1],_pr31[0][2])]} "
      f"ends={big24[_pr31[0][2]][1]}(pos{_pr31[0][2]}) second_pair="
      f"{_pair_span31[(_pr31[1][1],_pr31[1][2])]} starts={big24[_pr31[1][1]][1]}(pos{_pr31[1][1]}) "
      f"intervening_big_days={len(_between31)} "
      f"intervening_present={sum(1 for p in _between31 if p in _pos31)} "
      f"intervening_absent={sum(1 for p in _between31 if p not in _pos31)} "
      f"present_positions={','.join(str(p) for p in _between31 if p in _pos31) or 'none'} "
      f"cal_days_end_to_start={(_dates[_pr31[1][1]]-_dates[_pr31[0][2]]).days} "
      f"trading_days_end_to_start={_tidx[_pr31[1][1]]-_tidx[_pr31[0][2]]}")
# month split of its appearances
_mo31 = Counter(big24[p][1][:7] for p in _pos31)
print("SHARED_MONTH1731 " + " ".join(
    f"{m}:appearances={_mo31[m]},share={_mo31[m]/len(_pos31):.4f}" for m in sorted(_mo31))
    + f" months_present={len(_mo31)}")
# co-presence summary with the other 14
_co_days31 = {s: sum(1 for p in _pos31 if s in sets24[p]) for s in _others31}
_co_met31 = {s: c for s, c in _co_days31.items() if c > 0}
print(f"SHARED_COPRESENCE1731 other_stocks={len(_others31)} met_on_its_days={len(_co_met31)} "
      f"never_met={len(_others31)-len(_co_met31)} "
      f"co_stockdays_total={sum(_co_days31.values())} "
      f"mean_other_present_per_its_day={sum(_co_days31.values())/len(_pos31):.4f} "
      f"detail=" + " ".join(f"{syms[s]}:{c}" for s, c in
                             sorted(_co_days31.items(), key=lambda kv: (-kv[1], syms[kv[0]]))))
# contrast: the 14 single-pair stocks
for _lab, _ss in [("A_only7", _aonly31), ("B_only7", _bonly31), ("single_pair14", _others31)]:
    _ks = [len(pos_of[s]) for s in _ss]
    _gr = [_ge3_by_stock[s] for s in _ss]
    _ar = [_allrun_by_stock[s] for s in _ss]
    print(f"CONTRAST1731 {_lab} stocks={len(_ss)} pair_runs_each=1 "
          f"big29_stockdays mean={np.mean(_ks):.4f} median={np.median(_ks):.1f} "
          f"min={min(_ks)} max={max(_ks)} values={_freq26(_ks)} "
          f"ge3_runs mean={np.mean(_gr):.4f} values={_freq26(_gr)} "
          f"all348_runs mean={np.mean(_ar):.4f} values={_freq26(_ar)} "
          f"shared_big29_stockdays={len(_pos31)} shared_ge3_runs={_ge3_by_stock[_s31]} "
          f"shared_all348_runs={len(_runs31)}")
# identity checks
_id31 = (len(_pos31) == 7 and sum(r[3] for r in _runs31) == 7
         and sum(1 for r in _runs31 if (r[1], r[2]) in _pair_span31) == 2
         and len(_aonly31) + len(_bonly31) + 1 == 15 and 16 - 15 == 1)
print(f"IDENTITY1731 appearances={len(_pos31)} sum_run_L={sum(r[3] for r in _runs31)} must=7 "
      f"pair_runs_of_shared={sum(1 for r in _runs31 if (r[1],r[2]) in _pair_span31)} must=2 "
      f"unique_7plus7plus1={len(_aonly31)+len(_bonly31)+1} must=15 match={_id31}")
print("NOTE1731 description only: one shared stock, its 7 appearances share "
      "large days with the pair runs and are not independent; B-side run "
      "starts at pos0 and is truncated by the 29-day set, true length "
      "unverified; code prefix/parity are not industry; industry unverified; "
      "no rule, no threshold sweep, no passing verdict")

# ---------- 1736: sz002789 full-course run/gap composition ----------
print("DEF1736 full course of the 1731 shared stock sz002789 in three nested "
      "layers over window 2021-01-04..2026-11-30: (1) big45 = pre-only days "
      "with candidate count n>=11, all years (1696 fixed group; the 2024 "
      "29-day set is its subset); (2) preonly479 = all pre-only days (pre "
      "candidates nonempty, gate off); (3) pre1215 = all pre days (pre "
      "candidates nonempty, gate on or off). Candidate at t = "
      "mask[t-1]&traded[t]&elig[t] (1687 caliber). A run = maximal "
      "consecutive positions in that layer's own sequence where the stock "
      "is a candidate (layer-sequence count, NOT calendar/trading days); "
      "gap_seq = position diff between adjacent appearances, missed = "
      "gap_seq-1, gap_cal/gap_trading = calendar/panel trading-day diffs. "
      "n_day = whole-day candidate count. Description only: no rule, no "
      "threshold sweep (n>=11 inherited fixed), no passing verdict; "
      "industry unverified.")
_ok1731 = (syms[_s31] == "sz002789" and _pos31 == [0, 1, 2, 12, 13, 14, 16]
           and len(_runs31) == 3
           and [(r[1], r[2], r[3]) for r in _runs31] == [(0, 2, 3), (12, 14, 3), (16, 16, 1)]
           and len(_pos31) == 7 and _ge3_by_stock[_s31] == 2
           and _allrun_by_stock[_s31] == 3)
print(f"ANCHOR1731 code={syms[_s31]} must=sz002789 positions29={_pos31} "
      f"must=[0,1,2,12,13,14,16] runs29={[(r[1],r[2],r[3]) for r in _runs31]} "
      f"must=[(0,2,3),(12,14,3),(16,16,1)] appearances={len(_pos31)} must=7 "
      f"ge3_runs={_ge3_by_stock[_s31]} must=2 all348_runs={_allrun_by_stock[_s31]} "
      f"must=3 match={_ok1731}")
if not _ok1731:
    print("STOP 1731 anchor mismatch; 1736 NOT read"); raise SystemExit(1)

_s36 = _s31
# stock-level funnel over the window (context for absences)
_tw = list(range(s0, e0 + 1))
print(f"FUNNEL1736 code={syms[_s36]} window_days={len(_tw)} "
      f"traded_days={int(traded[_tw, _s36].sum())} "
      f"elig_days={int(elig_f[_tw, _s36].sum())} "
      f"mask_signal_days_t={int(mask_f[_tw, _s36].sum())} "
      f"pre_candidate_days={int(sum(1 for i in range(len(tt_all)) if _s36 in set(int(x) for x in pre_idx[i])))} "
      f"isST_days_window={int(ISST[_tw, _s36].sum())} "
      f"luS_days_window={int(luS[_tw, _s36].sum())}")

def _layer36(lab, sel_idx):
    """sel_idx: indices into tt_all forming the layer sequence, chronological."""
    seq = [(p, i, tt_all[i], days[tt_all[i]], len(pre_idx[i]), bool(gate_arr[i]))
           for p, i in enumerate(sel_idx)]
    present = [x for x in seq if _s36 in set(int(v) for v in pre_idx[x[1]])]
    ppos = [x[0] for x in present]
    # runs in layer sequence
    runs36 = []
    if ppos:
        a = b = ppos[0]
        for p in ppos[1:]:
            if p == b + 1:
                b = p
            else:
                runs36.append((a, b)); a = b = p
        runs36.append((a, b))
    L36 = [b - a + 1 for a, b in runs36]
    gaps36 = [(present[j][0], present[j + 1][0],
               present[j + 1][0] - present[j][0],
               (_dt.date.fromisoformat(present[j + 1][3])
                - _dt.date.fromisoformat(present[j][3])).days,
               present[j + 1][2] - present[j][2])
              for j in range(len(present) - 1)]
    nd, k = len(seq), len(present)
    print(f"LAYER1736 {lab} layer_days={nd} appearances={k} "
          f"present_share={k/nd if nd else float('nan'):.4f} absent_days={nd-k} "
          f"runs={len(runs36)} sum_run_L={sum(L36)} "
          f"run_L_mean={np.mean(L36) if L36 else float('nan'):.4f} "
          f"run_L_median={np.median(L36) if L36 else float('nan'):.1f} "
          f"run_L_max={max(L36) if L36 else 0} "
          f"run_L_freq={_freq26(L36) if L36 else 'none'} "
          f"single_runs={sum(1 for x in L36 if x == 1)} "
          f"runs_ge2={sum(1 for x in L36 if x >= 2)} "
          f"runs_ge3={sum(1 for x in L36 if x >= 3)} "
          f"stockdays_in_runs_ge3={sum(x for x in L36 if x >= 3)} "
          f"first={present[0][3] if present else 'none'}(seqpos{ppos[0] if ppos else '-'}) "
          f"last={present[-1][3] if present else 'none'}(seqpos{ppos[-1] if ppos else '-'}) "
          f"leading_absent={ppos[0] if ppos else nd} "
          f"trailing_absent={(nd-1-ppos[-1]) if ppos else nd} "
          f"span_seq={(ppos[-1]-ppos[0]+1) if ppos else 0} "
          f"density_in_span={k/(ppos[-1]-ppos[0]+1) if ppos else float('nan'):.4f}")
    if gaps36:
        gs = np.array([g[2] for g in gaps36], float)
        gc36 = np.array([g[3] for g in gaps36], float)
        gt36 = np.array([g[4] for g in gaps36], float)
        print(f"GAPS1736 {lab} total_gaps={len(gaps36)} must={k-1} "
              f"gap_seq_mean={gs.mean():.4f} gap_seq_median={np.median(gs):.1f} "
              f"gap_seq_p90={np.percentile(gs,90):.1f} gap_seq_max={int(gs.max())} "
              f"gap_seq_freq={_freq26(int(x) for x in gs)} "
              f"consecutive_gap1={int((gs==1).sum())} "
              f"return_after_break_gap_ge2={int((gs>=2).sum())} "
              f"missed_mean={(gs-1).mean():.4f} missed_max={int((gs-1).max())} "
              f"gap_cal_mean={gc36.mean():.4f} gap_cal_median={np.median(gc36):.1f} "
              f"gap_cal_max={int(gc36.max())} "
              f"gap_trading_mean={gt36.mean():.4f} "
              f"gap_trading_median={np.median(gt36):.1f} "
              f"gap_trading_max={int(gt36.max())} "
              f"identity_runs_eq_1_plus_breaks={len(runs36)==1+int((gs>=2).sum()) if k else len(runs36)==0}")
        _mx = max(gaps36, key=lambda g: (g[2], g[3]))
        print(f"GAPMAX1736 {lab} seqpos{_mx[0]}({seq[_mx[0]][3]})->seqpos{_mx[1]}"
              f"({seq[_mx[1]][3]}) gap_seq={_mx[2]} missed={_mx[2]-1} "
              f"gap_cal_days={_mx[3]} gap_trading_days={_mx[4]}")
    # n_day on present days
    if present:
        nv = np.array([x[4] for x in present], float)
        print(f"NDAY1736 {lab} present_n_mean={nv.mean():.4f} "
              f"present_n_median={np.median(nv):.1f} present_n_min={int(nv.min())} "
              f"present_n_max={int(nv.max())} "
              f"share_of_day_sum={float((1.0/nv).sum()):.4f} "
              f"share_of_day_mean={float((1.0/nv).mean()):.4f} "
              f"gate_on_present={sum(1 for x in present if x[5])} "
              f"gate_off_present={sum(1 for x in present if not x[5])}")
    # by year
    for y in range(2021, 2027):
        ys = [x for x in seq if int(x[3][:4]) == y]
        yp = [x for x in present if int(x[3][:4]) == y]
        yruns = [b - a + 1 for a, b in runs36
                 if int(seq[a][3][:4]) == y]
        print(f"YEAR1736 {lab} {y} layer_days={len(ys)} appearances={len(yp)} "
              f"present_share={len(yp)/len(ys) if ys else float('nan'):.4f} "
              f"share_of_all_appearances={len(yp)/k if k else float('nan'):.4f} "
              f"runs_starting_in_year={len(yruns)} "
              f"run_L_of_those={_freq26(yruns) if yruns else 'none'}")
    # run list
    for j, (a, b) in enumerate(runs36):
        print(f"RUN1736 {lab} idx={j} L={b-a+1} seqpos{a}..{b} "
              f"{seq[a][3]}..{seq[b][3]} "
              f"npath={'-'.join(str(seq[p][4]) for p in range(a,b+1))} "
              f"cal_span={(_dt.date.fromisoformat(seq[b][3])-_dt.date.fromisoformat(seq[a][3])).days} "
              f"trading_span={seq[b][2]-seq[a][2]} "
              f"touches_seq_start={a==0} touches_seq_end={b==nd-1}")
    # appearance dates by year (compact)
    for y in range(2021, 2027):
        yp = [x for x in present if int(x[3][:4]) == y]
        if yp:
            print(f"APPEAR1736 {lab} {y} count={len(yp)} " + " ".join(
                f"{x[3]}(seq{x[0]},n={x[4]})" for x in yp))
    return seq, present, runs36, gaps36

_big45_idx = [i for i in range(len(tt_all))
              if groups["pre_only"][i] and len(pre_idx[i]) >= 11]
_preonly_idx = [i for i in range(len(tt_all)) if groups["pre_only"][i]]
_pre_idx_all = [i for i in range(len(tt_all)) if pre_arr[i]]
_overlap_idx = [i for i in range(len(tt_all)) if groups["overlap"][i]]
print(f"LAYER_SIZES1736 big45={len(_big45_idx)} must=45 "
      f"preonly={len(_preonly_idx)} must=479 pre={len(_pre_idx_all)} must=1215 "
      f"overlap={len(_overlap_idx)} must=736 "
      f"match={len(_big45_idx)==45 and len(_preonly_idx)==479 and len(_pre_idx_all)==1215 and len(_overlap_idx)==736}")
if not (len(_big45_idx) == 45 and len(_preonly_idx) == 479
        and len(_pre_idx_all) == 1215):
    print("STOP layer size mismatch; 1736 NOT read"); raise SystemExit(1)
_seq45, _pres45, _runs45, _gaps45 = _layer36("big45", _big45_idx)
_seq479, _pres479, _runs479, _gaps479 = _layer36("preonly479", _preonly_idx)
_seq1215, _pres1215, _runs1215, _gaps1215 = _layer36("pre1215", _pre_idx_all)

# nesting / subset identities and where the 2024-29 seven sit in the full course
_d45 = [x[3] for x in _pres45]; _d479 = [x[3] for x in _pres479]
_d1215 = [x[3] for x in _pres1215]
_d29 = [big24[p][1] for p in _pos31]
print(f"NEST1736 appearances big45={len(_d45)} preonly479={len(_d479)} "
      f"pre1215={len(_d1215)} big45_subset_preonly={set(_d45)<=set(_d479)} "
      f"preonly_subset_pre={set(_d479)<=set(_d1215)} "
      f"gate_on_appearances={len(_d1215)-len(_d479)} "
      f"big29_seven={_d29} seven_subset_big45={set(_d29)<=set(_d45)} "
      f"big45_outside_2024_29={[d for d in _d45 if d not in set(_d29)]} "
      f"big45_before_2024-03-28={[d for d in _d45 if d < '2024-03-28']} "
      f"big45_after_2024-08-23={[d for d in _d45 if d > '2024-08-23']}")
# truncation check: neighbours of the 2024-29 block inside big45 sequence
_p29_in45 = [x[0] for x in _seq45 if x[3] in {dt for _, dt, _ in big24}]
print(f"BLOCK1736 big29_seqpos_in_big45={min(_p29_in45)}..{max(_p29_in45)} "
      f"count={len(_p29_in45)} contiguous={_p29_in45==list(range(min(_p29_in45),max(_p29_in45)+1))} "
      f"prev_big_day={_seq45[min(_p29_in45)-1][3] if min(_p29_in45)>0 else 'none'}"
      f"(n={_seq45[min(_p29_in45)-1][4] if min(_p29_in45)>0 else '-'},"
      f"present={_seq45[min(_p29_in45)-1][3] in set(_d45) if min(_p29_in45)>0 else '-'}) "
      f"next_big_day={_seq45[max(_p29_in45)+1][3] if max(_p29_in45)<44 else 'none'}"
      f"(n={_seq45[max(_p29_in45)+1][4] if max(_p29_in45)<44 else '-'},"
      f"present={_seq45[max(_p29_in45)+1][3] in set(_d45) if max(_p29_in45)<44 else '-'})")
# gap list for big45 (the direct full-course extension of the 1731 gaps)
for _a, _b, _g, _gc, _gt in _gaps45:
    print(f"GAP45_1736 seqpos{_a}({_seq45[_a][3]})->seqpos{_b}({_seq45[_b][3]}) "
          f"gap_big={_g} missed_big={_g-1} gap_cal_days={_gc} "
          f"gap_trading_days={_gt} same_run={_g==1}")
_id36 = (set(_d45) <= set(_d479) <= set(_d1215)
         and set(_d29) <= set(_d45) and len(_d29) == 7
         and sum(b - a + 1 for a, b in _runs45) == len(_d45)
         and sum(b - a + 1 for a, b in _runs479) == len(_d479)
         and sum(b - a + 1 for a, b in _runs1215) == len(_d1215))
print(f"IDENTITY1736 nesting_ok={set(_d45)<=set(_d479)<=set(_d1215)} "
      f"seven_in_big45={set(_d29)<=set(_d45)} "
      f"sum_run_L big45={sum(b-a+1 for a,b in _runs45)}={len(_d45)} "
      f"preonly479={sum(b-a+1 for a,b in _runs479)}={len(_d479)} "
      f"pre1215={sum(b-a+1 for a,b in _runs1215)}={len(_d1215)} match={_id36}")
print("NOTE1736 description only: one stock, appearances in nested layers "
      "share days and are not independent; run length counts layer-sequence "
      "positions, not calendar days; layers are truncated by the "
      "2021-01-04..2026-11-30 window, outside-window appearances "
      "unverified; code prefix/parity are not industry; industry "
      "unverified; no rule, no threshold sweep, no passing verdict")
# ---------- 1741: composition of the 6 extra (gate-on) pre-layer appearances ----------
print("DEF1741 extra = sz002789 appearances in pre1215 layer with gate on "
      "(above[t-1]=True), i.e. pre1215 appearances minus the 7 gate-off "
      "appearances shared with big45/preonly479 (1736). seq = 0-based "
      "position in the pre1215 sequence (1736 caliber); run idx = 0-based "
      "index of the pre1215 run (RUN1736 idx), offset = 1-based position "
      "inside that run; n = whole-day pre candidate count; intervals to "
      "adjacent gate-off appearances are given as pre-seq diff (missed = "
      "diff-1 pre positions between), calendar-day diff and panel "
      "trading-day diff. Description only: no rule, no threshold sweep "
      "(n>=11 inherited fixed from 1691/1696, counted descriptively only), "
      "no passing verdict; industry unverified.")
# anchor first: 1731 anchor + 1736 layer sizes/identity + exact extra/gate-off
# lists and pre run lengths from 1736 must reproduce before composition is read
_extra41 = [x for x in _pres1215 if x[5]]
_off41 = [x for x in _pres1215 if not x[5]]
_run_of41 = {}
for _j41, (_a41, _b41) in enumerate(_runs1215):
    for _p41 in range(_a41, _b41 + 1):
        _run_of41[_p41] = (_j41, _p41 - _a41 + 1, _b41 - _a41 + 1)
_must_extra41 = [("2024-04-02", 632, 92), ("2024-04-03", 633, 90),
                 ("2024-04-08", 634, 77), ("2025-03-04", 838, 18),
                 ("2025-03-05", 839, 20), ("2025-03-19", 849, 10)]
_must_off41 = [("2024-03-28", 629, 62), ("2024-03-29", 630, 72),
               ("2024-04-09", 635, 72), ("2024-07-04", 688, 35),
               ("2024-07-05", 689, 31), ("2024-07-08", 690, 55),
               ("2024-07-10", 692, 23)]
_got_extra41 = [(x[3], x[0], x[4]) for x in _extra41]
_got_off41 = [(x[3], x[0], x[4]) for x in _off41]
_L41 = [b - a + 1 for a, b in _runs1215]
_ok41 = (_ok1731 and _id36
         and len(_seq45) == 45 and len(_seq479) == 479
         and len(_seq1215) == 1215 and len(_overlap_idx) == 736
         and _got_extra41 == _must_extra41 and _got_off41 == _must_off41
         and _L41 == [2, 4, 3, 1, 2, 1]
         and len(_extra41) + len(_off41) == len(_pres1215) == 13
         and not ({x[3] for x in _extra41} & {x[3] for x in _off41})
         and {x[3] for x in _extra41} | {x[3] for x in _off41} == set(_d1215)
         and [x[3] for x in _off41] == _d479 == _d45)
print(f"ANCHOR1741_BASE anchor1731={_ok1731} identity1736={_id36} "
      f"layer_sizes big45={len(_seq45)} preonly={len(_seq479)} "
      f"pre={len(_seq1215)} overlap={len(_overlap_idx)} "
      f"must=45/479/1215/736 match={len(_seq45)==45 and len(_seq479)==479 and len(_seq1215)==1215 and len(_overlap_idx)==736}")
print(f"ANCHOR1741 extra={_got_extra41} must={_must_extra41} "
      f"gate_off={_got_off41} must={_must_off41} pre_run_L={_L41} "
      f"must=[2,4,3,1,2,1] extra_plus_off={len(_extra41)}+{len(_off41)}=13 "
      f"disjoint_union_pre={not ({x[3] for x in _extra41} & {x[3] for x in _off41}) and {x[3] for x in _extra41} | {x[3] for x in _off41} == set(_d1215)} "
      f"off_eq_preonly_eq_big45={[x[3] for x in _off41]==_d479==_d45} match={_ok41}")
if not _ok41:
    print("STOP 1741 anchor mismatch; extra-six composition NOT read")
    raise SystemExit(1)

def _iv41(x, y):
    """interval from appearance tuple x to y (y later): seq/cal/trading."""
    return (y[0] - x[0], (_dt.date.fromisoformat(y[3])
            - _dt.date.fromisoformat(x[3])).days, y[2] - x[2])

# full 13-appearance pre sequence, annotated (context for the extra six)
for _x41 in _pres1215:
    _j41, _off41p, _Lx41 = _run_of41[_x41[0]]
    print(f"PRE13_1741 seq{_x41[0]} date={_x41[3]} n={_x41[4]} "
          f"gate={'on' if _x41[5] else 'off'} "
          f"kind={'extra' if _x41[5] else 'gate_off'} "
          f"run_idx={_j41} offset={_off41p}/{_Lx41}")
# per-extra detail: run membership, neighbours in pre sequence, adjacent gate-off
for _k41, _x41 in enumerate(_extra41):
    _j41, _off41p, _Lx41 = _run_of41[_x41[0]]
    _run_members41 = [_seq1215[p] for p in range(_runs1215[_j41][0],
                                                  _runs1215[_j41][1] + 1)]
    _n_extra_run41 = sum(1 for m in _run_members41 if m[5])
    _prev_off41 = [y for y in _off41 if y[0] < _x41[0]]
    _next_off41 = [y for y in _off41 if y[0] > _x41[0]]
    if _prev_off41:
        _g41 = _iv41(_prev_off41[-1], _x41)
        _prev_s41 = (f"prev_gate_off={_prev_off41[-1][3]}(seq{_prev_off41[-1][0]},"
                     f"n={_prev_off41[-1][4]}) seq_diff={_g41[0]} "
                     f"missed_pre={_g41[0]-1} cal_diff={_g41[1]} "
                     f"trading_diff={_g41[2]}")
    else:
        _prev_s41 = "prev_gate_off=none"
    if _next_off41:
        _g41 = _iv41(_x41, _next_off41[0])
        _next_s41 = (f"next_gate_off={_next_off41[0][3]}(seq{_next_off41[0][0]},"
                     f"n={_next_off41[0][4]}) seq_diff={_g41[0]} "
                     f"missed_pre={_g41[0]-1} cal_diff={_g41[1]} "
                     f"trading_diff={_g41[2]}")
    else:
        _next_s41 = "next_gate_off=none"
    _pn41 = _seq1215[_x41[0] - 1] if _x41[0] > 0 else None
    _nn41 = _seq1215[_x41[0] + 1] if _x41[0] < len(_seq1215) - 1 else None
    _pres_dates41 = {y[3] for y in _pres1215}
    print(f"EXTRA1741 k={_k41+1}/6 date={_x41[3]} seq={_x41[0]} n={_x41[4]} "
          f"gate=on share_of_day={1.0/_x41[4]:.4f} n_ge11={_x41[4]>=11} "
          f"run_idx={_j41} run_L={_Lx41} offset={_off41p}/{_Lx41} "
          f"run_extra_members={_n_extra_run41} "
          f"run_gate_off_members={_Lx41-_n_extra_run41} "
          f"run_dates={','.join(m[3] for m in _run_members41)} "
          f"run_npath={'-'.join(str(m[4]) for m in _run_members41)} "
          f"run_gatepath={'/'.join('on' if m[5] else 'off' for m in _run_members41)} "
          f"prev_pre_day={_pn41[3] if _pn41 else 'none'}"
          f"(seq{_pn41[0] if _pn41 else '-'},n={_pn41[4] if _pn41 else '-'},"
          f"gate={'on' if _pn41 and _pn41[5] else 'off'},"
          f"present={_pn41[3] in _pres_dates41 if _pn41 else '-'}) "
          f"next_pre_day={_nn41[3] if _nn41 else 'none'}"
          f"(seq{_nn41[0] if _nn41 else '-'},n={_nn41[4] if _nn41 else '-'},"
          f"gate={'on' if _nn41 and _nn41[5] else 'off'},"
          f"present={_nn41[3] in _pres_dates41 if _nn41 else '-'}) "
          f"{_prev_s41} {_next_s41}")
# extra-to-extra adjacent intervals (within the six)
for _a41, _b41 in zip(_extra41, _extra41[1:]):
    _g41 = _iv41(_a41, _b41)
    print(f"EXTRA_GAP1741 seq{_a41[0]}({_a41[3]})->seq{_b41[0]}({_b41[3]}) "
          f"seq_diff={_g41[0]} missed_pre={_g41[0]-1} cal_diff={_g41[1]} "
          f"trading_diff={_g41[2]} "
          f"same_pre_run={_run_of41[_a41[0]][0]==_run_of41[_b41[0]][0]}")
# run-level composition: which pre runs contain extra, mixed vs pure
for _j41, (_a41, _b41) in enumerate(_runs1215):
    _mem41 = [_seq1215[p] for p in range(_a41, _b41 + 1)]
    _ne41 = sum(1 for m in _mem41 if m[5])
    print(f"RUNCOMP1741 run_idx={_j41} L={_b41-_a41+1} seq{_a41}..{_b41} "
          f"{_mem41[0][3]}..{_mem41[-1][3]} extra={_ne41} "
          f"gate_off={len(_mem41)-_ne41} "
          f"kind={'pure_extra' if _ne41==len(_mem41) else 'mixed' if _ne41 else 'pure_gate_off'} "
          f"dates={','.join(m[3] for m in _mem41)} "
          f"npath={'-'.join(str(m[4]) for m in _mem41)} "
          f"gatepath={'/'.join('on' if m[5] else 'off' for m in _mem41)}")
# 2024 sandwich vs 2025 standalone, stated as accounting facts
_e24 = [x for x in _extra41 if x[3][:4] == "2024"]
_e25 = [x for x in _extra41 if x[3][:4] == "2025"]
print(f"SANDWICH1741 2024_extra={len(_e24)} dates={','.join(x[3] for x in _e24)} "
      f"all_in_pre_run_idx={sorted({_run_of41[x[0]][0] for x in _e24})} "
      f"offsets={[f'{_run_of41[x[0]][1]}/{_run_of41[x[0]][2]}' for x in _e24]} "
      f"between_gate_off=2024-03-29(seq630,pre_run_idx0_last) and "
      f"2024-04-09(seq635,pre_run_idx1_last_offset4/4) "
      f"absent_pre_seq_between_630_and_632=631({_seq1215[631][3]},"
      f"n={_seq1215[631][4]},gate={'on' if _seq1215[631][5] else 'off'},present=False) "
      f"big45_preonly_run1_members=2024-03-28,2024-03-29,2024-04-09 "
      f"extra_inside_that_span_cal_trading=True")
print(f"STANDALONE1741 2025_extra={len(_e25)} dates={','.join(x[3] for x in _e25)} "
      f"pre_run_idx={[ _run_of41[x[0]][0] for x in _e25]} "
      f"run_Ls={[ _run_of41[x[0]][2] for x in _e25]} "
      f"gate_off_members_in_those_runs=0 "
      f"prev_gate_off=2024-07-10(seq692) next_gate_off=none")
# by year + n composition
_overlap_seq41 = [_seq1215[p] for p in range(len(_seq1215)) if _seq1215[p][5]]
for _y41 in range(2021, 2027):
    _ey41 = [x for x in _extra41 if int(x[3][:4]) == _y41]
    _py41 = [x for x in _pres1215 if int(x[3][:4]) == _y41]
    _ly41 = [x for x in _seq1215 if int(x[3][:4]) == _y41]
    _oy41 = [x for x in _overlap_seq41 if int(x[3][:4]) == _y41]
    _nv41 = np.array([x[4] for x in _ey41], float)
    print(f"YEAR1741 {_y41} extra={len(_ey41)} share_of_extra={len(_ey41)/6:.4f} "
          f"pre_appearances_year={len(_py41)} "
          f"extra_share_of_year_pre_appearances={len(_ey41)/len(_py41) if _py41 else float('nan'):.4f} "
          f"pre_layer_days_year={len(_ly41)} gate_on_pre_days_year={len(_oy41)} "
          f"extra_share_of_gate_on_pre_days_year={len(_ey41)/len(_oy41) if _oy41 else float('nan'):.4f} "
          f"n_values={[int(v) for v in _nv41]} "
          f"n_mean={_nv41.mean() if len(_nv41) else float('nan'):.4f} "
          f"n_median={np.median(_nv41) if len(_nv41) else float('nan'):.1f} "
          f"n_min={int(_nv41.min()) if len(_nv41) else '-'} "
          f"n_max={int(_nv41.max()) if len(_nv41) else '-'} "
          f"n_ge11={int((_nv41>=11).sum()) if len(_nv41) else 0}")
_nv41 = np.array([x[4] for x in _extra41], float)
_no41 = np.array([x[4] for x in _off41], float)
print(f"SUMMARY1741 extra=6 share_of_pre13={6/13:.4f} gate_off=7 "
      f"share_of_pre13={7/13:.4f} extra_share_of_gate_on_pre_days736="
      f"{6/736:.4f} extra_n_mean={_nv41.mean():.4f} "
      f"extra_n_median={np.median(_nv41):.1f} extra_n_range="
      f"{int(_nv41.min())}..{int(_nv41.max())} extra_n_ge11={int((_nv41>=11).sum())}/6 "
      f"gate_off_n_mean={_no41.mean():.4f} gate_off_n_median={np.median(_no41):.1f} "
      f"gate_off_n_range={int(_no41.min())}..{int(_no41.max())} "
      f"runs_with_extra=3/6 mixed_runs=1 pure_extra_runs=2 pure_gate_off_runs=3 "
      f"extra_offsets={[f'{_run_of41[x[0]][1]}/{_run_of41[x[0]][2]}' for x in _extra41]}")
_id41 = (len(_extra41) == 6 and len(_off41) == 7
         and sum(1 for j, (a, b) in enumerate(_runs1215)
                 if any(_seq1215[p][5] for p in range(a, b + 1))) == 3
         and len(_e24) == 3 and len(_e25) == 3
         and sum(_L41) == 13)
print(f"IDENTITY1741 extra_plus_off=6+7=13 runs_with_extra=3 "
      f"extra_2024_plus_2025=3+3=6 sum_pre_run_L={sum(_L41)}=13 match={_id41}")
print("NOTE1741 description only: the six extra appearances share one stock "
      "and nested-layer days and are not independent; seq/run length count "
      "pre-layer positions, not calendar days; window truncated "
      "2021-01-04..2026-11-30, outside-window unverified; industry "
      "unverified; no rule, no threshold sweep, no passing verdict")
# ---------- 1746: sz002789 seq631 absence splitting pre runs idx0/idx1 ----------
print("DEF1746 focus = the single pre1215 position seq631 (2024-04-01) where "
      "sz002789 is absent between its adjacent appearances seq630 "
      "(2024-03-29, last of pre run idx0 L=2) and seq632 (2024-04-02, "
      "first of pre run idx1 L=4), per 1741. Candidate at t = "
      "mask[t-1]&traded[t]&elig[t]; gate at t = above[t-1]; n = whole-day "
      "pre candidate count; seq/run length count pre-layer positions, not "
      "calendar/trading days (both diffs printed separately). Stock state "
      "uses only panel fields (OCHLV, close_bs, amt, isST) and the existing "
      "elig/mask constructions verbatim; mask percentile components are "
      "recomputed for this stock/day with the same ordinal-rank formula as "
      "pct_within. Hypothetical run lengths are accounting only. "
      "Description only: no rule, no threshold sweep, no passing verdict; "
      "industry unverified.")
# anchor first: 1741 identity + exact seq630/631/632 facts must reproduce
# before any 1746 composition is read
_a46 = _seq1215[630]; _b46 = _seq1215[631]; _c46 = _seq1215[632]
_pres_seq46 = {x[0] for x in _pres1215}
_ok46 = (_ok41 and _id41
         and (_a46[3], _a46[0], _a46[4], _a46[5]) == ("2024-03-29", 630, 72, False)
         and (_b46[3], _b46[0], _b46[4], _b46[5]) == ("2024-04-01", 631, 70, True)
         and (_c46[3], _c46[0], _c46[4], _c46[5]) == ("2024-04-02", 632, 92, True)
         and 630 in _pres_seq46 and 631 not in _pres_seq46
         and 632 in _pres_seq46
         and _runs1215[0] == (629, 630) and _runs1215[1] == (632, 635)
         and [b - a + 1 for a, b in _runs1215] == [2, 4, 3, 1, 2, 1]
         and syms[_s36] == "sz002789")
print(f"ANCHOR1746 anchor1741={_ok41} identity1741={_id41} "
      f"seq630=({_a46[3]},{_a46[0]},n={_a46[4]},gate_on={_a46[5]},present={630 in _pres_seq46}) "
      f"must=(2024-03-29,630,n=72,gate_on=False,present=True) "
      f"seq631=({_b46[3]},{_b46[0]},n={_b46[4]},gate_on={_b46[5]},present={631 in _pres_seq46}) "
      f"must=(2024-04-01,631,n=70,gate_on=True,present=False) "
      f"seq632=({_c46[3]},{_c46[0]},n={_c46[4]},gate_on={_c46[5]},present={632 in _pres_seq46}) "
      f"must=(2024-04-02,632,n=92,gate_on=True,present=True) "
      f"pre_runs_idx0={_runs1215[0]} must=(629,630) "
      f"pre_runs_idx1={_runs1215[1]} must=(632,635) "
      f"pre_run_L={[b-a+1 for a,b in _runs1215]} must=[2,4,3,1,2,1] "
      f"match={_ok46}")
if not _ok46:
    print("STOP 1746 anchor mismatch; seq631 composition NOT read")
    raise SystemExit(1)

_t46 = _b46[2]          # panel index of 2024-04-01
_i46 = _b46[1]          # index into tt_all
# neighbourhood in pre sequence (context rows only)
for _p46 in range(628, 637):
    _x46 = _seq1215[_p46]
    _r46 = _run_of41.get(_p46)
    print(f"NEIGH1746 seq{_p46} date={_x46[3]} signal_date={days[_x46[2]-1]} "
          f"n={_x46[4]} gate={'on' if _x46[5] else 'off'} "
          f"present={_p46 in _pres_seq46} "
          f"run_idx={_r46[0] if _r46 else '-'} "
          f"offset={f'{_r46[1]}/{_r46[2]}' if _r46 else '-'}")
# gate level behind above[t-1] (recomputed from mret_f, same construction)
_lvl46 = np.cumprod(1 + mret_f)
_ma46 = pd.Series(_lvl46).rolling(20).mean().values
for _x46 in (_a46, _b46, _c46):
    _s46 = _x46[2] - 1
    print(f"GATE1746 seq{_x46[0]} date={_x46[3]} signal_date={days[_s46]} "
          f"above_signal={bool(above_f[_s46])} "
          f"lvl_over_ma20_minus1={_lvl46[_s46]/_ma46[_s46]-1:.6f} "
          f"mret_signal={mret_f[_s46]:.6f}")
# candidate funnel on seq631 day: mask[t-1] -> &traded[t] -> &elig[t]
_mask_prev46 = mask_f[_t46 - 1]
print(f"FUNNEL1746 date={days[_t46]} signal_date={days[_t46-1]} "
      f"main_universe={int(main.sum())} elig_signal={int(elig_f[_t46-1].sum())} "
      f"mask_signal={int(_mask_prev46.sum())} "
      f"mask_signal_and_traded_t={int((_mask_prev46 & traded[_t46]).sum())} "
      f"mask_signal_and_elig_t={int((_mask_prev46 & elig_f[_t46]).sum())} "
      f"candidate_n={int((_mask_prev46 & traded[_t46] & elig_f[_t46]).sum())} "
      f"elig_t={int(elig_f[_t46].sum())} traded_t={int(traded[_t46].sum())} "
      f"gate_on={bool(above_f[_t46-1])}")
# candidate-set composition seq630 vs seq631 vs seq632
_set46 = {p: set(int(v) for v in pre_idx[_seq1215[p][1]])
          for p in (630, 631, 632)}
_A46, _B46, _C46 = _set46[630], _set46[631], _set46[632]
def _jac46(x, y):
    return len(x & y) / len(x | y) if x | y else float("nan")
print(f"CANDSETS1746 n630={len(_A46)} n631={len(_B46)} n632={len(_C46)} "
      f"inter_630_631={len(_A46&_B46)} jaccard_630_631={_jac46(_A46,_B46):.4f} "
      f"retention_630_to_631={len(_A46&_B46)/len(_A46):.4f} "
      f"share_of_631_from_630={len(_A46&_B46)/len(_B46):.4f} "
      f"inter_631_632={len(_B46&_C46)} jaccard_631_632={_jac46(_B46,_C46):.4f} "
      f"retention_631_to_632={len(_B46&_C46)/len(_B46):.4f} "
      f"share_of_632_from_631={len(_B46&_C46)/len(_C46):.4f} "
      f"inter_630_632={len(_A46&_C46)} jaccard_630_632={_jac46(_A46,_C46):.4f} "
      f"inter_all3={len(_A46&_B46&_C46)} union_all3={len(_A46|_B46|_C46)} "
      f"only630={len(_A46-_B46-_C46)} only631={len(_B46-_A46-_C46)} "
      f"only632={len(_C46-_A46-_B46)} "
      f"in630_632_not631={len((_A46&_C46)-_B46)} "
      f"in631_not630={len(_B46-_A46)} in632_not631={len(_C46-_B46)} "
      f"sz002789_in630={_s36 in _A46} in631={_s36 in _B46} in632={_s36 in _C46}")
_pref46 = Counter(syms[v][-6:][:3] for v in _B46)
print("CAND631_PREFIX_NOT_INDUSTRY1746 " + " ".join(
    f"{p}:count={_pref46[p]},share={_pref46[p]/len(_B46):.4f}"
    for p in sorted(_pref46))
    + f" luS_t_candidates={int(luS[_t46, sorted(_B46)].sum())} "
      f"dnS_t_candidates={int(dnS[_t46, sorted(_B46)].sum())} "
      f"isST_t_candidates={int(ISST[_t46, sorted(_B46)].sum())}")
# stock state: signal dates for seq630/631/632 and candidate dates
def _pct46(x, t):
    """pct_within ordinal rank for this stock at t (nan if not elig)."""
    idx = np.where(elig_f[t])[0]
    pos = np.where(idx == _s36)[0]
    if not len(pos):
        return float("nan"), len(idx)
    o = np.argsort(np.argsort(x[t, idx]))
    return float((o[pos[0]] + 0.5) / len(idx)), len(idx)
for _lab46, _t46x in [("signal_for_seq630", _a46[2] - 1),
                      ("signal_for_seq631", _b46[2] - 1),
                      ("signal_for_seq632_eq_seq631_date", _c46[2] - 1)]:
    _pr46, _ne46 = _pct46(r20, _t46x)
    _pa46, _ = _pct46(amt_raw, _t46x)
    _po46, _ = _pct46(off60, _t46x)
    print(f"STATE1746 {_lab46} date={days[_t46x]} code={syms[_s36]} "
          f"main={bool(main[_s36])} traded={bool(traded[_t46x,_s36])} "
          f"elig={bool(elig_f[_t46x,_s36])} mask={bool(mask_f[_t46x,_s36])} "
          f"isST={bool(ISST[_t46x,_s36])} close_bs={RAW[_t46x,_s36]:.4f} "
          f"close_panel={C[_t46x,_s36]:.4f} amt_bs={AMTBS[_t46x,_s36]:.4f} "
          f"amt_raw20={amt_raw[_t46x,_s36]:.4f} nhist={int(nhist[_t46x,_s36])} "
          f"bad60={bad60[_t46x,_s36]:.0f} r20={r20[_t46x,_s36]:.6f} "
          f"off60={off60[_t46x,_s36]:.6f} elig_universe={_ne46} "
          f"pct_r20={_pr46:.4f} pass_r20_gt0.6={bool(_pr46>0.6)} "
          f"pct_amt={_pa46:.4f} pass_amt_le0.2={bool(_pa46<=0.2)} "
          f"pct_off60={_po46:.4f} pass_off60_le0.2={bool(_po46<=0.2)}")
_O46, _C46p, _H46, _L46, _V46 = [d[k].astype(float) for k in "OCHLV"]  # upstream loops shadow L
for _lab46, _t46x in [("seq630_date", _a46[2]), ("seq631_date", _b46[2]),
                      ("seq632_date", _c46[2])]:
    print(f"DAYSTATE1746 {_lab46} date={days[_t46x]} code={syms[_s36]} "
          f"traded={bool(traded[_t46x,_s36])} "
          f"elig={bool(elig_f[_t46x,_s36])} mask={bool(mask_f[_t46x,_s36])} "
          f"isST={bool(ISST[_t46x,_s36])} "
          f"O={_O46[_t46x,_s36]:.4f} H={_H46[_t46x,_s36]:.4f} "
          f"L={_L46[_t46x,_s36]:.4f} C={_C46p[_t46x,_s36]:.4f} "
          f"V_panel={_V46[_t46x,_s36]:.4f} close_bs={RAW[_t46x,_s36]:.4f} "
          f"amt_bs={AMTBS[_t46x,_s36]:.4f} R_panel={R[_t46x,_s36]:.6f} "
          f"luS={bool(luS[_t46x,_s36])} dnS={bool(dnS[_t46x,_s36])} "
          f"nhist={int(nhist[_t46x,_s36])} bad60={bad60[_t46x,_s36]:.0f}")
# which candidate factor(s) fail on seq631 (accounting decomposition)
_f46 = dict(mask_signal=bool(mask_f[_t46 - 1, _s36]),
            traded_t=bool(traded[_t46, _s36]),
            elig_t=bool(elig_f[_t46, _s36]))
_fail46 = [k for k, v in _f46.items() if not v]
print(f"ABSENCE_FACTORS1746 candidate_factors={_f46} "
      f"failing_factors={_fail46} candidate={all(_f46.values())} "
      f"elig_signal={bool(elig_f[_t46-1,_s36])} "
      f"mask_on_seq631_date_for_next_day={bool(mask_f[_t46,_s36])}")
# adjacent-appearance interval composition 630 -> 631 -> 632
for _x46, _y46 in ((_a46, _b46), (_b46, _c46), (_a46, _c46)):
    _g46 = _iv41(_x46, _y46)
    _between46 = [days[t] for t in range(_x46[2] + 1, _y46[2])]
    _between_pre46 = [_seq1215[p][3] for p in range(_x46[0] + 1, _y46[0])]
    print(f"INTERVAL1746 seq{_x46[0]}({_x46[3]},n={_x46[4]},"
          f"gate={'on' if _x46[5] else 'off'},present={_x46[0] in _pres_seq46})"
          f"->seq{_y46[0]}({_y46[3]},n={_y46[4]},"
          f"gate={'on' if _y46[5] else 'off'},present={_y46[0] in _pres_seq46}) "
          f"seq_diff={_g46[0]} missed_pre={_g46[0]-1} cal_diff={_g46[1]} "
          f"trading_diff={_g46[2]} n_diff={_y46[4]-_x46[4]:+d} "
          f"trading_days_between={_between46} "
          f"pre_days_between={_between_pre46}")
print(f"SPLIT1746 run_idx0 seq629..630 L=2 dates=2024-03-28,2024-03-29 "
      f"npath=62-72 gatepath=off/off | absent seq631 2024-04-01 n=70 "
      f"gate=on | run_idx1 seq632..635 L=4 "
      f"dates=2024-04-02,2024-04-03,2024-04-08,2024-04-09 "
      f"npath=92-90-77-72 gatepath=on/on/on/off "
      f"combined_seq_span=629..635 positions=7 appearances_in_span=6 "
      f"absent_in_span=1 density_in_span={6/7:.4f}")
# hypotheticals, accounting only (not a rule, not a counterfactual claim)
print(f"HYPOTHETICAL1746 if_present_seq631 merged_run=seq629..635 L=7 "
      f"(2+1+4) pre_appearances=13->14 gate_on_appearances=6->7 "
      f"gate_off_appearances=7 pre_runs=6->5 "
      f"pre_run_L=[7,3,1,2,1] sum_L=14; "
      f"if_seq631_day_deleted_from_sequence_only merged_run_L=6 (2+4) "
      f"pre_appearances=13 pre_runs=6->5 pre_run_L=[6,3,1,2,1] sum_L=13")
_id46 = (len(_A46) == 72 and len(_B46) == 70 and len(_C46) == 92
         and _s36 in _A46 and _s36 not in _B46 and _s36 in _C46
         and not all(_f46.values())
         and len(_A46 | _B46 | _C46) == (len(_A46) + len(_B46) + len(_C46)
             - len(_A46 & _B46) - len(_A46 & _C46) - len(_B46 & _C46)
             + len(_A46 & _B46 & _C46))
         and _c46[0] - _a46[0] == 2 and _c46[2] - _a46[2] == 2)
print(f"IDENTITY1746 n630_631_632=72/70/92 present_absent_present="
      f"{_s36 in _A46}/{_s36 not in _B46}/{_s36 in _C46} "
      f"absence_has_failing_factor={not all(_f46.values())} "
      f"union_inclusion_exclusion_ok={len(_A46|_B46|_C46)==len(_A46)+len(_B46)+len(_C46)-len(_A46&_B46)-len(_A46&_C46)-len(_B46&_C46)+len(_A46&_B46&_C46)} "
      f"seq630_to_632_diff=2 trading_diff=2 match={_id46}")
print("NOTE1746 description only: one stock, one absent pre position between "
      "two appearances; seq/run length count pre-layer positions, not "
      "calendar days; hypothetical merged lengths are accounting only, not "
      "a rule or counterfactual return claim; V/amt panel units as stored, "
      "unit interpretation unverified; industry unverified; no threshold "
      "sweep, no passing verdict")
# ---------- 1751: sz002789 three percentile components, 1746 signal day vs 13 pre appearances ----------
print("DEF1751 focus = mask three percentile components of sz002789: "
      "(a) the 1746 signal day 2024-03-29 (signal for absent seq631, "
      "2024-04-01); (b) the signal days (t-1) of its 13 pre1215 "
      "appearance days t (1741 PRE13 list). Components are the existing "
      "mask construction verbatim: pct_r20>0.6, pct_amt<=0.2, "
      "pct_off60<=0.2, percentiles recomputed for this stock/day with "
      "the same ordinal-rank formula as pct_within over that day's "
      "elig universe (1746 _pct46). Slack = pct_r20-0.6 / 0.2-pct_amt / "
      "0.2-pct_off60 (positive = passes with that margin); binding = "
      "component with smallest slack. Raw r20/amt_raw20/off60 printed "
      "as stored/computed upstream; amt unit interpretation unverified. "
      "Description only: no rule, no threshold sweep (0.6/0.2/0.2 are "
      "the inherited mask cutoffs, not searched), no passing verdict; "
      "industry unverified.")
def _row51(seq, t, gate_on, present):
    s = t - 1
    pr, ne = _pct46(r20, s); pa, _ = _pct46(amt_raw, s); po, _ = _pct46(off60, s)
    sl = dict(r20=pr - 0.6, amt=0.2 - pa, off60=0.2 - po)
    bind = min(sl, key=lambda k: sl[k])
    return dict(seq=seq, date=days[t], signal=days[s], gate=bool(gate_on),
                present=bool(present), elig_universe=ne,
                elig_signal=bool(elig_f[s, _s36]),
                mask_signal=bool(mask_f[s, _s36]),
                isST_signal=bool(ISST[s, _s36]),
                close_bs_signal=float(RAW[s, _s36]),
                r20=float(r20[s, _s36]), amt_raw20=float(amt_raw[s, _s36]),
                off60=float(off60[s, _s36]),
                pct_r20=pr, pct_amt=pa, pct_off60=po, slack=sl,
                min_slack=sl[bind], binding=bind,
                n_pass=int(pr > 0.6) + int(pa <= 0.2) + int(po <= 0.2))
_focal51 = _row51(631, _b46[2], _b46[5], False)
_rows51 = []
for _x51 in _pres1215:
    _r51 = _row51(_x51[0], _x51[2], _x51[5], True)
    _r51["n"] = _x51[4]
    _j51, _o51, _L51 = _run_of41[_x51[0]]
    _r51["run_idx"] = _j51; _r51["offset"] = f"{_o51}/{_L51}"
    _rows51.append(_r51)
# anchor first: 1746 identity + focal/neighbour signal percentiles from
# 1746 STATE1746 lines + the fixed 13 list must reproduce before reading
_must13_51 = [(629,"2024-03-28"),(630,"2024-03-29"),(632,"2024-04-02"),
              (633,"2024-04-03"),(634,"2024-04-08"),(635,"2024-04-09"),
              (688,"2024-07-04"),(689,"2024-07-05"),(690,"2024-07-08"),
              (692,"2024-07-10"),(838,"2025-03-04"),(839,"2025-03-05"),
              (849,"2025-03-19")]
_got13_51 = [(r["seq"], r["date"]) for r in _rows51]
_neigh51 = {630: _row51(630, _a46[2], _a46[5], True),
            632: _row51(632, _c46[2], _c46[5], True)}
_ok51 = (_ok46 and _id46 and syms[_s36] == "sz002789"
         and _got13_51 == _must13_51 and len(_rows51) == 13
         and _focal51["signal"] == "2024-03-29"
         and round(_focal51["pct_r20"], 4) == 0.5803
         and round(_focal51["pct_amt"], 4) == 0.1161
         and round(_focal51["pct_off60"], 4) == 0.0634
         and round(_focal51["r20"], 6) == 0.042424
         and _focal51["elig_universe"] == 2846
         and not _focal51["mask_signal"] and _focal51["n_pass"] == 2
         and round(_neigh51[630]["pct_r20"], 4) == 0.7437
         and round(_neigh51[630]["pct_amt"], 4) == 0.1122
         and round(_neigh51[630]["pct_off60"], 4) == 0.0925
         and round(_neigh51[632]["pct_r20"], 4) == 0.7607
         and round(_neigh51[632]["pct_amt"], 4) == 0.1199
         and round(_neigh51[632]["pct_off60"], 4) == 0.0692
         and all(r["mask_signal"] and r["n_pass"] == 3 for r in _rows51))
print(f"ANCHOR1751 anchor1746={_ok46} identity1746={_id46} "
      f"pre13={_got13_51} must={_must13_51} "
      f"focal_signal={_focal51['signal']} must=2024-03-29 "
      f"focal_pct=({_focal51['pct_r20']:.4f},{_focal51['pct_amt']:.4f},"
      f"{_focal51['pct_off60']:.4f}) must=(0.5803,0.1161,0.0634) "
      f"focal_r20={_focal51['r20']:.6f} must=0.042424 "
      f"focal_elig_universe={_focal51['elig_universe']} must=2846 "
      f"focal_mask={_focal51['mask_signal']} focal_n_pass={_focal51['n_pass']}/3 "
      f"seq630_signal_pct=({_neigh51[630]['pct_r20']:.4f},"
      f"{_neigh51[630]['pct_amt']:.4f},{_neigh51[630]['pct_off60']:.4f}) "
      f"must=(0.7437,0.1122,0.0925) "
      f"seq632_signal_pct=({_neigh51[632]['pct_r20']:.4f},"
      f"{_neigh51[632]['pct_amt']:.4f},{_neigh51[632]['pct_off60']:.4f}) "
      f"must=(0.7607,0.1199,0.0692) "
      f"all13_mask_and_3pass={all(r['mask_signal'] and r['n_pass']==3 for r in _rows51)} "
      f"match={_ok51}")
if not _ok51:
    print("STOP 1751 anchor mismatch; percentile composition NOT read")
    raise SystemExit(1)
print(f"FOCAL1751 absent_seq631 date={_focal51['date']} "
      f"signal={_focal51['signal']} gate={'on' if _focal51['gate'] else 'off'} "
      f"elig_universe={_focal51['elig_universe']} "
      f"elig_signal={_focal51['elig_signal']} mask_signal={_focal51['mask_signal']} "
      f"isST_signal={_focal51['isST_signal']} "
      f"close_bs_signal={_focal51['close_bs_signal']:.4f} "
      f"r20={_focal51['r20']:.6f} pct_r20={_focal51['pct_r20']:.4f} "
      f"slack_r20={_focal51['slack']['r20']:+.4f} "
      f"amt_raw20={_focal51['amt_raw20']:.4f} pct_amt={_focal51['pct_amt']:.4f} "
      f"slack_amt={_focal51['slack']['amt']:+.4f} "
      f"off60={_focal51['off60']:.6f} pct_off60={_focal51['pct_off60']:.4f} "
      f"slack_off60={_focal51['slack']['off60']:+.4f} "
      f"min_slack={_focal51['min_slack']:+.4f} binding={_focal51['binding']} "
      f"n_pass={_focal51['n_pass']}/3")
for _k51, _r51 in enumerate(_rows51, 1):
    print(f"PRE13PCT1751 k={_k51}/13 seq{_r51['seq']} date={_r51['date']} "
          f"signal={_r51['signal']} n={_r51['n']} "
          f"gate={'on' if _r51['gate'] else 'off'} "
          f"run_idx={_r51['run_idx']} offset={_r51['offset']} "
          f"elig_universe={_r51['elig_universe']} "
          f"close_bs_signal={_r51['close_bs_signal']:.4f} "
          f"r20={_r51['r20']:.6f} pct_r20={_r51['pct_r20']:.4f} "
          f"slack_r20={_r51['slack']['r20']:+.4f} "
          f"amt_raw20={_r51['amt_raw20']:.4f} pct_amt={_r51['pct_amt']:.4f} "
          f"slack_amt={_r51['slack']['amt']:+.4f} "
          f"off60={_r51['off60']:.6f} pct_off60={_r51['pct_off60']:.4f} "
          f"slack_off60={_r51['slack']['off60']:+.4f} "
          f"min_slack={_r51['min_slack']:+.4f} binding={_r51['binding']} "
          f"n_pass={_r51['n_pass']}/3")
_comp51 = [("pct_r20", "r20"), ("pct_amt", "amt"), ("pct_off60", "off60")]
for _pk51, _ck51 in _comp51:
    _v51 = np.array([r[_pk51] for r in _rows51], float)
    _sl51 = np.array([r["slack"][_ck51] for r in _rows51], float)
    _imin51, _imax51 = int(np.argmin(_v51)), int(np.argmax(_v51))
    _fv51 = _focal51[_pk51]
    print(f"DIST13_1751 {_pk51} k=13 mean={_v51.mean():.4f} "
          f"median={np.median(_v51):.4f} p25={np.percentile(_v51,25):.4f} "
          f"p75={np.percentile(_v51,75):.4f} min={_v51.min():.4f}"
          f"(seq{_rows51[_imin51]['seq']},{_rows51[_imin51]['date']},"
          f"signal={_rows51[_imin51]['signal']}) "
          f"max={_v51.max():.4f}"
          f"(seq{_rows51[_imax51]['seq']},{_rows51[_imax51]['date']},"
          f"signal={_rows51[_imax51]['signal']}) "
          f"slack_mean={_sl51.mean():+.4f} slack_median={np.median(_sl51):+.4f} "
          f"slack_min={_sl51.min():+.4f} slack_max={_sl51.max():+.4f} "
          f"focal={_fv51:.4f} focal_minus_median13={_fv51-np.median(_v51):+.4f} "
          f"focal_minus_min13={_fv51-_v51.min():+.4f} "
          f"focal_minus_max13={_fv51-_v51.max():+.4f} "
          f"n13_below_focal={int((_v51<_fv51).sum())} "
          f"n13_above_focal={int((_v51>_fv51).sum())} "
          f"focal_slack={_focal51['slack'][_ck51]:+.4f}")
_ms51 = np.array([r["min_slack"] for r in _rows51], float)
_bind51 = Counter(r["binding"] for r in _rows51)
print(f"BINDING1751 binding_counts13={dict(sorted(_bind51.items()))} "
      f"sum={sum(_bind51.values())} must=13 "
      f"min_slack13_mean={_ms51.mean():+.4f} "
      f"min_slack13_median={np.median(_ms51):+.4f} "
      f"min_slack13_min={_ms51.min():+.4f}"
      f"(seq{_rows51[int(np.argmin(_ms51))]['seq']},"
      f"{_rows51[int(np.argmin(_ms51))]['date']},"
      f"binding={_rows51[int(np.argmin(_ms51))]['binding']}) "
      f"min_slack13_max={_ms51.max():+.4f}"
      f"(seq{_rows51[int(np.argmax(_ms51))]['seq']},"
      f"{_rows51[int(np.argmax(_ms51))]['date']},"
      f"binding={_rows51[int(np.argmax(_ms51))]['binding']}) "
      f"focal_min_slack={_focal51['min_slack']:+.4f} "
      f"focal_binding={_focal51['binding']} "
      f"distinct_signal_dates13={len({r['signal'] for r in _rows51})} "
      f"focal_signal_in_13_signals={_focal51['signal'] in {r['signal'] for r in _rows51}}")
for _lab51, _sel51 in [("gate_on", [r for r in _rows51 if r["gate"]]),
                       ("gate_off", [r for r in _rows51 if not r["gate"]]),
                       ("year2024", [r for r in _rows51 if r["date"][:4] == "2024"]),
                       ("year2025", [r for r in _rows51 if r["date"][:4] == "2025"])]:
    _parts51 = []
    for _pk51, _ck51 in _comp51:
        _v51 = np.array([r[_pk51] for r in _sel51], float)
        _parts51.append(f"{_pk51}_mean={_v51.mean():.4f},"
                        f"median={np.median(_v51):.4f},"
                        f"min={_v51.min():.4f},max={_v51.max():.4f}")
    print(f"SPLIT1751 {_lab51} k={len(_sel51)} "
          f"seqs={[r['seq'] for r in _sel51]} " + " ".join(_parts51)
          + f" min_slack_median={np.median([r['min_slack'] for r in _sel51]):+.4f}")
for _j51 in range(6):
    _sel51 = [r for r in _rows51 if r["run_idx"] == _j51]
    print(f"RUN1751 run_idx={_j51} L={len(_sel51)} "
          f"dates={','.join(r['date'] for r in _sel51)} "
          + " ".join(f"{_pk51}=[{','.join(f'{r[_pk51]:.4f}' for r in _sel51)}]"
                     for _pk51, _ in _comp51)
          + f" binding={[r['binding'] for r in _sel51]}")
_id51 = (len(_rows51) == 13 and sum(_bind51.values()) == 13
         and sum(1 for r in _rows51 if r["gate"]) == 6
         and sum(1 for r in _rows51 if not r["gate"]) == 7
         and sum(1 for r in _rows51 if r["date"][:4] == "2024") == 10
         and sum(1 for r in _rows51 if r["date"][:4] == "2025") == 3
         and all(r["n_pass"] == 3 for r in _rows51)
         and _focal51["n_pass"] == 2 and _focal51["binding"] == "r20")
print(f"IDENTITY1751 pre13=13 gate_on_plus_off=6+7 year2024_plus_2025=10+3 "
      f"binding_sum={sum(_bind51.values())} all13_3pass=True "
      f"focal_2pass_binding_r20={_focal51['n_pass']==2 and _focal51['binding']=='r20'} "
      f"match={_id51}")
print("NOTE1751 description only: one stock, 13 appearance signal days "
      "plus the 1746 absent signal day share nested-layer dates and are "
      "not independent; percentiles are ordinal ranks within each "
      "signal day's elig universe, so cross-day differences mix the "
      "stock's raw values with that day's universe; slack/binding are "
      "accounting distances to the inherited mask cutoffs, not a rule "
      "and not a threshold sweep; window truncated "
      "2021-01-04..2026-11-30, outside-window unverified; amt unit "
      "interpretation unverified; industry unverified; no passing verdict")
print("DONE")
