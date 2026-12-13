"""1700: exit-day composition of 1695 hold_closed days -- the 7.43 exit days/seed (xlog mean -0.0866, 1w) by month and by trade. Description only: no gate change, no threshold scan, no alternative exit rule, no passing verdict (292). Engine/anchors/top10/hold_closed recs verbatim from 1695; exit_day = hold_closed rec with trade ex==t (age=10). Per-month per-seed sums, pooled single-day distribution, per-trade (240 pooled, 8/seed) with/without exit in hold_closed, per-slot (entry date across seeds), concentration. Anchors (1695 totals + exit subset) must match or script stops. Data ends 2026-11-30."""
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
        trades.append(dict(sym=int(i), ent=int(t), ex=-1, via_pend=bool(via_pend))); cur_trade = len(trades)-1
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

BUCKETS = [("<-0.05", lambda v: v < -0.05), ("-0.05..-0.02", lambda v: -0.05 <= v < -0.02),
           ("-0.02..0", lambda v: -0.02 <= v < 0), ("0..0.02", lambda v: 0 <= v < 0.02),
           (">=0.02", lambda v: v >= 0.02)]

for prin in (10000, 100000):
    seeds = REC[prin]
    ex_seeds = [[rc for rc in s["recs"] if rc["exit_day"]] for s in seeds]
    ex_pool = [rc for e in ex_seeds for rc in e]
    tot_x = np.array([sum(rc["xlog"] for rc in e) for e in ex_seeds])
    print(f"EXIT1700 principal={prin} per_seed_n {cnt([len(e) for e in ex_seeds])} "
          f"n_hist={dict(sorted(Counter(len(e) for e in ex_seeds).items()))} pooled_n={len(ex_pool)}")
    for f in ("slog", "xlog", "ewlog"):
        print(f"EXIT1700 principal={prin} per_seed_sum_{f} {summ([sum(rc[f] for rc in e) for e in ex_seeds])}")
        print(f"EXIT1700 principal={prin} pooled_single_day_{f} {summ2([rc[f] for rc in ex_pool])}")
        vals = [rc[f] for rc in ex_pool]
        print(f"EXIT1700 principal={prin} pooled_single_day_{f}_buckets "
              + " ".join(f"{name}={sum(1 for v in vals if fn(v))}({np.mean([fn(v) for v in vals]):.4f})"
                         for name, fn in BUCKETS))
    # concentration pooled + per seed worst/best
    xs = np.sort(np.array([rc["xlog"] for rc in ex_pool]))
    for q in (0.10, 0.25, 0.50):
        k = max(1, int(round(q*len(xs))))
        print(f"EXIT1700 principal={prin} pooled_xlog_worst{int(q*100)}pct k={k} sum={xs[:k].sum():.4f} "
              f"share_of_pooled_sum={xs[:k].sum()/xs.sum():.4f} cutoff={xs[k-1]:.4f}")
    print(f"EXIT1700 principal={prin} pooled_xlog_best10pct k={max(1,int(round(0.1*len(xs))))} "
          f"sum={xs[-max(1,int(round(0.1*len(xs)))):].sum():.4f} "
          f"share_of_pooled_sum={xs[-max(1,int(round(0.1*len(xs)))):].sum()/xs.sum():.4f}")
    print(f"EXIT1700 principal={prin} per_seed_worst_single_xlog {summ2([min(rc['xlog'] for rc in e) for e in ex_seeds])}")
    print(f"EXIT1700 principal={prin} per_seed_best_single_xlog {summ2([max(rc['xlog'] for rc in e) for e in ex_seeds])}")
    print(f"EXIT1700 principal={prin} per_seed_worst_share_of_seed_exit_xlog_sum "
          f"{summ2([min(rc['xlog'] for rc in e)/sum(rc['xlog'] for rc in e) for e in ex_seeds if sum(rc['xlog'] for rc in e) != 0])}")
    print(f"EXIT1700 principal={prin} exit_dates_pooled={dict(sorted(Counter(days[rc['t']] for rc in ex_pool).items()))}")
    print(f"EXIT1700 principal={prin} entry_before_pooled={sum(1 for rc in ex_pool if rc['entry_before'])} "
          f"entry_inside_pooled={sum(1 for rc in ex_pool if rc['entry_inside'])} "
          f"via_pend_pooled={sum(1 for rc in ex_pool if rc['via_pend'])} "
          f"segment_first_day_pooled={sum(1 for rc in ex_pool if rc['seg_pos']==0)} "
          f"closed_run_hist={dict(sorted(Counter(rc['closed_run'] for rc in ex_pool).items()))} "
          f"first_age_hist={dict(sorted(Counter(rc['first_age'] for rc in ex_pool).items()))} "
          f"seg_pos_hist={dict(sorted(Counter(rc['seg_pos'] for rc in ex_pool).items()))}")

    # ---- per month ----
    maxerr = 0.0
    for r in top10:
        mo = r["mo"]
        ns = [sum(1 for rc in e if rc["mo"] == mo) for e in ex_seeds]
        ss = [sum(rc["slog"] for rc in e if rc["mo"] == mo) for e in ex_seeds]
        xsv = [sum(rc["xlog"] for rc in e if rc["mo"] == mo) for e in ex_seeds]
        es = [sum(rc["ewlog"] for rc in e if rc["mo"] == mo) for e in ex_seeds]
        pool = [rc for rc in ex_pool if rc["mo"] == mo]
        print(f"MONTH1700 principal={prin} month={mo} exit_days_per_seed {cnt(ns)} pooled_n={len(pool)} "
              f"share_of_exit_days={len(pool)/len(ex_pool):.4f} "
              f"per_seed_slog {summ(ss)} per_seed_xlog {summ(xsv)} per_seed_ewlog {summ(es)} "
              f"xlog_share_of_mean_total={np.mean(xsv)/tot_x.mean() if tot_x.mean()!=0 else float('nan'):.4f} "
              f"pooled_single_xlog {summ2([rc['xlog'] for rc in pool])} "
              f"pooled_single_slog_mean={np.mean([rc['slog'] for rc in pool]) if pool else float('nan'):.4f} "
              f"exit_dates={dict(sorted(Counter(days[rc['t']] for rc in pool).items()))} "
              f"entry_before_pooled={sum(1 for rc in pool if rc['entry_before'])}")
    recon = np.zeros(len(seeds))
    for r in top10:
        recon += np.array([sum(rc["xlog"] for rc in e if rc["mo"] == r["mo"]) for e in ex_seeds])
    maxerr = max(maxerr, float(np.abs(recon-tot_x).max()))
    print(f"MONTH1700 principal={prin} max_ident_err_vs_exit_total={maxerr:.2e}")

    # ---- per trade pooled ----
    trades = []  # one per (seed, ent)
    for k, s in enumerate(seeds):
        by_ent = {}
        for rc in s["recs"]: by_ent.setdefault(rc["ent"], []).append(rc)
        for ent, v in by_ent.items():
            exrc = [rc for rc in v if rc["exit_day"]]
            trades.append(dict(seed=k, ent=ent, ex=v[0]["ex"], mos=sorted({rc["mo"] for rc in v}),
                               hc_n=len(v), hc_xlog=sum(rc["xlog"] for rc in v),
                               hc_slog=sum(rc["slog"] for rc in v),
                               carry_xlog=sum(rc["xlog"] for rc in v if not rc["exit_day"]),
                               carry_slog=sum(rc["slog"] for rc in v if not rc["exit_day"]),
                               exit_rc=exrc[0] if exrc else None,
                               entry_before=v[0]["entry_before"], via_pend=v[0]["via_pend"]))
    with_ex = [tr for tr in trades if tr["exit_rc"] is not None]
    without = [tr for tr in trades if tr["exit_rc"] is None]
    print(f"TRADE1700 principal={prin} pooled_trades={len(trades)} with_exit_in_hold_closed={len(with_ex)} "
          f"({len(with_ex)/len(trades):.4f}) without={len(without)} ({len(without)/len(trades):.4f})")
    # why without: exit date month / gate
    reasons = Counter()
    for tr in without:
        ex = tr["ex"]; exmo = days[ex][:7] if 0 <= ex < len(days) else "none"
        gate = bool(above_f[ex-1]) if ex > 0 else None
        reasons[(tuple(tr["mos"]), days[tr["ent"]], days[ex] if ex >= 0 else "none",
                 exmo in top10_mos, gate)] += 1
    for key, c in sorted(reasons.items(), key=lambda kv: str(kv[0])):
        print(f"TRADE1700 principal={prin} without_exit hc_months={key[0]} entry={key[1]} exit={key[2]} "
              f"exit_month_in_top10={key[3]} gate_open_on_exit={key[4]} n={c}")
    print(f"TRADE1700 principal={prin} with_exit_carry_hc_xlog {summ2([tr['carry_xlog'] for tr in with_ex])}")
    print(f"TRADE1700 principal={prin} with_exit_total_hc_xlog {summ2([tr['hc_xlog'] for tr in with_ex])}")
    print(f"TRADE1700 principal={prin} without_exit_total_hc_xlog {summ2([tr['hc_xlog'] for tr in without])}")
    print(f"TRADE1700 principal={prin} with_exit_exit_minus_carry_xlog "
          f"{summ2([tr['exit_rc']['xlog']-tr['carry_xlog'] for tr in with_ex])} "
          f"frac_exit_xlog_lt_carry={np.mean([tr['exit_rc']['xlog'] < tr['carry_xlog'] for tr in with_ex]):.4f} "
          f"corr_exit_carry_xlog={np.corrcoef([tr['exit_rc']['xlog'] for tr in with_ex], [tr['carry_xlog'] for tr in with_ex])[0,1]:.4f}")
    print(f"TRADE1700 principal={prin} hc_days_hist_with_exit={dict(sorted(Counter(tr['hc_n'] for tr in with_ex).items()))} "
          f"hc_days_hist_without={dict(sorted(Counter(tr['hc_n'] for tr in without).items()))}")
    for name, fn in [("hc3-5", lambda n: n <= 5), ("hc6-7", lambda n: 6 <= n <= 7), ("hc8-10", lambda n: n >= 8)]:
        sub = [tr for tr in with_ex if fn(tr["hc_n"])]
        print(f"TRADE1700 principal={prin} group={name} n={len(sub)} "
              f"exit_xlog {summ2([tr['exit_rc']['xlog'] for tr in sub])} "
              f"carry_xlog_mean={np.mean([tr['carry_xlog'] for tr in sub]) if sub else float('nan'):.4f}")
    for name, fn in [("entry_before_month", lambda tr: tr["entry_before"]),
                     ("entry_inside_month", lambda tr: not tr["entry_before"])]:
        sub = [tr for tr in with_ex if fn(tr)]
        print(f"TRADE1700 principal={prin} group={name} n={len(sub)} "
              f"exit_xlog {summ2([tr['exit_rc']['xlog'] for tr in sub])} "
              f"exit_slog_mean={np.mean([tr['exit_rc']['slog'] for tr in sub]) if sub else float('nan'):.4f} "
              f"carry_xlog_mean={np.mean([tr['carry_xlog'] for tr in sub]) if sub else float('nan'):.4f}")

    # ---- per slot (entry date across seeds) ----
    slots = {}
    for tr in trades: slots.setdefault(tr["ent"], []).append(tr)
    print(f"SLOT1700 principal={prin} n_slots_by_entry_date={len(slots)} "
          f"slot_sizes={dict(sorted(Counter(len(v) for v in slots.values()).items()))}")
    slot_recon = 0.0
    for ent in sorted(slots):
        v = slots[ent]; we = [tr for tr in v if tr["exit_rc"] is not None]
        slot_recon += sum(tr["exit_rc"]["xlog"] for tr in we)
        print(f"SLOT1700 principal={prin} entry={days[ent]} entry_month={days[ent][:7]} n_trades={len(v)} "
              f"hc_months={sorted({m for tr in v for m in tr['mos']})} "
              f"exit_dates={dict(sorted(Counter(days[tr['ex']] for tr in v).items()))} "
              f"with_exit={len(we)} hc_n_mean={np.mean([tr['hc_n'] for tr in v]):.2f} "
              f"exit_xlog {summ2([tr['exit_rc']['xlog'] for tr in we])} "
              f"exit_slog_mean={np.mean([tr['exit_rc']['slog'] for tr in we]) if we else float('nan'):.4f} "
              f"exit_ewlog_mean={np.mean([tr['exit_rc']['ewlog'] for tr in we]) if we else float('nan'):.4f} "
              f"carry_hc_xlog_mean={np.mean([tr['carry_xlog'] for tr in we]) if we else float('nan'):.4f} "
              f"total_hc_xlog_mean={np.mean([tr['hc_xlog'] for tr in v]):.4f} "
              f"share_of_pooled_exit_xlog_sum={sum(tr['exit_rc']['xlog'] for tr in we)/tot_x.sum():.4f}")
    print(f"SLOT1700 principal={prin} slot_exit_xlog_sum={slot_recon:.4f} pooled_exit_xlog_sum={tot_x.sum():.4f} "
          f"ident_err={abs(slot_recon-tot_x.sum()):.2e}")

    # ---- exit-day groupings (per-seed sums) ----
    for label, keyfn, order in [
        ("closed_run_bucket", lambda rc: "cr1" if rc["closed_run"] == 1 else "cr2-3" if rc["closed_run"] <= 3
         else "cr4-7" if rc["closed_run"] <= 7 else "cr>7", ["cr1", "cr2-3", "cr4-7", "cr>7"]),
        ("segment_position", lambda rc: "seg_first" if rc["seg_pos"] == 0 else "seg_rest",
         ["seg_first", "seg_rest"]),
        ("first_age_bucket", lambda rc: "fa1-2" if rc["first_age"] <= 2 else "fa3-5" if rc["first_age"] <= 5
         else "fa6-10", ["fa1-2", "fa3-5", "fa6-10"]),
        ("entry_timing", lambda rc: "before" if rc["entry_before"] else "inside", ["before", "inside"])]:
        for g in order:
            ns = [sum(1 for rc in e if keyfn(rc) == g) for e in ex_seeds]
            xsv = [sum(rc["xlog"] for rc in e if keyfn(rc) == g) for e in ex_seeds]
            pool = [rc for rc in ex_pool if keyfn(rc) == g]
            print(f"GROUP1700 principal={prin} partition={label} group={g} days_per_seed {cnt(ns)} "
                  f"pooled_n={len(pool)} per_seed_xlog {summ(xsv)} "
                  f"xlog_share_of_mean_total={np.mean(xsv)/tot_x.mean() if tot_x.mean()!=0 else float('nan'):.4f} "
                  f"pooled_single_xlog_mean={np.mean([rc['xlog'] for rc in pool]) if pool else float('nan'):.4f} "
                  f"pooled_single_xlog_med={np.median([rc['xlog'] for rc in pool]) if pool else float('nan'):.4f} "
                  f"frac_pos_pooled={np.mean([rc['xlog']>0 for rc in pool]) if pool else float('nan'):.4f}")
print("NOTE1700 description only: exit days are the age=10 scheduled-exit subset of 1695 "
      "hold_closed days inside ex-post top10 months (selection on outcome); exit-day log is "
      "whole-portfolio daily log incl sell friction, accounting landing point, not evidence "
      "exit timing is wrong and no alternative exit rule tested; EW no cost/incl ST-lowprice; "
      "real slip unverified; no gate change, no threshold scan, no passing verdict")
print("DONE")
