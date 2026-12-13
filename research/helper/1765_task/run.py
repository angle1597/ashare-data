"""1765 (engine/anchors/1710-1760 sections from 1760_task/run.py; passive per-trade accounting fields recorded in try_buy/exit, no calculation change; 1765 section appended before final NOTE1710): per-seed resid composition of 1760 N2 neg8 (seeds 5/7/8/10/14/16/17/18, entry 2022-03-31 exit 2022-04-18), exact sequential split resid=dilution_log+exit_slip_log+sellfee_log, entry leftover/lot composition, two-principal (1w/10w) contrast. Description only: no rule, no threshold scan, no passing verdict (292, no split-half). ANCHOR_ALL/1760 must match or script stops before 1765 tables. Data ends 2026-11-30."""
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
    day_overnight = np.zeros(e0-s0+1, bool); day_entry = np.zeros(e0-s0+1, bool); day_endhold = np.zeros(e0-s0+1, bool)
    day_ov_ent = np.full(e0-s0+1, -1, int); day_ov_sym = np.full(e0-s0+1, -1, int)
    trades = []; cur_trade = -1
    ntr = att = blk = sub = nosub = decide = skip = skip_noprice = entries = 0
    hold_days = pend_days = 0
    def try_buy(i, t, via_pend=False):
        nonlocal decide, skip, skip_noprice, hold, ent, exd
        nonlocal notional, leftover, buyfee, entries, cur_trade
        decide += 1
        if kind == "flat":
            hold = i; ent = t; exd = t+Hd; entries += 1; entry_dates.append(days[t]); day_entry[t-s0] = True
            trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend))); cur_trade = len(trades)-1
            return True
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
        hold = i; ent = t; exd = t+Hd; entries += 1; entry_dates.append(days[t]); day_entry[t-s0] = True
        trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend),
                           cash_before=float(cash), lots=int(sh), entry_px_raw=float(px),
                           notional=float(notional), leftover=float(leftover),
                           buyfee=float(buyfee), buy_slip_amt=float(notional*slip))); cur_trade = len(trades)-1
        return True
    for t in range(s0, e0+1):
        day_overnight[t-s0] = hold >= 0
        if hold >= 0:
            day_ov_ent[t-s0] = ent; day_ov_sym[t-s0] = hold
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
                if cur_trade >= 0:
                    _pos_prev = notional*P[t-1, hold]/P[ent, hold]
                    trades[cur_trade].update(
                        sell_gross=float(sn_gross), sell_sn=float(sn), sellfee=float(sf),
                        sell_slip_amt=float(sn_gross*slip), pos_prev=float(_pos_prev),
                        nav_prev=float(leftover+_pos_prev), cash_after=float(cash),
                        cum_r_to_exit=float(r))
            hold = -1; ntr += 1; exit_dates.append(days[t])
            if cur_trade >= 0: trades[cur_trade]["ex"] = int(t); cur_trade = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t, via_pend=True)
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
        day_endhold[t-s0] = hold >= 0
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                    decide=decide, skip=skip, skip_noprice=skip_noprice,
                    entries=entries, hold_days=hold_days, pend_days=pend_days,
                    entry_dates=entry_dates, exit_dates=exit_dates,
                    day_overnight=day_overnight, day_entry=day_entry,
                    day_endhold=day_endhold, day_ov_ent=day_ov_ent,
                    day_ov_sym=day_ov_sym, trades=trades), fees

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

# ---------- anchors + full-universe slip01 (1655/1660 caliber) ----------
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
strat_curves = {}
for prin, must in [(10000.0, 2.4260), (100000.0, 2.7549)]:
    tag = f"slip01_lot_{int(prin)}"
    cur, sts, fees = run_cell(cands_f, "real_lot", (prin, 0.001))
    o = report(tag, cur, mret_f, sts); fee_report(tag, fees)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_{tag} med={o['med']:.4f} must={must:.4f} match={ok}")
    strat_curves[int(prin)] = (cur, sts)
    rcur, rsts, rfees = run_cell(cands_r, "real_lot", (prin, 0.001))
    rand = report(f"rand_slip01_lot_{int(prin)}", rcur, mret_f, rsts)
    fee_report(f"rand_slip01_lot_{int(prin)}", rfees)
    print(f"RAND_INCR principal={int(prin)} incr={o['med']-rand['med']:.4f} "
          f"ratio={o['med']/rand['med']:.4f} strat_med={o['med']:.4f} rand_med={rand['med']:.4f}")
print(f"ANCHOR_ALL match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; monthly NOT read"); raise SystemExit(1)

# ---------- 1695: hold_closed 47 days composition ----------
print("DEF1695 hold_closed day=top10-month day with gate closed (not above[t-1]) and literal "
      "holding (overnight into day OR entry at close, 1680/1690); attributed to overnight trade "
      "carried into day (entry index recorded passively); age=trading days t-entry_t; "
      "segment=maximal consecutive hold_closed days within one top10 month from same trade; "
      "entry_before_month=entry_t before that month first trading day, else entry_inside_month; "
      "first_age=age on segment first day; exit_day=trade exit_t==t; closed_run=consecutive "
      "gate-closed days ending t (full window); slog/xlog/ewlog=1690 daily logs summed over "
      "group per seed, mean/med/p10/p90 over 30 seeds, group means add to hold_closed total")
tt_all = list(range(s0, e0+1))
gate_open = np.array([bool(above_f[t-1]) for t in tt_all])
ew = mret_f[tt_all]; ew_log = np.log1p(ew)
assert len(tt_all) == len(dts) == 1431
months = sorted({x[:7] for x in dts})
midx = {mo: np.array([i for i, x in enumerate(dts) if x[:7] == mo]) for mo in months}
def ew_sub(idx, mask):
    x = ew[idx][mask]
    return (float(np.prod(1+x)-1) if len(x) else 0.0), float(np.log1p(x).sum()) if len(x) else 0.0
mrows = []
for mo in months:
    idx = midx[mo]; go = gate_open[idx]
    cc, cl = ew_sub(idx, ~go)
    mrows.append(dict(mo=mo, idx=idx, nd=len(idx), closed_n=int((~go).sum()),
                      open_n=int(go.sum()), closed_comp=cc, closed_log=cl))
neg = [r for r in mrows if r["closed_n"] > 0 and r["closed_comp"] < 0]
top10 = sorted(neg, key=lambda r: r["closed_comp"])[:10]
top10_mos = [r["mo"] for r in top10]
expect = ["2024-01", "2022-04", "2026-10", "2024-06", "2026-06",
          "2022-09", "2022-01", "2021-01", "2026-05", "2022-12"]
cash10 = -sum(r["closed_log"] for r in top10)
# consecutive gate-closed run length ending at each window day
closed_run = np.zeros(len(dts), int); run = 0
for i in range(len(dts)):
    run = 0 if gate_open[i] else run + 1
    closed_run[i] = run

def summ(v):
    v = np.array(v, float)
    return (f"mean={v.mean():.4f} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
            f"p90={np.percentile(v,90):.4f} frac_pos={(v>0).mean():.4f}")
def cnt(v):
    v = np.array(v, float)
    return f"med={np.median(v):.0f} range={int(v.min())}-{int(v.max())} mean={v.mean():.2f}"
def dist(v):
    v = np.array(v, float)
    if len(v) == 0: return "n=0"
    return (f"n={len(v)} mean={v.mean():.2f} med={np.median(v):.1f} "
            f"p10={np.percentile(v,10):.1f} p90={np.percentile(v,90):.1f} "
            f"min={v.min():.0f} max={v.max():.0f}")

# per-seed hold_closed records
REC = {}
for prin in (10000, 100000):
    cur, sts = strat_curves[prin]
    seeds = []
    for k in range(len(cur)):
        nav_prev = np.concatenate([[1.0], cur[k, :-1]])
        sd = cur[k]/nav_prev - 1
        slog = np.log1p(sd); xlog = slog - ew_log
        hold = sts[k]["day_overnight"] | sts[k]["day_entry"]
        trade_by_ent = {tr["ent"]: tr for tr in sts[k]["trades"]}
        recs = []
        for r in top10:
            idx = r["idx"]; mo_start_t = s0 + int(idx[0])
            prev_i, prev_ent, seg_id = None, None, -1
            for i in idx:
                if not (hold[i] and not gate_open[i]):
                    prev_i, prev_ent = None, None; continue
                t = s0 + int(i); ent = int(sts[k]["day_ov_ent"][i])
                tr = trade_by_ent.get(ent, {})
                if prev_i is None or int(i) != prev_i + 1 or ent != prev_ent:
                    seg_id += 1; seg_pos = 0
                else:
                    seg_pos += 1
                prev_i, prev_ent = int(i), ent
                recs.append(dict(mo=r["mo"], i=int(i), t=t, ent=ent,
                                 sym=int(sts[k]["day_ov_sym"][i]),
                                 age=t-ent if ent >= 0 else -1,
                                 entry_before=bool(ent >= 0 and ent < mo_start_t),
                                 entry_inside=bool(ent >= mo_start_t),
                                 entry_gate_open=bool(ent > 0 and above_f[ent-1]),
                                 via_pend=bool(tr.get("via_pend", False)),
                                 ex=int(tr.get("ex", -1)),
                                 exit_day=bool(tr.get("ex", -1) == t),
                                 seg=(r["mo"], seg_id), seg_pos=seg_pos,
                                 closed_run=int(closed_run[i]),
                                 entry_day_also=bool(sts[k]["day_entry"][i]),
                                 slog=float(slog[i]), xlog=float(xlog[i]),
                                 ewlog=float(ew_log[i])))
        # segment first_age / length backfill
        seg_first = {}
        for rc in recs:
            seg_first.setdefault(rc["seg"], rc)
        for rc in recs:
            rc["first_age"] = seg_first[rc["seg"]]["age"]
        entry_closed_top10 = int(sum(1 for r in top10 for i in r["idx"]
                                     if sts[k]["day_entry"][i] and not gate_open[i]))
        seeds.append(dict(recs=recs, entry_closed_top10=entry_closed_top10,
                          n_trades_total=len(sts[k]["trades"])))
    REC[prin] = seeds

a1695 = (top10_mos == expect and sum(r["closed_n"] for r in top10) == 150
         and int(gate_open.sum()) == 817 and abs(cash10 - 0.8505) < 0.00005
         and abs(float(np.prod(1+ew)) - 1.3631) < 0.00005 and len(neg) == 29)
for prin, must_slog, must_xlog in [(10000, -0.0751, 0.0827), (100000, -0.0762, 0.0815)]:
    ns = np.array([len(s["recs"]) for s in REC[prin]], float)
    ms = np.mean([sum(rc["slog"] for rc in s["recs"]) for s in REC[prin]])
    mx = np.mean([sum(rc["xlog"] for rc in s["recs"]) for s in REC[prin]])
    ec = sum(s["entry_closed_top10"] for s in REC[prin])
    ok = (np.median(ns) == 47 and ns.min() == 47 and ns.max() == 49
          and abs(ns.mean() - 47.50) < 1e-9 and ec == 0
          and abs(ms - must_slog) < 0.00006 and abs(mx - must_xlog) < 0.00006
          and all(rc["ent"] >= 0 for s in REC[prin] for rc in s["recs"]))
    a1695 &= ok
    print(f"ANCHOR1695 principal={prin} hold_closed_days med={np.median(ns):.0f} "
          f"range={int(ns.min())}-{int(ns.max())} mean={ns.mean():.2f} must=47/47-49/47.50 "
          f"entry_closed_top10_pooled={ec} slog_mean={ms:.4f} must={must_slog:.4f} "
          f"xlog_mean={mx:.4f} must={must_xlog:.4f} match={ok}")
print(f"ANCHOR1695 top10={','.join(top10_mos)} expect_match={top10_mos == expect} "
      f"closed_n_top10={sum(r['closed_n'] for r in top10)} must=150 "
      f"open_n_top10={sum(r['open_n'] for r in top10)} cash_log_top10={cash10:.4f} must=0.8505 "
      f"gate_open_total={int(gate_open.sum())} must=817 ew_terminal={float(np.prod(1+ew)):.4f} "
      f"must=1.3631 closed_neg_months={len(neg)}/61 match={a1695}")
if not a1695:
    print("STOP 1690 anchor mismatch; 47-day composition NOT read"); raise SystemExit(1)


# ---------- 1700: exit-day subset of 1695 hold_closed days ----------
print("DEF1700 exit_day=hold_closed rec with trade ex==t (age=10 scheduled exit, in a top10 "
      "month with gate closed); subset of 1695 hold_closed recs, same slog/xlog/ewlog; "
      "per-month sums per seed over 30 seeds; per-trade=one distinct trade (ent) within a seed, "
      "pooled 240 trades (8/seed); slot=trades grouped by entry date ent across seeds; "
      "carry_hc=sum over that trade's non-exit hold_closed days; description only")
from collections import Counter

def summ2(v):
    v = np.array(v, float)
    if len(v) == 0: return "n=0"
    return (f"n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} "
            f"p10={np.percentile(v,10):.4f} p25={np.percentile(v,25):.4f} "
            f"p75={np.percentile(v,75):.4f} p90={np.percentile(v,90):.4f} "
            f"min={v.min():.4f} max={v.max():.4f} frac_pos={(v>0).mean():.4f} "
            f"frac_neg={(v<0).mean():.4f} sum={v.sum():.4f}")

# exit anchor first (1695 exit_vs_carry numbers)
a1700 = True
for prin, must in [(10000, (-0.1274, -0.0866)), (100000, (-0.1311, -0.0904))]:
    seeds = REC[prin]
    ns = np.array([sum(1 for rc in s["recs"] if rc["exit_day"]) for s in seeds], float)
    ms = np.mean([sum(rc["slog"] for rc in s["recs"] if rc["exit_day"]) for s in seeds])
    mx = np.mean([sum(rc["xlog"] for rc in s["recs"] if rc["exit_day"]) for s in seeds])
    me = np.mean([sum(rc["ewlog"] for rc in s["recs"] if rc["exit_day"]) for s in seeds])
    ages = {rc["age"] for s in seeds for rc in s["recs"] if rc["exit_day"]}
    ok = (abs(ns.mean()-7.43) < 0.005 and int(ns.min()) == 7 and int(ns.max()) == 8
          and abs(ms-must[0]) < 0.00006 and abs(mx-must[1]) < 0.00006
          and abs(me-(-0.0407)) < 0.00006 and ages == {10})
    a1700 &= ok
    print(f"ANCHOR1700 principal={prin} exit_days med={np.median(ns):.0f} range={int(ns.min())}-{int(ns.max())} "
          f"mean={ns.mean():.2f} must=7/7-8/7.43 pooled={int(ns.sum())} slog_mean={ms:.4f} must={must[0]:.4f} "
          f"xlog_mean={mx:.4f} must={must[1]:.4f} ewlog_mean={me:.4f} must=-0.0407 ages={sorted(ages)} match={ok}")
print(f"ANCHOR1700 match={a1700}")
if not a1700:
    print("STOP 1695 exit-day anchor mismatch; composition NOT read"); raise SystemExit(1)

# ---------- 1710: per-trade decomposition of three-month exit-day xlog ----------
print("DEF1710 three_months=2022-01,2026-10,2022-04 (1705 ex-post selection on exit-xlog share); "
      "pool=exit_day recs (age=10, gate closed, top10 month) pooled over 30 seeds, each rec one "
      "trade-exit; stock_r=Rc[t,sym] (forward-adj close return, |r|>25% clipped to 0 in Rc/P engine), "
      "stock_log=log1p(stock_r); ew_r=mret_f[t], ewlog=log1p(ew_r); slog=portfolio daily log "
      "(incl leftover cash, exit slip 0.1% + sell fee on exit day); resid=slog-stock_log "
      "(cash-weight dilution + exit friction); identity xlog=stock_log-ewlog+resid; "
      "description only, no threshold scan, no rule change, no passing verdict (292)")
THREE = ["2022-01", "2026-10", "2022-04"]
OTHER = [mo for mo in top10_mos if mo not in THREE
         and sum(1 for s in REC[10000] for rc in s["recs"]
                 if rc["exit_day"] and rc["mo"] == mo) > 0]

def exit_recs(prin, mos):
    return [[rc for rc in s["recs"] if rc["exit_day"] and rc["mo"] in mos]
            for s in REC[prin]]

def enrich(rc):
    t, sym = rc["t"], rc["sym"]
    stock_r = float(Rc[t, sym]); stock_log = float(np.log1p(stock_r))
    ew_r = float(mret_f[t])
    return dict(mo=rc["mo"], t=t, sym=sym, date=days[t], ent_date=days[rc["ent"]],
                stock_r=stock_r, stock_r_raw=float(R[t, sym]), stock_log=stock_log,
                ew_r=ew_r, ewlog=float(rc["ewlog"]), minus_ewlog=-float(rc["ewlog"]),
                slog=float(rc["slog"]), resid=float(rc["slog"]) - stock_log,
                xlog=float(rc["xlog"]), gap_r=stock_r - ew_r,
                gap_log=stock_log - float(rc["ewlog"]))

# anchor: reproduce 1705 three-month pooled single-day means before reading decomposition
a1710 = True
for prin, must_x in [(10000, -0.0198), (100000, -0.0206)]:
    pool = [enrich(rc) for e in exit_recs(prin, THREE) for rc in e]
    mx = float(np.mean([p["xlog"] for p in pool]))
    ms = float(np.mean([p["slog"] for p in pool]))
    me = float(np.mean([p["ewlog"] for p in pool]))
    ident = max(abs(p["stock_log"] - p["ewlog"] + p["resid"] - p["xlog"]) for p in pool)
    ok = (len(pool) == 90 and abs(mx - must_x) < 0.00006
          and abs(me - (-0.0047)) < 0.00006 and ident < 1e-12
          and (prin != 10000 or abs(ms - (-0.0246)) < 0.00006))
    a1710 &= ok
    print(f"ANCHOR1710 principal={prin} pooled_n={len(pool)} must=90 xlog_per_day_mean={mx:.4f} "
          f"must={must_x:.4f} slog_per_day_mean={ms:.4f} ewlog_per_day_mean={me:.4f} "
          f"must_ewlog=-0.0047 identity_max_err={ident:.2e} match={ok}")
print(f"ANCHOR1710 match={a1710}")
if not a1710:
    print("STOP 1705 anchor mismatch; decomposition NOT read"); raise SystemExit(1)
print(f"GROUPS1710 three={','.join(THREE)} other_exit={','.join(OTHER)}")

FIELDS = ["stock_r", "stock_log", "ew_r", "ewlog", "minus_ewlog",
          "gap_r", "gap_log", "resid", "slog", "xlog"]
