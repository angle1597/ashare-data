"""1686: gate left-tail month composition -- 1682 closed-day EW compound
most-negative 10 months: gate-closed days / EW decline per month.
Description only (1682 engine/anchors verbatim below).
Description only: no gate change, no threshold scan, no passing verdict.
Engine/anchors verbatim from 1670 (gate/mask/elig caliber from 1660/1667);
equal-weight daily return mret_f verbatim from 1676/1671 half_setup(None):
daily mean Rc over main-board traded & ~bad(|R|>25%) stocks, daily
rebalanced, no isST/price/hist exclusion, no cost.
Partition: each trading day t in 2021-01-04..2026-11-30 by gate state for t:
gate_open day = above[t-1] (EW lvl>20d MA at t-1); gate_closed/empty day =
not above[t-1] (no new-entry signal that day; NOTE strategy may still hold
a position opened earlier on a gate-closed day, and may be literally empty
on a gate-open day -- this is NOT the 1676 literal empty/holding split).
Per month/year/segment/total and per subset: n days, share, EW compound
prod(1+mret)-1 over subset days, daily mean/median, win share (>0),
log sum, arith pp sum; cash-minus-EW log on closed days = -log sum.
Identity (1+closed_comp)*(1+open_comp)=1+total_EW_comp checked.
Anchors FIRST (stop if mismatch): flat 2.9899/2.3442/1.4380, slip0.1% lot
10k/100k 2.4260/2.7549, 2026-06/07 gate 0, 2026-11 gate 3 cand 0 (1670);
gate total open 817/1431 and EW terminal 1.3631 checked in new section.
Data cache_full5_v2+bs_aligned_v2, ends 2026-11-30."""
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

# ---------- 1682: gate-closed vs gate-open EW returns, monthly/yearly ----------
print("PARTITION_DEF gate_open_day t: above[t-1]; gate_closed_empty_day t: not above[t-1] "
      "(no new-entry signal; strategy may still hold earlier position that day, "
      "not the 1676 literal empty/holding split); ew_daily=mret_f[t] (1676/1671 caliber, "
      "main-board traded & ~bad mean Rc, no isST/price/hist excl, no cost); "
      "subset_comp=prod(1+ew_daily over subset days)-1 (empty subset comp=0 by convention, "
      "sign counts exclude n=0 subsets); cash_minus_ew_log_closed=-sum(log1p(ew_daily)) on closed days")
tt_all = list(range(s0, e0+1))
gate_open = np.array([bool(above_f[t-1]) for t in tt_all])
ew = mret_f[tt_all]
assert len(tt_all) == len(dts) == 1431
ew_term = float(np.prod(1+ew)-1)
gate_ok = (int(gate_open.sum()) == 817)
ew_ok = abs((1+ew_term) - 1.3631) < 0.00005
print(f"ANCHOR_CHECK gate_total_open={int(gate_open.sum())}/{len(tt_all)} must=817 match={gate_ok}")
print(f"ANCHOR_CHECK ew_terminal={1+ew_term:.4f} must=1.3631 match={ew_ok}")
if not (gate_ok and ew_ok):
    print("STOP anchor mismatch; partition NOT read"); raise SystemExit(1)

def subset_stats(mask):
    x = ew[mask]; n = int(mask.sum())
    if n == 0:
        return dict(n=0, comp=0.0, mean=float("nan"), med=float("nan"),
                    win=float("nan"), logsum=0.0, arith=0.0)
    return dict(n=n, comp=float(np.prod(1+x)-1), mean=float(x.mean()),
                med=float(np.median(x)), win=float((x > 0).mean()),
                logsum=float(np.log1p(x).sum()), arith=float(x.sum()))

