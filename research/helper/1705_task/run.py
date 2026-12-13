"""1705 (engine/anchors/top10/hold_closed verbatim from 1700; 1700 composition section replaced by 1705 three-month contrast): exit-day composition of 1695 hold_closed days -- the 7.43 exit days/seed (xlog mean -0.0866, 1w) by month and by trade. Description only: no gate change, no threshold scan, no alternative exit rule, no passing verdict (292). Engine/anchors/top10/hold_closed recs verbatim from 1695; exit_day = hold_closed rec with trade ex==t (age=10). Per-month per-seed sums, pooled single-day distribution, per-trade (240 pooled, 8/seed) with/without exit in hold_closed, per-slot (entry date across seeds), concentration. Anchors (1695 totals + exit subset) must match or script stops. Data ends 2026-11-30."""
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

# ---------- 1705: three exit months vs other exit months ----------
print("DEF1705 three_months=2022-01,2026-10,2022-04 selected ex post by 1700 exit-xlog share "
      "(selection on outcome); other_exit_months=top10 months with pooled exit days>0 excluding "
      "the three; gate_open=above_f[t-1]; ewlog=log1p(mret_f[t]) summed over calendar days in "
      "month split gate open/closed; hold=literal overnight|entry (1695), cash=not hold; "
      "cell slog/xlog per-seed sums mean over 30 seeds; exit subset as 1700; description only, "
      "no threshold scan, no rule change, no passing verdict (292, no split-half)")
from collections import Counter
THREE = ["2022-01", "2026-10", "2022-04"]

def exit_recs(prin, mos):
    return [[rc for rc in s["recs"] if rc["exit_day"] and rc["mo"] in mos]
            for s in REC[prin]]

# 1705 anchor: three-month share (1w) on top of ANCHOR1700 (7.43 / pooled 223 / xlog -0.0866)
a1705 = True
for prin, must_share in [(10000, 0.6870), (100000, None)]:
    tot = np.array([sum(rc["xlog"] for rc in e) for e in exit_recs(prin, top10_mos)])
    tri = np.array([sum(rc["xlog"] for rc in e) for e in exit_recs(prin, THREE)])
    pooled = sum(len(e) for e in exit_recs(prin, top10_mos))
    share = float(tri.mean()/tot.mean())
    ok = (abs(np.mean([len(e) for e in exit_recs(prin, top10_mos)])-7.43) < 0.005
          and pooled == 223
          and (must_share is None or abs(share-must_share) < 0.0001)
          and (prin != 10000 or abs(tot.mean()-(-0.0866)) < 0.00006))
    a1705 &= ok
    print(f"ANCHOR1705 principal={prin} exit_days_mean={np.mean([len(e) for e in exit_recs(prin, top10_mos)]):.2f} "
          f"must=7.43 pooled={pooled} must=223 xlog_mean={tot.mean():.4f} "
          f"three_xlog_mean={tri.mean():.4f} three_share={share:.4f} "
          f"must={must_share if must_share is not None else 'n/a'} match={ok}")
print(f"ANCHOR1705 match={a1705}")
if not a1705:
    print("STOP 1700 anchor mismatch; three-month composition NOT read"); raise SystemExit(1)

OTHER = [mo for mo in top10_mos if mo not in THREE
         and sum(1 for s in REC[10000] for rc in s["recs"]
                 if rc["exit_day"] and rc["mo"] == mo) > 0]
ZERO = [mo for mo in top10_mos if mo not in THREE and mo not in OTHER]
print(f"GROUPS1705 three={','.join(THREE)} other_exit={','.join(OTHER)} zero_exit_top10={','.join(ZERO)}")

def runs_of(mask):
    out, cur = [], 0
    for v in mask:
        if v: cur += 1
        elif cur: out.append(cur); cur = 0
    if cur: out.append(cur)
    return out

def ew_stats(vals):
    v = np.array(vals, float)
    if len(v) == 0: return "n=0"
    return (f"n={len(v)} sum={v.sum():.4f} comp={np.expm1(v.sum()):.4f} mean={v.mean():.4f} "
            f"med={np.median(v):.4f} min={v.min():.4f} max={v.max():.4f} frac_pos={(v>0).mean():.4f}")