for prin in (10000, 100000):
    for label, mos in [(mo, [mo]) for mo in THREE] + \
                      [("THREE", THREE), ("OTHER_EXIT", OTHER), ("ALL_EXIT7", THREE + OTHER)]:
        pool = [enrich(rc) for e in exit_recs(prin, mos) for rc in e]
        print(f"POOL1710 principal={prin} group={label} pooled_n={len(pool)} "
              f"distinct_exit_dates={len({p['date'] for p in pool})} "
              f"exit_dates={sorted({p['date'] for p in pool})} "
              f"distinct_syms={len({p['sym'] for p in pool})} "
              f"distinct_entry_dates={len({p['ent_date'] for p in pool})} "
              f"clipped_stock_r_n={sum(1 for p in pool if p['stock_r'] != p['stock_r_raw'])}")
        for f in FIELDS:
            print(f"DIST1710 principal={prin} group={label} field={f} "
                  f"{summ2([p[f] for p in pool])}")
        # mean decomposition shares of xlog mean (sign-aware: >0 = pushes same way as xlog mean)
        mx = np.mean([p["xlog"] for p in pool])
        parts = {f: float(np.mean([p[f] for p in pool]))
                 for f in ("stock_log", "minus_ewlog", "resid", "gap_log")}
        print(f"DECOMP1710 principal={prin} group={label} xlog_mean={mx:.4f} "
              f"stock_log_mean={parts['stock_log']:.4f} share_of_xlog={parts['stock_log']/mx:.4f} "
              f"minus_ewlog_mean={parts['minus_ewlog']:.4f} share_of_xlog={parts['minus_ewlog']/mx:.4f} "
              f"resid_mean={parts['resid']:.4f} share_of_xlog={parts['resid']/mx:.4f} "
              f"gap_log_mean={parts['gap_log']:.4f} check_sum="
              f"{parts['stock_log']+parts['minus_ewlog']+parts['resid']:.4f}")
        # sign quadrants stock_log x ewlog, and gap sign
        for sname, smask in [("stock_down", lambda p: p["stock_log"] < 0),
                             ("stock_up", lambda p: p["stock_log"] > 0)]:
            for ename, emask in [("ew_down", lambda p: p["ewlog"] < 0),
                                 ("ew_up", lambda p: p["ewlog"] > 0)]:
                sub = [p for p in pool if smask(p) and emask(p)]
                if sub:
                    print(f"QUAD1710 principal={prin} group={label} cell={sname}_{ename} "
                          f"n={len(sub)} frac={len(sub)/len(pool):.4f} "
                          f"xlog_mean={np.mean([p['xlog'] for p in sub]):.4f} "
                          f"stock_log_mean={np.mean([p['stock_log'] for p in sub]):.4f} "
                          f"ewlog_mean={np.mean([p['ewlog'] for p in sub]):.4f}")
        print(f"SIGN1710 principal={prin} group={label} "
              f"frac_stock_down={np.mean([p['stock_log']<0 for p in pool]):.4f} "
              f"frac_ew_down={np.mean([p['ewlog']<0 for p in pool]):.4f} "
              f"frac_gap_log_neg={np.mean([p['gap_log']<0 for p in pool]):.4f} "
              f"frac_xlog_neg={np.mean([p['xlog']<0 for p in pool]):.4f} "
              f"frac_resid_neg={np.mean([p['resid']<0 for p in pool]):.4f} "
              f"distinct_ewlog_values={sorted({round(p['ewlog'],4) for p in pool})}")
    # per-seed sums (3 exits/seed in THREE): component means add to per-seed xlog mean
    for label, mos in [("THREE", THREE), ("OTHER_EXIT", OTHER)]:
        rows = []
        for e in exit_recs(prin, mos):
            ps = [enrich(rc) for rc in e]
            rows.append({f: float(sum(p[f] for p in ps))
                         for f in ("stock_log", "minus_ewlog", "resid", "xlog", "slog", "ewlog")})
        print(f"PERSEED1710 principal={prin} group={label} " +
              " ".join(f"{f}_sum {summ([r[f] for r in rows])}"
                       for f in ("stock_log", "minus_ewlog", "resid", "xlog")))
    # left tail: worst 9 of 90 THREE exits by xlog (bottom decile count, fixed) vs rest
    pool = sorted([enrich(rc) for e in exit_recs(prin, THREE) for rc in e],
                  key=lambda p: p["xlog"])
    for label, sub in [("WORST9", pool[:9]), ("REST81", pool[9:])]:
        from collections import Counter as _C
        print(f"TAIL1710 principal={prin} group={label} n={len(sub)} "
              f"months={dict(sorted(_C(p['mo'] for p in sub).items()))} " +
              " ".join(f"{f}_mean={np.mean([p[f] for p in sub]):.4f} "
                       f"{f}_med={np.median([p[f] for p in sub]):.4f}"
                       for f in ("xlog", "stock_log", "ewlog", "minus_ewlog", "resid", "gap_log")))
    print(f"TAIL1710 principal={prin} worst9_xlog_sum_share_of_three_sum="
          f"{sum(p['xlog'] for p in pool[:9])/sum(p['xlog'] for p in pool):.4f} "
          f"worst9_stock_log_sum={sum(p['stock_log'] for p in pool[:9]):.4f} "
          f"three_stock_log_sum={sum(p['stock_log'] for p in pool):.4f}")


# ---------- 1715: worst-9 entry timing / holding span / same-day EW ----------
print("DEF1715 worst9=9 smallest-xlog records of 1710 THREE pooled 90 exits per principal "
      "(fixed count=bottom decile of 90, same selection as 1710 TAIL, ex-post on outcome); "
      "per record: seed, entry date/month, entry trading-day ordinal within entry month, "
      "entry_rel_exit_month_start=ent_t minus first trading day index of exit month "
      "(negative=entered before exit month), entry_before_exit_month, entry_gate_open=above[ent-1], "
      "via_pend (limit-up substitute next-day buy), exit date/ordinal, age=t-ent trading days, "
      "calendar_span=exit_date-entry_date in calendar days, stock_r/ew_r same exit day, xlog and "
      "its share of THREE xlog sum; groups WORST9 vs REST81 vs APR_REST21 (2022-04 non-worst) vs "
      "THREE90; description only, no rule/threshold/verdict (292)")
from datetime import date as _date
def _d(x):
    y, m, dd = map(int, x.split("-")); return _date(y, m, dd)
_month_first = {}
for _i, _x in enumerate(days):
    _month_first.setdefault(_x[:7], _i)
def pool1715(prin):
    out = []
    for k, seed in enumerate(REC[prin]):
        for rc in seed["recs"]:
            if not (rc["exit_day"] and rc["mo"] in THREE):
                continue
            p = enrich(rc)
            ent_date = days[rc["ent"]]; exit_date = days[rc["t"]]
            p.update(seed=k, ent=rc["ent"], age=rc["age"],
                     ent_month=ent_date[:7],
                     ent_ord_in_month=rc["ent"] - _month_first[ent_date[:7]] + 1,
                     exit_ord_in_month=rc["t"] - _month_first[rc["mo"]] + 1,
                     ent_rel_exit_month_start=rc["ent"] - _month_first[rc["mo"]],
                     entry_before=rc["entry_before"], entry_gate_open=rc["entry_gate_open"],
                     via_pend=rc["via_pend"], closed_run_exit=rc["closed_run"],
                     seg_pos=rc["seg_pos"], first_age=rc["first_age"],
                     calendar_span=(_d(exit_date) - _d(ent_date)).days)
            out.append(p)
    return sorted(out, key=lambda p: p["xlog"])
POOLS1715 = {prin: pool1715(prin) for prin in (10000, 100000)}
# anchor: reproduce 1710 worst-9 facts before reading composition
a1715 = True
for prin, must_share in [(10000, 0.3260), (100000, 0.3268)]:
    pool = POOLS1715[prin]; w9 = pool[:9]
    share = sum(p["xlog"] for p in w9) / sum(p["xlog"] for p in pool)
    msr = float(np.mean([p["stock_r"] for p in w9]))
    ok = (len(pool) == 90 and all(p["mo"] == "2022-04" for p in w9)
          and abs(share - must_share) < 0.00006 and abs(msr - (-0.0604)) < 0.00006
          and abs(float(np.mean([p["xlog"] for p in pool]))
                  - (-0.0198 if prin == 10000 else -0.0206)) < 0.00006)
    a1715 &= ok
    print(f"ANCHOR1715 principal={prin} pooled_n={len(pool)} must=90 worst9_months="
          f"{dict(sorted(Counter(p['mo'] for p in w9).items()))} must_all=2022-04 "
          f"worst9_stock_r_mean={msr:.4f} must=-0.0604 worst9_xlog_sum_share={share:.4f} "
          f"must={must_share:.4f} match={ok}")
print(f"ANCHOR1715 match={a1715}")
if not a1715:
    print("STOP 1710 worst-9 anchor mismatch; composition NOT read"); raise SystemExit(1)
for prin in (10000, 100000):
    pool = POOLS1715[prin]; w9, rest = pool[:9], pool[9:]
    apr_rest = [p for p in rest if p["mo"] == "2022-04"]
    tot_x = sum(p["xlog"] for p in pool)
    for rank, p in enumerate(w9, 1):
        print(f"WORST9_1715 principal={prin} rank={rank} seed={p['seed']} mo={p['mo']} "
              f"entry_date={p['ent_date']} entry_month={p['ent_month']} "
              f"entry_ord_in_month={p['ent_ord_in_month']} "
              f"entry_rel_exit_month_start_td={p['ent_rel_exit_month_start']} "
              f"entry_before_exit_month={p['entry_before']} entry_gate_open={p['entry_gate_open']} "
              f"via_pend={p['via_pend']} exit_date={p['date']} exit_ord_in_month={p['exit_ord_in_month']} "
              f"age_td={p['age']} calendar_span_d={p['calendar_span']} "
              f"closed_run_exit={p['closed_run_exit']} seg_pos={p['seg_pos']} first_age={p['first_age']} "
              f"stock_r={p['stock_r']:.4f} stock_log={p['stock_log']:.4f} ew_r={p['ew_r']:.4f} "
              f"ewlog={p['ewlog']:.4f} minus_ewlog={p['minus_ewlog']:.4f} resid={p['resid']:.4f} "
              f"xlog={p['xlog']:.4f} xlog_share_of_three_sum={p['xlog']/tot_x:.4f}")
    for label, sub in [("WORST9", w9), ("REST81", rest), ("APR_REST21", apr_rest), ("THREE90", pool)]:
        print(f"SUM1715 principal={prin} group={label} n={len(sub)} "
              f"entry_months={dict(sorted(Counter(p['ent_month'] for p in sub).items()))} "
              f"distinct_entry_dates={len({p['ent_date'] for p in sub})} "
              f"entry_dates={sorted(Counter(p['ent_date'] for p in sub).items())} "
              f"distinct_exit_dates={len({p['date'] for p in sub})} "
              f"exit_dates={sorted(Counter(p['date'] for p in sub).items())} "
              f"distinct_syms={len({p['sym'] for p in sub})} "
              f"ages_td={sorted(Counter(p['age'] for p in sub).items())} "
              f"calendar_spans_d={sorted(Counter(p['calendar_span'] for p in sub).items())} "
              f"entry_rel_exit_month_start_td={sorted(Counter(p['ent_rel_exit_month_start'] for p in sub).items())} "
              f"entry_ord_in_month={sorted(Counter(p['ent_ord_in_month'] for p in sub).items())} "
              f"frac_entry_before_exit_month={np.mean([p['entry_before'] for p in sub]):.4f} "
              f"frac_entry_gate_open={np.mean([p['entry_gate_open'] for p in sub]):.4f} "
              f"frac_via_pend={np.mean([p['via_pend'] for p in sub]):.4f} "
              f"stock_r_distinct={sorted({round(p['stock_r'],4) for p in sub})} "
              f"ew_r_distinct={sorted({round(p['ew_r'],4) for p in sub})} "
              f"frac_ew_r_pos={np.mean([p['ew_r']>0 for p in sub]):.4f} "
              f"frac_ew_r_neg={np.mean([p['ew_r']<0 for p in sub]):.4f} "
              f"xlog_sum={sum(p['xlog'] for p in sub):.4f} xlog_mean={np.mean([p['xlog'] for p in sub]):.4f} "
              f"xlog_sum_share_of_three={sum(p['xlog'] for p in sub)/tot_x:.4f}")
_w9a = {(p["seed"], p["ent_date"], p["date"]) for p in POOLS1715[10000][:9]}
_w9b = {(p["seed"], p["ent_date"], p["date"]) for p in POOLS1715[100000][:9]}
print(f"OVERLAP1715 worst9_1w_vs_10w same_seed_entry_exit_n={len(_w9a & _w9b)} of 9 "
      f"only_1w={sorted(_w9a - _w9b)} only_10w={sorted(_w9b - _w9a)}")
print("NOTE1715 description only: worst9 selected ex-post on realized exit-day xlog "
      "(selection on outcome, inherited from 1705/1710); 9 records share one exit date and one "
      "same-day EW value by construction of the pool, records across seeds are not independent; "
      "age is the engine scheduled 10-trading-day hold (exit deferred only on limit-down/suspension, "
      "none in worst9 if ages all 10); entry timing fields describe this realized sample only, "
      "no entry-timing rule, no threshold scan, no split-half, no passing verdict (292)")


# ---------- 1720: same-stock same-day seed-duplication groups in THREE90 ----------
print("DEF1720 group_key=(sym,entry_date,exit_date) within 1710 THREE pooled 90 exit records "
      "per principal; group_size=number of seeds (of 30) holding that identical stock/entry/exit; "
      "also keys (sym,exit_date) and (sym,entry_date) counted to check equivalence; "
      "HHI=sum((k/90)^2) over groups, effective_groups=1/HHI, record_weighted_mean_k=sum(k^2)/90, "
      "duplicate_records=90-n_groups (records beyond first copy per group); xlog shares use THREE "
      "xlog sum denominator (negative, sign-aware); stock identity not named (1710 caliber, group "
      "labelled by month/entry/exit only); description only, no rule/threshold/verdict (292)")
from collections import defaultdict as _dd
def groups1720(pool):
    g=_dd(list)
    for p in pool: g[(p["sym"],p["ent_date"],p["date"])].append(p)
    rows=[]
    for (sym,ent,ex),ps in g.items():
        rows.append(dict(sym=sym,ent=ent,exit=ex,mo=ps[0]["mo"],k=len(ps),
                         seeds=sorted(p["seed"] for p in ps),
                         stock_r=ps[0]["stock_r"],ew_r=ps[0]["ew_r"],
                         xlog_sum=sum(p["xlog"] for p in ps),
                         xlog_mean=float(np.mean([p["xlog"] for p in ps])),
                         xlog_min=min(p["xlog"] for p in ps),xlog_max=max(p["xlog"] for p in ps),
                         resid_min=min(p["resid"] for p in ps),resid_max=max(p["resid"] for p in ps),
                         ages=sorted({p["age"] for p in ps})))
    return sorted(rows,key=lambda r:(r["exit"],-r["k"],r["xlog_mean"]))
GROUPS1720={}
a1720=True
for prin,must_share in [(10000,0.3260),(100000,0.3268)]:
    pool=POOLS1715[prin]; w9=pool[:9]; rows=groups1720(pool); GROUPS1720[prin]=rows
    tot_x=sum(p["xlog"] for p in pool)
    w9keys={(p["sym"],p["ent_date"],p["date"]) for p in w9}
    w9row=[r for r in rows if (r["sym"],r["ent"],r["exit"]) in w9keys]
    keys_se=len({(p["sym"],p["date"]) for p in pool})
    keys_en=len({(p["sym"],p["ent_date"]) for p in pool})
    ok=(len(pool)==90 and sum(r["k"] for r in rows)==90 and len(w9keys)==1
        and len(w9row)==1 and w9row[0]["k"]==9
        and abs(w9row[0]["xlog_sum"]/tot_x-must_share)<0.00006
        and abs(w9row[0]["stock_r"]-(-0.0604))<0.00006
        and w9row[0]["ent"]=="2022-03-31" and w9row[0]["exit"]=="2022-04-18")
    a1720&=ok
    print(f"ANCHOR1720 principal={prin} pooled_n={len(pool)} must=90 n_groups={len(rows)} "
          f"sum_k={sum(r['k'] for r in rows)} keys_sym_exit={keys_se} keys_sym_entry={keys_en} "
          f"worst9_distinct_keys={len(w9keys)} must=1 worst9_group_k={w9row[0]['k'] if w9row else -1} must=9 "
          f"worst9_group_entry={w9row[0]['ent'] if w9row else 'NA'} exit={w9row[0]['exit'] if w9row else 'NA'} "
          f"stock_r={w9row[0]['stock_r']:.4f} must=-0.0604 xlog_sum={w9row[0]['xlog_sum']:.4f} "
          f"share={w9row[0]['xlog_sum']/tot_x:.4f} must={must_share:.4f} match={ok}")
print(f"ANCHOR1720 match={a1720}")
if not a1720:
    print("STOP 1715 anchor mismatch; duplication NOT read"); raise SystemExit(1)
for prin in (10000,100000):
    pool=POOLS1715[prin]; rows=GROUPS1720[prin]; tot_x=sum(p["xlog"] for p in pool)
    ks=[r["k"] for r in rows]; hhi=sum((k/90)**2 for k in ks)
    print(f"SUM1720 principal={prin} n_records=90 n_groups={len(rows)} distinct_syms={len({p['sym'] for p in pool})} "
          f"distinct_entry_dates={len({p['ent_date'] for p in pool})} distinct_exit_dates={len({p['date'] for p in pool})} "
          f"k_min={min(ks)} k_med={float(np.median(ks)):.1f} k_mean={np.mean(ks):.4f} k_max={max(ks)} "
          f"k_dist_groups={sorted(Counter(ks).items())} "
          f"records_by_k={sorted((k,k*c) for k,c in Counter(ks).items())} "
          f"singleton_groups={sum(1 for k in ks if k==1)} duplicate_records_beyond_first={90-len(rows)} "
          f"frac_records_in_k_ge2={sum(k for k in ks if k>=2)/90:.4f} "
          f"frac_records_in_k_ge5={sum(k for k in ks if k>=5)/90:.4f} "
          f"frac_records_in_k_ge9={sum(k for k in ks if k>=9)/90:.4f} "
          f"record_weighted_mean_k={sum(k*k for k in ks)/90:.4f} "
          f"mean_other_seeds_same_group={sum(k*(k-1) for k in ks)/90:.4f} "
          f"HHI={hhi:.4f} effective_groups={1/hhi:.4f} "
          f"top1_group_record_share={max(ks)/90:.4f} "
          f"top3_groups_record_share={sum(sorted(ks,reverse=True)[:3])/90:.4f} "
          f"xlog_sum_three={tot_x:.4f}")
    for gi,r in enumerate(sorted(rows,key=lambda r:r["xlog_mean"]),1):
        print(f"GROUP1720 principal={prin} rank_by_xlog_mean={gi} mo={r['mo']} entry={r['ent']} exit={r['exit']} "
              f"k_seeds={r['k']} record_share={r['k']/90:.4f} seeds={r['seeds']} ages_td={r['ages']} "
              f"stock_r={r['stock_r']:.4f} ew_r={r['ew_r']:.4f} xlog_mean={r['xlog_mean']:.4f} "
              f"xlog_min={r['xlog_min']:.4f} xlog_max={r['xlog_max']:.4f} xlog_sum={r['xlog_sum']:.4f} "
              f"xlog_sum_share_of_three={r['xlog_sum']/tot_x:.4f} "
              f"resid_min={r['resid_min']:.4f} resid_max={r['resid_max']:.4f}")
    for mo in THREE:
        sub=[p for p in pool if p["mo"]==mo]; mrows=[r for r in rows if r["mo"]==mo]
        mks=[r["k"] for r in mrows]; mhhi=sum((k/len(sub))**2 for k in mks)
        print(f"MONTH1720 principal={prin} mo={mo} n_records={len(sub)} entry_dates={sorted({p['ent_date'] for p in sub})} "
              f"exit_dates={sorted({p['date'] for p in sub})} n_groups={len(mrows)} k_sorted_desc={sorted(mks,reverse=True)} "
              f"k_dist_groups={sorted(Counter(mks).items())} duplicate_records_beyond_first={len(sub)-len(mrows)} "
              f"record_weighted_mean_k={sum(k*k for k in mks)/len(sub):.4f} HHI_within_month={mhhi:.4f} "
              f"effective_groups={1/mhhi:.4f} largest_group_k={max(mks)} largest_record_share={max(mks)/len(sub):.4f} "
              f"xlog_sum={sum(p['xlog'] for p in sub):.4f} xlog_sum_share_of_three={sum(p['xlog'] for p in sub)/tot_x:.4f}")
    # cumulative concentration: groups sorted by xlog_sum ascending (most negative first)
    cum=0.0
    for gi,r in enumerate(sorted(rows,key=lambda r:r["xlog_sum"]),1):
        cum+=r["xlog_sum"]
        print(f"CUM1720 principal={prin} rank_by_xlog_sum={gi} mo={r['mo']} entry={r['ent']} exit={r['exit']} "
              f"k={r['k']} cum_records={sum(x['k'] for x in sorted(rows,key=lambda x:x['xlog_sum'])[:gi])} "
              f"xlog_sum={r['xlog_sum']:.4f} cum_xlog_sum={cum:.4f} cum_share_of_three={cum/tot_x:.4f}")
    # per-seed: each seed contributes how many records / distinct groups
    seed_n=Counter(p["seed"] for p in pool)
    print(f"SEED1720 principal={prin} n_seeds={len(seed_n)} records_per_seed_dist={sorted(Counter(seed_n.values()).items())} "
          f"seeds_in_largest_group={max(rows,key=lambda r:r['k'])['seeds']}")
_ka={(r["sym"],r["ent"],r["exit"]):r["k"] for r in GROUPS1720[10000]}
_kb={(r["sym"],r["ent"],r["exit"]):r["k"] for r in GROUPS1720[100000]}
print(f"OVERLAP1720 groups_1w={len(_ka)} groups_10w={len(_kb)} same_keys={len(set(_ka)&set(_kb))} "
      f"same_key_same_k={sum(1 for kk in set(_ka)&set(_kb) if _ka[kk]==_kb[kk])} "
      f"k_diffs={sorted((str(kk[1:]),_ka[kk],_kb[kk]) for kk in set(_ka)&set(_kb) if _ka[kk]!=_kb[kk])}")
print("NOTE1720 description only: THREE months/exit dates ex-post selected (1705/1710, selection on "
      "outcome); 90 records are 30 seeds x 3 fixed exit dates, seeds draw from the same small mask "
      "pool on the same entry day, so same-stock same-day duplicates are structural, records/groups "
      "are not independent draws and effective_groups is a concentration descriptor, not a sample-size "
      "claim; xlog within a group differs only via resid (leftover-cash weight + exit friction); "
      "no de-duplication rule, no threshold scan, no split-half, no passing verdict (292)")