def fmt(tag, label, idx):
    """idx = positions into dts/ew/gate_open arrays."""
    m = np.zeros(len(dts), bool); m[idx] = True
    o = subset_stats(m & gate_open); c = subset_stats(m & ~gate_open)
    tot = subset_stats(m)
    ident = (1+c["comp"])*(1+o["comp"]) - (1+tot["comp"])
    nd = len(idx)
    print(f"{tag} {label} ndays={nd} "
          f"closed_n={c['n']} closed_share={c['n']/nd:.4f} closed_comp={c['comp']:.4f} "
          f"closed_mean={c['mean']:.6f} closed_med={c['med']:.6f} closed_win={c['win']:.4f} "
          f"closed_logsum={c['logsum']:.4f} closed_arith_pp={c['arith']:.4f} "
          f"cash_minus_ew_log_closed={-c['logsum']:.4f} "
          f"open_n={o['n']} open_share={o['n']/nd:.4f} open_comp={o['comp']:.4f} "
          f"open_mean={o['mean']:.6f} open_med={o['med']:.6f} open_win={o['win']:.4f} "
          f"open_logsum={o['logsum']:.4f} open_arith_pp={o['arith']:.4f} "
          f"total_comp={tot['comp']:.4f} total_mean={tot['mean']:.6f} "
          f"mean_diff_open_minus_closed={o['mean']-c['mean']:.6f} identity_err={ident:.2e}")
    return dict(label=label, nd=nd, closed=c, open=o, total=tot, ident=ident)

months = sorted({x[:7] for x in dts})
print(f"MONTHS n={len(months)} {months[0]}..{months[-1]} data_end={dts[-1]}")
mrows = [fmt("MONTH", mo, [i for i, x in enumerate(dts) if x[:7] == mo]) for mo in months]
yrows = [fmt("YEAR", str(y), [i for i, x in enumerate(dts) if int(x[:4]) == y])
         for y in range(2021, 2027)]
srows = [fmt("SEG", f"{y0}-{y1}", [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1])
         for y0, y1 in [(2021, 2023), (2024, 2026)]]
trow = fmt("TOTAL", "2021-01..2026-11", list(range(len(dts))))
print(f"IDENTITY_MAX_ABS_ERR months={max(abs(r['ident']) for r in mrows):.2e} "
      f"years={max(abs(r['ident']) for r in yrows):.2e} total={abs(trow['ident']):.2e}")

# monthly distribution of closed/open subset compound (n>0 subsets only)
for side in ("closed", "open"):
    rr = [r for r in mrows if r[side]["n"] > 0]
    comp = np.array([r[side]["comp"] for r in rr])
    mean = np.array([r[side]["mean"] for r in rr])
    neg = [r["label"] for r in rr if r[side]["comp"] < 0]
    pos = [r["label"] for r in rr if r[side]["comp"] > 0]
    print(f"MONTH_DIST {side} months_with_n_gt0={len(rr)}/{len(mrows)} "
          f"comp_neg_months={len(neg)} comp_pos_months={len(pos)} "
          f"comp_med={np.median(comp):.4f} comp_p10={np.percentile(comp,10):.4f} "
          f"comp_p90={np.percentile(comp,90):.4f} comp_min={comp.min():.4f} comp_max={comp.max():.4f} "
          f"daily_mean_med={np.median(mean):.6f} frac_months_comp_neg={len(neg)/len(rr):.4f}")
    srt = sorted(rr, key=lambda r: r[side]["comp"])
    print(f"MONTH_EXTREME {side} most_neg5=" +
          ",".join(f"{r['label']}:{r[side]['comp']:.4f}(n={r[side]['n']})" for r in srt[:5]) +
          " most_pos5=" +
          ",".join(f"{r['label']}:{r[side]['comp']:.4f}(n={r[side]['n']})" for r in srt[-5:][::-1]))