# ---- calendar EW / gate composition per month (principal-independent) ----
month_info = {}
for mo in THREE + OTHER:
    idx = midx[mo]; go = gate_open[idx]; el = ew_log[idx]
    pat = "".join("O" if g else "C" for g in go)
    ex_dates = sorted({days[rc["t"]] for s in REC[10000] for rc in s["recs"]
                       if rc["exit_day"] and rc["mo"] == mo})
    ex_ew = {dt: float(ew_log[dts.index(dt)]) for dt in ex_dates}
    order = np.argsort(el)
    worst = [(dts[idx[j]], float(el[j]), "O" if go[j] else "C") for j in order[:3]]
    best = [(dts[idx[j]], float(el[j]), "O" if go[j] else "C") for j in order[-3:][::-1]]
    # rank of each exit date in month ewlog ascending (1=worst)
    ranks = {dt: int(1+sum(1 for v in el if v < ex_ew[dt])) for dt in ex_dates}
    month_info[mo] = dict(idx=idx, go=go, el=el)
    print(f"CAL1705 month={mo} group={'three' if mo in THREE else 'other'} ndays={len(idx)} "
          f"gate_open_n={int(go.sum())} gate_closed_n={int((~go).sum())} "
          f"closed_frac={(~go).mean():.4f} pattern_OC={pat} "
          f"closed_runs={runs_of(~go)} open_runs={runs_of(go)} "
          f"transitions={int(sum(1 for a,b in zip(go,go[1:]) if a!=b))} "
          f"first_closed={dts[idx[np.where(~go)[0][0]]] if (~go).any() else 'none'} "
          f"last_closed={dts[idx[np.where(~go)[0][-1]]] if (~go).any() else 'none'} "
          f"exit_dates={ex_dates} exit_ewlog={ {k: round(v,4) for k,v in ex_ew.items()} } "
          f"exit_ewlog_rank_asc={ranks}")
    print(f"EW1705 month={mo} total {ew_stats(el)} | gate_open {ew_stats(el[go])} | "
          f"gate_closed {ew_stats(el[~go])} | worst3={[(a,round(b,4),c) for a,b,c in worst]} "
          f"best3={[(a,round(b,4),c) for a,b,c in best]}")

for label, mos in [("THREE", THREE), ("OTHER_EXIT", OTHER), ("ALL_EXIT7", THREE+OTHER)]:
    idx = np.concatenate([midx[mo] for mo in mos]); go = gate_open[idx]; el = ew_log[idx]
    print(f"CAL1705 group={label} months={','.join(mos)} ndays={len(idx)} gate_open_n={int(go.sum())} "
          f"gate_closed_n={int((~go).sum())} closed_frac={(~go).mean():.4f}")
    print(f"EW1705 group={label} total {ew_stats(el)} | gate_open {ew_stats(el[go])} | "
          f"gate_closed {ew_stats(el[~go])}")

