"""1680: 62 slip0.1% single-slot yearly empty-vs-holding excess decomposition
2021-2026 (description only). Engine/anchors verbatim from 1676 (pulled via
PAT get-file research/helper/1676_task/run.py, identical to local copy);
only change: 1676 2026-only DECOMP section generalised to each calendar
year 2021..2026 (2026 to 2026-11-30). Holding day = overnight hold into
the day (incl. exit day) OR entry at that day close; empty day = neither
(strategy daily return identically 0). Year base NAV = prev year last
trading day NAV; 2021 base = 1.0 before 2021-01-04 (seg_medians caliber).
Primary log decomposition + secondary arithmetic daily-pp; identity
empty+holding=total checked per seed per year, plus sum-over-years vs
full-period identity per seed. 2026 row cross-checked vs 1676 DECOMP
rounded values. No threshold scan, no passing verdict.
Anchors FIRST: full flat 0.25/0.5/1% 2.9899/2.3442/1.4380; full slip01
10k/100k 2.4260/2.7549 (1655/1660/1676). Data ends 2026-11-30.
Fees 1601/1650. Panel cache_full5_v2+bs_aligned_v2.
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

# ---------- 1680: yearly 2021-2026 excess empty-vs-holding decomposition ----------
print("YEAR_DEF holding_day=overnight_hold_into_day(incl_exit_day) OR entry_at_day_close; "
      "empty_day=neither (strat daily ret identically 0, checked per year); "
      "strat_daily=NAV_t/NAV_{t-1}-1 (year first day prev=prev year last td; 2021 prev NAV=1.0 before 2021-01-04); "
      "eqw_daily=mret_f same day (1676 eqw caliber); "
      "log_excess_daily=log1p(strat)-log1p(eqw), year sum=log((1+strat_year_ret)/(1+eqw_year_ret)); "
      "arith_excess_daily=strat-eqw, year sum=daily-pp sum (NOT compounded year excess); "
      "identity empty+holding=total per seed per year, max abs err printed; "
      "component medians need not add to total median, means do; "
      "share=mean component/mean log total, NOT interpretable when mean log total<=0 or near 0 (flagged)")
years = list(range(2021, 2027))
# 1676 DECOMP rounded reference for 2026 cross-check: (mean_empty, mean_hold, mean_total) log
ref1676 = {10000: (0.1741, -0.0395, 0.1346), 100000: (0.1741, -0.0359, 0.1382)}
for prin in (10000, 100000):
    cur, sts = strat_curves[prin]
    seed_year_log_total = np.zeros(len(cur)); seed_year_ar_total = np.zeros(len(cur))
    seed_year_log_empty = np.zeros(len(cur)); seed_year_log_hold = np.zeros(len(cur))
    for y in years:
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        eqw_d = mret_f[[s0+i for i in idx]]
        eqw_year = float(np.prod(1+eqw_d)-1)
        rows = []
        for k in range(len(cur)):
            base = cur[k, idx[0]-1] if idx[0] > 0 else 1.0
            nav_prev = np.concatenate([[base], cur[k, idx[:-1]]])
            sd = cur[k, idx]/nav_prev - 1
            ov = sts[k]["day_overnight"][idx]; en = sts[k]["day_entry"][idx]
            hold_d = ov | en; empty_d = ~hold_d
            la = np.log1p(sd) - np.log1p(eqw_d); ar = sd - eqw_d
            yret = cur[k, idx[-1]]/base - 1
            rows.append(dict(
                hold_n=int(hold_d.sum()), empty_n=int(empty_d.sum()), ov_n=int(ov.sum()),
                en_n=int(en.sum()), en_only_n=int((en & ~ov).sum()), both_n=int((en & ov).sum()),
                empty_gate_closed_n=int((empty_d & ~above_f[[s0+i-1 for i in idx]]).sum()),
                exits_n=sum(1 for d in sts[k]["exit_dates"] if int(d[:4]) == y),
                log_empty=float(la[empty_d].sum()), log_hold=float(la[hold_d].sum()), log_total=float(la.sum()),
                ar_empty=float(ar[empty_d].sum()), ar_hold=float(ar[hold_d].sum()), ar_total=float(ar.sum()),
                eqw_empty_comp=float(np.prod(1+eqw_d[empty_d])-1), eqw_hold_comp=float(np.prod(1+eqw_d[hold_d])-1),
                strat_hold_comp=float(np.prod(1+sd[hold_d])-1), yret=float(yret),
                empty_strat_maxabs=float(np.abs(sd[empty_d]).max()) if empty_d.any() else 0.0,
                log_vs_comp_err=float(la.sum() - np.log((1+yret)/(1+eqw_year))),
                eqw_partition_err=float((1+np.prod(1+eqw_d[empty_d])-1)*(1+np.prod(1+eqw_d[hold_d])-1) - (1+eqw_year))))
        def A(key): return np.array([r[key] for r in rows], float)
        seed_year_log_total += A("log_total"); seed_year_ar_total += A("ar_total")
        seed_year_log_empty += A("log_empty"); seed_year_log_hold += A("log_hold")
        print(f"DECOMP_YEAR_COUNT principal={prin} year={y} ndays={len(idx)} span={dts[idx[0]]}..{dts[idx[-1]]} "
              f"hold_days_med={np.median(A('hold_n')):.0f} hold_range={int(A('hold_n').min())}-{int(A('hold_n').max())} "
              f"empty_days_med={np.median(A('empty_n')):.0f} empty_range={int(A('empty_n').min())}-{int(A('empty_n').max())} "
              f"overnight_med={np.median(A('ov_n')):.0f} entry_med={np.median(A('en_n')):.0f} "
              f"entry_only_med={np.median(A('en_only_n')):.0f} exit_and_reentry_same_day_med={np.median(A('both_n')):.0f} "
              f"exits_med={np.median(A('exits_n')):.0f} "
              f"empty_gate_closed_prevday_med={np.median(A('empty_gate_closed_n')):.0f}")
        for tag, pre in [("LOG", "log"), ("ARITH", "ar")]:
            e, h, tt = A(pre+"_empty"), A(pre+"_hold"), A(pre+"_total")
            print(f"DECOMP_YEAR_{tag} principal={prin} year={y} mean_empty={e.mean():.4f} mean_hold={h.mean():.4f} mean_total={tt.mean():.4f} "
                  f"mean_identity_err={e.mean()+h.mean()-tt.mean():.2e} med_empty={np.median(e):.4f} "
                  f"empty_p10={np.percentile(e,10):.4f} empty_p90={np.percentile(e,90):.4f} med_hold={np.median(h):.4f} "
                  f"hold_p10={np.percentile(h,10):.4f} hold_p90={np.percentile(h,90):.4f} med_total={np.median(tt):.4f} "
                  f"total_p10={np.percentile(tt,10):.4f} total_p90={np.percentile(tt,90):.4f} "
                  f"max_abs_identity_err_seed={np.abs(e+h-tt).max():.2e} "
                  f"frac_seed_empty_pos={(e>0).mean():.4f} frac_seed_hold_pos={(h>0).mean():.4f} frac_seed_total_pos={(tt>0).mean():.4f}")
        le, lh, lt = A("log_empty"), A("log_hold"), A("log_total")
        print(f"DECOMP_YEAR_SHARE principal={prin} year={y} mean_empty_share_of_mean_log_total={le.mean()/lt.mean():.4f} "
              f"mean_hold_share_of_mean_log_total={lh.mean()/lt.mean():.4f} "
              f"share_interpretable={bool(lt.mean() > 0.02)} note_seed_level_share_not_reported")
        print(f"DECOMP_YEAR_COMP principal={prin} year={y} eqw_empty_comp_med={np.median(A('eqw_empty_comp')):.4f} "
              f"eqw_hold_comp_med={np.median(A('eqw_hold_comp')):.4f} strat_hold_comp_med={np.median(A('strat_hold_comp')):.4f} "
              f"strat_year_ret_med={np.median(A('yret')):.4f} eqw_year_ret={eqw_year:.4f} "
              f"empty_strat_daily_maxabs_allseeds={A('empty_strat_maxabs').max():.2e} "
              f"max_abs_log_vs_compounded_err={np.abs(A('log_vs_comp_err')).max():.2e} "
              f"max_abs_eqw_partition_err={np.abs(A('eqw_partition_err')).max():.2e}")
        if y == 2026:
            ref = ref1676[prin]
            got = (round(float(le.mean()), 4), round(float(lh.mean()), 4), round(float(lt.mean()), 4))
            print(f"DECOMP2026_VS1676 principal={prin} got_mean_empty_hold_total={got} ref1676={ref} match={got == ref}")
    # sum-over-years vs full-period identity, per seed
    eqw_full_d = mret_f[s0:e0+1]
    full_err_log = []; full_err_ar = []; full_tot_log = []
    for k in range(len(cur)):
        nav_prev = np.concatenate([[1.0], cur[k, :-1]])
        sd = cur[k]/nav_prev - 1
        la = np.log1p(sd) - np.log1p(eqw_full_d); ar = sd - eqw_full_d
        full_err_log.append(seed_year_log_total[k] - la.sum())
        full_err_ar.append(seed_year_ar_total[k] - ar.sum())
        full_tot_log.append(la.sum())
    print(f"DECOMP_SUMYEARS principal={prin} mean_log_empty_sum={seed_year_log_empty.mean():.4f} "
          f"mean_log_hold_sum={seed_year_log_hold.mean():.4f} mean_log_total_sum={seed_year_log_total.mean():.4f} "
          f"mean_log_total_fullperiod={np.mean(full_tot_log):.4f} "
          f"max_abs_sumyears_vs_full_log_err_seed={np.abs(full_err_log).max():.2e} "
          f"max_abs_sumyears_vs_full_arith_err_seed={np.abs(full_err_ar).max():.2e} "
          f"med_log_empty_sum={np.median(seed_year_log_empty):.4f} med_log_hold_sum={np.median(seed_year_log_hold):.4f} "
          f"med_log_total_sum={np.median(seed_year_log_total):.4f}")
print("NOTE1680 description only: yearly 2021-2026 empty/holding excess decomposition, 1676 caliber; no threshold scan, no filter, no passing verdict")
print("NOTE description only: fixed slip0.1% assumed, real slip unverified")
print("DONE")