# months where closed comp and open comp signs differ / agree (both n>0)
both = [r for r in mrows if r["closed"]["n"] > 0 and r["open"]["n"] > 0]
cn_on = [r["label"] for r in both if r["closed"]["comp"] < 0 and r["open"]["comp"] < 0]
cn_op = [r["label"] for r in both if r["closed"]["comp"] < 0 and r["open"]["comp"] > 0]
cp_on = [r["label"] for r in both if r["closed"]["comp"] > 0 and r["open"]["comp"] < 0]
cp_op = [r["label"] for r in both if r["closed"]["comp"] > 0 and r["open"]["comp"] > 0]
print(f"MONTH_SIGN both_n_gt0={len(both)} closed_neg_open_neg={len(cn_on)} "
      f"closed_neg_open_pos={len(cn_op)} closed_pos_open_neg={len(cp_on)} "
      f"closed_pos_open_pos={len(cp_op)}")
# per-year closed-comp sign months
for y in range(2021, 2027):
    rr = [r for r in mrows if r["label"][:4] == str(y) and r["closed"]["n"] > 0]
    neg = sum(1 for r in rr if r["closed"]["comp"] < 0)
    print(f"YEAR_CLOSED_SIGN {y} months_closed_n_gt0={len(rr)} closed_comp_neg_months={neg} "
          f"closed_comp_pos_months={len(rr)-neg}")

# ---------- 1686: most-negative 10 closed months composition ----------
# anchor re-check specific to 1682 headline (stop if mismatch)
c_tot, o_tot = trow["closed"], trow["open"]
neg_rows = [r for r in mrows if r["closed"]["n"] > 0 and r["closed"]["comp"] < 0]
a1682 = (c_tot["n"] == 614 and abs(c_tot["comp"] - (-0.2717)) < 0.00005
         and o_tot["n"] == 817 and abs(o_tot["comp"] - 0.8717) < 0.00005
         and len(neg_rows) == 29
         and sum(1 for r in mrows if r["closed"]["n"] > 0) == 61)
print(f"ANCHOR1682 closed_n={c_tot['n']} must=614 closed_comp={c_tot['comp']:.4f} must=-0.2717 "
      f"open_n={o_tot['n']} must=817 open_comp={o_tot['comp']:.4f} must=0.8717 "
      f"closed_neg_months={len(neg_rows)}/61 must=29/61 match={a1682}")
if not a1682:
    print("STOP 1682 anchor mismatch; top10 NOT read"); raise SystemExit(1)
print("TOP10_DEF rank closed months (n>0, 61) by closed_comp ascending (=cash log desc, monotonic); "
      "cash_log=-closed_logsum; share_net=cash_log/total_cash_log(net, incl pos months offset); "
      "share_gross_neg=cash_log/sum cash_log over 29 neg months; cum shares in rank order")
total_cash = -c_tot["logsum"]
gross_neg_cash = sum(-r["closed"]["logsum"] for r in neg_rows)
gross_pos_cash = sum(-r["closed"]["logsum"] for r in mrows
                     if r["closed"]["n"] > 0 and r["closed"]["comp"] > 0)
print(f"LEFT_TAIL_BASE total_cash_log={total_cash:.4f} gross_neg_cash_log={gross_neg_cash:.4f} "
      f"gross_pos_cash_log={gross_pos_cash:.4f} check_gross_net={gross_neg_cash+gross_pos_cash:.4f} "
      f"neg_months={len(neg_rows)} pos_months={sum(1 for r in mrows if r['closed']['n']>0 and r['closed']['comp']>0)}")