# ---- gate x hold/cash cells + exit split, per principal ----
checks = []
for prin in (10000, 100000):
    cur, sts = strat_curves[prin]
    slog_all, xlog_all, hold_all = [], [], []
    for k in range(len(cur)):
        nav_prev = np.concatenate([[1.0], cur[k, :-1]])
        sl = np.log1p(cur[k]/nav_prev - 1)
        slog_all.append(sl); xlog_all.append(sl - ew_log)
        hold_all.append(sts[k]["day_overnight"] | sts[k]["day_entry"])
    tot_x = np.array([sum(rc["xlog"] for rc in e) for e in exit_recs(prin, top10_mos)])
    tot_s = np.array([sum(rc["slog"] for rc in e) for e in exit_recs(prin, top10_mos)])
    pooled_tot = sum(len(e) for e in exit_recs(prin, top10_mos))
    for label, mos in [(mo, [mo]) for mo in THREE+OTHER] + \
                      [("THREE", THREE), ("OTHER_EXIT", OTHER), ("ALL_EXIT7", THREE+OTHER)]:
        idx = np.concatenate([midx[mo] for mo in mos]); go = gate_open[idx]
        cells = {}
        for cname, cmask in [("open_hold", go), ("open_cash", go),
                             ("closed_hold", ~go), ("closed_cash", ~go)]:
            want_hold = cname.endswith("hold")
            ns, ss, xs = [], [], []
            for k in range(30):
                m = cmask & (hold_all[k][idx] if want_hold else ~hold_all[k][idx])
                ns.append(int(m.sum())); ss.append(float(slog_all[k][idx][m].sum()))
                xs.append(float(xlog_all[k][idx][m].sum()))
            cells[cname] = (ns, ss, xs)
            print(f"CELL1705 principal={prin} group={label} cell={cname} "
                  f"days_per_seed {cnt(ns)} slog_mean={np.mean(ss):.4f} slog_med={np.median(ss):.4f} "
                  f"xlog_mean={np.mean(xs):.4f} xlog_med={np.median(xs):.4f}")
        cell_n_err = max(abs(sum(cells[c][0][k] for c in cells) - len(idx)) for k in range(30))
        # exit split
        exs = exit_recs(prin, mos); pool = [rc for e in exs for rc in e]
        print(f"EXIT1705 principal={prin} group={label} exit_days_per_seed {cnt([len(e) for e in exs])} "
              f"pooled_n={len(pool)} share_of_exit_days={len(pool)/pooled_tot:.4f} "
              f"per_seed_slog {summ([sum(rc['slog'] for rc in e) for e in exs])} "
              f"per_seed_xlog {summ([sum(rc['xlog'] for rc in e) for e in exs])} "
              f"per_seed_ewlog {summ([sum(rc['ewlog'] for rc in e) for e in exs])} "
              f"xlog_share={np.mean([sum(rc['xlog'] for rc in e) for e in exs])/tot_x.mean():.4f} "
              f"slog_share={np.mean([sum(rc['slog'] for rc in e) for e in exs])/tot_s.mean():.4f} "
              f"pooled_single_xlog {summ2([rc['xlog'] for rc in pool])} "
              f"pooled_single_slog_mean={np.mean([rc['slog'] for rc in pool]):.4f} "
              f"pooled_single_slog_med={np.median([rc['slog'] for rc in pool]):.4f} "
              f"pooled_single_ewlog_mean={np.mean([rc['ewlog'] for rc in pool]):.4f} "
              f"entry_before_pooled={sum(1 for rc in pool if rc['entry_before'])} "
              f"entry_inside_pooled={sum(1 for rc in pool if rc['entry_inside'])} "
              f"closed_run_hist={dict(sorted(Counter(rc['closed_run'] for rc in pool).items()))} "
              f"first_age_hist={dict(sorted(Counter(rc['first_age'] for rc in pool).items()))}")
        # hold_closed (non-exit carry) within group for context
        hc = [[rc for rc in s["recs"] if rc["mo"] in mos] for s in REC[prin]]
        print(f"HC1705 principal={prin} group={label} hold_closed_days_per_seed {cnt([len(e) for e in hc])} "
              f"per_seed_xlog_mean={np.mean([sum(rc['xlog'] for rc in e) for e in hc]):.4f} "
              f"per_seed_slog_mean={np.mean([sum(rc['slog'] for rc in e) for e in hc]):.4f} "
              f"carry_non_exit_xlog_mean={np.mean([sum(rc['xlog'] for rc in e if not rc['exit_day']) for e in hc]):.4f} "
              f"carry_non_exit_slog_mean={np.mean([sum(rc['slog'] for rc in e if not rc['exit_day']) for e in hc]):.4f}")
        checks.append(cell_n_err)
    # contrast three vs other (per-seed and per-exit-day)
    for f in ("xlog", "slog", "ewlog"):
        a = np.array([sum(rc[f] for rc in e) for e in exit_recs(prin, THREE)])
        b = np.array([sum(rc[f] for rc in e) for e in exit_recs(prin, OTHER)])
        pa = [rc[f] for e in exit_recs(prin, THREE) for rc in e]
        pb = [rc[f] for e in exit_recs(prin, OTHER) for rc in e]
        print(f"CONTRAST1705 principal={prin} field={f} three_per_seed_mean={a.mean():.4f} "
              f"other_per_seed_mean={b.mean():.4f} diff_per_seed={a.mean()-b.mean():.4f} "
              f"three_pooled_per_day_mean={np.mean(pa):.4f} three_pooled_per_day_med={np.median(pa):.4f} "
              f"three_frac_pos={np.mean([v>0 for v in pa]):.4f} "
              f"other_pooled_per_day_mean={np.mean(pb):.4f} other_pooled_per_day_med={np.median(pb):.4f} "
              f"other_frac_pos={np.mean([v>0 for v in pb]):.4f} "
              f"diff_per_day_mean={np.mean(pa)-np.mean(pb):.4f}")

# identity checks
ew_err = 0.0
for mo in THREE+OTHER:
    idx = midx[mo]; go = gate_open[idx]
    ew_err = max(ew_err, abs(float(ew_log[idx][go].sum()+ew_log[idx][~go].sum()-ew_log[idx].sum())))
share_sum = 0.0
for prin in (10000,):
    tot = np.mean([sum(rc["xlog"] for rc in e) for e in exit_recs(prin, top10_mos)])
    share_sum = float((np.mean([sum(rc["xlog"] for rc in e) for e in exit_recs(prin, THREE)])
                       + np.mean([sum(rc["xlog"] for rc in e) for e in exit_recs(prin, OTHER)]))/tot)
print(f"CHECK1705 ew_open_plus_closed_max_err={ew_err:.2e} cell_days_max_err={max(checks)} "
      f"three_plus_other_xlog_share={share_sum:.4f} match={ew_err < 1e-12 and max(checks) == 0 and abs(share_sum-1) < 1e-9}")
print("NOTE1705 description only: three months selected ex post on realized exit-xlog share "
      "(selection on outcome, on top of ex-post top10 months); ewlog/gate composition and exit "
      "xlog/slog split are accounting description, not prediction and not evidence about exit "
      "timing or gate design; pooled exit days are few fixed dates x seeds, not independent; "
      "EW no cost/incl ST-lowprice; real slip unverified; no threshold scan, no rule change, "
      "no split-half, no passing verdict (292)")
print("DONE")
