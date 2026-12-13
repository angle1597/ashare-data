"""1690: gate left-tail top10 months holding对照 -- 1686 most-negative 10
closed months, same-month strategy holding log excess (1680 caliber) /
EW / gate-open-day composition. Description only: no gate change, no
threshold scan, no month picking rule, no passing verdict (292: no
split-half, no pass claim). Engine/anchors verbatim from 1685 (which
reuses 1680 holding decomposition + 1660/1667 gate/mask/elig); top10
selection verbatim from 1686 (rank 61 closed months by closed-day EW
compound ascending, ex post selection on outcome). Holding day =
overnight hold into day (incl exit day) OR entry at day close (1680);
empty day = neither (strat daily ret identically 0, checked).
Daily log excess = log1p(strat daily) - log1p(EW daily mret_f).
Subsets per month / pooled top10 / rest61 / all: total, holding, empty,
gate-open, gate-closed, holding x gate cross. Data ends 2026-11-30."""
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
    ntr = att = blk = sub = nosub = decide = skip = skip_noprice = entries = 0
    hold_days = pend_days = 0
    def try_buy(i, t):
        nonlocal decide, skip, skip_noprice, hold, ent, exd
        nonlocal notional, leftover, buyfee, entries
        decide += 1
        if kind == "flat":
            hold = i; ent = t; exd = t+Hd; entries += 1; entry_dates.append(days[t]); day_entry[t-s0] = True; return True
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
        hold = i; ent = t; exd = t+Hd; entries += 1; entry_dates.append(days[t]); day_entry[t-s0] = True; return True
    for t in range(s0, e0+1):
        day_overnight[t-s0] = hold >= 0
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
        day_endhold[t-s0] = hold >= 0
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub,
                    decide=decide, skip=skip, skip_noprice=skip_noprice,
                    entries=entries, hold_days=hold_days, pend_days=pend_days,
                    entry_dates=entry_dates, exit_dates=exit_dates,
                    day_overnight=day_overnight, day_entry=day_entry,
                    day_endhold=day_endhold), fees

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

# ---------- 1690: 1686 top10 months, holding log / EW / gate-open composition ----------
print("DEF1690 top10=1686 ranking: 61 months with gate-closed days ranked by closed-day EW "
      "compound ascending (ex post, selection on outcome); gate_open day t=above[t-1], "
      "gate_closed=not above[t-1]; ew_daily=mret_f (main-board traded & ~bad mean Rc, "
      "no isST/price/hist excl, no cost); holding_day=overnight_hold_into_day(incl exit day) "
      "OR entry_at_day_close (1680); empty_day=neither; strat_daily=NAV_t/NAV_{t-1}-1 "
      "(first window day prev NAV=1.0; month first day prev=prior trading day NAV, so month "
      "strat log includes overnight return into month first day if holding); "
      "log_excess_daily=log1p(strat)-log1p(ew); subset log=sum over subset days per seed, "
      "reported mean/med/p10/p90 over 30 seeds; component medians need not add, means do; "
      "entry-day strat log is buy friction only (buy at close, no stock return that day), "
      "exit-day strat log includes that day stock return minus sell friction")
tt_all = list(range(s0, e0+1))
gate_open = np.array([bool(above_f[t-1]) for t in tt_all])
ew = mret_f[tt_all]; ew_log = np.log1p(ew)
assert len(tt_all) == len(dts) == 1431
cand_day = np.array([cands_f[s0+i] is not None for i in range(len(dts))])
cand_n = np.array([len(cands_f[s0+i]) if cands_f[s0+i] is not None else 0
                   for i in range(len(dts))])
months = sorted({x[:7] for x in dts})
midx = {mo: np.array([i for i, x in enumerate(dts) if x[:7] == mo]) for mo in months}
def ew_sub(idx, mask):
    x = ew[idx][mask]
    return (float(np.prod(1+x)-1) if len(x) else 0.0), float(np.log1p(x).sum()) if len(x) else 0.0
mrows = []
for mo in months:
    idx = midx[mo]; go = gate_open[idx]
    cc, cl = ew_sub(idx, ~go); oc, ol = ew_sub(idx, go); tc, tl = ew_sub(idx, np.ones(len(idx), bool))
    mrows.append(dict(mo=mo, idx=idx, nd=len(idx), closed_n=int((~go).sum()),
                      open_n=int(go.sum()), closed_comp=cc, closed_log=cl,
                      open_comp=oc, open_log=ol, total_comp=tc, total_log=tl,
                      cand_days=int(cand_day[idx].sum()), cand_stockdays=int(cand_n[idx].sum()),
                      cand_days_open=int((cand_day[idx] & go).sum())))