# ---------- 1725: 10 groups, group-equal vs record-weighted composition ----------
print("DEF1725 groups=1720 key (sym,entry_date,exit_date), 10 groups in THREE90 per principal; "
      "group value=within-group mean of records (stock_r/ew_r/stock_log/ewlog identical within "
      "group, xlog/slog/resid vary only via resid); record_weighted_mean=sum(k_g*mean_g)/90 "
      "(=pooled 90 mean, 1710 caliber); group_equal_mean=sum(mean_g)/10; diff=group_equal minus "
      "record_weighted; identity xlog=stock_log-ewlog+resid holds under both weightings and for "
      "diff; per-group diff contribution=(1/10-k_g/90)*mean_g, sums to diff; sd=population sd "
      "(record sd over 90 records, group sd over 10 group means); frac_neg_group=share of 10 "
      "group means <0, frac_neg_record=share of 90 records <0; corr across 10 groups only; "
      "description only, no rule/threshold/month-picking/verdict (292)")
from collections import defaultdict as _dd25
F25=["xlog","stock_log","minus_ewlog","resid","gap_log","slog","ewlog","stock_r","ew_r"]
def grows1725(pool):
    g=_dd25(list)
    for p in pool: g[(p["sym"],p["ent_date"],p["date"])].append(p)
    rows=[]
    for (sym,ent,ex),ps in g.items():
        r=dict(sym=sym,ent=ent,exit=ex,mo=ps[0]["mo"],k=len(ps))
        for f in F25: r[f]=float(np.mean([p[f] for p in ps]))
        r["xlog_sum"]=sum(p["xlog"] for p in ps)
        r["frac_xlog_neg_in_group"]=float(np.mean([p["xlog"]<0 for p in ps]))
        rows.append(r)
    return sorted(rows,key=lambda r:r["xlog"])
# anchor first: reproduce 1720 headline numbers exactly, else stop
a1725=True; G25={}
for prin,must in [(10000,dict(tot=-1.7857,share30=0.3657,share9=0.3260)),
                  (100000,dict(tot=-1.8539,share30=0.3591,share9=0.3268))]:
    pool=POOLS1715[prin]; rows=grows1725(pool); G25[prin]=rows
    ks=sorted([r["k"] for r in rows],reverse=True); hhi=sum((k/90)**2 for k in ks)
    tot=sum(p["xlog"] for p in pool)
    r30=[r for r in rows if r["k"]==30]; r9=[r for r in rows if r["k"]==9]
    ok=(len(pool)==90 and len(rows)==10 and ks==[30,9,8,8,8,8,8,5,3,3]
        and 90-len(rows)==80 and sum(1 for k in ks if k==1)==0
        and abs(hhi-0.1659)<0.00006 and abs(1/hhi-6.0268)<0.0006
        and abs(tot-must["tot"])<0.0002 and len(r30)==1 and r30[0]["mo"]=="2022-01"
        and abs(r30[0]["xlog_sum"]/tot-must["share30"])<0.00006
        and len(r9)==1 and abs(r9[0]["xlog_sum"]/tot-must["share9"])<0.00006)
    a1725&=ok
    print(f"ANCHOR1725_PRE principal={prin} pooled_n={len(pool)} n_groups={len(rows)} "
          f"k_sorted_desc={ks} duplicate_beyond_first={90-len(rows)} singleton=0 "
          f"HHI={hhi:.4f} must=0.1659 effective_groups={1/hhi:.4f} must=6.0268 "
          f"xlog_sum={tot:.4f} must={must['tot']:.4f} "
          f"k30_mo={r30[0]['mo'] if r30 else 'NA'} k30_share={r30[0]['xlog_sum']/tot:.4f} "
          f"must={must['share30']:.4f} worst9group_share={r9[0]['xlog_sum']/tot:.4f} "
          f"must={must['share9']:.4f} match={ok}")
print(f"ANCHOR1725_PRE match={a1725}")
if not a1725:
    print("STOP 1720 anchor mismatch; 1725 weighting tables NOT read"); raise SystemExit(1)
for prin in (10000,100000):
    pool=POOLS1715[prin]; rows=G25[prin]; tot=sum(p["xlog"] for p in pool)
    gsum_x=sum(r["xlog"] for r in rows)  # =10*group-equal mean
    print(f"WEIGHT1725 principal={prin} n_records=90 n_groups=10 "
          f"weight_delta_by_k={sorted((k,round(0.1-k/90,4)) for k in sorted({r['k'] for r in rows}))} "
          f"month_record_weight={[(mo,round(sum(r['k'] for r in rows if r['mo']==mo)/90,4)) for mo in THREE]} "
          f"month_group_weight={[(mo,round(sum(1 for r in rows if r['mo']==mo)/10,4)) for mo in THREE]} "
          f"month_n_groups={[(mo,sum(1 for r in rows if r['mo']==mo)) for mo in THREE]}")
    means={}
    for f in F25:
        rec=float(np.mean([p[f] for p in pool]))
        grp=float(np.mean([r[f] for r in rows])); means[f]=(rec,grp,grp-rec)
        print(f"MEAN1725 principal={prin} field={f} record_weighted_mean={rec:.4f} "
              f"group_equal_mean={grp:.4f} diff_group_minus_record={grp-rec:.4f} "
              f"ratio_group_over_record={(grp/rec if rec!=0 else float('nan')):.4f} "
              f"record_med={np.median([p[f] for p in pool]):.4f} "
              f"group_mean_med={np.median([r[f] for r in rows]):.4f} "
              f"record_sd_pop={np.std([p[f] for p in pool]):.4f} "
              f"group_mean_sd_pop={np.std([r[f] for r in rows]):.4f} "
              f"record_min={min(p[f] for p in pool):.4f} record_max={max(p[f] for p in pool):.4f} "
              f"group_mean_min={min(r[f] for r in rows):.4f} group_mean_max={max(r[f] for r in rows):.4f} "
              f"frac_neg_record={np.mean([p[f]<0 for p in pool]):.4f} "
              f"frac_neg_groupmean={np.mean([r[f]<0 for r in rows]):.4f} "
              f"frac_pos_record={np.mean([p[f]>0 for p in pool]):.4f} "
              f"frac_pos_groupmean={np.mean([r[f]>0 for r in rows]):.4f}")
    dx=means["xlog"][2]
    print(f"DECOMP1725 principal={prin} diff_xlog={dx:.4f} "
          f"diff_stock_log={means['stock_log'][2]:.4f} share_of_diff_xlog={means['stock_log'][2]/dx:.4f} "
          f"diff_minus_ewlog={means['minus_ewlog'][2]:.4f} share_of_diff_xlog={means['minus_ewlog'][2]/dx:.4f} "
          f"diff_resid={means['resid'][2]:.4f} share_of_diff_xlog={means['resid'][2]/dx:.4f} "
          f"check_sum={means['stock_log'][2]+means['minus_ewlog'][2]+means['resid'][2]:.4f} "
          f"record_xlog_check={means['stock_log'][0]+means['minus_ewlog'][0]+means['resid'][0]:.4f} "
          f"group_xlog_check={means['stock_log'][1]+means['minus_ewlog'][1]+means['resid'][1]:.4f}")
    for gi,r in enumerate(rows,1):
        dw=0.1-r["k"]/90
        print(f"GROUPW1725 principal={prin} rank_by_xlog_mean={gi} mo={r['mo']} entry={r['ent']} "
              f"exit={r['exit']} k={r['k']} w_record={r['k']/90:.4f} w_group=0.1000 dw={dw:.4f} "
              f"stock_r={r['stock_r']:.4f} ew_r={r['ew_r']:.4f} stock_log={r['stock_log']:.4f} "
              f"minus_ewlog={r['minus_ewlog']:.4f} resid_mean={r['resid']:.4f} xlog_mean={r['xlog']:.4f} "
              f"frac_xlog_neg_in_group={r['frac_xlog_neg_in_group']:.4f} "
              f"xlog_record_share={r['xlog_sum']/tot:.4f} xlog_group_equal_share={r['xlog']/gsum_x:.4f} "
              f"contrib_diff_xlog={dw*r['xlog']:.4f} contrib_diff_stock_log={dw*r['stock_log']:.4f} "
              f"contrib_diff_minus_ewlog={dw*r['minus_ewlog']:.4f} contrib_diff_resid={dw*r['resid']:.4f}")
    print(f"CONTRIB1725 principal={prin} sum_contrib_diff_xlog="
          f"{sum((0.1-r['k']/90)*r['xlog'] for r in rows):.4f} must_equal_diff_xlog={dx:.4f} "
          f"largest_abs_contrib_mo_k={max(rows,key=lambda r:abs((0.1-r['k']/90)*r['xlog']))['mo']}/"
          f"{max(rows,key=lambda r:abs((0.1-r['k']/90)*r['xlog']))['k']} "
          f"largest_abs_contrib={max(((0.1-r['k']/90)*r['xlog'] for r in rows),key=abs):.4f}")
    for mo in THREE:
        sub=[p for p in pool if p["mo"]==mo]; mrows=[r for r in rows if r["mo"]==mo]
        print(f"MONTHW1725 principal={prin} mo={mo} n_records={len(sub)} n_groups={len(mrows)} "
              f"w_record={len(sub)/90:.4f} w_group={len(mrows)/10:.4f} "
              f"xlog_record_mean_within={np.mean([p['xlog'] for p in sub]):.4f} "
              f"xlog_group_equal_mean_within={np.mean([r['xlog'] for r in mrows]):.4f} "
              f"stock_r_record_mean_within={np.mean([p['stock_r'] for p in sub]):.4f} "
              f"stock_r_group_equal_mean_within={np.mean([r['stock_r'] for r in mrows]):.4f} "
              f"contrib_to_overall_record_xlog_mean={sum(p['xlog'] for p in sub)/90:.4f} "
              f"contrib_to_overall_group_xlog_mean={sum(r['xlog'] for r in mrows)/10:.4f} "
              f"contrib_diff_xlog={sum(r['xlog'] for r in mrows)/10-sum(p['xlog'] for p in sub)/90:.4f}")
    # negative / positive parts under both weightings (xlog and stock_r)
    for f in ("xlog","stock_r","stock_log"):
        print(f"NEGPOS1725 principal={prin} field={f} "
              f"neg_part_record_mean={sum(p[f] for p in pool if p[f]<0)/90:.4f} "
              f"neg_part_group_mean={sum(r[f] for r in rows if r[f]<0)/10:.4f} "
              f"pos_part_record_mean={sum(p[f] for p in pool if p[f]>0)/90:.4f} "
              f"pos_part_group_mean={sum(r[f] for r in rows if r[f]>0)/10:.4f} "
              f"n_neg_groups={sum(1 for r in rows if r[f]<0)} n_pos_groups={sum(1 for r in rows if r[f]>0)}")
    # sign quadrants stock_log x ewlog: records vs group means
    for sname,sm in [("stock_down",lambda v:v<0),("stock_up",lambda v:v>0)]:
        for ename,em in [("ew_down",lambda v:v<0),("ew_up",lambda v:v>0)]:
            nr=sum(1 for p in pool if sm(p["stock_log"]) and em(p["ewlog"]))
            ng=sum(1 for r in rows if sm(r["stock_log"]) and em(r["ewlog"]))
            if nr or ng:
                print(f"QUAD1725 principal={prin} cell={sname}_{ename} "
                      f"frac_record={nr/90:.4f} n_record={nr} frac_group={ng/10:.4f} n_group={ng}")
    ks=np.array([r["k"] for r in rows],dtype=float)
    for f in ("xlog","stock_r","stock_log","ew_r"):
        v=np.array([r[f] for r in rows])
        cov=float(np.mean((ks-ks.mean())*(v-v.mean())))
        print(f"CORR1725 principal={prin} field={f} n_groups=10 "
              f"pearson_k_vs_groupmean={np.corrcoef(ks,v)[0,1]:.4f} "
              f"spearman_k_vs_groupmean={stats.spearmanr(ks,v).statistic:.4f} "
              f"cov_pop_k_mean={cov:.4f} record_minus_group_check_cov_over_meank={cov/ks.mean():.4f} "
              f"record_minus_group={means[f][0]-means[f][1]:.4f}")
print("NOTE1725 description only: THREE months/10 groups ex-post selected (1705/1710/1720, "
      "selection on outcome); group-equal weighting is an accounting reweighting of the same "
      "10 realized groups (each group still shares entry/exit day, mask and EW value with its "
      "month-mates), not 10 independent observations and not a de-duplication or sampling rule; "
      "record-weighted mean is the 1710 pooled-90 mean by construction; diff sign/magnitude "
      "describes this sample's k-vs-outcome association only; no threshold scan, no month "
      "picking, no split-half, no passing verdict (292)")


# ---------- 1730: EW-benchmark reweighting composition of 1725 diff ----------
print("DEF1730 diff=group_equal(1/10 per group) minus record_weighted(k/90) as in 1725; "
      "focus field minus_ewlog=-log1p(same-day EW return), constant within each exit month "
      "(one exit date per month, 3 distinct values); per-group contrib=dw_g*minus_ewlog_g with "
      "dw_g=1/10-k_g/90; per-month contrib=(Wgroup_m-Wrecord_m)*minus_ewlog_m; "
      "between=sum_m (Wgroup_m-Wrecord_m)*record_mean_within_m(field), "
      "within=sum_m Wgroup_m*(group_mean_within_m-record_mean_within_m), between+within=diff; "
      "month_equal_cf=1/3 per month with group-equal within month (fixed accounting counterfactual, "
      "not a rule); shares sign-aware vs diff_minus_ewlog and diff_xlog; 6dp printed; "
      "description only, no rule/threshold/month-picking/verdict (292)")
# anchor: reproduce 1725 headline numbers exactly, else stop before 1730 tables
a1730=True; M1730={}
for prin,must in [(10000,dict(xr=-0.0198,xg=-0.0181,dx=0.0017,mr=0.0047,mg=0.0061,dm=0.0014,
                              share=0.8355,ewr=-0.0047,ewg=-0.0061,srr=-0.0228,srg=-0.0226)),
                  (100000,dict(xr=-0.0206,xg=-0.0189,dx=0.0017,mr=0.0047,mg=0.0061,dm=0.0014,
                               share=0.8462,ewr=-0.0047,ewg=-0.0061,srr=-0.0228,srg=-0.0226))]:
    pool=POOLS1715[prin]; rows=G25[prin]
    def rec(f): return float(np.mean([p[f] for p in pool]))
    def grp(f): return float(np.mean([r[f] for r in rows]))
    vals=dict(xr=rec("xlog"),xg=grp("xlog"),mr=rec("minus_ewlog"),mg=grp("minus_ewlog"),
              ewr=rec("ewlog"),ewg=grp("ewlog"),srr=rec("stock_r"),srg=grp("stock_r"))
    vals["dx"]=vals["xg"]-vals["xr"]; vals["dm"]=vals["mg"]-vals["mr"]
    vals["share"]=vals["dm"]/vals["dx"]; M1730[prin]=vals
    mw={mo:(sum(r["k"] for r in rows if r["mo"]==mo)/90,
            sum(1 for r in rows if r["mo"]==mo)/10) for mo in THREE}
    ok=(len(pool)==90 and len(rows)==10
        and all(abs(vals[k]-must[k])<0.00006 for k in must)
        and abs(mw["2022-01"][0]-1/3)<1e-12 and abs(mw["2022-01"][1]-0.1)<1e-12
        and abs(mw["2026-10"][0]-1/3)<1e-12 and abs(mw["2026-10"][1]-0.5)<1e-12
        and abs(mw["2022-04"][0]-1/3)<1e-12 and abs(mw["2022-04"][1]-0.4)<1e-12)
    a1730&=ok
    print(f"ANCHOR1730 principal={prin} xlog_record={vals['xr']:.4f} must={must['xr']:.4f} "
          f"xlog_group={vals['xg']:.4f} must={must['xg']:.4f} diff_xlog={vals['dx']:.4f} must={must['dx']:.4f} "
          f"minus_ewlog_record={vals['mr']:.4f} must={must['mr']:.4f} minus_ewlog_group={vals['mg']:.4f} "
          f"must={must['mg']:.4f} diff_minus_ewlog={vals['dm']:.4f} must={must['dm']:.4f} "
          f"share_of_diff_xlog={vals['share']:.4f} must={must['share']:.4f} "
          f"ewlog_record={vals['ewr']:.4f} ewlog_group={vals['ewg']:.4f} "
          f"stock_r_record={vals['srr']:.4f} stock_r_group={vals['srg']:.4f} "
          f"month_w_record_group={[(mo,round(mw[mo][0],4),round(mw[mo][1],4)) for mo in THREE]} match={ok}")
print(f"ANCHOR1730 match={a1730}")
if not a1730:
    print("STOP 1725 anchor mismatch; 1730 benchmark tables NOT read"); raise SystemExit(1)