srt_neg = sorted(neg_rows, key=lambda r: r["closed"]["comp"])
top10 = srt_neg[:10]
cum_cash = 0.0; cum_n = 0
for i, r in enumerate(top10, 1):
    cash = -r["closed"]["logsum"]; cum_cash += cash; cum_n += r["closed"]["n"]
    print(f"TOP10 rank={i} month={r['label']} ndays={r['nd']} closed_n={r['closed']['n']} "
          f"closed_share={r['closed']['n']/r['nd']:.4f} closed_comp={r['closed']['comp']:.4f} "
          f"closed_mean={r['closed']['mean']:.6f} closed_med={r['closed']['med']:.6f} "
          f"closed_win={r['closed']['win']:.4f} cash_log={cash:.4f} "
          f"share_net={cash/total_cash:.4f} share_gross_neg={cash/gross_neg_cash:.4f} "
          f"cum_cash_log={cum_cash:.4f} cum_share_net={cum_cash/total_cash:.4f} "
          f"cum_share_gross_neg={cum_cash/gross_neg_cash:.4f} cum_closed_n={cum_n} "
          f"open_n={r['open']['n']} open_comp={r['open']['comp']:.4f} total_comp={r['total']['comp']:.4f} "
          f"full_closed={int(r['open']['n']==0)}")
for k in (1, 3, 5, 10):
    rr = top10[:k]; cash = sum(-r["closed"]["logsum"] for r in rr)
    nn = sum(r["closed"]["n"] for r in rr)
    comp = float(np.exp(-cash) - 1)
    print(f"TOPK k={k} closed_n={nn} closed_n_share_of_614={nn/614:.4f} "
          f"combined_closed_comp={comp:.4f} cash_log={cash:.4f} "
          f"share_net={cash/total_cash:.4f} share_gross_neg={cash/gross_neg_cash:.4f} "
          f"months={','.join(r['label'] for r in rr)}")
rest = [r for r in mrows if r["closed"]["n"] > 0 and r not in top10]
rest_neg = [r for r in rest if r["closed"]["comp"] < 0]
for tag, rr in [("rest51", rest), ("rest_neg19", rest_neg)]:
    cash = sum(-r["closed"]["logsum"] for r in rr); nn = sum(r["closed"]["n"] for r in rr)
    print(f"REST {tag} months={len(rr)} closed_n={nn} closed_n_share_of_614={nn/614:.4f} "
          f"combined_closed_comp={float(np.exp(-cash)-1):.4f} cash_log={cash:.4f} "
          f"share_net={cash/total_cash:.4f} share_gross_neg={cash/gross_neg_cash:.4f}")
# composition descriptors (no threshold scan / no rule)
from collections import Counter
yc = Counter(r["label"][:4] for r in top10)
print("TOP10_BY_YEAR " + " ".join(f"{y}={yc.get(str(y),0)}" for y in range(2021, 2027))
      + f" full_closed_months={sum(1 for r in top10 if r['open']['n']==0)}/10"
      + f" closed_share_med={np.median([r['closed']['n']/r['nd'] for r in top10]):.4f}"
      + f" closed_share_min={min(r['closed']['n']/r['nd'] for r in top10):.4f}"
      + f" closed_share_max={max(r['closed']['n']/r['nd'] for r in top10):.4f}"
      + f" closed_n_med={np.median([r['closed']['n'] for r in top10]):.1f}"
      + f" closed_mean_bp_med={np.median([r['closed']['mean'] for r in top10])*10000:.1f}"
      + f" open_comp_neg_months={sum(1 for r in top10 if r['open']['n']>0 and r['open']['comp']<0)}"
      + f"/{sum(1 for r in top10 if r['open']['n']>0)}_with_open_days")
print(f"TOP10_NEXT rank11={srt_neg[10]['label']}:{srt_neg[10]['closed']['comp']:.4f}(n={srt_neg[10]['closed']['n']}) "
      f"rank10_gap_pp={(top10[-1]['closed']['comp']-srt_neg[10]['closed']['comp'])*100:.2f}")
print("NOTE1686 description only: gate not changed, no threshold scan, no month picking rule, "
      "no passing verdict; top10 selected ex post by realized closed_comp (selection on outcome, "
      "concentration shares are accounting description not predictive); closed-day EW compound is "
      "hypothetical EW holder return those days, not strategy P&L; EW no cost / incl ST-lowprice "
      "asymmetry vs elig caliber; 2026 is Jan-Nov only")
print("DONE")