neg = [r for r in mrows if r["closed_n"] > 0 and r["closed_comp"] < 0]
top10 = sorted(neg, key=lambda r: r["closed_comp"])[:10]
top10_mos = [r["mo"] for r in top10]
expect = ["2024-01", "2022-04", "2026-10", "2024-06", "2026-06",
          "2022-09", "2022-01", "2021-01", "2026-05", "2022-12"]
cash10 = -sum(r["closed_log"] for r in top10)
a1690 = (top10_mos == expect and sum(r["closed_n"] for r in top10) == 150
         and int(gate_open.sum()) == 817 and abs(cash10 - 0.8505) < 0.00005
         and abs(float(np.prod(1+ew)) - 1.3631) < 0.00005 and len(neg) == 29)
print(f"ANCHOR1690 top10={','.join(top10_mos)} expect_match={top10_mos == expect} "
      f"closed_n_top10={sum(r['closed_n'] for r in top10)} must=150 "
      f"open_n_top10={sum(r['open_n'] for r in top10)} ndays_top10={sum(r['nd'] for r in top10)} "
      f"cash_log_top10={cash10:.4f} must=0.8505 gate_open_total={int(gate_open.sum())} must=817 "
      f"ew_terminal={float(np.prod(1+ew)):.4f} must=1.3631 closed_neg_months={len(neg)}/61 "
      f"match={a1690}")
if not a1690:
    print("STOP 1686 anchor mismatch; top10 holding NOT read"); raise SystemExit(1)

# per-seed daily arrays per principal
SEED = {}
for prin in (10000, 100000):
    cur, sts = strat_curves[prin]
    arrs = []
    for k in range(len(cur)):
        nav_prev = np.concatenate([[1.0], cur[k, :-1]])
        sd = cur[k]/nav_prev - 1
        hold = sts[k]["day_overnight"] | sts[k]["day_entry"]
        exit_d = np.zeros(len(dts), bool)
        pos = {d: i for i, d in enumerate(dts)}
        for d in sts[k]["exit_dates"]:
            if d in pos: exit_d[pos[d]] = True
        arrs.append(dict(sd=sd, slog=np.log1p(sd), xlog=np.log1p(sd)-ew_log,
                         hold=hold, ov=sts[k]["day_overnight"], en=sts[k]["day_entry"],
                         ex=exit_d, endhold=sts[k]["day_endhold"]))
    SEED[prin] = arrs

def summ(v):
    v = np.array(v, float)
    return (f"mean={v.mean():.4f} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} "
            f"p90={np.percentile(v,90):.4f} frac_pos={(v>0).mean():.4f}")
def cnt(v):
    v = np.array(v, float)
    return f"med={np.median(v):.0f} range={int(v.min())}-{int(v.max())} mean={v.mean():.2f}"