_contrib1730={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; rows=G25[prin]; vals=M1730[prin]
    dx,dm=vals["dx"],vals["dm"]
    # distinct EW values / constancy within month
    for mo in THREE:
        sub=[p for p in pool if p["mo"]==mo]; mrows=[r for r in rows if r["mo"]==mo]
        print(f"EWVAL1730 principal={prin} mo={mo} exit_dates={sorted({p['date'] for p in sub})} "
              f"distinct_ew_r={sorted({round(p['ew_r'],6) for p in sub})} "
              f"distinct_minus_ewlog={sorted({round(p['minus_ewlog'],6) for p in sub})} "
              f"n_records={len(sub)} n_groups={len(mrows)} ks={sorted([r['k'] for r in mrows],reverse=True)}")
    print(f"EWVAL1730 principal={prin} distinct_ewlog_overall={sorted({round(p['ewlog'],6) for p in pool})} "
          f"n_distinct={len({round(p['ewlog'],6) for p in pool})}")
    # per-month composition of benchmark reweighting
    month_contrib={}
    for mo in THREE:
        sub=[p for p in pool if p["mo"]==mo]; mrows=[r for r in rows if r["mo"]==mo]
        wr=len(sub)/90; wg=len(mrows)/10; dwm=wg-wr
        minus=float(sub[0]["minus_ewlog"]); ewr=float(sub[0]["ew_r"])
        contrib=dwm*minus; month_contrib[mo]=contrib
        print(f"MONTH1730 principal={prin} mo={mo} n_groups={len(mrows)} ks={sorted([r['k'] for r in mrows],reverse=True)} "
              f"w_record={wr:.6f} w_group={wg:.6f} dw_month={dwm:.6f} ew_r={ewr:.6f} ewlog={-minus:.6f} "
              f"minus_ewlog={minus:.6f} contrib_record_minus={wr*minus:.6f} contrib_group_minus={wg*minus:.6f} "
              f"contrib_diff_minus={contrib:.6f} share_of_diff_minus={contrib/dm:.4f} "
              f"share_of_diff_xlog={contrib/dx:.4f} contrib_diff_ewlog={-contrib:.6f}")
    print(f"MONTH1730_SUM principal={prin} sum_contrib_diff_minus={sum(month_contrib.values()):.6f} "
          f"must_equal_diff_minus={dm:.6f} gross_abs_month={sum(abs(v) for v in month_contrib.values()):.6f} "
          f"pos_month_sum={sum(v for v in month_contrib.values() if v>0):.6f} "
          f"neg_month_sum={sum(v for v in month_contrib.values() if v<0):.6f} "
          f"cancellation_ratio={1-abs(dm)/sum(abs(v) for v in month_contrib.values()):.4f}")
    # per-group composition, ranked by benchmark contrib descending
    grows=[]
    for r in rows:
        dw=0.1-r["k"]/90; c=dw*r["minus_ewlog"]
        grows.append(dict(mo=r["mo"],ent=r["ent"],exit=r["exit"],k=r["k"],dw=dw,
                          minus=r["minus_ewlog"],ew_r=r["ew_r"],contrib=c,
                          stock_r=r["stock_r"],xlog=r["xlog"]))
    _contrib1730[prin]=[(g["mo"],g["k"],g["contrib"]) for g in grows]
    cum=0.0
    for gi,g in enumerate(sorted(grows,key=lambda g:-g["contrib"]),1):
        cum+=g["contrib"]
        print(f"GROUP1730 principal={prin} rank_by_contrib_diff_minus={gi} mo={g['mo']} entry={g['ent']} "
              f"exit={g['exit']} k={g['k']} w_record={g['k']/90:.6f} w_group=0.100000 dw={g['dw']:.6f} "
              f"ew_r={g['ew_r']:.6f} minus_ewlog={g['minus']:.6f} contrib_diff_minus={g['contrib']:.6f} "
              f"share_of_diff_minus={g['contrib']/dm:.4f} share_of_diff_xlog={g['contrib']/dx:.4f} "
              f"cum_contrib={cum:.6f} cum_share_of_diff_minus={cum/dm:.4f} "
              f"stock_r={g['stock_r']:.4f} xlog_mean={g['xlog']:.4f}")
    pos=sum(g["contrib"] for g in grows if g["contrib"]>0)
    neg=sum(g["contrib"] for g in grows if g["contrib"]<0)
    gross=sum(abs(g["contrib"]) for g in grows)
    print(f"GROSS1730 principal={prin} sum_contrib={pos+neg:.6f} must_equal_diff_minus={dm:.6f} "
          f"pos_group_sum={pos:.6f} n_pos_groups={sum(1 for g in grows if g['contrib']>0)} "
          f"neg_group_sum={neg:.6f} n_neg_groups={sum(1 for g in grows if g['contrib']<0)} "
          f"zero_groups={sum(1 for g in grows if g['contrib']==0)} gross_abs_group={gross:.6f} "
          f"net_over_gross={dm/gross:.4f} cancellation_ratio={1-abs(dm)/gross:.4f} "
          f"sum_dw_pos={sum(g['dw'] for g in grows if g['dw']>0):.6f} "
          f"sum_dw_neg={sum(g['dw'] for g in grows if g['dw']<0):.6f} "
          f"largest_pos_contrib={max(g['contrib'] for g in grows):.6f} "
          f"largest_neg_contrib={min(g['contrib'] for g in grows):.6f}")
    # between-month vs within-month split for each identity field
    for f in ("minus_ewlog","stock_log","resid","xlog"):
        between=within=0.0; parts=[]
        for mo in THREE:
            sub=[p for p in pool if p["mo"]==mo]; mrows=[r for r in rows if r["mo"]==mo]
            wr=len(sub)/90; wg=len(mrows)/10
            mr=float(np.mean([p[f] for p in sub])); mg=float(np.mean([r[f] for r in mrows]))
            b=(wg-wr)*mr; w=wg*(mg-mr); between+=b; within+=w
            parts.append(f"{mo}:between={b:.6f},within={w:.6f}")
        diff=float(np.mean([r[f] for r in rows])-np.mean([p[f] for p in pool]))
        print(f"BETWEEN1730 principal={prin} field={f} diff={diff:.6f} between_month={between:.6f} "
              f"within_month={within:.6f} check_sum={between+within:.6f} "
              f"between_share_of_diff={(between/diff if diff!=0 else float('nan')):.4f} "
              f"within_share_of_diff={(within/diff if diff!=0 else float('nan')):.4f} "
              f"per_month={' '.join(parts)}")
    # fixed accounting counterfactuals (same 10 groups, no new rule)
    def grp(f): return float(np.mean([r[f] for r in rows]))
    def rec(f): return float(np.mean([p[f] for p in pool]))
    month_equal_minus=sum(float(np.mean([r["minus_ewlog"] for r in rows if r["mo"]==mo]))
                          for mo in THREE)/3
    month_equal_xlog=sum(float(np.mean([r["xlog"] for r in rows if r["mo"]==mo]))
                         for mo in THREE)/3
    xlog_grp_ew_at_record=grp("stock_log")+rec("minus_ewlog")+grp("resid")
    xlog_grp_stockresid_at_record=rec("stock_log")+grp("minus_ewlog")+rec("resid")
    print(f"CF1730 principal={prin} minus_ewlog_record={rec('minus_ewlog'):.6f} "
          f"minus_ewlog_group={grp('minus_ewlog'):.6f} minus_ewlog_month_equal_cf={month_equal_minus:.6f} "
          f"month_equal_cf_minus_record={month_equal_minus-rec('minus_ewlog'):.6f} "
          f"xlog_record={rec('xlog'):.6f} xlog_group={grp('xlog'):.6f} "
          f"xlog_month_equal_cf={month_equal_xlog:.6f} "
          f"xlog_group_with_ew_held_at_record={xlog_grp_ew_at_record:.6f} "
          f"gap_vs_xlog_record={xlog_grp_ew_at_record-rec('xlog'):.6f} "
          f"xlog_group_with_stock_resid_held_at_record={xlog_grp_stockresid_at_record:.6f} "
          f"gap2_vs_xlog_record={xlog_grp_stockresid_at_record-rec('xlog'):.6f}")
    dws=np.array([g["dw"] for g in grows]); mns=np.array([g["minus"] for g in grows])
    print(f"CORR1730 principal={prin} n_groups=10 pearson_dw_vs_minus_ewlog={np.corrcoef(dws,mns)[0,1]:.4f} "
          f"spearman_dw_vs_minus_ewlog={stats.spearmanr(dws,mns).statistic:.4f} "
          f"mean_dw={dws.mean():.6f} mean_minus_ewlog_group={mns.mean():.6f} "
          f"cov_pop_dw_minus={float(np.mean((dws-dws.mean())*(mns-mns.mean()))):.6f} "
          f"note_mean_dw_zero_so_diff_minus_equals_10x_cov={10*float(np.mean((dws-dws.mean())*(mns-mns.mean()))):.6f}")
_c1=sorted(_contrib1730[10000]); _c2=sorted(_contrib1730[100000])
print(f"PRIN1730 benchmark_contrib_identical_1w_10w="
      f"{all(abs(a[2]-b[2])<1e-12 for a,b in zip(_c1,_c2))} "
      f"max_abs_contrib_diff={max(abs(a[2]-b[2]) for a,b in zip(_c1,_c2)):.2e} "
      f"note=EW benchmark and group keys/k identical across principals, only resid/xlog differ")
print("NOTE1730 description only: THREE months/10 groups/3 exit dates ex-post selected "
      "(1705/1710/1720/1725, selection on outcome); minus_ewlog takes only 3 distinct values, "
      "so its reweighting diff is entirely between-month weight shift by construction "
      "(within-month term identically zero), not evidence about benchmark behaviour in general; "
      "group-equal and month-equal are accounting reweightings of the same realized groups, "
      "not independent observations, de-duplication or sampling rules; shares are sign-aware "
      "ratios of small diffs and can exceed 100% under cancellation; EW no cost/incl ST-lowprice "
      "caliber as 1710, real slip unverified; no threshold scan, no month picking, "
      "no split-half, no passing verdict (292)")


# ---------- 1735: group-layer composition inside 2026-10 five groups ----------
print("DEF1735 oct_groups=2026-10 subset of 1720/1725 ten groups (k=8,8,8,3,3, entry "
      "2026-09-22, exit 2026-10-14); minus_ewlog constant within month (+0.014128), so per-group "
      "benchmark contrib=dw_g*minus_ewlog with dw_g=1/10-k_g/90 is proportional to dw_g alone; "
      "within_oct record weight=k/30 vs group weight=1/5; overall Oct month weight 1/3->0.5; "
      "per-field Oct total contrib to overall diff=sum_g dw_g*mean_g = between (0.5-1/3)*"
      "record_mean_oct + within 0.5*(group_mean_oct-record_mean_oct); equal-k counterfactual "
      "is fixed arithmetic (same 5 groups/30 records, k=6 each), not a rule; shares sign-aware "
      "vs Oct contrib, diff_minus_ewlog and diff_xlog; description only (292)")
# anchor: reproduce 1730 Oct facts exactly, else stop before 1735 tables
a1735=True; OCT35={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; rows=G25[prin]; vals=M1730[prin]
    orows=[r for r in rows if r["mo"]=="2026-10"]
    dm,dx=vals["dm"],vals["dx"]
    oct_contrib=sum((0.1-r["k"]/90)*r["minus_ewlog"] for r in orows)
    k3=[r for r in orows if r["k"]==3]; k8=[r for r in orows if r["k"]==8]
    c3=[(0.1-r["k"]/90)*r["minus_ewlog"] for r in k3]
    c8=[(0.1-r["k"]/90)*r["minus_ewlog"] for r in k8]
    ok=(len(orows)==5 and sorted([r["k"] for r in orows],reverse=True)==[8,8,8,3,3]
        and sum(r["k"] for r in orows)==30 and len(k3)==2 and len(k8)==3
        and all(r["ent"]=="2026-09-22" and r["exit"]=="2026-10-14" for r in orows)
        and abs(orows[0]["minus_ewlog"]-0.014128)<0.0000005
        and abs(oct_contrib-0.002355)<0.0000005 and abs(oct_contrib/dm-1.6654)<0.00006
        and all(abs(c-0.000942)<0.0000005 and abs(c/dm-0.6662)<0.00006 for c in c3)
        and all(abs(c-0.000157)<0.0000005 and abs(c/dm-0.1110)<0.00006 for c in c8)
        and abs(dm-0.001414)<0.0000005)
    a1735&=ok; OCT35[prin]=orows
    print(f"ANCHOR1735 principal={prin} oct_n_groups={len(orows)} ks={sorted([r['k'] for r in orows],reverse=True)} "
          f"records={sum(r['k'] for r in orows)} entry_exit={sorted({(r['ent'],r['exit']) for r in orows})} "
          f"minus_ewlog={orows[0]['minus_ewlog']:.6f} must=0.014128 oct_contrib={oct_contrib:.6f} must=0.002355 "
          f"oct_share_diff_minus={oct_contrib/dm:.4f} must=1.6654 k3_each_contrib={c3[0]:.6f} must=0.000942 "
          f"k3_each_share={c3[0]/dm:.4f} must=0.6662 k8_each_contrib={c8[0]:.6f} must=0.000157 "
          f"k8_each_share={c8[0]/dm:.4f} must=0.1110 diff_minus={dm:.6f} must=0.001414 match={ok}")
print(f"ANCHOR1735 match={a1735}")
if not a1735:
    print("STOP 1730 anchor mismatch; 1735 Oct tables NOT read"); raise SystemExit(1)
for prin in (10000,100000):
    pool=POOLS1715[prin]; orows=OCT35[prin]; vals=M1730[prin]
    dm,dx=vals["dm"],vals["dx"]
    opool=[p for p in pool if p["mo"]=="2026-10"]
    oct_contrib=sum((0.1-r["k"]/90)*r["minus_ewlog"] for r in orows)
    dw_sum=sum(0.1-r["k"]/90 for r in orows)
    # group labels G1..G5 by k ascending then stock_r ascending (no stock identity named)
    grows=sorted(orows,key=lambda r:(r["k"],r["stock_r"]))
    # seed partition check from pool records
    from collections import defaultdict as _dd35
    seeds_by_key=_dd35(list)
    for p in opool: seeds_by_key[(p["sym"],p["ent_date"],p["date"])].append(p["seed"])
    all_seeds=sorted(s for v in seeds_by_key.values() for s in v)
    print(f"OCT1735_SUM principal={prin} n_groups=5 n_records=30 distinct_syms={len({p['sym'] for p in opool})} "
          f"entry=2026-09-22 exit=2026-10-14 ew_r={opool[0]['ew_r']:.6f} minus_ewlog={opool[0]['minus_ewlog']:.6f} "
          f"month_w_record={30/90:.6f} month_w_group={5/10:.6f} dw_month={dw_sum:.6f} "
          f"oct_contrib_minus={oct_contrib:.6f} share_diff_minus={oct_contrib/dm:.4f} share_diff_xlog={oct_contrib/dx:.4f} "
          f"seed_partition_0_29={all_seeds==list(range(30))} "
          f"record_HHI_within_oct={sum((r['k']/30)**2 for r in orows):.4f} "
          f"effective_groups_record={1/sum((r['k']/30)**2 for r in orows):.4f} "
          f"group_HHI_within_oct={5*(0.2**2):.4f} dw_HHI={sum(((0.1-r['k']/90)/dw_sum)**2 for r in orows):.4f} "
          f"effective_groups_dw={1/sum(((0.1-r['k']/90)/dw_sum)**2 for r in orows):.4f}")
    cum=0.0
    for gi,r in enumerate(grows,1):
        dw=0.1-r["k"]/90; c=dw*r["minus_ewlog"]; cum+=c
        recs=[p for p in opool if p["sym"]==r["sym"]]
        print(f"GROUP1735 principal={prin} label=G{gi} k={r['k']} seeds={sorted(seeds_by_key[(r['sym'],r['ent'],r['exit'])])} "
              f"w_record_overall={r['k']/90:.6f} w_group_overall=0.100000 dw={dw:.6f} dw_share_oct={dw/dw_sum:.4f} "
              f"w_record_within_oct={r['k']/30:.4f} w_group_within_oct=0.2000 "
              f"weight_ratio_group_over_record_overall={0.1/(r['k']/90):.4f} "
              f"contrib_minus={c:.6f} share_oct_contrib={c/oct_contrib:.4f} share_diff_minus={c/dm:.4f} "
              f"share_diff_xlog={c/dx:.4f} cum_contrib={cum:.6f} cum_share_oct={cum/oct_contrib:.4f} "
              f"cum_share_diff_minus={cum/dm:.4f} stock_r={r['stock_r']:.4f} stock_log={r['stock_log']:.4f} "
              f"resid_mean={r['resid']:.4f} resid_min={min(p['resid'] for p in recs):.4f} resid_max={max(p['resid'] for p in recs):.4f} "
              f"xlog_mean={r['xlog']:.4f} xlog_min={min(p['xlog'] for p in recs):.4f} xlog_max={max(p['xlog'] for p in recs):.4f} "
              f"frac_xlog_neg_in_group={r['frac_xlog_neg_in_group']:.4f} "
              f"contrib_stock_log={dw*r['stock_log']:.6f} contrib_resid={dw*r['resid']:.6f} "
              f"contrib_xlog={dw*r['xlog']:.6f} check_xlog_parts={dw*r['stock_log']+c+dw*r['resid']:.6f}")
    for kclass in (3,8):
        sub=[r for r in orows if r["k"]==kclass]
        dwc=sum(0.1-r["k"]/90 for r in sub); cc=dwc*sub[0]["minus_ewlog"]
        recs=[p for p in opool if any(p["sym"]==r["sym"] for r in sub)]
        print(f"CLASS1735 principal={prin} k={kclass} n_groups={len(sub)} n_records={sum(r['k'] for r in sub)} "
              f"record_share_oct={sum(r['k'] for r in sub)/30:.4f} group_share_oct={len(sub)/5:.4f} "
              f"record_share_overall={sum(r['k'] for r in sub)/90:.4f} group_share_overall={len(sub)/10:.4f} "
              f"dw_each={0.1-kclass/90:.6f} dw_sum={dwc:.6f} dw_share_oct={dwc/dw_sum:.4f} "
              f"contrib_minus_sum={cc:.6f} share_oct_contrib={cc/oct_contrib:.4f} share_diff_minus={cc/dm:.4f} "
              f"share_diff_xlog={cc/dx:.4f} stock_r_group_mean={np.mean([r['stock_r'] for r in sub]):.4f} "
              f"stock_r_record_mean={np.mean([p['stock_r'] for p in recs]):.4f} "
              f"stock_r_values={sorted(round(r['stock_r'],4) for r in sub)} "
              f"xlog_group_mean={np.mean([r['xlog'] for r in sub]):.4f} "
              f"xlog_record_mean={np.mean([p['xlog'] for p in recs]):.4f} "
              f"xlog_values={sorted(round(r['xlog'],4) for r in sub)} "
              f"resid_group_mean={np.mean([r['resid'] for r in sub]):.4f} "
              f"contrib_xlog_sum={sum((0.1-r['k']/90)*r['xlog'] for r in sub):.6f} "
              f"contrib_stock_log_sum={sum((0.1-r['k']/90)*r['stock_log'] for r in sub):.6f} "
              f"contrib_resid_sum={sum((0.1-r['k']/90)*r['resid'] for r in sub):.6f}")
    print(f"RATIO1735 principal={prin} dw_k3_over_dw_k8={(0.1-3/90)/(0.1-8/90):.4f} "
          f"contrib_k3_over_k8={((0.1-3/90)*orows[0]['minus_ewlog'])/((0.1-8/90)*orows[0]['minus_ewlog']):.4f} "
          f"k3_two_share_oct={2*(0.1-3/90)/dw_sum:.4f} k8_three_share_oct={3*(0.1-8/90)/dw_sum:.4f} "
          f"note=minus_ewlog identical across five groups so contrib ratio equals dw ratio exactly")
    # within-Oct weighting and between/within split of Oct total contribution, per field
    for f in ("minus_ewlog","stock_log","resid","xlog","stock_r","slog"):
        rec_m=float(np.mean([p[f] for p in opool]))
        grp_m=float(np.mean([r[f] for r in orows]))
        between=(0.5-1/3)*rec_m; within=0.5*(grp_m-rec_m)
        total=sum((0.1-r["k"]/90)*r[f] for r in orows)
        print(f"WITHIN1735 principal={prin} field={f} record_mean_oct={rec_m:.6f} "
              f"group_mean_oct={grp_m:.6f} within_diff_group_minus_record={grp_m-rec_m:.6f} "
              f"between_contrib={between:.6f} within_contrib={within:.6f} "
              f"oct_total_contrib_to_overall_diff={total:.6f} check_between_plus_within={between+within:.6f}")
    # fixed arithmetic counterfactuals (same groups, not rules)
    minus=float(orows[0]["minus_ewlog"])
    eqk_dw=0.1-6/90; eqk_c=eqk_dw*minus
    print(f"CF1735 principal={prin} equal_k6_each_dw={eqk_dw:.6f} equal_k6_each_contrib={eqk_c:.6f} "
          f"equal_k6_each_share_diff_minus={eqk_c/dm:.4f} equal_k6_total_oct_contrib={5*eqk_c:.6f} "
          f"actual_total_oct_contrib={oct_contrib:.6f} total_unchanged={abs(5*eqk_c-oct_contrib)<1e-12} "
          f"month_weight_fixed_third_benchmark_contrib={0.0:.6f} "
          f"note1=total Oct benchmark contrib depends only on n_groups=5 and minus_ewlog, "
          f"k distribution only sets concentration across groups; "
          f"note2=within-Oct redistribution at fixed month weight leaves benchmark unchanged "
          f"because minus_ewlog is month-constant")
    # overall diff reconciliation: Oct five groups vs other five groups
    other=[r for r in G25[prin] if r["mo"]!="2026-10"]
    for f in ("minus_ewlog","stock_log","resid","xlog"):
        oc=sum((0.1-r["k"]/90)*r[f] for r in orows)
        ot=sum((0.1-r["k"]/90)*r[f] for r in other)
        print(f"RECON1735 principal={prin} field={f} oct5_contrib={oc:.6f} other5_contrib={ot:.6f} "
              f"sum={oc+ot:.6f} overall_diff={float(np.mean([r[f] for r in G25[prin]])-np.mean([p[f] for p in pool])):.6f}")
print("NOTE1735 description only: 2026-10 five groups share one entry date, one exit date, "
      "one mask pool and one EW value; k is seed-duplication count from the same small mask, "
      "not five independent observations; each k=3 group reaching 66.6% of the net benchmark "
      "diff is arithmetic of dw (6x a k=8 group) times a month-constant minus_ewlog, divided "
      "by a small net diff after cross-month cancellation, not evidence about those stocks "
      "(their stock_r/xlog differ sharply while benchmark contrib is identical); equal-k and "
      "fixed-month-weight counterfactuals are accounting identities, not sampling rules; "
      "no threshold scan, no month picking, no split-half, no passing verdict (292)")



# ---------- 1740: dw weight-multiple composition of all ten groups ----------
print("DEF1740 ten_groups=1720/1725 groups (k=30,9,8x5,5,3x2) in THREE90; "
      "w_record=k/90, w_group=1/10, dw=1/10-k/90=(9-k)/90; "
      "dw_multiple=dw/dw_ref with dw_ref=smallest POSITIVE dw among ten groups "
      "=k=8 dw=1/90=+0.011111, sign retained, so dw_multiple=9-k exactly "
      "(k=3:+6, k=5:+4, k=8:+1, k=9:0, k=30:-21); weight_ratio=w_group/w_record=9/k; "
      "benchmark contrib=dw*minus_ewlog(month) (1730, minus_ewlog month-constant, "
      "3 distinct values), share=contrib/diff_minus_ewlog (net +0.001414), sign-aware; "
      "cum_share in table order k ascending then month then stock_r ascending, plus "
      "contrib-descending rank cum; k-class sums aggregate groups of same k (k=8 spans "
      "2026-10 and 2022-04 with opposite-sign minus_ewlog, split by month too); "
      "description only, no rule/threshold/month-picking/verdict (292)")
# anchor: reproduce 1735 + ten-group facts exactly, else stop before 1740 tables
a1740=True
for prin in (10000,100000):
    pool=POOLS1715[prin]; rows=G25[prin]; vals=M1730[prin]
    dm,dx=vals["dm"],vals["dx"]
    ks=sorted([r["k"] for r in rows],reverse=True)
    dw_by_k={k:0.1-k/90 for k in sorted({r["k"] for r in rows})}
    oct_rows=[r for r in rows if r["mo"]=="2026-10"]
    other_contrib=sum((0.1-r["k"]/90)*r["minus_ewlog"] for r in rows if r["mo"]!="2026-10")
    tot_contrib=sum((0.1-r["k"]/90)*r["minus_ewlog"] for r in rows)
    k9=[r for r in rows if r["k"]==9]; k30=[r for r in rows if r["k"]==30]
    ok=(len(rows)==10 and ks==[30,9,8,8,8,8,8,5,3,3] and sum(ks)==90
        and abs(dm-0.001414)<0.0000005 and abs(tot_contrib-dm)<1e-12
        and abs(sum(dw_by_k[r["k"]] for r in rows))<1e-12
        and abs(sum(max(dw_by_k[r["k"]],0.0) for r in rows)-0.233333)<0.0000005
        and abs(dw_by_k[3]-0.066667)<0.0000005 and abs(dw_by_k[8]-0.011111)<0.0000005
        and abs(dw_by_k[3]/dw_by_k[8]-6.0)<1e-9
        and abs(dw_by_k[30]-(-0.233333))<0.0000005 and abs(dw_by_k[30]/dw_by_k[8]-(-21.0))<1e-9
        and abs(dw_by_k[9])<1e-12 and len(k9)==1 and len(k30)==1
        and abs((0.1-9/90)*k9[0]["minus_ewlog"])<1e-12
        and sorted([r["k"] for r in oct_rows],reverse=True)==[8,8,8,3,3]
        and abs(sum((0.1-r["k"]/90)*r["minus_ewlog"] for r in oct_rows)-0.002355)<0.0000005
        and abs(other_contrib-(-0.000941))<0.0000005
        and all(abs((0.1-3/90)*r["minus_ewlog"]-0.000942)<0.0000005
                for r in oct_rows if r["k"]==3)
        and all(abs((0.1-8/90)*r["minus_ewlog"]-0.000157)<0.0000005
                for r in oct_rows if r["k"]==8))
    a1740&=ok
    print(f"ANCHOR1740 principal={prin} n_groups={len(rows)} ks_desc={ks} sum_k={sum(ks)} "
          f"diff_minus={dm:.6f} must=0.001414 total_contrib={tot_contrib:.6f} "
          f"sum_dw={sum(dw_by_k[r['k']] for r in rows):.6f} must=0.000000 "
          f"sum_pos_dw={sum(max(dw_by_k[r['k']],0.0) for r in rows):.6f} must=0.233333 "
          f"dw_k3={dw_by_k[3]:.6f} dw_k8={dw_by_k[8]:.6f} ratio_k3_k8={dw_by_k[3]/dw_by_k[8]:.4f} must=6.0000 "
          f"dw_k30={dw_by_k[30]:.6f} mult_k30={dw_by_k[30]/dw_by_k[8]:.4f} must=-21.0000 "
          f"dw_k9={dw_by_k[9]:.6f} oct_contrib={sum((0.1-r['k']/90)*r['minus_ewlog'] for r in oct_rows):.6f} "
          f"must=0.002355 other5_contrib={other_contrib:.6f} must=-0.000941 match={ok}")
print(f"ANCHOR1740 match={a1740}")
if not a1740:
    print("STOP 1735/ten-group anchor mismatch; 1740 composition NOT read"); raise SystemExit(1)
_contrib1740={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; rows=G25[prin]; vals=M1730[prin]
    dm,dx=vals["dm"],vals["dx"]
    dw_ref=0.1-8/90
    from collections import defaultdict as _dd40
    seeds_by_key=_dd40(list)
    for p in pool: seeds_by_key[(p["sym"],p["ent_date"],p["date"])].append(p["seed"])
    grows=[]
    for r in rows:
        dw=0.1-r["k"]/90; c=dw*r["minus_ewlog"]
        grows.append(dict(mo=r["mo"],ent=r["ent"],exit=r["exit"],k=r["k"],dw=dw,
                          mult=dw/dw_ref,w_rec=r["k"]/90,wratio=0.1/(r["k"]/90),
                          minus=r["minus_ewlog"],ew_r=r["ew_r"],contrib=c,
                          stock_r=r["stock_r"],xlog=r["xlog"],
                          seeds=sorted(seeds_by_key[(r["sym"],r["ent"],r["exit"])])))
    _contrib1740[prin]=[(g["mo"],g["k"],round(g["stock_r"],6),g["contrib"]) for g in grows]
    pos_c=sum(g["contrib"] for g in grows if g["contrib"]>0)
    neg_c=sum(g["contrib"] for g in grows if g["contrib"]<0)
    gross_c=sum(abs(g["contrib"]) for g in grows)
    absdw=sum(abs(g["dw"]) for g in grows)
    hhi_absdw=sum((abs(g["dw"])/absdw)**2 for g in grows)
    print(f"SUM1740 principal={prin} n_groups=10 n_records=90 ks_desc={sorted([g['k'] for g in grows],reverse=True)} "
          f"dw_ref_k8={dw_ref:.6f} sum_dw={sum(g['dw'] for g in grows):.6f} "
          f"sum_pos_dw={sum(g['dw'] for g in grows if g['dw']>0):.6f} "
          f"sum_neg_dw={sum(g['dw'] for g in grows if g['dw']<0):.6f} sum_abs_dw={absdw:.6f} "
          f"absdw_HHI={hhi_absdw:.4f} effective_groups_absdw={1/hhi_absdw:.4f} "
          f"diff_minus={dm:.6f} diff_xlog={dx:.6f} pos_contrib_sum={pos_c:.6f} "
          f"n_pos={sum(1 for g in grows if g['contrib']>0)} neg_contrib_sum={neg_c:.6f} "
          f"n_neg={sum(1 for g in grows if g['contrib']<0)} n_zero={sum(1 for g in grows if g['contrib']==0)} "
          f"gross_abs_contrib={gross_c:.6f} net_over_gross={dm/gross_c:.4f} "
          f"cancellation_ratio={1-abs(dm)/gross_c:.4f} "
          f"minus_ewlog_by_month={[(mo,round(float([p for p in pool if p['mo']==mo][0]['minus_ewlog']),6)) for mo in THREE]}")
    # main table order: k ascending, then month, then stock_r ascending
    cum=0.0
    for gi,g in enumerate(sorted(grows,key=lambda g:(g["k"],g["mo"],g["stock_r"])),1):
        cum+=g["contrib"]
        print(f"GROUP1740 principal={prin} label=T{gi} mo={g['mo']} entry={g['ent']} exit={g['exit']} "
              f"k={g['k']} seeds={g['seeds']} w_record={g['w_rec']:.6f} w_group=0.100000 dw={g['dw']:.6f} "
              f"dw_multiple_vs_k8={g['mult']:.4f} weight_ratio_group_over_record={g['wratio']:.4f} "
              f"absdw_share={abs(g['dw'])/absdw:.4f} minus_ewlog={g['minus']:.6f} ew_r={g['ew_r']:.6f} "
              f"contrib_minus={g['contrib']:.6f} share_diff_minus={g['contrib']/dm:.4f} "
              f"share_diff_xlog={g['contrib']/dx:.4f} cum_contrib_kasc={cum:.6f} "
              f"cum_share_diff_minus_kasc={cum/dm:.4f} stock_r={g['stock_r']:.4f} xlog_mean={g['xlog']:.4f}")
    cum=0.0; cum_rec=0
    for gi,g in enumerate(sorted(grows,key=lambda g:-g["contrib"]),1):
        cum+=g["contrib"]; cum_rec+=g["k"]
        print(f"RANK1740 principal={prin} rank_by_contrib_desc={gi} mo={g['mo']} k={g['k']} "
              f"dw={g['dw']:.6f} dw_multiple_vs_k8={g['mult']:.4f} minus_ewlog={g['minus']:.6f} "
              f"contrib_minus={g['contrib']:.6f} share_diff_minus={g['contrib']/dm:.4f} "
              f"cum_contrib={cum:.6f} cum_share_diff_minus={cum/dm:.4f} cum_records={cum_rec} "
              f"stock_r={g['stock_r']:.4f} xlog_mean={g['xlog']:.4f}")
    # k-class summary (k ascending), cumulative over classes in that order
    cum=0.0
    for kclass in sorted({g["k"] for g in grows}):
        sub=[g for g in grows if g["k"]==kclass]
        dw_each=0.1-kclass/90; dw_sum=sum(g["dw"] for g in sub)
        cc=sum(g["contrib"] for g in sub); cum+=cc
        print(f"CLASS1740 principal={prin} k={kclass} n_groups={len(sub)} n_records={sum(g['k'] for g in sub)} "
              f"months={sorted({g['mo'] for g in sub})} record_share={sum(g['k'] for g in sub)/90:.4f} "
              f"group_share={len(sub)/10:.4f} w_record_each={kclass/90:.6f} w_group_each=0.100000 "
              f"dw_each={dw_each:.6f} dw_multiple_vs_k8={dw_each/dw_ref:.4f} "
              f"weight_ratio_group_over_record={0.1/(kclass/90):.4f} dw_sum={dw_sum:.6f} "
              f"absdw_share={sum(abs(g['dw']) for g in sub)/absdw:.4f} "
              f"contrib_minus_sum={cc:.6f} share_diff_minus={cc/dm:.4f} share_diff_xlog={cc/dx:.4f} "
              f"cum_contrib_kasc={cum:.6f} cum_share_diff_minus_kasc={cum/dm:.4f} "
              f"contrib_each_values={sorted(round(g['contrib'],6) for g in sub)} "
              f"stock_r_values={sorted(round(g['stock_r'],4) for g in sub)} "
              f"xlog_values={sorted(round(g['xlog'],4) for g in sub)}")
        for mo in sorted({g["mo"] for g in sub}):
            msub=[g for g in sub if g["mo"]==mo]; mcc=sum(g["contrib"] for g in msub)
            print(f"CLASSMONTH1740 principal={prin} k={kclass} mo={mo} n_groups={len(msub)} "
                  f"n_records={sum(g['k'] for g in msub)} dw_each={dw_each:.6f} "
                  f"dw_multiple_vs_k8={dw_each/dw_ref:.4f} dw_sum={sum(g['dw'] for g in msub):.6f} "
                  f"minus_ewlog={msub[0]['minus']:.6f} contrib_each={msub[0]['contrib']:.6f} "
                  f"contrib_sum={mcc:.6f} share_diff_minus={mcc/dm:.4f}")
    for mo in THREE:
        sub=[g for g in grows if g["mo"]==mo]; cc=sum(g["contrib"] for g in sub)
        print(f"MONTH1740 principal={prin} mo={mo} n_groups={len(sub)} ks={sorted([g['k'] for g in sub],reverse=True)} "
              f"w_record={sum(g['k'] for g in sub)/90:.6f} w_group={len(sub)/10:.6f} "
              f"dw_sum={sum(g['dw'] for g in sub):.6f} minus_ewlog={sub[0]['minus']:.6f} "
              f"contrib_sum={cc:.6f} share_diff_minus={cc/dm:.4f}")
    print(f"RATIO1740 principal={prin} dw_multiple_by_k="
          f"{[(k,round((0.1-k/90)/dw_ref,4)) for k in sorted({g['k'] for g in grows})]} "
          f"weight_ratio_by_k={[(k,round(0.1/(k/90),4)) for k in sorted({g['k'] for g in grows})]} "
          f"note_dw_multiple_equals_9_minus_k_exactly_because_dw=(9-k)/90_and_dw_ref=1/90; "
          f"contrib_multiple_vs_oct_k8_only_within_same_month_minus_ewlog, "
          f"across months contrib also scales by month minus_ewlog sign and size")
_c1=sorted(_contrib1740[10000]); _c2=sorted(_contrib1740[100000])
print(f"PRIN1740 dw_contrib_identical_1w_10w="
      f"{all(abs(a[3]-b[3])<1e-12 for a,b in zip(_c1,_c2))} "
      f"max_abs_contrib_diff={max(abs(a[3]-b[3]) for a,b in zip(_c1,_c2)):.2e} "
      f"note=dw/minus_ewlog/group keys identical across principals, only resid/xlog differ")
print("NOTE1740 description only: ten groups/three months/three exit dates ex-post selected "
      "(1705/1710/1720/1725/1730/1735, selection on outcome); k is seed-duplication count from "
      "the same small mask on one entry day per month, groups are not independent observations; "
      "dw_multiple=9-k is an arithmetic identity of the two weightings, not a measured effect; "
      "contrib sign flips across months with minus_ewlog even at identical dw (k=8 in 2026-10 "
      "vs 2022-04), and k=9 contributes exactly zero at any minus_ewlog; shares divide by the "
      "small net diff after cancellation and can exceed 100% or be negative; "
      "no threshold scan, no month picking, no split-half, no passing verdict (292)")



# ---------- 1745: composition of the single k=30 negative-dw group ----------
print("DEF1745 k30_group=the unique k=30 group among 1740 ten groups (THREE90); "
      "w_record=30/90, w_group=1/10, dw=1/10-30/90=-21/90=-0.233333, dw_multiple vs "
      "smallest positive dw (k=8, +1/90) =-21 exactly (1740 identity 9-k); "
      "benchmark contrib=dw*minus_ewlog(2022-01), share vs net diff_minus +0.001414 "
      "and vs diff_xlog, sign-aware; same_month_others=other groups with mo=2022-01; "
      "cancellation: pos=sum positive contribs (2026-10 five groups), neg_k30, "
      "neg_other=sum remaining negative contribs (2022-04 k=5/8/8), gross=sum|contrib|, "
      "net=pos+neg_k30+neg_other, cancellation_ratio=1-|net|/gross (1740); "
      "subtotals without k30 / pos+k30 are arithmetic subtotals only, not a rule; "
      "weight extracted from k30 (-dw) redistributed as positive dw to other groups "
      "(k=9 receives 0); description only, no rule/threshold/month-picking/verdict (292)")
# anchor: reproduce 1740 k=30 + cancellation facts exactly, else stop
a1745=True; K30_1745={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; rows=G25[prin]; vals=M1730[prin]
    dm,dx=vals["dm"],vals["dx"]
    grows=[]
    for r in rows:
        dw=0.1-r["k"]/90
        grows.append(dict(mo=r["mo"],ent=r["ent"],exit=r["exit"],sym=r["sym"],k=r["k"],
                          dw=dw,minus=r["minus_ewlog"],ew_r=r["ew_r"],
                          contrib=dw*r["minus_ewlog"],stock_r=r["stock_r"],xlog=r["xlog"]))
    k30=[g for g in grows if g["k"]==30]
    pos=sum(g["contrib"] for g in grows if g["contrib"]>0)
    neg=sum(g["contrib"] for g in grows if g["contrib"]<0)
    gross=sum(abs(g["contrib"]) for g in grows)
    g=k30[0] if len(k30)==1 else None
    ok=(len(k30)==1 and g["mo"]=="2022-01" and g["ent"]=="2022-01-10"
        and g["exit"]=="2022-01-24" and abs(g["dw"]-(-0.233333))<0.0000005
        and abs(g["dw"]/(0.1-8/90)-(-21.0))<1e-9
        and abs(g["minus"]-0.003154)<0.0000005
        and abs(g["contrib"]-(-0.000736))<0.0000005
        and abs(g["contrib"]/dm-(-0.5205))<0.00005
        and abs(dm-0.001414)<0.0000005 and abs(pos-0.002355)<0.0000005
        and abs(neg-(-0.000941))<0.0000005 and abs(gross-0.003295)<0.0000005
        and abs((1-abs(dm)/gross)-0.5710)<0.00005
        and sum(1 for x in grows if x["mo"]=="2022-01")==1
        and sorted([x["k"] for x in grows],reverse=True)==[30,9,8,8,8,8,8,5,3,3])
    a1745&=ok; K30_1745[prin]=(grows,g)
    print(f"ANCHOR1745 principal={prin} n_k30_groups={len(k30)} mo={g['mo'] if g else 'NA'} "
          f"entry={g['ent'] if g else 'NA'} exit={g['exit'] if g else 'NA'} "
          f"dw={g['dw']:.6f} must=-0.233333 mult={g['dw']/(0.1-8/90):.4f} must=-21.0000 "
          f"minus_ewlog={g['minus']:.6f} must=0.003154 contrib={g['contrib']:.6f} must=-0.000736 "
          f"share_diff_minus={g['contrib']/dm:.4f} must=-0.5205 diff_minus={dm:.6f} must=0.001414 "
          f"pos={pos:.6f} must=0.002355 neg={neg:.6f} must=-0.000941 gross={gross:.6f} must=0.003295 "
          f"cancellation={1-abs(dm)/gross:.4f} must=0.5710 same_month_groups="
          f"{sum(1 for x in grows if x['mo']=='2022-01')} must=1 match={ok}")
print(f"ANCHOR1745 match={a1745}")
if not a1745:
    print("STOP 1740 anchor mismatch; 1745 k30 composition NOT read"); raise SystemExit(1)
_contrib1745={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; vals=M1730[prin]; dm,dx=vals["dm"],vals["dx"]
    grows,g=K30_1745[prin]
    _contrib1745[prin]=g["contrib"]
    recs=[p for p in pool if p["sym"]==g["sym"] and p["ent_date"]==g["ent"] and p["date"]==g["exit"]]
    others=[x for x in grows if x is not g]
    same_month=[x for x in others if x["mo"]==g["mo"]]
    oct5=[x for x in grows if x["mo"]=="2026-10"]
    apr4=[x for x in grows if x["mo"]=="2022-04"]
    pos=sum(x["contrib"] for x in grows if x["contrib"]>0)
    neg=sum(x["contrib"] for x in grows if x["contrib"]<0)
    neg_other=neg-g["contrib"]
    gross=sum(abs(x["contrib"]) for x in grows)
    absdw=sum(abs(x["dw"]) for x in grows)
    print(f"K30_1745 principal={prin} mo={g['mo']} entry={g['ent']} exit={g['exit']} k=30 "
          f"n_records={len(recs)} seeds={sorted(p['seed'] for p in recs)} "
          f"distinct_syms={len({p['sym'] for p in recs})} distinct_entry_dates={len({p['ent_date'] for p in recs})} "
          f"distinct_exit_dates={len({p['date'] for p in recs})} "
          f"w_record={30/90:.6f} w_group=0.100000 dw={g['dw']:.6f} "
          f"dw_multiple_vs_k8={g['dw']/(0.1-8/90):.4f} weight_ratio_group_over_record={0.1/(30/90):.4f} "
          f"record_share={30/90:.4f} group_share={1/10:.4f} absdw_share={abs(g['dw'])/absdw:.4f} "
          f"minus_ewlog={g['minus']:.6f} ew_r={g['ew_r']:.6f} contrib_minus={g['contrib']:.6f} "
          f"share_diff_minus={g['contrib']/dm:.4f} share_diff_xlog={g['contrib']/dx:.4f} "
          f"diff_minus={dm:.6f} diff_xlog={dx:.6f} stock_r={g['stock_r']:.4f} "
          f"xlog_mean={g['xlog']:.4f} xlog_min={min(p['xlog'] for p in recs):.4f} "
          f"xlog_max={max(p['xlog'] for p in recs):.4f} "
          f"resid_mean={float(np.mean([p['resid'] for p in recs])):.4f}")
    print(f"SAMEMONTH1745 principal={prin} mo={g['mo']} n_groups_in_month="
          f"{sum(1 for x in grows if x['mo']==g['mo'])} n_other_groups_same_month={len(same_month)} "
          f"month_record_share={30/90:.4f} month_group_share={1/10:.4f} "
          f"month_dw_sum={g['dw']:.6f} month_contrib_sum={g['contrib']:.6f} "
          f"month_share_diff_minus={g['contrib']/dm:.4f} "
          f"note=k30 group is the sole 2022-01 group, so same-month contrast set is empty; "
          f"contrast below is vs the other two months")
    for label,sub in [("OTHER9",others),("OCT5_2026-10",oct5),("APR4_2022-04",apr4)]:
        cc=sum(x["contrib"] for x in sub); dws=sum(x["dw"] for x in sub)
        print(f"CONTRAST1745 principal={prin} vs={label} n_groups={len(sub)} "
              f"ks={sorted([x['k'] for x in sub],reverse=True)} n_records={sum(x['k'] for x in sub)} "
              f"record_share={sum(x['k'] for x in sub)/90:.4f} group_share={len(sub)/10:.4f} "
              f"dw_sum={dws:.6f} minus_ewlog_values={sorted({round(x['minus'],6) for x in sub})} "
              f"contrib_sum={cc:.6f} share_diff_minus={cc/dm:.4f} "
              f"k30_dw_over_abs_dw_sum={g['dw']/abs(dws):.4f} "
              f"k30_contrib_over_contrib_sum={g['contrib']/cc:.4f} "
              f"subtotal_k30_plus_vs={g['contrib']+cc:.6f} "
              f"subtotal_share_diff_minus={(g['contrib']+cc)/dm:.4f}")
    # minus_ewlog month contrast (scale of contrib per unit dw)
    mvals={mo:[x for x in grows if x["mo"]==mo][0]["minus"] for mo in THREE}
    print(f"MINUS1745 principal={prin} minus_ewlog_by_month="
          f"{[(mo,round(mvals[mo],6)) for mo in THREE]} "
          f"jan_over_oct={mvals['2022-01']/mvals['2026-10']:.4f} "
          f"jan_over_apr={mvals['2022-01']/mvals['2022-04']:.4f} "
          f"abs_jan_over_abs_apr={abs(mvals['2022-01'])/abs(mvals['2022-04']):.4f} "
          f"contrib_per_unit_absdw_k30={abs(g['contrib'])/abs(g['dw']):.6f}")
    print(f"CANCEL1745 principal={prin} pos_contrib={pos:.6f} pos_share_diff_minus={pos/dm:.4f} "
          f"n_pos_groups={sum(1 for x in grows if x['contrib']>0)} "
          f"neg_k30={g['contrib']:.6f} neg_other={neg_other:.6f} neg_total={neg:.6f} "
          f"n_neg_groups={sum(1 for x in grows if x['contrib']<0)} "
          f"n_zero_groups={sum(1 for x in grows if x['contrib']==0)} "
          f"gross_abs={gross:.6f} net={dm:.6f} net_over_gross={dm/gross:.4f} "
          f"cancellation_ratio={1-abs(dm)/gross:.4f} "
          f"k30_share_of_abs_neg={abs(g['contrib'])/abs(neg):.4f} "
          f"neg_other_share_of_abs_neg={abs(neg_other)/abs(neg):.4f} "
          f"k30_share_of_gross={abs(g['contrib'])/gross:.4f} "
          f"neg_other_share_of_gross={abs(neg_other)/gross:.4f} "
          f"pos_share_of_gross={pos/gross:.4f} "
          f"k30_abs_over_pos={abs(g['contrib'])/pos:.4f} "
          f"neg_other_abs_over_pos={abs(neg_other)/pos:.4f} "
          f"neg_total_abs_over_pos={abs(neg)/pos:.4f} "
          f"subtotal_without_k30={dm-g['contrib']:.6f} "
          f"subtotal_without_k30_share={(dm-g['contrib'])/dm:.4f} "
          f"subtotal_pos_plus_k30={pos+g['contrib']:.6f} "
          f"subtotal_pos_plus_k30_share={(pos+g['contrib'])/dm:.4f}")
    # where the extracted weight goes: positive dw recipients by k-class and month
    for kclass in sorted({x["k"] for x in others}):
        sub=[x for x in others if x["k"]==kclass]
        print(f"REDIST1745 principal={prin} recipient_k={kclass} n_groups={len(sub)} "
              f"months={sorted({x['mo'] for x in sub})} dw_each={sub[0]['dw']:.6f} "
              f"dw_sum={sum(x['dw'] for x in sub):.6f} "
              f"share_of_extracted={sum(x['dw'] for x in sub)/abs(g['dw']):.4f} "
              f"contrib_sum={sum(x['contrib'] for x in sub):.6f} "
              f"share_diff_minus={sum(x['contrib'] for x in sub)/dm:.4f}")
    for mo in ("2026-10","2022-04"):
        sub=[x for x in others if x["mo"]==mo]
        print(f"REDISTMONTH1745 principal={prin} recipient_mo={mo} n_groups={len(sub)} "
              f"ks={sorted([x['k'] for x in sub],reverse=True)} "
              f"dw_sum={sum(x['dw'] for x in sub):.6f} "
              f"share_of_extracted={sum(x['dw'] for x in sub)/abs(g['dw']):.4f} "
              f"minus_ewlog={sub[0]['minus']:.6f} contrib_sum={sum(x['contrib'] for x in sub):.6f} "
              f"share_diff_minus={sum(x['contrib'] for x in sub)/dm:.4f}")
    print(f"SUM1745 principal={prin} extracted_weight={abs(g['dw']):.6f} "
          f"sum_pos_dw_others={sum(x['dw'] for x in others if x['dw']>0):.6f} "
          f"sum_dw_all={sum(x['dw'] for x in grows):.6f} "
          f"k30_is_only_negative_dw={sum(1 for x in grows if x['dw']<0)==1} "
          f"n_negative_dw_groups={sum(1 for x in grows if x['dw']<0)} "
          f"n_positive_dw_groups={sum(1 for x in grows if x['dw']>0)} "
          f"n_zero_dw_groups={sum(1 for x in grows if x['dw']==0)}")
print(f"PRIN1745 k30_contrib_identical_1w_10w="
      f"{abs(_contrib1745[10000]-_contrib1745[100000])<1e-12} "
      f"max_abs_contrib_diff={abs(_contrib1745[10000]-_contrib1745[100000]):.2e} "
      f"note=dw/minus_ewlog/group key identical across principals, only resid/xlog differ")
print("NOTE1745 description only: k=30 group is one stock/one entry day/one exit day repeated "
      "by all 30 seeds (seed duplication from the same small mask, not 30 independent "
      "observations); it is the sole group of its month 2022-01, so there is no same-month "
      "contrast group; dw=-21/90 and the -21 multiple are arithmetic identities of the two "
      "weightings (1740), contrib sign is dw sign times month minus_ewlog sign; shares divide "
      "by the small net diff after 57.10% cancellation and read as composition, not strength; "
      "subtotals without k30 are arithmetic only and imply no de-duplication/reweighting rule; "
      "no threshold scan, no month picking, no split-half, no passing verdict (292)")



# ---------- 1750: other three negative-contrib groups composition ----------
print("DEF1750 neg_other_groups=negative benchmark-contrib groups excluding k=30 "
      "(1745 CANCEL1745 neg_other); contrib=dw*minus_ewlog(month), dw=(9-k)/90, "
      "dw_multiple vs smallest positive dw (k=8,+1/90)=9-k; shares: of |neg_other| "
      "(within the three), of |neg_total| (all 4 negative groups), of gross, signed "
      "share of net diff_minus, |contrib|/pos (offset of positive contrib); per-month "
      "split over THREE months; k-class split; same-month zero group and k30/pos "
      "contrasts are arithmetic composition only; description only, no rule/threshold/"
      "month-picking/verdict (292)")
a1750=True; NEG1750={}
for prin in (10000,100000):
    rows=G25[prin]; dm,dx=M1730[prin]["dm"],M1730[prin]["dx"]
    grows=[]
    for r in rows:
        dw=0.1-r["k"]/90
        grows.append(dict(mo=r["mo"],ent=r["ent"],exit=r["exit"],sym=r["sym"],k=r["k"],
                          dw=dw,minus=r["minus_ewlog"],ew_r=r["ew_r"],
                          contrib=dw*r["minus_ewlog"],stock_r=r["stock_r"],xlog=r["xlog"]))
    neg=[g for g in grows if g["contrib"]<0]
    k30=[g for g in neg if g["k"]==30]
    other=sorted([g for g in neg if g["k"]!=30],key=lambda g:(g["contrib"],g["stock_r"]))
    pos=sum(g["contrib"] for g in grows if g["contrib"]>0)
    negtot=sum(g["contrib"] for g in neg); nego=sum(g["contrib"] for g in other)
    gross=sum(abs(g["contrib"]) for g in grows)
    ok=(len(neg)==4 and len(k30)==1 and len(other)==3
        and sorted([g["k"] for g in other],reverse=True)==[8,8,5]
        and all(g["mo"]=="2022-04" for g in other)
        and all(g["ent"]=="2022-03-31" and g["exit"]=="2022-04-18" for g in other)
        and abs(nego-(-0.000205))<0.0000005
        and abs(abs(nego)/abs(negtot)-0.2178)<0.00005
        and abs(negtot-(-0.000941))<0.0000005 and abs(pos-0.002355)<0.0000005
        and abs(gross-0.003295)<0.0000005 and abs(dm-0.001414)<0.0000005
        and abs(sum(g["dw"] for g in other)-0.066667)<0.0000005
        and sum(g["k"] for g in other)==21
        and all(g["dw"]>0 and g["minus"]<0 for g in other)
        and abs(other[0]["minus"]-(-0.003074))<0.0000005)
    a1750&=ok; NEG1750[prin]=(grows,other)
    print(f"ANCHOR1750 principal={prin} n_neg_groups={len(neg)} n_other={len(other)} "
          f"ks_desc={sorted([g['k'] for g in other],reverse=True)} must=[8, 8, 5] "
          f"months={sorted({g['mo'] for g in other})} entry={other[0]['ent']} exit={other[0]['exit']} "
          f"neg_other={nego:.6f} must=-0.000205 share_abs_neg={abs(nego)/abs(negtot):.4f} must=0.2178 "
          f"neg_total={negtot:.6f} must=-0.000941 pos={pos:.6f} must=0.002355 gross={gross:.6f} "
          f"must=0.003295 diff_minus={dm:.6f} must=0.001414 dw_sum={sum(g['dw'] for g in other):.6f} "
          f"must=0.066667 n_records={sum(g['k'] for g in other)} must=21 "
          f"minus_ewlog={other[0]['minus']:.6f} must=-0.003074 match={ok}")
print(f"ANCHOR1750 match={a1750}")
if not a1750:
    print("STOP 1745 anchor mismatch; 1750 neg-other composition NOT read"); raise SystemExit(1)
_contrib1750={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; dm,dx=M1730[prin]["dm"],M1730[prin]["dx"]
    grows,other=NEG1750[prin]
    _contrib1750[prin]=[round(g["contrib"],12) for g in other]
    pos=sum(g["contrib"] for g in grows if g["contrib"]>0)
    negtot=sum(g["contrib"] for g in grows if g["contrib"]<0)
    nego=sum(g["contrib"] for g in other)
    gross=sum(abs(g["contrib"]) for g in grows)
    k30=[g for g in grows if g["k"]==30][0]
    zero=[g for g in grows if g["contrib"]==0]
    unit=abs([g for g in other if g["k"]==8][0]["contrib"])
    for gi,g in enumerate(other,1):
        recs=[p for p in pool if p["sym"]==g["sym"] and p["ent_date"]==g["ent"] and p["date"]==g["exit"]]
        print(f"GROUP1750 principal={prin} label=N{gi} mo={g['mo']} entry={g['ent']} exit={g['exit']} "
              f"k={g['k']} n_records={len(recs)} seeds={sorted(p['seed'] for p in recs)} "
              f"distinct_syms={len({p['sym'] for p in recs})} "
              f"w_record={g['k']/90:.6f} w_group=0.100000 dw={g['dw']:.6f} "
              f"dw_multiple_vs_k8={g['dw']/(0.1-8/90):.4f} "
              f"weight_ratio_group_over_record={0.1/(g['k']/90):.4f} "
              f"minus_ewlog={g['minus']:.6f} ew_r={g['ew_r']:.6f} contrib={g['contrib']:.6f} "
              f"share_of_neg_other={abs(g['contrib'])/abs(nego):.4f} "
              f"share_of_abs_neg_total={abs(g['contrib'])/abs(negtot):.4f} "
              f"share_of_gross={abs(g['contrib'])/gross:.4f} share_diff_minus={g['contrib']/dm:.4f} "
              f"share_diff_xlog={g['contrib']/dx:.4f} abs_over_pos={abs(g['contrib'])/pos:.4f} "
              f"abs_contrib_over_k8_unit={abs(g['contrib'])/unit:.4f} "
              f"abs_contrib_over_k30={abs(g['contrib'])/abs(k30['contrib']):.4f} "
              f"stock_r={g['stock_r']:.4f} xlog_mean={g['xlog']:.4f} "
              f"xlog_min={min(p['xlog'] for p in recs):.4f} xlog_max={max(p['xlog'] for p in recs):.4f} "
              f"resid_mean={float(np.mean([p['resid'] for p in recs])):.4f}")
    hhi=sum((abs(g["contrib"])/abs(nego))**2 for g in other)
    print(f"SUM1750 principal={prin} n_groups=3 ks_desc={sorted([g['k'] for g in other],reverse=True)} "
          f"n_records={sum(g['k'] for g in other)} record_share={sum(g['k'] for g in other)/90:.4f} "
          f"group_share={3/10:.4f} dw_sum={sum(g['dw'] for g in other):.6f} "
          f"minus_ewlog={other[0]['minus']:.6f} contrib_sum={nego:.6f} "
          f"share_of_abs_neg_total={abs(nego)/abs(negtot):.4f} share_of_gross={abs(nego)/gross:.4f} "
          f"share_diff_minus={nego/dm:.4f} share_diff_xlog={nego/dx:.4f} "
          f"abs_over_pos={abs(nego)/pos:.4f} abs_over_k30={abs(nego)/abs(k30['contrib']):.4f} "
          f"within_HHI={hhi:.4f} effective_groups_within={1/hhi:.4f} "
          f"all_dw_positive={all(g['dw']>0 for g in other)} all_minus_negative={all(g['minus']<0 for g in other)} "
          f"distinct_syms={len({g['sym'] for g in other})} distinct_entry_dates={len({g['ent'] for g in other})} "
          f"distinct_exit_dates={len({g['exit'] for g in other})} "
          f"subtotal_pos_plus_neg_other={pos+nego:.6f} subtotal_share={(pos+nego)/dm:.4f} "
          f"subtotal_without_neg_other={dm-nego:.6f} subtotal_without_share={(dm-nego)/dm:.4f}")
    for mo in THREE:
        sub=[g for g in other if g["mo"]==mo]
        msub=[g for g in grows if g["mo"]==mo]
        cc=sum(g["contrib"] for g in sub)
        print(f"MONTH1750 principal={prin} mo={mo} n_neg_other_groups={len(sub)} "
              f"ks={sorted([g['k'] for g in sub],reverse=True)} n_records={sum(g['k'] for g in sub)} "
              f"dw_sum={sum(g['dw'] for g in sub):.6f} minus_ewlog={msub[0]['minus']:.6f} "
              f"contrib_sum={cc:.6f} share_of_neg_other={(abs(cc)/abs(nego) if sub else 0.0):.4f} "
              f"share_of_abs_neg_total={abs(cc)/abs(negtot):.4f} share_diff_minus={cc/dm:.4f} "
              f"month_n_groups_all={len(msub)} month_ks_all={sorted([g['k'] for g in msub],reverse=True)} "
              f"month_dw_sum_all={sum(g['dw'] for g in msub):.6f} "
              f"month_contrib_all={sum(g['contrib'] for g in msub):.6f}")
    for kclass in sorted({g["k"] for g in other},reverse=True):
        sub=[g for g in other if g["k"]==kclass]
        cc=sum(g["contrib"] for g in sub)
        print(f"CLASS1750 principal={prin} k={kclass} n_groups={len(sub)} n_records={sum(g['k'] for g in sub)} "
              f"dw_each={sub[0]['dw']:.6f} dw_sum={sum(g['dw'] for g in sub):.6f} contrib_sum={cc:.6f} "
              f"share_of_neg_other={abs(cc)/abs(nego):.4f} share_of_abs_neg_total={abs(cc)/abs(negtot):.4f} "
              f"share_of_gross={abs(cc)/gross:.4f} share_diff_minus={cc/dm:.4f} abs_over_pos={abs(cc)/pos:.4f}")
    for label,sub in [("K30",[k30]),("POS5_2026-10",[g for g in grows if g["contrib"]>0]),
                      ("ZERO_K9_SAMEMONTH",zero),("NEG_TOTAL4",[g for g in grows if g["contrib"]<0])]:
        cc=sum(g["contrib"] for g in sub)
        print(f"CONTRAST1750 principal={prin} vs={label} n_groups={len(sub)} "
              f"ks={sorted([g['k'] for g in sub],reverse=True)} months={sorted({g['mo'] for g in sub})} "
              f"n_records={sum(g['k'] for g in sub)} dw_sum={sum(g['dw'] for g in sub):.6f} "
              f"contrib_sum={cc:.6f} share_diff_minus={cc/dm:.4f} "
              f"neg_other_abs_over_abs_vs={(abs(nego)/abs(cc) if cc!=0 else float('nan')):.4f} "
              f"subtotal_neg_other_plus_vs={nego+cc:.6f} subtotal_share={(nego+cc)/dm:.4f}")
print(f"PRIN1750 neg_other_contrib_identical_1w_10w={_contrib1750[10000]==_contrib1750[100000]} "
      f"contribs={_contrib1750[10000]} note=dw/minus_ewlog/group keys identical across "
      f"principals, only resid/xlog differ")
print("NOTE1750 description only: the other three negative groups are all in 2022-04 "
      "(k=5/8/8, same entry 2022-03-31 and exit 2022-04-18, three stocks; the same-month "
      "k=9 group has dw=0 and contrib 0); their dw are all positive and contrib is "
      "negative only because 2022-04 minus_ewlog is negative (sign = dw sign x month "
      "minus_ewlog sign), unlike k=30 whose dw is negative; k is seed duplication from "
      "the same small mask, not independent observations; shares divide by small "
      "neg_other/neg_total/net after 57.10% cancellation and read as composition, not "
      "strength; subtotals are arithmetic only and imply no de-duplication/reweighting "
      "rule; no threshold scan, no month picking, no split-half, no passing verdict (292)")


# ---------- 1755: 21 records of three neg groups, same entry/exit, per-group ----------
print("DEF1755 three_neg_groups=1750 other (k=5/8/8, labels N1/N2/N3 in 1750 order "
      "contrib asc then stock_r asc); all share entry=2022-03-31 exit=2022-04-18 "
      "mo=2022-04; 21 records pooled over seeds, group_key=(sym,entry,exit) as 1720, "
      "stock not named (1710 caliber); per record seed/stock_r/stock_log/ew_r/ewlog/"
      "minus_ewlog/gap_log/slog/resid/xlog plus entry-timing fields (1715); identity "
      "xlog=stock_log-ewlog+resid; shares vs pooled-21 sums (sign-aware), vs APR30 "
      "(same entry/exit incl k=9 zero group) and THREE90 xlog sums; seed partition of "
      "the 30 seeds across the four 2022-04 groups; description only, no rule/"
      "threshold/month-picking/verdict (292)")
def _st1755(v):
    v=np.array(v,float)
    return (f"mean={v.mean():.4f} med={np.median(v):.4f} sd_pop={v.std():.4f} "
            f"min={v.min():.4f} max={v.max():.4f} sum={v.sum():.4f} "
            f"frac_pos={(v>0).mean():.4f} frac_neg={(v<0).mean():.4f}")
_exp_seeds1755=[[0,9,12,13,28],[5,7,8,10,14,16,17,18],[1,2,4,19,20,21,27,29]]
_exp_stock1755=[0.0153,0.0044,0.0156]
_exp_xlog1755={10000:[0.0087,-0.0018,0.0069],100000:[0.0097,-0.0010,0.0098]}
a1755=True; REC1755={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; grows,other=NEG1750[prin]
    groups=[]
    for g in other:
        recs=sorted([p for p in pool if p["sym"]==g["sym"] and p["ent_date"]==g["ent"]
                     and p["date"]==g["exit"]],key=lambda p:p["seed"])
        groups.append((g,recs))
    rec21=[p for _,rs in groups for p in rs]
    nego=sum(g["contrib"] for g in other)
    ok=(len(other)==3 and [g["k"] for g in other]==[5,8,8] and len(rec21)==21
        and all(g["ent"]=="2022-03-31" and g["exit"]=="2022-04-18" and g["mo"]=="2022-04"
                for g in other)
        and [sorted(p["seed"] for p in rs) for _,rs in groups]==_exp_seeds1755
        and all(abs(g["stock_r"]-e)<0.00005 for g,e in zip(other,_exp_stock1755))
        and all(abs(float(np.mean([p["xlog"] for p in rs]))-e)<0.00005
                for (_,rs),e in zip(groups,_exp_xlog1755[prin]))
        and abs(nego-(-0.000205))<0.0000005
        and len({p["seed"] for p in rec21})==21
        and len({p["sym"] for p in rec21})==3
        and len({p["ent_date"] for p in rec21})==1 and len({p["date"] for p in rec21})==1
        and len({round(p["ew_r"],6) for p in rec21})==1)
    a1755&=ok; REC1755[prin]=groups
    print(f"ANCHOR1755 principal={prin} n_groups={len(other)} ks_in_label_order={[g['k'] for g in other]} "
          f"must=[5, 8, 8] n_records={len(rec21)} must=21 entry=2022-03-31 exit=2022-04-18 "
          f"seeds_by_group={[sorted(p['seed'] for p in rs) for _,rs in groups]} "
          f"stock_r_by_group={[round(g['stock_r'],4) for g in other]} must={_exp_stock1755} "
          f"xlog_mean_by_group={[round(float(np.mean([p['xlog'] for p in rs])),4) for _,rs in groups]} "
          f"must={_exp_xlog1755[prin]} neg_other={nego:.6f} must=-0.000205 "
          f"distinct_seeds={len({p['seed'] for p in rec21})} distinct_syms={len({p['sym'] for p in rec21})} "
          f"distinct_entry={len({p['ent_date'] for p in rec21})} distinct_exit={len({p['date'] for p in rec21})} "
          f"distinct_ew_r={len({round(p['ew_r'],6) for p in rec21})} match={ok}")
print(f"ANCHOR1755 match={a1755}")
if not a1755:
    print("STOP 1750 anchor mismatch; 1755 composition NOT read"); raise SystemExit(1)
_keys1755={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; groups=REC1755[prin]
    rec21=[p for _,rs in groups for p in rs]
    tot={f:float(sum(p[f] for p in rec21)) for f in
         ("stock_log","minus_ewlog","resid","xlog","slog","gap_log")}
    apr=[p for p in pool if p["mo"]=="2022-04"]
    k9g=[r for r in G25[prin] if r["k"]==9][0]
    k9recs=sorted([p for p in pool if p["sym"]==k9g["sym"] and p["ent_date"]==k9g["ent"]
                   and p["date"]==k9g["exit"]],key=lambda p:p["seed"])
    _keys1755[prin]=[(g["sym"],g["ent"],g["exit"],tuple(sorted(p["seed"] for p in rs)))
                     for g,rs in groups]
    for gi,(g,rs) in enumerate(groups,1):
        print(f"GROUP1755 principal={prin} label=N{gi} mo={g['mo']} entry={g['ent']} exit={g['exit']} "
              f"k={g['k']} n_records={len(rs)} record_share_of_21={len(rs)/21:.4f} "
              f"record_share_of_90={len(rs)/90:.4f} seeds={sorted(p['seed'] for p in rs)} "
              f"distinct_syms={len({p['sym'] for p in rs})} distinct_entry={len({p['ent_date'] for p in rs})} "
              f"distinct_exit={len({p['date'] for p in rs})} "
              f"ages_td={sorted({p['age'] for p in rs})} calendar_spans_d={sorted({p['calendar_span'] for p in rs})} "
              f"ent_ord_in_month={sorted({p['ent_ord_in_month'] for p in rs})} "
              f"exit_ord_in_month={sorted({p['exit_ord_in_month'] for p in rs})} "
              f"ent_rel_exit_month_start_td={sorted({p['ent_rel_exit_month_start'] for p in rs})} "
              f"entry_before_exit_month={sorted({p['entry_before'] for p in rs})} "
              f"entry_gate_open={sorted({p['entry_gate_open'] for p in rs})} "
              f"via_pend={sorted({p['via_pend'] for p in rs})} "
              f"closed_run_exit={sorted({p['closed_run_exit'] for p in rs})} "
              f"seg_pos={sorted({p['seg_pos'] for p in rs})} first_age={sorted({p['first_age'] for p in rs})} "
              f"stock_r={g['stock_r']:.4f} stock_log={rs[0]['stock_log']:.4f} ew_r={g['ew_r']:.6f} "
              f"minus_ewlog={g['minus']:.6f} gap_log={rs[0]['gap_log']:.4f} contrib={g['contrib']:.6f} "
              f"dw={g['dw']:.6f}")
        for f in ("xlog","slog","resid"):
            print(f"DIST1755 principal={prin} label=N{gi} field={f} {_st1755([p[f] for p in rs])} "
                  f"sum_share_of_pooled21={sum(p[f] for p in rs)/tot[f]:.4f}")
        print(f"SHARE1755 principal={prin} label=N{gi} "
              f"stock_log_sum={sum(p['stock_log'] for p in rs):.4f} "
              f"stock_log_sum_share21={sum(p['stock_log'] for p in rs)/tot['stock_log']:.4f} "
              f"minus_ewlog_sum={sum(p['minus_ewlog'] for p in rs):.4f} "
              f"minus_ewlog_sum_share21={sum(p['minus_ewlog'] for p in rs)/tot['minus_ewlog']:.4f} "
              f"gap_log_sum={sum(p['gap_log'] for p in rs):.4f} "
              f"gap_log_sum_share21={sum(p['gap_log'] for p in rs)/tot['gap_log']:.4f} "
              f"xlog_sum_share_apr30={sum(p['xlog'] for p in rs)/sum(p['xlog'] for p in apr):.4f} "
              f"xlog_sum_share_three90={sum(p['xlog'] for p in rs)/sum(p['xlog'] for p in pool):.4f}")
        for p in rs:
            print(f"RECORD1755 principal={prin} label=N{gi} seed={p['seed']} entry={p['ent_date']} "
                  f"exit={p['date']} age_td={p['age']} calendar_span_d={p['calendar_span']} "
                  f"stock_r={p['stock_r']:.4f} stock_log={p['stock_log']:.4f} ew_r={p['ew_r']:.6f} "
                  f"minus_ewlog={p['minus_ewlog']:.6f} gap_log={p['gap_log']:.4f} "
                  f"slog={p['slog']:.4f} resid={p['resid']:.4f} xlog={p['xlog']:.4f} "
                  f"xlog_share_of_pooled21_sum={p['xlog']/tot['xlog']:.4f}")
    hhi21=sum((len(rs)/21)**2 for _,rs in groups)
    print(f"SUM1755 principal={prin} n_groups=3 n_records=21 ks_label_order={[g['k'] for g,_ in groups]} "
          f"distinct_syms={len({p['sym'] for p in rec21})} distinct_seeds={len({p['seed'] for p in rec21})} "
          f"seeds_sorted={sorted(p['seed'] for p in rec21)} "
          f"distinct_entry={len({p['ent_date'] for p in rec21})} entry={rec21[0]['ent_date']} "
          f"distinct_exit={len({p['date'] for p in rec21})} exit={rec21[0]['date']} "
          f"ages_td={sorted({p['age'] for p in rec21})} calendar_spans_d={sorted({p['calendar_span'] for p in rec21})} "
          f"stock_r_distinct={sorted({round(p['stock_r'],4) for p in rec21})} "
          f"ew_r_distinct={[round(x,6) for x in sorted({p['ew_r'] for p in rec21})]} "
          f"record_HHI_within21={hhi21:.4f} effective_groups_within21={1/hhi21:.4f} "
          f"duplicate_records_beyond_first_per_group={21-3} "
          f"frac_records_stock_up={np.mean([p['stock_r']>0 for p in rec21]):.4f} "
          f"frac_records_xlog_pos={np.mean([p['xlog']>0 for p in rec21]):.4f} "
          f"frac_records_xlog_neg={np.mean([p['xlog']<0 for p in rec21]):.4f} "
          f"frac_records_resid_neg={np.mean([p['resid']<0 for p in rec21]):.4f}")
    for f in ("stock_log","minus_ewlog","resid","xlog","slog","gap_log"):
        print(f"POOLED1755 principal={prin} field={f} {_st1755([p[f] for p in rec21])}")
    # seed partition of all 30 seeds across the four same-entry/exit 2022-04 groups
    seed_sets=[set(p["seed"] for p in rs) for _,rs in groups]+[set(p["seed"] for p in k9recs)]
    print(f"SEEDPART1755 principal={prin} apr_groups_k={[g['k'] for g,_ in groups]+[9]} "
          f"seed_sets={[sorted(x) for x in seed_sets]} union_n={len(set().union(*seed_sets))} "
          f"pairwise_disjoint={all(not (seed_sets[i]&seed_sets[j]) for i in range(4) for j in range(i+1,4))} "
          f"covers_0_29={set().union(*seed_sets)==set(range(30))} "
          f"complement_of_21_in_30={sorted(set(range(30))-set(p['seed'] for p in rec21))} "
          f"k9_stock_r={k9g['stock_r']:.4f} k9_xlog_mean={float(np.mean([p['xlog'] for p in k9recs])):.4f} "
          f"k9_xlog_sum={sum(p['xlog'] for p in k9recs):.4f}")
    for label,sub in [("K9_SAME_ENTRY_EXIT",k9recs),("APR30_SAME_ENTRY_EXIT",apr),
                      ("THREE90",pool)]:
        print(f"CONTRAST1755 principal={prin} vs={label} n_records={len(sub)} "
              f"record_share_21_over_vs={21/len(sub):.4f} "
              f"xlog_sum_vs={sum(p['xlog'] for p in sub):.4f} xlog_sum_21={tot['xlog']:.4f} "
              f"xlog_sum_share_21_over_vs={tot['xlog']/sum(p['xlog'] for p in sub):.4f} "
              f"stock_log_sum_vs={sum(p['stock_log'] for p in sub):.4f} "
              f"stock_log_sum_share_21_over_vs={tot['stock_log']/sum(p['stock_log'] for p in sub):.4f} "
              f"distinct_syms_vs={len({p['sym'] for p in sub})} "
              f"distinct_entry_vs={len({p['ent_date'] for p in sub})} "
              f"distinct_exit_vs={len({p['date'] for p in sub})}")
    cum=0.0
    lab={id(p):f"N{gi}" for gi,(_,rs) in enumerate(groups,1) for p in rs}
    for rank,p in enumerate(sorted(rec21,key=lambda p:p["xlog"]),1):
        cum+=p["xlog"]
        print(f"CUM1755 principal={prin} rank_by_xlog_asc={rank} label={lab[id(p)]} seed={p['seed']} "
              f"xlog={p['xlog']:.4f} cum_xlog={cum:.4f} cum_share_of_pooled21={cum/tot['xlog']:.4f}")
print(f"PRIN1755 group_keys_seeds_identical_1w_10w={_keys1755[10000]==_keys1755[100000]} "
      f"note=sym/entry/exit/seeds/stock_r/ew identical across principals, only resid/slog/xlog differ")
print("NOTE1755 description only: the 21 records are 3 stocks on one entry day "
      "(2022-03-31) and one exit day (2022-04-18) repeated by disjoint seed subsets "
      "(5/8/8 of 30 seeds; the remaining 9 seeds form the same-entry/exit k=9 zero-"
      "contrib group), not 21 independent observations; within a group stock_r/ew_r/"
      "gap are identical and records differ only via resid (leftover-cash weight + "
      "exit friction); benchmark contrib negativity comes from dw>0 times negative "
      "month minus_ewlog (1750), while these stocks rose on the exit day, so record "
      "xlog composition and contrib composition are different objects; shares divide "
      "by pooled-21/APR30/THREE90 sums after cancellation, sign-aware, composition "
      "not strength; no threshold scan, no month picking, no split-half, no passing "
      "verdict (292)")



# ---------- 1760: the 8 negative-xlog records, all in N2, per-seed/per-stock ----------
print("DEF1760 neg8=records with xlog<0 among 1755 pooled 21 (three neg-contrib groups "
      "N1/N2/N3, same entry=2022-03-31 exit=2022-04-18); 1755 found 13 pos / 8 neg and "
      "all 8 neg in N2 (k=8, one stock not named, 1710 caliber); per-seed fields as "
      "RECORD1755 plus rank within neg8 and within pooled21, shares of neg8 xlog/resid "
      "sums (both negative, share positive) and of pooled21 xlog sum (sign-aware), "
      "deviation from neg8 mean, gap_cover=gap_log/|resid| (arithmetic decomposition "
      "xlog=gap_log+resid only, not a threshold/rule); contrasts POS13=N1+N3 records, "
      "N1, N3, POOLED21, APR30 (same entry/exit incl k=9), THREE90; description only, "
      "no rule/threshold/month-picking/verdict (292)")
_exp1760={10000:dict(xmean=-0.0018,xsum=-0.0145,xmin=-0.0022,xmax=-0.0014,
                     rmean=-0.0032,rsum=-0.0254,smean=0.0013,ssum=0.0101),
          100000:dict(xmean=-0.0010,xsum=-0.0076,xmin=-0.0010,xmax=-0.0009,
                      rmean=-0.0023,rsum=-0.0185,smean=0.0021,ssum=0.0170)}
a1760=True; NEG1760={}
for prin in (10000,100000):
    groups=REC1755[prin]
    lab={id(p):f"N{gi}" for gi,(_,rs) in enumerate(groups,1) for p in rs}
    rec21=[p for _,rs in groups for p in rs]
    neg8=sorted([p for p in rec21 if p["xlog"]<0],key=lambda p:p["seed"])
    pos13=[p for p in rec21 if p["xlog"]>0]
    g2,rs2=groups[1]; e=_exp1760[prin]
    ok=(len(rec21)==21 and len(neg8)==8 and len(pos13)==13
        and all(lab[id(p)]=="N2" for p in neg8)
        and sorted(p["seed"] for p in neg8)==[5,7,8,10,14,16,17,18]
        and sorted(p["seed"] for p in neg8)==sorted(p["seed"] for p in rs2)
        and len({p["sym"] for p in neg8})==1
        and len({p["ent_date"] for p in neg8})==1 and neg8[0]["ent_date"]=="2022-03-31"
        and len({p["date"] for p in neg8})==1 and neg8[0]["date"]=="2022-04-18"
        and abs(g2["stock_r"]-0.0044)<0.00005 and g2["k"]==8
        and abs(float(np.mean([p["xlog"] for p in neg8]))-e["xmean"])<0.00006
        and abs(sum(p["xlog"] for p in neg8)-e["xsum"])<0.00006
        and abs(min(p["xlog"] for p in neg8)-e["xmin"])<0.00006
        and abs(max(p["xlog"] for p in neg8)-e["xmax"])<0.00006
        and abs(float(np.mean([p["resid"] for p in neg8]))-e["rmean"])<0.00006
        and abs(sum(p["resid"] for p in neg8)-e["rsum"])<0.00006
        and abs(float(np.mean([p["slog"] for p in neg8]))-e["smean"])<0.00006
        and abs(sum(p["slog"] for p in neg8)-e["ssum"])<0.00006
        and all(p["stock_r"]>0 and p["ew_r"]>0 and p["gap_log"]>0
                and p["slog"]>0 and p["resid"]<0 for p in neg8)
        and sorted({lab[id(p)] for p in pos13})==["N1","N3"])
    a1760&=ok; NEG1760[prin]=neg8
    print(f"ANCHOR1760 principal={prin} pooled21_n={len(rec21)} xlog_neg_n={len(neg8)} must=8 "
          f"xlog_pos_n={len(pos13)} must=13 neg_labels={sorted({lab[id(p)] for p in neg8})} must=['N2'] "
          f"neg_seeds={sorted(p['seed'] for p in neg8)} must=[5, 7, 8, 10, 14, 16, 17, 18] "
          f"distinct_syms={len({p['sym'] for p in neg8})} must=1 entry=2022-03-31 exit=2022-04-18 "
          f"stock_r={g2['stock_r']:.4f} must=0.0044 "
          f"xlog_mean={float(np.mean([p['xlog'] for p in neg8])):.4f} must={e['xmean']:.4f} "
          f"xlog_sum={sum(p['xlog'] for p in neg8):.4f} must={e['xsum']:.4f} "
          f"xlog_min={min(p['xlog'] for p in neg8):.4f} must={e['xmin']:.4f} "
          f"xlog_max={max(p['xlog'] for p in neg8):.4f} must={e['xmax']:.4f} "
          f"resid_mean={float(np.mean([p['resid'] for p in neg8])):.4f} must={e['rmean']:.4f} "
          f"slog_mean={float(np.mean([p['slog'] for p in neg8])):.4f} must={e['smean']:.4f} "
          f"all_stock_up_ew_up_gap_pos_slog_pos_resid_neg="
          f"{all(p['stock_r']>0 and p['ew_r']>0 and p['gap_log']>0 and p['slog']>0 and p['resid']<0 for p in neg8)} "
          f"match={ok}")
print(f"ANCHOR1760 match={a1760}")
if not a1760:
    print("STOP 1755 neg8 anchor mismatch; 1760 composition NOT read"); raise SystemExit(1)
_seedkeys1760={}
for prin in (10000,100000):
    pool=POOLS1715[prin]; groups=REC1755[prin]; neg8=NEG1760[prin]
    rec21=[p for _,rs in groups for p in rs]
    pos13=[p for p in rec21 if p["xlog"]>0]
    g2=groups[1][0]
    apr=[p for p in pool if p["mo"]=="2022-04"]
    tot21={f:float(sum(p[f] for p in rec21)) for f in
           ("stock_log","minus_ewlog","resid","xlog","slog","gap_log")}
    tot8={f:float(sum(p[f] for p in neg8)) for f in tot21}
    _seedkeys1760[prin]=[(p["seed"],p["sym"],p["ent_date"],p["date"]) for p in neg8]
    p0=neg8[0]
    print(f"STOCK1760 principal={prin} label=N2 n_records=8 distinct_syms=1 "
          f"seeds={sorted(p['seed'] for p in neg8)} entry={p0['ent_date']} exit={p0['date']} "
          f"ages_td={sorted({p['age'] for p in neg8})} calendar_spans_d={sorted({p['calendar_span'] for p in neg8})} "
          f"ent_ord_in_month={sorted({p['ent_ord_in_month'] for p in neg8})} "
          f"exit_ord_in_month={sorted({p['exit_ord_in_month'] for p in neg8})} "
          f"ent_rel_exit_month_start_td={sorted({p['ent_rel_exit_month_start'] for p in neg8})} "
          f"entry_before_exit_month={sorted({p['entry_before'] for p in neg8})} "
          f"entry_gate_open={sorted({p['entry_gate_open'] for p in neg8})} "
          f"via_pend={sorted({p['via_pend'] for p in neg8})} "
          f"closed_run_exit={sorted({p['closed_run_exit'] for p in neg8})} "
          f"seg_pos={sorted({p['seg_pos'] for p in neg8})} first_age={sorted({p['first_age'] for p in neg8})} "
          f"stock_r={g2['stock_r']:.4f} stock_log={p0['stock_log']:.4f} ew_r={g2['ew_r']:.6f} "
          f"minus_ewlog={g2['minus']:.6f} gap_log={p0['gap_log']:.4f} contrib={g2['contrib']:.6f} "
          f"dw={g2['dw']:.6f} k={g2['k']} duplicate_records_beyond_first={8-1} "
          f"record_share_of_21={8/21:.4f} record_share_of_apr30={8/30:.4f} "
          f"record_share_of_three90={8/90:.4f} neg_share_of_pooled21_neg={8/8:.4f} "
          f"stock_r_smallest_among_N1N2N3=True stock_r_N1N2N3={[round(g['stock_r'],4) for g,_ in groups]}")
    for f in ("xlog","slog","resid"):
        v=np.array([p[f] for p in neg8],float)
        print(f"DIST1760 principal={prin} field={f} {_st1755(v)} "
              f"p25={np.percentile(v,25):.4f} p75={np.percentile(v,75):.4f} "
              f"range={v.max()-v.min():.4f} sum_share_of_pooled21={tot8[f]/tot21[f]:.4f}")
    print(f"DECOMP1760 principal={prin} n=8 stock_log_sum={tot8['stock_log']:.4f} "
          f"minus_ewlog_sum={tot8['minus_ewlog']:.4f} resid_sum={tot8['resid']:.4f} "
          f"xlog_sum={tot8['xlog']:.4f} check_stock_plus_minus_plus_resid="
          f"{tot8['stock_log']+tot8['minus_ewlog']+tot8['resid']:.4f} "
          f"gap_log_sum={tot8['gap_log']:.4f} slog_sum={tot8['slog']:.4f} "
          f"per_record stock_log={tot8['stock_log']/8:.4f} minus_ewlog={tot8['minus_ewlog']/8:.4f} "
          f"resid={tot8['resid']/8:.4f} xlog={tot8['xlog']/8:.4f} gap_log={tot8['gap_log']/8:.4f} "
          f"gap_cover_of_abs_resid_sum={tot8['gap_log']/abs(tot8['resid']):.4f} "
          f"abs_resid_over_gap_sum={abs(tot8['resid'])/tot8['gap_log']:.4f} "
          f"xlog_sum_share_pooled21={tot8['xlog']/tot21['xlog']:.4f} "
          f"stock_log_sum_share_pooled21={tot8['stock_log']/tot21['stock_log']:.4f} "
          f"resid_sum_share_pooled21={tot8['resid']/tot21['resid']:.4f} "
          f"gap_log_sum_share_pooled21={tot8['gap_log']/tot21['gap_log']:.4f} "
          f"slog_sum_share_pooled21={tot8['slog']/tot21['slog']:.4f}")
    rank8={p["seed"]:i for i,p in enumerate(sorted(neg8,key=lambda p:p["xlog"]),1)}
    rank21={id(p):i for i,p in enumerate(sorted(rec21,key=lambda p:p["xlog"]),1)}
    mx8=float(np.mean([p["xlog"] for p in neg8])); mr8=float(np.mean([p["resid"] for p in neg8]))
    for p in neg8:  # seed ascending
        print(f"SEED1760 principal={prin} seed={p['seed']} rank_by_xlog_asc_in_neg8={rank8[p['seed']]} "
              f"rank_by_xlog_asc_in_pooled21={rank21[id(p)]} entry={p['ent_date']} exit={p['date']} "
              f"age_td={p['age']} calendar_span_d={p['calendar_span']} "
              f"stock_r={p['stock_r']:.4f} stock_log={p['stock_log']:.4f} ew_r={p['ew_r']:.6f} "
              f"minus_ewlog={p['minus_ewlog']:.6f} gap_log={p['gap_log']:.4f} "
              f"slog={p['slog']:.4f} resid={p['resid']:.4f} xlog={p['xlog']:.4f} "
              f"xlog_share_of_neg8_sum={p['xlog']/tot8['xlog']:.4f} "
              f"xlog_share_of_pooled21_sum={p['xlog']/tot21['xlog']:.4f} "
              f"resid_share_of_neg8_resid_sum={p['resid']/tot8['resid']:.4f} "
              f"xlog_dev_from_neg8_mean={p['xlog']-mx8:.4f} resid_dev_from_neg8_mean={p['resid']-mr8:.4f} "
              f"gap_cover_of_abs_resid={p['gap_log']/abs(p['resid']):.4f}")
    cum=0.0
    for rank,p in enumerate(sorted(neg8,key=lambda p:p["xlog"]),1):
        cum+=p["xlog"]
        print(f"CUM1760 principal={prin} rank_by_xlog_asc={rank} seed={p['seed']} "
              f"xlog={p['xlog']:.4f} cum_xlog={cum:.4f} cum_share_of_neg8_sum={cum/tot8['xlog']:.4f} "
              f"cum_share_of_pooled21_sum={cum/tot21['xlog']:.4f}")
    for label,sub in [("POS13_N1N3",pos13),("N1",groups[0][1]),("N3",groups[2][1]),
                      ("POOLED21",rec21),("APR30_SAME_ENTRY_EXIT",apr),("THREE90",pool)]:
        print(f"CONTRAST1760 principal={prin} vs={label} n_records={len(sub)} "
              f"record_ratio_neg8_over_vs={8/len(sub):.4f} "
              f"xlog_sum_vs={sum(p['xlog'] for p in sub):.4f} "
              f"xlog_mean_vs={float(np.mean([p['xlog'] for p in sub])):.4f} "
              f"xlog_mean_neg8_minus_vs={mx8-float(np.mean([p['xlog'] for p in sub])):.4f} "
              f"xlog_sum_neg8={tot8['xlog']:.4f} "
              f"xlog_sum_share_neg8_over_vs={tot8['xlog']/sum(p['xlog'] for p in sub):.4f} "
              f"stock_log_sum_vs={sum(p['stock_log'] for p in sub):.4f} "
              f"stock_log_sum_share_neg8_over_vs={tot8['stock_log']/sum(p['stock_log'] for p in sub):.4f} "
              f"distinct_syms_vs={len({p['sym'] for p in sub})} "
              f"distinct_seeds_vs={len({p['seed'] for p in sub})} "
              f"xlog_neg_n_vs={sum(1 for p in sub if p['xlog']<0)} "
              f"xlog_pos_n_vs={sum(1 for p in sub if p['xlog']>0)}")
    print(f"SIGN1760 principal={prin} neg8 stock_up={sum(1 for p in neg8 if p['stock_r']>0)}/8 "
          f"ew_up={sum(1 for p in neg8 if p['ew_r']>0)}/8 gap_pos={sum(1 for p in neg8 if p['gap_log']>0)}/8 "
          f"slog_pos={sum(1 for p in neg8 if p['slog']>0)}/8 resid_neg={sum(1 for p in neg8 if p['resid']<0)}/8 "
          f"xlog_neg={sum(1 for p in neg8 if p['xlog']<0)}/8 "
          f"pos13 stock_up={sum(1 for p in pos13 if p['stock_r']>0)}/13 "
          f"resid_neg={sum(1 for p in pos13 if p['resid']<0)}/13 "
          f"xlog_pos={sum(1 for p in pos13 if p['xlog']>0)}/13 "
          f"gap_log_neg8={p0['gap_log']:.4f} gap_log_N1={groups[0][1][0]['gap_log']:.4f} "
          f"gap_log_N3={groups[2][1][0]['gap_log']:.4f} "
          f"resid_mean_neg8={mr8:.4f} resid_mean_pos13={float(np.mean([p['resid'] for p in pos13])):.4f}")
    ident=max(abs(p["stock_log"]-p["ewlog"]+p["resid"]-p["xlog"]) for p in neg8)
    checks=[len(neg8)==8,all(p["xlog"]<0 for p in neg8),
            len({p["sym"] for p in neg8})==1,len({p["seed"] for p in neg8})==8,
            abs(tot8["stock_log"]+tot8["minus_ewlog"]+tot8["resid"]-tot8["xlog"])<1e-12,
            ident<1e-12,sorted(rank8.values())==list(range(1,9)),
            sorted(rank21[id(p)] for p in neg8)==list(range(1,9))]
    print(f"CHECKS1760 principal={prin} checks={sum(checks)}/{len(checks)} "
          f"identity_max_err={ident:.2e} neg8_ranks_in_pooled21={sorted(rank21[id(p)] for p in neg8)} "
          f"all_pass={all(checks)}")
_d1760=[b["xlog"]-a["xlog"] for a,b in zip(NEG1760[10000],NEG1760[100000])]
_dr1760=[b["resid"]-a["resid"] for a,b in zip(NEG1760[10000],NEG1760[100000])]
print(f"PRIN1760 seed_stock_entry_exit_identical_1w_10w="
      f"{_seedkeys1760[10000]==_seedkeys1760[100000]} "
      f"xlog_10w_minus_1w_by_seed={[(a['seed'],round(d,4)) for a,d in zip(NEG1760[10000],_d1760)]} "
      f"xlog_diff_mean={float(np.mean(_d1760)):.4f} xlog_diff_min={min(_d1760):.4f} "
      f"xlog_diff_max={max(_d1760):.4f} resid_diff_mean={float(np.mean(_dr1760)):.4f} "
      f"neg_in_both_principals={sum(1 for a,b in zip(NEG1760[10000],NEG1760[100000]) if a['xlog']<0 and b['xlog']<0)}/8 "
      f"note=sym/entry/exit/seeds/stock_r/ew/gap identical across principals, only resid/slog/xlog differ")
print("NOTE1760 description only: the 8 negative records are one stock (N2) on one entry "
      "day (2022-03-31) and one exit day (2022-04-18) repeated by 8 disjoint seeds, not "
      "8 independent observations (7 records beyond the first copy); stock_r/ew_r/gap_log "
      "are identical across the 8 and per-seed xlog dispersion comes only from resid "
      "(leftover-cash weight + exit friction, not split further, real slip unverified); "
      "the stock rose on the exit day and slog is positive for all 8, xlog is negative "
      "because gap_log is smaller in magnitude than |resid| in this realized sample "
      "(arithmetic decomposition, not a threshold or rule); shares divide by neg8/"
      "pooled21/APR30/THREE90 sums after cancellation, sign-aware, composition not "
      "strength; three months/groups ex-post selected (selection on outcome); "
      "no threshold scan, no month picking, no split-half, no passing verdict (292)")


# ---------- 1765: N2 resid per-seed / two-principal composition ----------
print("DEF1765 neg8=NEG1760 (N2, seeds 5/7/8/10/14/16/17/18, entry 2022-03-31 "
      "exit 2022-04-18, stock_r exit day identical); resid=slog-stock_log split exactly "
      "sequentially: dilution_log=log1p(w_prev*stock_r)-log1p(stock_r) with "
      "w_prev=pos_prev/nav_prev (pos_prev=notional*P[exit-1]/P[entry], nav_prev=leftover+pos_prev), "
      "exit_slip_log=log((leftover+sell_sn)/(leftover+sell_gross)), "
      "sellfee_log=log(cash_after/(leftover+sell_sn)); sum of three=resid (checked); "
      "entry composition from passive accounting fields (cash_before/lots/entry_px_raw/"
      "notional/leftover/buyfee/buy_slip_amt, recorded without changing engine math; "
      "buy slip/fee are sunk before exit day and enter exit-day resid only via leftover/w_prev); "
      "shares of resid sum sign-aware (resid sum negative, component sums negative, share positive); "
      "description only, no rule/threshold/month-picking/verdict (292)")
ROWS1765={}
for prin in (10000,100000):
    neg8=NEG1760[prin]; sts=strat_curves[prin][1]; rows=[]
    for p in neg8:
        tr=[x for x in sts[p["seed"]]["trades"]
            if x["sym"]==p["sym"] and x["ent"]==p["ent"] and x["ex"]==p["t"]]
        assert len(tr)==1, (prin,p["seed"],len(tr))
        tr=tr[0]; r=p["stock_r"]
        w=tr["pos_prev"]/tr["nav_prev"]
        dil=float(np.log1p(w*r)-np.log1p(r))
        slipl=float(np.log((tr["leftover"]+tr["sell_sn"])/(tr["leftover"]+tr["sell_gross"])))
        feel=float(np.log(tr["cash_after"]/(tr["leftover"]+tr["sell_sn"])))
        rows.append(dict(seed=p["seed"],resid=p["resid"],slog=p["slog"],xlog=p["xlog"],
            stock_r=r,gap_log=p["gap_log"],dilution=dil,slip_log=slipl,fee_log=feel,
            w_prev=w,cash_frac_prev=tr["leftover"]/tr["nav_prev"],
            cash_before=tr["cash_before"],lots=tr["lots"],entry_px=tr["entry_px_raw"],
            notional=tr["notional"],leftover=tr["leftover"],buyfee=tr["buyfee"],
            buy_slip_amt=tr["buy_slip_amt"],sell_gross=tr["sell_gross"],sell_sn=tr["sell_sn"],
            sellfee=tr["sellfee"],sell_slip_amt=tr["sell_slip_amt"],pos_prev=tr["pos_prev"],
            nav_prev=tr["nav_prev"],cash_after=tr["cash_after"],cum_r=tr["cum_r_to_exit"],
            recon_err=abs(dil+slipl+feel-p["resid"]),
            slog_recon_err=abs(float(np.log(tr["cash_after"]/tr["nav_prev"]))-p["slog"])))
    ROWS1765[prin]=rows
    rsum=sum(x["resid"] for x in rows)
    ok=(len(rows)==8 and max(x["recon_err"] for x in rows)<1e-12
        and max(x["slog_recon_err"] for x in rows)<1e-12
        and abs(rsum-(-0.0254 if prin==10000 else -0.0185))<0.00006
        and all(x["resid"]<0 and x["dilution"]<0 and x["slip_log"]<0 and x["fee_log"]<0 for x in rows))
    print(f"ANCHOR1765 principal={prin} n=8 seeds={[x['seed'] for x in rows]} "
          f"resid_sum={rsum:.6f} must={-0.0254 if prin==10000 else -0.0185:.4f} "
          f"resid_mean={rsum/8:.6f} recon_max_err={max(x['recon_err'] for x in rows):.2e} "
          f"slog_recon_max_err={max(x['slog_recon_err'] for x in rows):.2e} "
          f"all_resid_dilution_slip_fee_neg={all(x['resid']<0 and x['dilution']<0 and x['slip_log']<0 and x['fee_log']<0 for x in rows)} match={ok}")
    if not ok:
        print("STOP 1765 anchor/recon mismatch; composition NOT read"); raise SystemExit(1)
for prin in (10000,100000):
    rows=ROWS1765[prin]; rsum=sum(x["resid"] for x in rows)
    rmean=rsum/8
    rank={x["seed"]:i for i,x in enumerate(sorted(rows,key=lambda x:x["resid"]),1)}
    wrank={x["seed"]:i for i,x in enumerate(sorted(rows,key=lambda x:x["w_prev"]),1)}
    for x in rows:
        print(f"SEED1765 principal={prin} seed={x['seed']} rank_resid_asc={rank[x['seed']]} "
              f"rank_w_prev_asc={wrank[x['seed']]} resid={x['resid']:.6f} "
              f"dilution={x['dilution']:.6f} slip_log={x['slip_log']:.6f} fee_log={x['fee_log']:.6f} "
              f"dil_share_own_resid={x['dilution']/x['resid']:.4f} slip_share_own_resid={x['slip_log']/x['resid']:.4f} "
              f"fee_share_own_resid={x['fee_log']/x['resid']:.4f} resid_share_of_sum={x['resid']/rsum:.4f} "
              f"resid_dev_from_mean={x['resid']-rmean:.6f} slog={x['slog']:.6f} xlog={x['xlog']:.6f} "
              f"stock_r={x['stock_r']:.6f} gap_log={x['gap_log']:.6f} w_prev={x['w_prev']:.4f} "
              f"cash_frac_prev={x['cash_frac_prev']:.4f} cash_before={x['cash_before']:.2f} lots={x['lots']} "
              f"entry_px_raw={x['entry_px']:.2f} lot_value={100*x['entry_px']:.2f} notional={x['notional']:.2f} "
              f"invested_frac_entry={x['notional']/x['cash_before']:.4f} leftover={x['leftover']:.2f} "
              f"leftover_frac_entry={x['leftover']/x['cash_before']:.4f} leftover_in_lots={x['leftover']/(100*x['entry_px']):.4f} "
              f"buyfee={x['buyfee']:.2f} buy_min_bind={x['notional']*1.001*0.00025<5.0} "
              f"buy_slip_amt={x['buy_slip_amt']:.2f} pos_prev={x['pos_prev']:.2f} nav_prev={x['nav_prev']:.2f} "
              f"cum_r_entry_to_exit={x['cum_r']:.4f} sell_gross={x['sell_gross']:.2f} sell_sn={x['sell_sn']:.2f} "
              f"sell_slip_amt={x['sell_slip_amt']:.2f} sellfee={x['sellfee']:.2f} "
              f"sell_min_bind={x['sell_sn']*0.00025<5.0} cash_after={x['cash_after']:.2f}")
    for f in ("resid","dilution","slip_log","fee_log","w_prev","cash_frac_prev",
              "leftover_frac_entry","invested_frac_entry"):
        v=np.array([x[f] if f not in ("leftover_frac_entry","invested_frac_entry")
                    else (x["leftover"]/x["cash_before"] if f=="leftover_frac_entry"
                          else x["notional"]/x["cash_before"]) for x in rows],float)
        extra=""
        if f in ("resid","dilution","slip_log","fee_log"):
            extra=f" sum={v.sum():.6f} sum_share_of_resid_sum={v.sum()/rsum:.4f}"
        print(f"DIST1765 principal={prin} field={f} mean={v.mean():.6f} med={np.median(v):.6f} "
              f"sd_pop={v.std():.6f} min={v.min():.6f} max={v.max():.6f} range={v.max()-v.min():.6f}{extra}")
    cum=0.0
    for i,x in enumerate(sorted(rows,key=lambda x:x["resid"]),1):
        cum+=x["resid"]
        print(f"CUM1765 principal={prin} rank_resid_asc={i} seed={x['seed']} resid={x['resid']:.6f} "
              f"cum_resid={cum:.6f} cum_share_of_resid_sum={cum/rsum:.4f}")
    print(f"COMP1765 principal={prin} resid_sum={rsum:.6f} "
          f"dilution_sum={sum(x['dilution'] for x in rows):.6f} slip_sum={sum(x['slip_log'] for x in rows):.6f} "
          f"fee_sum={sum(x['fee_log'] for x in rows):.6f} "
          f"check_sum={sum(x['dilution']+x['slip_log']+x['fee_log'] for x in rows):.6f} "
          f"dilution_share={sum(x['dilution'] for x in rows)/rsum:.4f} "
          f"slip_share={sum(x['slip_log'] for x in rows)/rsum:.4f} "
          f"fee_share={sum(x['fee_log'] for x in rows)/rsum:.4f} "
          f"entry_px_distinct={sorted({round(x['entry_px'],2) for x in rows})} "
          f"lots_range={min(x['lots'] for x in rows)}-{max(x['lots'] for x in rows)} "
          f"cash_before_range={min(x['cash_before'] for x in rows):.2f}-{max(x['cash_before'] for x in rows):.2f} "
          f"buy_min_bind_n={sum(x['notional']*1.001*0.00025<5.0 for x in rows)}/8 "
          f"sell_min_bind_n={sum(x['sell_sn']*0.00025<5.0 for x in rows)}/8 "
          f"spearman_w_prev_vs_resid={stats.spearmanr([x['w_prev'] for x in rows],[x['resid'] for x in rows]).statistic:.4f} "
          f"spearman_leftover_frac_vs_resid={stats.spearmanr([x['leftover']/x['cash_before'] for x in rows],[x['resid'] for x in rows]).statistic:.4f}")
_a,_b=ROWS1765[10000],ROWS1765[100000]
for x,y in zip(_a,_b):
    assert x["seed"]==y["seed"]
    print(f"PRIN1765 seed={x['seed']} resid_1w={x['resid']:.6f} resid_10w={y['resid']:.6f} "
          f"resid_diff_10w_minus_1w={y['resid']-x['resid']:.6f} "
          f"dilution_diff={y['dilution']-x['dilution']:.6f} slip_diff={y['slip_log']-x['slip_log']:.6f} "
          f"fee_diff={y['fee_log']-x['fee_log']:.6f} "
          f"check_diff_sum={(y['dilution']-x['dilution'])+(y['slip_log']-x['slip_log'])+(y['fee_log']-x['fee_log']):.6f} "
          f"w_prev_1w={x['w_prev']:.4f} w_prev_10w={y['w_prev']:.4f} w_diff={y['w_prev']-x['w_prev']:.4f} "
          f"leftover_frac_1w={x['leftover']/x['cash_before']:.4f} leftover_frac_10w={y['leftover']/y['cash_before']:.4f} "
          f"cash_before_ratio_10w_over_1w={y['cash_before']/x['cash_before']:.4f} "
          f"lots_1w={x['lots']} lots_10w={y['lots']} lots_ratio={y['lots']/x['lots']:.4f} "
          f"rank_resid_1w={sorted(_a,key=lambda z:z['resid']).index(x)+1} "
          f"rank_resid_10w={sorted(_b,key=lambda z:z['resid']).index(y)+1}")
_d=[y["resid"]-x["resid"] for x,y in zip(_a,_b)]
print(f"PRINSUM1765 resid_sum_1w={sum(x['resid'] for x in _a):.6f} resid_sum_10w={sum(x['resid'] for x in _b):.6f} "
      f"resid_sum_diff={sum(_d):.6f} resid_diff_mean={float(np.mean(_d)):.6f} "
      f"resid_diff_min={min(_d):.6f} resid_diff_max={max(_d):.6f} "
      f"dilution_sum_diff={sum(y['dilution']-x['dilution'] for x,y in zip(_a,_b)):.6f} "
      f"slip_sum_diff={sum(y['slip_log']-x['slip_log'] for x,y in zip(_a,_b)):.6f} "
      f"fee_sum_diff={sum(y['fee_log']-x['fee_log'] for x,y in zip(_a,_b)):.6f} "
      f"dilution_share_of_diff={sum(y['dilution']-x['dilution'] for x,y in zip(_a,_b))/sum(_d):.4f} "
      f"slip_share_of_diff={sum(y['slip_log']-x['slip_log'] for x,y in zip(_a,_b))/sum(_d):.4f} "
      f"fee_share_of_diff={sum(y['fee_log']-x['fee_log'] for x,y in zip(_a,_b))/sum(_d):.4f} "
      f"w_prev_mean_1w={float(np.mean([x['w_prev'] for x in _a])):.4f} "
      f"w_prev_mean_10w={float(np.mean([x['w_prev'] for x in _b])):.4f} "
      f"spearman_resid_1w_vs_10w={stats.spearmanr([x['resid'] for x in _a],[x['resid'] for x in _b]).statistic:.4f} "
      f"resid_neg_both={sum(1 for x,y in zip(_a,_b) if x['resid']<0 and y['resid']<0)}/8 "
      f"note=same seed/stock/entry/exit/stock_r/gap both principals; only cash_before/lots/leftover/w and fees differ")
for prin in (10000,100000):
    rows=ROWS1765[prin]
    checks=[len(rows)==8,max(x["recon_err"] for x in rows)<1e-12,
            max(x["slog_recon_err"] for x in rows)<1e-12,
            all(x["resid"]<0 for x in rows),
            abs(sum(x["dilution"]+x["slip_log"]+x["fee_log"] for x in rows)
                -sum(x["resid"] for x in rows))<1e-12,
            len({x["entry_px"] for x in rows})==1]
    print(f"CHECKS1765 principal={prin} checks={sum(checks)}/{len(checks)} all_pass={all(checks)}")
print("NOTE1765 description only: 8 records are one stock (N2) one entry/exit repeated by "
      "8 seeds, not 8 independent observations; sequential split order dilution->slip->fee is an "
      "accounting convention (components sum exactly to resid, alternative order reallocates only "
      "second-order cross terms); buy-side slip/fee sunk at entry, in exit-day resid only via "
      "leftover/w_prev; real slip unverified (engine 0.1% assumption); three months/groups ex-post "
      "selected (selection on outcome); no threshold scan, no split-half, no passing verdict (292)")

print("NOTE1710 description only: three months and their 3 exit dates are ex-post selected "
      "(1705, selection on outcome); pooled 90 exits = 3 fixed exit dates x 30 seeds, ewlog takes "
      "only 3 distinct values in THREE, records are not independent; stock_log uses engine Rc "
      "(|r|>25% clipped, count printed); resid mixes leftover-cash dilution with exit slip/sell fee "
      "and is not split further here; EW no cost/incl ST-lowprice; real slip unverified; "
      "no threshold scan, no rule change, no split-half, no passing verdict (292)")
print("DONE")
