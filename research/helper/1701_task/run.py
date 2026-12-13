"""1701: candidate composition of the 2024 pre-only large days.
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
print("DONE")