def analyse(tag, label, idx):
    idx = np.array(idx); go = gate_open[idx]
    tc, tl = ew_sub(idx, np.ones(len(idx), bool))
    cc, cl = ew_sub(idx, ~go); oc, ol = ew_sub(idx, go)
    print(f"EW1690 {tag} {label} ndays={len(idx)} closed_n={int((~go).sum())} open_n={int(go.sum())} "
          f"closed_comp={cc:.4f} closed_log={cl:.4f} open_comp={oc:.4f} open_log={ol:.4f} "
          f"total_comp={tc:.4f} total_log={tl:.4f} cand_days={int(cand_day[idx].sum())} "
          f"cand_days_open={int((cand_day[idx] & go).sum())} "
          f"cand_stockdays={int(cand_n[idx].sum())}")
    for prin in (10000, 100000):
        rows = []
        for a in SEED[prin]:
            hold = a["hold"][idx]; empty = ~hold
            sub = dict(total=np.ones(len(idx), bool), hold=hold, empty=empty,
                       open=go, closed=~go, hold_open=hold & go, hold_closed=hold & ~go,
                       empty_open=empty & go, empty_closed=empty & ~go)
            r = {f"n_{k}": int(v.sum()) for k, v in sub.items()}
            r.update(ov_n=int(a["ov"][idx].sum()), en_n=int(a["en"][idx].sum()),
                     en_open_n=int((a["en"][idx] & go).sum()),
                     en_closed_n=int((a["en"][idx] & ~go).sum()),
                     ex_n=int(a["ex"][idx].sum()),
                     ex_open_n=int((a["ex"][idx] & go).sum()),
                     ex_closed_n=int((a["ex"][idx] & ~go).sum()),
                     endhold_n=int(a["endhold"][idx].sum()))
            for k, v in sub.items():
                r[f"slog_{k}"] = float(a["slog"][idx][v].sum())
                r[f"xlog_{k}"] = float(a["xlog"][idx][v].sum())
                r[f"ewlog_{k}"] = float(ew_log[idx][v].sum())
            r["empty_strat_maxabs"] = float(np.abs(a["sd"][idx][empty]).max()) if empty.any() else 0.0
            r["ident_hold"] = r["xlog_hold"] + r["xlog_empty"] - r["xlog_total"]
            r["ident_gate"] = r["xlog_open"] + r["xlog_closed"] - r["xlog_total"]
            r["ident_cross"] = (r["xlog_hold_open"] + r["xlog_hold_closed"]
                                + r["xlog_empty_open"] + r["xlog_empty_closed"] - r["xlog_total"])
            rows.append(r)
        def A(key): return np.array([r[key] for r in rows], float)
        print(f"COUNT1690 {tag} {label} principal={prin} ndays={len(idx)} "
              f"hold_days {cnt(A('n_hold'))} empty_days {cnt(A('n_empty'))} "
              f"overnight {cnt(A('ov_n'))} entry {cnt(A('en_n'))} "
              f"entry_open {cnt(A('en_open_n'))} entry_closed {cnt(A('en_closed_n'))} "
              f"exit {cnt(A('ex_n'))} exit_open {cnt(A('ex_open_n'))} exit_closed {cnt(A('ex_closed_n'))} "
              f"hold_open {cnt(A('n_hold_open'))} hold_closed {cnt(A('n_hold_closed'))} "
              f"empty_open {cnt(A('n_empty_open'))} empty_closed {cnt(A('n_empty_closed'))} "
              f"endhold {cnt(A('endhold_n'))} hold_share_med={np.median(A('n_hold'))/len(idx):.4f}")
        for k in ("total", "hold", "empty", "open", "closed",
                  "hold_open", "hold_closed", "empty_open", "empty_closed"):
            print(f"LOG1690 {tag} {label} principal={prin} subset={k} "
                  f"slog {summ(A('slog_'+k))} ewlog {summ(A('ewlog_'+k))} xlog {summ(A('xlog_'+k))}")
        print(f"PERDAY1690 {tag} {label} principal={prin} ndays={len(idx)} "
              f"xlog_total_mean_per_day={A('xlog_total').mean()/len(idx):.6f} "
              f"xlog_hold_mean_per_holdday={np.mean([r['xlog_hold']/r['n_hold'] if r['n_hold'] else np.nan for r in rows]):.6f} "
              f"xlog_empty_mean_per_emptyday={np.mean([r['xlog_empty']/r['n_empty'] if r['n_empty'] else np.nan for r in rows]):.6f} "
              f"slog_total_mean_per_day={A('slog_total').mean()/len(idx):.6f} "
              f"ewlog_total_per_day={tl/len(idx):.6f} "
              f"xlog_empty_share_of_mean_total={A('xlog_empty').mean()/A('xlog_total').mean() if A('xlog_total').mean()!=0 else float('nan'):.4f} "
              f"xlog_hold_share_of_mean_total={A('xlog_hold').mean()/A('xlog_total').mean() if A('xlog_total').mean()!=0 else float('nan'):.4f} "
              f"xlog_closed_share_of_mean_total={A('xlog_closed').mean()/A('xlog_total').mean() if A('xlog_total').mean()!=0 else float('nan'):.4f} "
              f"xlog_open_share_of_mean_total={A('xlog_open').mean()/A('xlog_total').mean() if A('xlog_total').mean()!=0 else float('nan'):.4f} "
              f"empty_strat_maxabs={A('empty_strat_maxabs').max():.2e} "
              f"max_ident_err={max(np.abs(A('ident_hold')).max(), np.abs(A('ident_gate')).max(), np.abs(A('ident_cross')).max()):.2e}")

for i, r in enumerate(top10, 1):
    analyse(f"MONTH{i}", r["mo"], r["idx"])
top_idx = np.concatenate([r["idx"] for r in top10])
rest_idx = np.array([i for i, x in enumerate(dts) if x[:7] not in set(top10_mos)])
analyse("POOL", "top10_months", top_idx)
analyse("POOL", "rest61_months", rest_idx)
analyse("POOL", "all71_months", np.arange(len(dts)))
# gate-open days inside top10 only, and gate-closed days inside top10 only
analyse("GATEOPEN", "top10_open_days_only", top_idx[gate_open[top_idx]])
analyse("GATECLOSED", "top10_closed_days_only", top_idx[~gate_open[top_idx]])
print("NOTE1690 description only: top10 ex post by realized closed-day EW compound "
      "(selection on outcome, not predictive, no month rule); holding/empty is literal "
      "strategy state (1680), gate open/closed is signal state (1686) -- the two partitions "
      "differ and cross cells are shown; EW no cost / incl ST-lowprice asymmetry vs elig "
      "caliber; strat log includes real fees+lot+slip0.1% assumption (real slip unverified); "
      "2021-01 is hist>=120 warmup month; 2026 months are within Jan-Nov data; "
      "no gate change, no threshold scan, no passing verdict")
print("DONE")
