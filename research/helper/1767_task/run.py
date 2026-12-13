"""1767 (built on 1762 verbatim): exactly-2 BC/AB/AC three-group day/member composition, description only. Anchor first.
1762 (built on 1757 verbatim): ABC triple-intersection always-0 composition:
1757 pairwise-vs-triple gap, day by day, description only. Anchor first.
1757 (built on 1752 verbatim engine): run 6 seven-day day-by-day candidate/gate composition.
1752 multi-day runs 3/6/8; this item only zooms run 6 (2024-02-23..03-04, 7d, 210).
1742: post-warmup empty gate-open 454 = 15 cands-none all-30 days (450) + 2
cands-exist 2-seed days (4); 17 days form 8 consecutive-trading-day runs,
3 multi-day runs hold 360 seed-days (79.30%), longest 2024-02-23..03-04
7-day run holds 210 (46.26%). This item anchor-verifies ANCHOR_ALL/1737/1742
and the 8-run skeleton first, then describes only run-by-run composition
(span, trading-day length, seed-days, share of 454, candidate composition,
year attribution) and multi-day vs single-day contrast. Pipeline/engine/
definitions verbatim 1742 (upstream 1737/1732/1727/1722/1717/1712/1707);
only addition is the 1747 section. Description only: no month picking, no
parameter scan, no rule/gate change, no passing verdict (292). Data ends
2026-11-30.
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
HOLD1685 = {}  # (prin,year) -> holding stats, filled in decomp loop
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
        HOLD1685[(prin, y)] = dict(
            hold_mean=float(lh.mean()), hold_med=float(np.median(lh)),
            hold_p10=float(np.percentile(lh, 10)), hold_p90=float(np.percentile(lh, 90)),
            frac_hold_pos=float((lh > 0).mean()),
            empty_mean=float(le.mean()), total_mean=float(lt.mean()),
            hold_days_med=float(np.median(A("hold_n"))), empty_days_med=float(np.median(A("empty_n"))),
            entry_med=float(np.median(A("en_n"))), exits_med=float(np.median(A("exits_n"))),
            hold_per_holdday_mean=float(np.mean(lh / A("hold_n"))),
            ndays=len(idx))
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

# ---------- 1692: monthly holding/empty log distribution ----------
print("MONTH1692_DEF month=calendar month of trading day (2021-01 starts 2021-01-04); "
      "holding_day/empty_day and log_excess_daily as 1680/1685; monthly log=sum of daily log excess "
      "over that subset in month, 30-seed mean/med/p10/p90; positive_month=30-seed mean>0 "
      "(also median>0 share and pooled seed-month>0 share); zero-hold/zero-empty months by median day count; "
      "no month picking, no calendar-month ranking, description only")
months = sorted(set(x[:7] for x in dts))
ref_hold = {10000: {2021:-0.1956,2022:0.1320,2023:0.2235,2024:0.1244,2025:0.1119,2026:-0.0395},
            100000:{2021:-0.1883,2022:0.1529,2023:0.2300,2024:0.1323,2025:0.1298,2026:-0.0359}}
eqw_full_d = mret_f[s0:e0+1]
STORE = {}
for prin in (10000, 100000):
    cur, sts = strat_curves[prin]
    M = {m: dict(hold=[], empty=[], total=[], hold_n=[], empty_n=[], entry=[], exits=[]) for m in months}
    seed_month_hold = {m: [] for m in months}; seed_month_empty = {m: [] for m in months}
    for k in range(len(cur)):
        nav_prev = np.concatenate([[1.0], cur[k, :-1]])
        sd = cur[k]/nav_prev - 1
        la = np.log1p(sd) - np.log1p(eqw_full_d)
        hold_d = sts[k]["day_overnight"] | sts[k]["day_entry"]
        for m in months:
            idx = np.array([i for i, x in enumerate(dts) if x[:7] == m])
            hd = hold_d[idx]
            M[m]["hold"].append(float(la[idx][hd].sum())); M[m]["empty"].append(float(la[idx][~hd].sum()))
            M[m]["total"].append(float(la[idx].sum()))
            M[m]["hold_n"].append(int(hd.sum())); M[m]["empty_n"].append(int((~hd).sum()))
            M[m]["entry"].append(int(sts[k]["day_entry"][idx].sum()))
            M[m]["exits"].append(sum(1 for d in sts[k]["exit_dates"] if d[:7] == m))
    STORE[prin] = M
    # anchor: monthly sums aggregated by year vs 1685 yearly holding means; identity per month
    ok = True; max_id = 0.0
    for y in years:
        ms = [m for m in months if int(m[:4]) == y]
        ymean = float(np.mean([sum(M[m]["hold"][k] for m in ms) for k in range(30)]))
        mok = round(ymean, 4) == ref_hold[prin][y]; ok &= mok
        print(f"ANCHOR1692_YEARHOLD principal={prin} year={y} monthly_sum_hold_mean={ymean:.4f} must1685={ref_hold[prin][y]:.4f} match={mok}")
    for m in months:
        h = np.array(M[m]["hold"]); e = np.array(M[m]["empty"]); tt = np.array(M[m]["total"])
        max_id = max(max_id, float(np.abs(h+e-tt).max()))
    print(f"ANCHOR1692 principal={prin} n_months={len(months)} span={months[0]}..{months[-1]} "
          f"max_abs_month_identity_err_seed={max_id:.2e} match={ok}")
    if not ok:
        print("STOP anchor mismatch; monthly NOT read"); raise SystemExit(1)
for prin in (10000, 100000):
    M = STORE[prin]
    for m in months:
        h = np.array(M[m]["hold"]); e = np.array(M[m]["empty"]); tt = np.array(M[m]["total"])
        hn = np.array(M[m]["hold_n"], float); en = np.array(M[m]["empty_n"], float)
        nd = int(hn[0] + en[0])
        print(f"MONTH1692 principal={prin} month={m} ndays={nd} hold_days_med={np.median(hn):.0f} "
              f"hold_days_range={int(hn.min())}-{int(hn.max())} empty_days_med={np.median(en):.0f} "
              f"entry_med={np.median(M[m]['entry']):.0f} exits_med={np.median(M[m]['exits']):.0f} "
              f"hold_mean={h.mean():.4f} hold_med={np.median(h):.4f} hold_p10={np.percentile(h,10):.4f} hold_p90={np.percentile(h,90):.4f} "
              f"frac_seed_hold_pos={(h>0).mean():.4f} empty_mean={e.mean():.4f} empty_med={np.median(e):.4f} "
              f"frac_seed_empty_pos={(e>0).mean():.4f} total_mean={tt.mean():.4f} total_med={np.median(tt):.4f} "
              f"frac_seed_total_pos={(tt>0).mean():.4f}")
    # distribution over months (values only, no month labels for extremes: no picking)
    for comp in ("hold", "empty", "total"):
        mm = np.array([np.mean(M[m][comp]) for m in months])
        md = np.array([np.median(M[m][comp]) for m in months])
        seed_pool = np.array([v for m in months for v in M[m][comp]])
        dn_key = "hold_n" if comp == "hold" else ("empty_n" if comp == "empty" else None)
        if dn_key:
            zero_m = sum(1 for m in months if np.median(M[m][dn_key]) == 0)
            nz = np.array([np.mean(M[m][comp]) for m in months if np.median(M[m][dn_key]) > 0])
        else:
            zero_m = 0; nz = mm
        print(f"DIST1692 principal={prin} comp={comp} n_months={len(months)} sum_month_mean={mm.sum():.4f} "
              f"month_mean_avg={mm.mean():.4f} month_mean_med={np.median(mm):.4f} "
              f"p10={np.percentile(mm,10):.4f} p25={np.percentile(mm,25):.4f} p75={np.percentile(mm,75):.4f} p90={np.percentile(mm,90):.4f} "
              f"min={mm.min():.4f} max={mm.max():.4f} pos_months_mean={(mm>0).sum()} pos_share_mean={(mm>0).mean():.4f} "
              f"neg_months_mean={(mm<0).sum()} zero_months_mean={(mm==0).sum()} "
              f"pos_months_median={(md>0).sum()} pos_share_median={(md>0).mean():.4f} "
              f"seed_month_pos_share={(seed_pool>0).mean():.4f} seed_month_n={len(seed_pool)} "
              f"zero_day_months_med={zero_m} pos_share_mean_excl_zero_day={(nz>0).mean() if len(nz) else float('nan'):.4f} n_excl={len(nz)}")
    # per-year positive-month counts (2026 = 11 months, 2021 warmup)
    for y in years:
        ms = [m for m in months if int(m[:4]) == y]
        line = f"YEARPOS1692 principal={prin} year={y} n_months={len(ms)}"
        for comp in ("hold", "empty", "total"):
            mm = np.array([np.mean(M[m][comp]) for m in ms])
            line += f" {comp}_pos={(mm>0).sum()}/{len(ms)} {comp}_pos_share={(mm>0).mean():.4f} {comp}_sum_mean={mm.sum():.4f}"
        hn_med = [np.median(M[m]["hold_n"]) for m in ms]
        line += f" hold_days_month_med_avg={np.mean(hn_med):.2f} zero_hold_months={sum(1 for v in hn_med if v==0)}"
        print(line)
    # runs of positive/negative hold months (lengths only, no dates)
    mm = np.array([np.mean(M[m]["hold"]) for m in months])
    def maxrun(mask):
        best = cur_r = 0
        for v in mask:
            cur_r = cur_r + 1 if v else 0; best = max(best, cur_r)
        return best
    print(f"RUN1692 principal={prin} hold_pos_max_run={maxrun(mm>0)} hold_neg_max_run={maxrun(mm<0)} "
          f"hold_sign_changes={int((np.diff(np.sign(mm))!=0).sum())} n_months={len(mm)}")
# ---------- 1697: right-tail month concentration (holding log only) ----------
print("TAIL1697_DEF primary=71 monthly holding-log 30-seed means sorted desc; "
      "top5/top10 sums; shares vs net_total(all71 incl neg/zero) and vs pos_sum(months>0 only); "
      "excl_tail_net=net-topK; seed layer=same inside each of 30 seeds, cross-seed med/p10/p90; "
      "top months NOT named, no month picking, description only")
for prin in (10000, 100000):
    M = STORE[prin]
    mm = np.array([np.mean(M[m]["hold"]) for m in months])
    srt = np.sort(mm)[::-1]
    net = float(mm.sum()); pos = float(mm[mm > 0].sum()); neg = float(mm[mm < 0].sum())
    npos = int((mm > 0).sum()); nneg = int((mm < 0).sum()); nzero = int((mm == 0).sum())
    # anchor vs 1692 DIST hold sum
    must = {10000: 0.3567, 100000: 0.4209}[prin]
    print(f"ANCHOR1697 principal={prin} net_hold_sum_month_mean={net:.4f} must1692={must:.4f} "
          f"match={round(net,4)==must} n_months={len(mm)} n_pos={npos} n_neg={nneg} n_zero={nzero}")
    assert round(net, 4) == must
    print(f"TAIL1697_BASE principal={prin} net={net:.4f} pos_sum={pos:.4f} neg_sum={neg:.4f} "
          f"pos_plus_neg_minus_net={pos+neg-net:.2e} month_mean_avg={mm.mean():.4f} "
          f"top1={srt[0]:.4f} top5_month_values=" + ",".join(f"{v:.4f}" for v in srt[:5]) +
          " months6_10_values=" + ",".join(f"{v:.4f}" for v in srt[5:10]))
    for K in (5, 10):
        top = float(srt[:K].sum()); rest = srt[K:]
        print(f"TAIL1697 principal={prin} K={K} topK_sum={top:.4f} share_of_net={top/net:.4f} "
              f"share_of_pos_sum={top/pos:.4f} excl_tail_net={net-top:.4f} "
              f"excl_tail_n_months={len(rest)} excl_tail_month_mean_avg={rest.mean():.4f} "
              f"excl_tail_pos_months={int((rest>0).sum())} excl_tail_pos_sum={float(rest[rest>0].sum()):.4f} "
              f"K_share_of_months={K/len(mm):.4f}")
    # seed layer: each seed own 71 monthly holding logs
    H = np.array([[M[m]["hold"][k] for m in months] for k in range(30)])  # 30 x 71
    for K in (5, 10):
        top_k = np.sort(H, axis=1)[:, ::-1][:, :K].sum(axis=1)
        net_k = H.sum(axis=1); pos_k = np.where(H > 0, H, 0.0).sum(axis=1)
        excl_k = net_k - top_k
        sh_net = top_k / net_k; sh_pos = top_k / pos_k
        print(f"TAIL1697_SEED principal={prin} K={K} n_seeds=30 "
              f"topK_sum_med={np.median(top_k):.4f} topK_sum_p10={np.percentile(top_k,10):.4f} topK_sum_p90={np.percentile(top_k,90):.4f} "
              f"net_med={np.median(net_k):.4f} net_p10={np.percentile(net_k,10):.4f} net_p90={np.percentile(net_k,90):.4f} "
              f"frac_seed_net_pos={(net_k>0).mean():.4f} "
              f"share_of_net_med={np.median(sh_net):.4f} share_of_net_p10={np.percentile(sh_net,10):.4f} share_of_net_p90={np.percentile(sh_net,90):.4f} "
              f"share_of_pos_sum_med={np.median(sh_pos):.4f} share_of_pos_sum_p10={np.percentile(sh_pos,10):.4f} share_of_pos_sum_p90={np.percentile(sh_pos,90):.4f} "
              f"excl_tail_net_med={np.median(excl_k):.4f} excl_tail_net_p10={np.percentile(excl_k,10):.4f} excl_tail_net_p90={np.percentile(excl_k,90):.4f} "
              f"frac_seed_excl_tail_net_pos={(excl_k>0).mean():.4f}")

# ---------- 1702: gate-open share, top10 right-tail months vs rest ----------
print("GATE1702_DEF gate_day(t)=above_f[t-1] (entry-decision gate, equal-weight lvl>20dMA at t-1); "
      "month_share=open_days/ndays in calendar month; groups=1697 top10 months by monthly holding-log "
      "30-seed mean desc vs remaining 61; primary pooled day-weighted, also month-unweighted stats; "
      "seed layer=each seed own top10; top months NOT named, description only")
# monthly gate counts over window days s0..e0 (1431 days)
gate_m = {}
for m in months:
    idx = [i for i, x in enumerate(dts) if x[:7] == m]  # window-relative
    open_n = int(sum(1 for i in idx if above_f[s0+i-1]))
    gate_m[m] = (open_n, len(idx))
tot_open = sum(v[0] for v in gate_m.values()); tot_days = sum(v[1] for v in gate_m.values())
print(f"GATE1702_ALL n_months={len(months)} gate_open_days={tot_open}/{tot_days} pooled_share={tot_open/tot_days:.4f} "
      f"month_share_mean={np.mean([v[0]/v[1] for v in gate_m.values()]):.4f} "
      f"month_share_med={np.median([v[0]/v[1] for v in gate_m.values()]):.4f} "
      f"funnel_gate_days_above_s0_e0excl={int(above_f[s0:e0].sum())}/{e0-s0} "
      f"note_alignment_differs_by_one_day_each_end")
top10_sets = {}
for prin in (10000, 100000):
    M = STORE[prin]
    mm = np.array([np.mean(M[m]["hold"]) for m in months])
    order = np.argsort(-mm, kind="stable")
    top_idx = sorted(order[:10].tolist()); rest_idx = sorted(order[10:].tolist())
    top10_sets[prin] = set(top_idx)
    # anchor: top10 sum must equal 1697 TAIL1697 K=10
    must_top10 = {10000: 0.7876, 100000: 0.8276}[prin]
    got_top10 = float(mm[top_idx].sum())
    print(f"ANCHOR1702 principal={prin} top10_hold_sum={got_top10:.4f} must1697={must_top10:.4f} "
          f"match={round(got_top10,4)==must_top10} n_top={len(top_idx)} n_rest={len(rest_idx)}")
    assert round(got_top10, 4) == must_top10
    for gname, gidx in [("top10", top_idx), ("rest61", rest_idx)]:
        shares = np.array([gate_m[months[i]][0]/gate_m[months[i]][1] for i in gidx])
        on = sum(gate_m[months[i]][0] for i in gidx); dn = sum(gate_m[months[i]][1] for i in gidx)
        print(f"GATE1702 principal={prin} group={gname} n_months={len(gidx)} gate_open_days={on}/{dn} "
              f"pooled_share={on/dn:.4f} month_share_mean={shares.mean():.4f} month_share_med={np.median(shares):.4f} "
              f"p10={np.percentile(shares,10):.4f} p90={np.percentile(shares,90):.4f} "
              f"min={shares.min():.4f} max={shares.max():.4f} "
              f"months_share_ge_half={int((shares>=0.5).sum())}/{len(gidx)} "
              f"months_share_eq1={int((shares==1).sum())} months_share_eq0={int((shares==0).sum())} "
              f"hold_sum={float(mm[gidx].sum()):.4f} hold_month_mean={float(mm[gidx].mean()):.4f}")
    # diff line
    def pooled(gidx):
        return sum(gate_m[months[i]][0] for i in gidx)/sum(gate_m[months[i]][1] for i in gidx)
    def mmean(gidx):
        return float(np.mean([gate_m[months[i]][0]/gate_m[months[i]][1] for i in gidx]))
    print(f"GATE1702_DIFF principal={prin} pooled_top10_minus_rest={pooled(top_idx)-pooled(rest_idx):+.4f} "
          f"month_mean_top10_minus_rest={mmean(top_idx)-mmean(rest_idx):+.4f} "
          f"pooled_ratio_top10_over_rest={pooled(top_idx)/pooled(rest_idx):.4f}")
    # seed layer: each seed own top10 months
    H = np.array([[M[m]["hold"][k] for m in months] for k in range(30)])
    sh_top = np.array([gate_m[m][0]/gate_m[m][1] for m in months])
    on_arr = np.array([gate_m[m][0] for m in months], float); dn_arr = np.array([gate_m[m][1] for m in months], float)
    seed_pooled_top, seed_pooled_rest, seed_diff = [], [], []
    for k in range(30):
        o = np.argsort(-H[k], kind="stable"); ti, ri = o[:10], o[10:]
        pt = on_arr[ti].sum()/dn_arr[ti].sum(); pr = on_arr[ri].sum()/dn_arr[ri].sum()
        seed_pooled_top.append(pt); seed_pooled_rest.append(pr); seed_diff.append(pt-pr)
    for nm, arr in [("pooled_top10", seed_pooled_top), ("pooled_rest61", seed_pooled_rest), ("diff", seed_diff)]:
        a = np.array(arr)
        print(f"GATE1702_SEED principal={prin} stat={nm} med={np.median(a):.4f} p10={np.percentile(a,10):.4f} "
              f"p90={np.percentile(a,90):.4f} min={a.min():.4f} max={a.max():.4f} frac_pos={(a>0).mean():.4f}")
print(f"GATE1702_OVERLAP top10_overlap_1w_10w={len(top10_sets[10000] & top10_sets[100000])}/10")

# ---------- 1707: gate x holding/empty four-cell mechanical decomposition ----------
print("MECH1707_DEF groups fixed as 1702 (top10 by monthly holding-log 30-seed mean desc vs rest61, "
      "per principal); unit=pooled seed-days (30 seeds x group calendar days; gate deterministic so pooled "
      "gate share = calendar pooled share, checked); holding_day=overnight_hold OR entry_at_close (1680), "
      "empty=neither; gate_day(t)=above_f[t-1]; P_g=w_gH*p_gH+w_gE*p_gE with w=holding/empty weight, "
      "p=gate-open share within cell; symmetric Bennet: diff=comp+within, "
      "comp=sum_c dw_c*pbar_c, within=sum_c wbar_c*dp_c; three-fold rest-reference as check; "
      "accounting identity only, NOT causal: weights endogenous to gate path and top10 selection; "
      "top months NOT named, description only")
gate_day = np.array([bool(above_f[s0+i-1]) for i in range(e0-s0+1)])
cands_exist = np.array([cands_f[s0+i] is not None for i in range(e0-s0+1)])
month_pos = {m: j for j, m in enumerate(months)}
day_month = np.array([month_pos[x[:7]] for x in dts])
must1707 = {10000: (143, 204, 674, 1227, 0.1517), 100000: (147, 198, 670, 1233, 0.1990)}
for prin in (10000, 100000):
    M = STORE[prin]
    mm = np.array([np.mean(M[m]["hold"]) for m in months])
    order = np.argsort(-mm, kind="stable")
    top_idx = sorted(order[:10].tolist()); rest_idx = sorted(order[10:].tolist())
    gmask = {"top10": np.isin(day_month, top_idx), "rest61": np.isin(day_month, rest_idx),
             "all71": np.ones(len(dts), bool)}
    # anchor first: 1702 pooled counts/shares/diff + all-period 817/1431; stop on mismatch
    t_on, t_dn = int(gate_day[gmask["top10"]].sum()), int(gmask["top10"].sum())
    r_on, r_dn = int(gate_day[gmask["rest61"]].sum()), int(gmask["rest61"].sum())
    a_on, a_dn = int(gate_day.sum()), len(gate_day)
    diff_cal = t_on/t_dn - r_on/r_dn
    mo, md, ro, rd, mdiff = must1707[prin]
    aok = (t_on, t_dn, r_on, r_dn) == (mo, md, ro, rd) and round(diff_cal, 4) == mdiff \
        and (a_on, a_dn) == (817, 1431)
    print(f"ANCHOR1707 principal={prin} top10_gate={t_on}/{t_dn}={t_on/t_dn:.4f} must={mo}/{md} "
          f"rest61_gate={r_on}/{r_dn}={r_on/r_dn:.4f} must={ro}/{rd} diff={diff_cal:+.4f} must={mdiff:+.4f} "
          f"all_gate={a_on}/{a_dn}={a_on/a_dn:.4f} must=817/1431 match={aok}")
    if not aok:
        print("STOP anchor1707 mismatch; decomposition NOT read"); raise SystemExit(1)
    cur, sts = strat_curves[prin]
    hold_mat = np.array([sts[k]["day_overnight"] | sts[k]["day_entry"] for k in range(30)])
    entry_mat = np.array([sts[k]["day_entry"] for k in range(30)])
    over_mat = np.array([sts[k]["day_overnight"] for k in range(30)])
    cell = {}
    for gname in ("top10", "rest61", "all71"):
        gm = gmask[gname]
        H = hold_mat[:, gm]; G = np.broadcast_to(gate_day[gm], H.shape)
        n_sd = H.size
        ho = int((H & G).sum()); hc = int((H & ~G).sum())
        eo = int((~H & G).sum()); ec = int((~H & ~G).sum())
        wH = (ho+hc)/n_sd; pH = ho/(ho+hc); pE = eo/(eo+ec); P = (ho+eo)/n_sd
        p_cal = float(gate_day[gm].mean())
        cell[gname] = dict(wH=wH, pH=pH, pE=pE, P=P)
        print(f"MECH1707_CELL principal={prin} group={gname} cal_days={int(gm.sum())} seed_days={n_sd} "
              f"hold_open={ho} hold_closed={hc} empty_open={eo} empty_closed={ec} "
              f"cell_share_hold_open={ho/n_sd:.4f} hold_closed={hc/n_sd:.4f} "
              f"empty_open={eo/n_sd:.4f} empty_closed={ec/n_sd:.4f} "
              f"w_hold={wH:.4f} w_empty={1-wH:.4f} hold_days_per_seed={wH*gm.sum():.2f} "
              f"p_gate_given_hold={pH:.4f} ({ho}/{ho+hc}) p_gate_given_empty={pE:.4f} ({eo}/{eo+ec}) "
              f"P_gate={P:.4f} identity_err={P-(wH*pH+(1-wH)*pE):.2e} "
              f"pooled_vs_calendar_err={P-p_cal:.2e} "
              f"frac_gate_open_days_that_are_hold={ho/(ho+eo):.4f} "
              f"frac_gate_closed_days_that_are_hold={hc/(hc+ec):.4f}")
    ct, cr = cell["top10"], cell["rest61"]
    diff = ct["P"] - cr["P"]
    dwH = ct["wH"] - cr["wH"]
    pbarH, pbarE = (ct["pH"]+cr["pH"])/2, (ct["pE"]+cr["pE"])/2
    wbarH, wbarE = (ct["wH"]+cr["wH"])/2, ((1-ct["wH"])+(1-cr["wH"]))/2
    comp = dwH*pbarH - dwH*pbarE            # dwE = -dwH
    within_H = wbarH*(ct["pH"]-cr["pH"]); within_E = wbarE*(ct["pE"]-cr["pE"])
    within = within_H + within_E
    comp3 = dwH*cr["pH"] - dwH*cr["pE"]
    within3 = cr["wH"]*(ct["pH"]-cr["pH"]) + (1-cr["wH"])*(ct["pE"]-cr["pE"])
    inter3 = dwH*(ct["pH"]-cr["pH"]) - dwH*(ct["pE"]-cr["pE"])
    print(f"MECH1707_DECOMP principal={prin} diff={diff:+.4f} delta_w_hold={dwH:+.4f} "
          f"pbar_hold={pbarH:.4f} pbar_empty={pbarE:.4f} pbar_hold_minus_empty={pbarH-pbarE:+.4f} "
          f"comp_sym={comp:+.4f} comp_share_of_diff={comp/diff:.4f} "
          f"within_sym={within:+.4f} within_share_of_diff={within/diff:.4f} "
          f"within_hold_part={within_H:+.4f} within_empty_part={within_E:+.4f} "
          f"dp_hold={ct['pH']-cr['pH']:+.4f} dp_empty={ct['pE']-cr['pE']:+.4f} "
          f"wbar_hold={wbarH:.4f} wbar_empty={wbarE:.4f} "
          f"identity_err_sym={comp+within-diff:.2e} "
          f"threefold_restref comp={comp3:+.4f} within={within3:+.4f} interaction={inter3:+.4f} "
          f"identity_err_3fold={comp3+within3+inter3-diff:.2e}")
    # seed layer, groups fixed: per-seed diff is the same calendar diff; split varies with holding pattern
    comp_k, within_k, diff_k, wH_top_k, wH_rest_k = [], [], [], [], []
    for k in range(30):
        cs = {}
        for gname in ("top10", "rest61"):
            gm = gmask[gname]; H = hold_mat[k, gm]; G = gate_day[gm]
            ho = int((H & G).sum()); hc = int((H & ~G).sum())
            eo = int((~H & G).sum()); ec = int((~H & ~G).sum())
            cs[gname] = dict(wH=(ho+hc)/len(H), pH=ho/(ho+hc), pE=eo/(eo+ec), P=(ho+eo)/len(H))
        a, b = cs["top10"], cs["rest61"]; dw = a["wH"]-b["wH"]
        cp = dw*((a["pH"]+b["pH"])/2 - (a["pE"]+b["pE"])/2)
        wn = (a["wH"]+b["wH"])/2*(a["pH"]-b["pH"]) + ((1-a["wH"])+(1-b["wH"]))/2*(a["pE"]-b["pE"])
        comp_k.append(cp); within_k.append(wn); diff_k.append(a["P"]-b["P"])
        wH_top_k.append(a["wH"]); wH_rest_k.append(b["wH"])
    for nm, arr in [("comp_sym", comp_k), ("within_sym", within_k), ("diff", diff_k),
                    ("w_hold_top10", wH_top_k), ("w_hold_rest61", wH_rest_k)]:
        a = np.array(arr)
        print(f"MECH1707_SEED principal={prin} stat={nm} med={np.median(a):+.4f} p10={np.percentile(a,10):+.4f} "
              f"p90={np.percentile(a,90):+.4f} min={a.min():+.4f} max={a.max():+.4f}")
    print(f"MECH1707_SEED_ID principal={prin} max_abs_comp_plus_within_minus_diff_seed="
          f"{np.abs(np.array(comp_k)+np.array(within_k)-np.array(diff_k)).max():.2e} "
          f"diff_range={min(diff_k):+.4f}..{max(diff_k):+.4f} note_diff_fixed_by_calendar_gate_and_groups")
    # subcells: entry day vs overnight continuation (overnight & no entry, incl exit day) vs empty
    for gname in ("top10", "rest61", "all71"):
        gm = gmask[gname]
        E = entry_mat[:, gm]; O = over_mat[:, gm]; G = np.broadcast_to(gate_day[gm], E.shape)
        CE = np.broadcast_to(cands_exist[gm], E.shape)
        cont = O & ~E; emp = ~O & ~E
        def sub(mask):
            n = int(mask.sum()); o = int((mask & G).sum())
            return n, o, (o/n if n else float("nan"))
        en, eo_, ep = sub(E); cn, co, cp_ = sub(cont); mn, mo_, mp = sub(emp)
        print(f"MECH1707_SUB principal={prin} group={gname} seed_days={E.size} "
              f"entry_days={en} entry_gate_open={eo_} entry_p_gate={ep:.4f} entry_gate_closed={en-eo_} "
              f"continuation_days={cn} continuation_gate_open={co} continuation_p_gate={cp_:.4f} "
              f"continuation_gate_closed={cn-co} "
              f"empty_days={mn} empty_gate_open={mo_} empty_p_gate={mp:.4f} empty_gate_closed={mn-mo_} "
              f"empty_open_cands_exist={int((emp & G & CE).sum())} "
              f"empty_open_cands_none={int((emp & G & ~CE).sum())} "
              f"share_seed_days_entry={en/E.size:.4f} continuation={cn/E.size:.4f} empty={mn/E.size:.4f}")

# ---------- 1712: empty-day gate-open composition by year / candidate existence ----------
print("EMPTY1712_DEF empty_day=neither overnight_hold nor entry_at_close (1680/1707 verbatim); "
      "gate_day(t)=above_f[t-1]; cands_exist(t)=cold_cands list nonempty at t, which by construction "
      "requires gate open (above_f[t-1]) AND mask[t-1]&traded[t]&elig[t] nonempty, so gate-closed "
      "days are cands_none by construction and empty&cands_exist days are gate-open by construction; "
      "unit=pooled seed-days (30 seeds) plus distinct calendar-day counts; year=calendar year of day; "
      "groups top10/rest61/all71 fixed as 1702/1707 per principal; top months NOT named; description only")
cand_n = np.array([len(cands_f[s0+i]) if cands_f[s0+i] is not None else 0 for i in range(e0-s0+1)])
day_year = np.array([int(x[:4]) for x in dts])
must1712 = {10000: (30, 480, 1354, 11986), 100000: (30, 540, 1354, 11926)}
for prin in (10000, 100000):
    M = STORE[prin]
    mm = np.array([np.mean(M[m]["hold"]) for m in months])
    order = np.argsort(-mm, kind="stable")
    top_idx = sorted(order[:10].tolist()); rest_idx = sorted(order[10:].tolist())
    gmask = {"top10": np.isin(day_month, top_idx), "rest61": np.isin(day_month, rest_idx),
             "all71": np.ones(len(dts), bool)}
    cur, sts = strat_curves[prin]
    hold_mat = np.array([sts[k]["day_overnight"] | sts[k]["day_entry"] for k in range(30)])
    emp_mat = ~hold_mat
    # anchor first: 1707 empty cells; stop on mismatch
    got = []
    for gname in ("top10", "rest61"):
        gm = gmask[gname]; E = emp_mat[:, gm]; G = np.broadcast_to(gate_day[gm], E.shape)
        got += [int((E & G).sum()), int(E.sum())]
    mo, md, ro, rd = must1712[prin]
    aok = tuple(got) == (mo, md, ro, rd)
    print(f"ANCHOR1712 principal={prin} top10_empty_gate={got[0]}/{got[1]}={got[0]/got[1]:.4f} must={mo}/{md} "
          f"rest61_empty_gate={got[2]}/{got[3]}={got[2]/got[3]:.4f} must={ro}/{rd} "
          f"diff={got[0]/got[1]-got[2]/got[3]:+.4f} match={aok}")
    if not aok:
        print("STOP anchor1712 mismatch; composition NOT read"); raise SystemExit(1)
    # candidate-existence 2x2 within empty days + calendar-day layer
    for gname in ("top10", "rest61", "all71"):
        gm = gmask[gname]; E = emp_mat[:, gm]; G = np.broadcast_to(gate_day[gm], E.shape)
        CE = np.broadcast_to(cands_exist[gm], E.shape); CN = np.broadcast_to(cand_n[gm], E.shape)
        nE = int(E.sum()); eo = int((E & G).sum())
        e_none_open = int((E & G & ~CE).sum()); e_none_closed = int((E & ~G & ~CE).sum())
        e_exist_open = int((E & G & CE).sum()); e_exist_closed = int((E & ~G & CE).sum())
        # distinct calendar days in group by gate x cands (all seeds, not only empty)
        gd, ce_d = gate_day[gm], cands_exist[gm]
        # calendar days with >=1 seed empty & gate open; seeds-empty count on gate-open cands-none days
        emp_per_day = E.sum(axis=0)
        go_none_days = gd & ~ce_d
        print(f"EMPTY1712_CAND principal={prin} group={gname} empty_seed_days={nE} empty_gate_open={eo} "
              f"p_gate_given_empty={eo/nE:.4f} empty_cands_none_gate_open={e_none_open} "
              f"share_of_empty_open_cands_none={e_none_open/eo if eo else float('nan'):.4f} "
              f"empty_cands_none_gate_closed={e_none_closed} empty_cands_exist_gate_open={e_exist_open} "
              f"empty_cands_exist_gate_closed={e_exist_closed} "
              f"empty_cands_none_total={e_none_open+e_none_closed} "
              f"p_gate_given_empty_cands_none={e_none_open/(e_none_open+e_none_closed):.4f} "
              f"empty_cands_exist_total={e_exist_open+e_exist_closed} "
              f"p_gate_given_empty_cands_exist={e_exist_open/(e_exist_open+e_exist_closed) if e_exist_open+e_exist_closed else float('nan'):.4f} "
              f"cand_n_on_empty_open_exist_med={float(np.median(CN[E & G & CE])) if e_exist_open else float('nan'):.1f} "
              f"identity_err={eo-(e_none_open+e_exist_open)} "
              f"cal_days={int(gm.sum())} cal_gate_open_cands_none_days={int(go_none_days.sum())} "
              f"cal_gate_open_cands_exist_days={int((gd & ce_d).sum())} "
              f"cal_gate_closed_days={int((~gd).sum())} "
              f"cal_days_any_seed_empty_gate_open={int(((emp_per_day>0) & gd).sum())} "
              f"seeds_empty_on_gate_open_cands_none_days_med={float(np.median(emp_per_day[go_none_days])) if go_none_days.any() else float('nan'):.1f} "
              f"seeds_empty_on_gate_open_cands_none_days_min={int(emp_per_day[go_none_days].min()) if go_none_days.any() else -1} "
              f"max={int(emp_per_day[go_none_days].max()) if go_none_days.any() else -1}")
    # yearly split of empty days, per group
    year_cell = {}
    for gname in ("top10", "rest61", "all71"):
        gm = gmask[gname]
        E_all = emp_mat[:, gm]; G_all = np.broadcast_to(gate_day[gm], E_all.shape)
        tot_e, tot_eo = int(E_all.sum()), int((E_all & G_all).sum())
        year_cell[gname] = {}
        for y in years:
            ym = gm & (day_year == y)
            E = emp_mat[:, ym]; G = np.broadcast_to(gate_day[ym], E.shape)
            CE = np.broadcast_to(cands_exist[ym], E.shape)
            nE = int(E.sum()); eo = int((E & G).sum())
            year_cell[gname][y] = (nE, eo)
            print(f"EMPTY1712_YEAR principal={prin} group={gname} year={y} cal_days_in_group={int(ym.sum())} "
                  f"cal_gate_open_days={int(gate_day[ym].sum())} "
                  f"cal_gate_open_cands_none_days={int((gate_day[ym] & ~cands_exist[ym]).sum())} "
                  f"empty_seed_days={nE} share_of_group_empty={nE/tot_e:.4f} "
                  f"empty_gate_open={eo} share_of_group_empty_open={eo/tot_eo if tot_eo else float('nan'):.4f} "
                  f"empty_gate_closed={nE-eo} "
                  f"p_gate_given_empty={eo/nE if nE else float('nan'):.4f} "
                  f"empty_open_cands_none={int((E & G & ~CE).sum())} "
                  f"empty_open_cands_exist={int((E & G & CE).sum())} "
                  f"empty_per_cal_day={nE/int(ym.sum()) if ym.sum() else float('nan'):.2f}")
        chk_e = sum(v[0] for v in year_cell[gname].values()); chk_eo = sum(v[1] for v in year_cell[gname].values())
        print(f"EMPTY1712_YEAR_SUM principal={prin} group={gname} sum_year_empty={chk_e} must={tot_e} "
              f"sum_year_empty_open={chk_eo} must={tot_eo} match={chk_e==tot_e and chk_eo==tot_eo}")
    # Kitagawa over years for p_gate_given_empty gap top10-rest61 (symmetric Bennet)
    ct, cr = year_cell["top10"], year_cell["rest61"]
    Nt = sum(v[0] for v in ct.values()); Nr = sum(v[0] for v in cr.values())
    pt = sum(v[1] for v in ct.values())/Nt; pr_ = sum(v[1] for v in cr.values())/Nr
    comp_y = within_y = 0.0; parts = []
    for y in years:
        wt, wr = ct[y][0]/Nt, cr[y][0]/Nr
        pyt = ct[y][1]/ct[y][0] if ct[y][0] else 0.0
        pyr = cr[y][1]/cr[y][0] if cr[y][0] else 0.0
        # years with zero empty in a group: p undefined; weight is 0 there, use other group's p
        # so within term for that year is 0 and all of it lands in composition (flagged in print)
        if ct[y][0] == 0: pyt = pyr
        if cr[y][0] == 0: pyr = pyt
        c = (wt-wr)*(pyt+pyr)/2; w = (wt+wr)/2*(pyt-pyr)
        comp_y += c; within_y += w; parts.append((y, wt, wr, pyt, pyr, c, w))
    print(f"EMPTY1712_DECOMP_YEAR principal={prin} p_top={pt:.4f} p_rest={pr_:.4f} diff={pt-pr_:+.4f} "
          f"comp_year_mix={comp_y:+.4f} within_year={within_y:+.4f} "
          f"identity_err={comp_y+within_y-(pt-pr_):.2e} "
          f"note_zero_empty_year_p_set_to_other_group_within_zero")
    for y, wt, wr, pyt, pyr, c, w in parts:
        print(f"EMPTY1712_DECOMP_YEAR_PART principal={prin} year={y} w_top={wt:.4f} w_rest={wr:.4f} "
              f"p_top={pyt:.4f} p_rest={pyr:.4f} comp_part={c:+.4f} within_part={w:+.4f}")
    # seed layer: per-seed p_gate_given_empty by group (groups fixed)
    for gname in ("top10", "rest61"):
        gm = gmask[gname]; ps, ns = [], []
        for k in range(30):
            e = emp_mat[k, gm]; ns.append(int(e.sum()))
            ps.append(float(gate_day[gm][e].mean()) if e.any() else float("nan"))
        a = np.array(ps); nn = np.array(ns, float)
        print(f"EMPTY1712_SEED principal={prin} group={gname} empty_days_per_seed_med={np.median(nn):.1f} "
              f"range={int(nn.min())}-{int(nn.max())} p_gate_given_empty_med={np.nanmedian(a):.4f} "
              f"p10={np.nanpercentile(a,10):.4f} p90={np.nanpercentile(a,90):.4f} "
              f"min={np.nanmin(a):.4f} max={np.nanmax(a):.4f} seeds_zero_empty={int((nn==0).sum())}")

# ---------- 1717: 2021 concentration of empty-day gate-open (1050/1384), monthly composition ----------
print("EMPTY1717_DEF scope=calendar year 2021 only, all71 group, per principal; months in calendar order "
      "2021-01..2021-12, NO ranking, NO month picking, NO top10/rest61 split by month (would name top months); "
      "empty_day/gate_day/cands_exist verbatim 1712; unit=pooled seed-days (30 seeds) plus distinct calendar days; "
      "gate-closed days are cands_none by construction, empty&cands_exist implies gate open by construction; "
      "description only")
must1717 = {10000: (1384, 1050, 1380, 2760, 46, 168, 243)}
for prin in (10000, 100000):
    cur, sts = strat_curves[prin]
    hold_mat = np.array([sts[k]["day_overnight"] | sts[k]["day_entry"] for k in range(30)])
    emp_mat = ~hold_mat
    G_all = np.broadcast_to(gate_day, emp_mat.shape)
    CE_all = np.broadcast_to(cands_exist, emp_mat.shape)
    tot_eo = int((emp_mat & G_all).sum())
    tot_eo_none = int((emp_mat & G_all & ~CE_all).sum())
    y21 = (day_year == 2021)
    E21 = emp_mat[:, y21]; G21 = np.broadcast_to(gate_day[y21], E21.shape)
    eo21 = int((E21 & G21).sum()); e21 = int(E21.sum())
    go_none21 = int((gate_day[y21] & ~cands_exist[y21]).sum())
    go21 = int(gate_day[y21].sum()); cal21 = int(y21.sum())
    share21 = eo21/tot_eo; share_none = tot_eo_none/tot_eo
    if prin in must1717:
        aok = (tot_eo, eo21, tot_eo_none, e21, go_none21, go21, cal21) == must1717[prin] \
            and round(share21, 4) == 0.7587 and round(share_none, 4) == 0.9971
    else:
        aok = True  # 10wan printed for comparison, anchor must-values are 1wan (1712 headline)
    print(f"ANCHOR1717 principal={prin} empty_gate_open_all={tot_eo} empty_gate_open_2021={eo21} "
          f"share_2021={share21:.4f} empty_open_cands_none_all={tot_eo_none} share_cands_none={share_none:.4f} "
          f"empty_2021={e21} cal2021_gate_open_cands_none_days={go_none21} cal2021_gate_open_days={go21} "
          f"cal2021_days={cal21} match={aok}")
    if not aok:
        print("STOP anchor1717 mismatch; monthly composition NOT read"); raise SystemExit(1)
    # monthly decomposition, calendar order
    cum_eo = 0; sum_e = sum_eo = sum_none = sum_exist = sum_cal = sum_go = sum_go_none = sum_go_exist = 0
    month_eo = []
    for mo in range(1, 13):
        ym = y21 & np.array([int(x[5:7]) == mo for x in dts])
        E = emp_mat[:, ym]; G = np.broadcast_to(gate_day[ym], E.shape)
        CE = np.broadcast_to(cands_exist[ym], E.shape)
        nE = int(E.sum()); eo = int((E & G).sum())
        eo_none = int((E & G & ~CE).sum()); eo_exist = int((E & G & CE).sum())
        e_closed = nE - eo
        cal = int(ym.sum()); go = int(gate_day[ym].sum())
        go_none = int((gate_day[ym] & ~cands_exist[ym]).sum())
        go_exist = int((gate_day[ym] & cands_exist[ym]).sum())
        gc = cal - go
        emp_per_day = E.sum(axis=0)
        go_none_mask = gate_day[ym] & ~cands_exist[ym]
        any_emp_go = int(((emp_per_day > 0) & gate_day[ym]).sum())
        cum_eo += eo; month_eo.append(eo)
        sum_e += nE; sum_eo += eo; sum_none += eo_none; sum_exist += eo_exist
        sum_cal += cal; sum_go += go; sum_go_none += go_none; sum_go_exist += go_exist
        print(f"EMPTY1717_MONTH principal={prin} month=2021-{mo:02d} cal_days={cal} "
              f"cal_gate_open_days={go} cal_gate_open_cands_none_days={go_none} "
              f"cal_gate_open_cands_exist_days={go_exist} cal_gate_closed_days={gc} "
              f"empty_seed_days={nE} empty_gate_open={eo} share_of_2021_empty_open={eo/eo21 if eo21 else float('nan'):.4f} "
              f"cum_share_of_2021_empty_open={cum_eo/eo21 if eo21 else float('nan'):.4f} "
              f"share_of_month_empty={eo/nE if nE else float('nan'):.4f} "
              f"empty_open_cands_none={eo_none} empty_open_cands_exist={eo_exist} "
              f"share_open_cands_none={eo_none/eo if eo else float('nan'):.4f} "
              f"empty_gate_closed={e_closed} empty_cands_exist_total={int((E & CE).sum())} "
              f"cal_days_any_seed_empty_gate_open={any_emp_go} "
              f"seeds_empty_on_gate_open_cands_none_days_med={float(np.median(emp_per_day[go_none_mask])) if go_none_mask.any() else float('nan'):.1f} "
              f"min={int(emp_per_day[go_none_mask].min()) if go_none_mask.any() else -1} "
              f"max={int(emp_per_day[go_none_mask].max()) if go_none_mask.any() else -1} "
              f"empty_open_per_gate_open_cands_none_day={eo_none/go_none if go_none else float('nan'):.2f}")
    print(f"EMPTY1717_SUM principal={prin} sum_month_empty={sum_e} must={e21} sum_month_empty_open={sum_eo} "
          f"must={eo21} sum_month_open_cands_none={sum_none} sum_month_open_cands_exist={sum_exist} "
          f"sum_month_cal={sum_cal} must={cal21} sum_month_gate_open={sum_go} must={go21} "
          f"sum_month_gate_open_cands_none={sum_go_none} must={go_none21} "
          f"sum_month_gate_open_cands_exist={sum_go_exist} "
          f"match={sum_e==e21 and sum_eo==eo21 and sum_cal==cal21 and sum_go==go21 and sum_go_none==go_none21}")
    me = np.array(month_eo, float)
    print(f"EMPTY1717_DIST principal={prin} months_with_empty_open_gt0={int((me>0).sum())}/12 "
          f"months_zero={int((me==0).sum())}/12 month_empty_open_med={np.median(me):.1f} "
          f"min={int(me.min())} max={int(me.max())} hhi_month_shares={float(((me/eo21)**2).sum()) if eo21 else float('nan'):.4f} "
          f"note_calendar_order_only_no_ranking_no_month_named_as_pick")

# ---------- 1722: 2021-03 daily composition of empty gate-open 630 ----------
print("EMPTY1722_DEF scope=2021-03 only (month pre-specified by 1717/task, no month-selection "
      "inference here), all71 group, per principal, days in calendar order; "
      "empty_day/gate_day(t)=above_f[t-1]/cands_exist verbatim 1712/1717; "
      "unit=pooled seed-days (30 seeds) plus distinct calendar days; "
      "daily funnel: mask_prev_n=|mask_f[t-1]|, elig_prev_n=|elig_f[t-1]|, elig_n=|elig_f[t]|, "
      "mask_prev_traded_n=|mask_f[t-1]&traded[t]|, mask_prev_elig_n=|mask_f[t-1]&elig_f[t]|, "
      "intersect_n=|mask_f[t-1]&traded[t]&elig_f[t]| (=cand_n when gate open, computed regardless); "
      "gate-closed/cands-none by construction; description only")
# gate margin at t-1 recomputed from mret_f exactly as half_setup (lvl vs 20d MA)
_lvl = np.cumprod(1 + mret_f); _ma = pd.Series(_lvl).rolling(20).mean().values
gate_margin = np.array([_lvl[s0+i-1]/_ma[s0+i-1]-1 if np.isfinite(_ma[s0+i-1]) and _ma[s0+i-1] != 0
                        else float("nan") for i in range(e0-s0+1)])
mar = np.array([x[:7] == "2021-03" for x in dts])
mar_idx = np.where(mar)[0]
must1722 = (23, 22, 21, 1, 1, 660, 630, 630, 0, 30, 21)
for prin in (10000, 100000):
    cur, sts = strat_curves[prin]
    over_mat = np.array([sts[k]["day_overnight"] for k in range(30)])
    entry_mat = np.array([sts[k]["day_entry"] for k in range(30)])
    hold_mat = over_mat | entry_mat
    emp_mat = ~hold_mat
    E = emp_mat[:, mar]; G = np.broadcast_to(gate_day[mar], E.shape)
    CE = np.broadcast_to(cands_exist[mar], E.shape)
    cal = int(mar.sum()); go = int(gate_day[mar].sum())
    go_none = int((gate_day[mar] & ~cands_exist[mar]).sum())
    go_exist = int((gate_day[mar] & cands_exist[mar]).sum()); gc = cal - go
    nE = int(E.sum()); eo = int((E & G).sum())
    eo_none = int((E & G & ~CE).sum()); eo_exist = int((E & G & CE).sum())
    e_closed = nE - eo
    any_emp_go = int(((E.sum(axis=0) > 0) & gate_day[mar]).sum())
    got1722 = (cal, go, go_none, go_exist, gc, nE, eo, eo_none, eo_exist, e_closed, any_emp_go)
    aok = got1722 == must1722 and round(eo/1050, 4) == 0.6000 and round(eo/1384, 4) == 0.4552
    print(f"ANCHOR1722 principal={prin} month=2021-03 cal_days={cal} gate_open_days={go} "
          f"gate_open_cands_none_days={go_none} gate_open_cands_exist_days={go_exist} "
          f"gate_closed_days={gc} empty_seed_days={nE} empty_gate_open={eo} "
          f"empty_open_cands_none={eo_none} empty_open_cands_exist={eo_exist} "
          f"empty_gate_closed={e_closed} cal_days_any_seed_empty_gate_open={any_emp_go} "
          f"share_of_2021_empty_open1050={eo/1050:.4f} share_of_all_empty_open1384={eo/1384:.4f} "
          f"share_of_month_empty={eo/nE:.4f} match={aok}")
    if not aok:
        print("STOP anchor1722 mismatch; daily composition NOT read"); raise SystemExit(1)
    # daily decomposition, calendar order
    cum_eo = 0; sum_e = sum_eo = 0
    for j, i in enumerate(mar_idx):
        t = s0 + i
        seeds_empty = int(emp_mat[:, i].sum()); seeds_hold = 30 - seeds_empty
        seeds_over = int(over_mat[:, i].sum()); seeds_entry = int(entry_mat[:, i].sum())
        eo_day = seeds_empty if gate_day[i] else 0
        eo_none_day = seeds_empty if (gate_day[i] and not cands_exist[i]) else 0
        eo_exist_day = seeds_empty if (gate_day[i] and cands_exist[i]) else 0
        cum_eo += eo_day; sum_e += seeds_empty; sum_eo += eo_day
        mask_prev = mask_f[t-1]; inter = mask_prev & traded[t] & elig_f[t]
        print(f"EMPTY1722_DAY principal={prin} date={dts[i]} gate_open={int(gate_day[i])} "
              f"gate_margin_prev={gate_margin[i]:+.4f} cands_exist={int(cands_exist[i])} cand_n={int(cand_n[i])} "
              f"elig_prev_n={int(elig_f[t-1].sum())} elig_n={int(elig_f[t].sum())} "
              f"mask_prev_n={int(mask_prev.sum())} mask_prev_traded_n={int((mask_prev & traded[t]).sum())} "
              f"mask_prev_elig_n={int((mask_prev & elig_f[t]).sum())} intersect_n={int(inter.sum())} "
              f"seeds_empty={seeds_empty} seeds_holding={seeds_hold} seeds_overnight={seeds_over} "
              f"seeds_entry={seeds_entry} empty_gate_open={eo_day} empty_open_cands_none={eo_none_day} "
              f"empty_open_cands_exist={eo_exist_day} cum_empty_gate_open={cum_eo} "
              f"cum_share_of_630={cum_eo/eo:.4f} share_of_630={eo_day/eo:.4f}")
    print(f"EMPTY1722_SUM principal={prin} sum_day_empty={sum_e} must={nE} sum_day_empty_open={sum_eo} "
          f"must={eo} match={sum_e == nE and sum_eo == eo}")
    # by day-type composition
    types = [("gate_open_cands_none", gate_day[mar] & ~cands_exist[mar]),
             ("gate_open_cands_exist", gate_day[mar] & cands_exist[mar]),
             ("gate_closed", ~gate_day[mar])]
    for tname, tm in types:
        Et = E[:, tm]; dates_t = [dts[i] for i in mar_idx[tm]]
        print(f"EMPTY1722_TYPE principal={prin} type={tname} cal_days={int(tm.sum())} "
              f"seed_days_total={30*int(tm.sum())} empty_seed_days={int(Et.sum())} "
              f"holding_seed_days={int((~Et).sum())} "
              f"empty_gate_open={int(Et.sum()) if tname.startswith('gate_open') else 0} "
              f"share_of_630={(int(Et.sum())/eo if tname.startswith('gate_open') else 0.0):.4f} "
              f"share_of_month_empty={int(Et.sum())/nE:.4f} "
              f"seeds_empty_per_day_med={float(np.median(Et.sum(axis=0))) if tm.any() else float('nan'):.1f} "
              f"min={int(Et.sum(axis=0).min()) if tm.any() else -1} "
              f"max={int(Et.sum(axis=0).max()) if tm.any() else -1} "
              f"dates={','.join(dates_t) if dates_t else '-'}")
    # funnel stats over gate-open cands-none days (why candidate list empty, mechanically)
    gn_idx = mar_idx[gate_day[mar] & ~cands_exist[mar]]
    for label, vals in [
            ("elig_prev_n", [int(elig_f[s0+i-1].sum()) for i in gn_idx]),
            ("elig_n", [int(elig_f[s0+i].sum()) for i in gn_idx]),
            ("mask_prev_n", [int(mask_f[s0+i-1].sum()) for i in gn_idx]),
            ("intersect_n", [int((mask_f[s0+i-1] & traded[s0+i] & elig_f[s0+i]).sum()) for i in gn_idx]),
            ("cand_n", [int(cand_n[i]) for i in gn_idx])]:
        v = np.array(vals, float)
        print(f"EMPTY1722_FUNNEL principal={prin} scope=gate_open_cands_none_days n_days={len(v)} "
              f"field={label} med={np.median(v):.1f} min={int(v.min())} max={int(v.max())} "
              f"days_zero={int((v == 0).sum())}/{len(v)} first={int(v[0])} last={int(v[-1])}")
    # seed layer within March
    per_seed_eo = (E & G).sum(axis=1); per_seed_e = E.sum(axis=1)
    print(f"EMPTY1722_SEED principal={prin} empty_open_per_seed_med={np.median(per_seed_eo):.1f} "
          f"min={int(per_seed_eo.min())} max={int(per_seed_eo.max())} "
          f"distinct_values={sorted(set(int(x) for x in per_seed_eo))} "
          f"empty_per_seed_med={np.median(per_seed_e):.1f} min={int(per_seed_e.min())} "
          f"max={int(per_seed_e.max())} distinct_empty={sorted(set(int(x) for x in per_seed_e))} "
          f"seeds_all30_contribute={int((per_seed_eo == per_seed_eo.max()).sum())}")
    # consecutive runs (trading days) of gate-open cands-none / gate-open / empty-all-seeds
    for label, m in [("gate_open_cands_none", gate_day[mar] & ~cands_exist[mar]),
                     ("gate_open", gate_day[mar]),
                     ("all30_seeds_empty", E.sum(axis=0) == 30),
                     ("any_seed_empty_gate_open", (E.sum(axis=0) > 0) & gate_day[mar])]:
        runs = []; start = None
        for j in range(len(m) + 1):
            on = bool(m[j]) if j < len(m) else False
            if on and start is None: start = j
            if not on and start is not None:
                runs.append((dts[mar_idx[start]], dts[mar_idx[j-1]], j - start)); start = None
        print(f"EMPTY1722_RUNS principal={prin} kind={label} n_runs={len(runs)} "
              f"total_days={int(m.sum())} runs=" +
              (";".join(f"{a}..{b}({n}d)" for a, b, n in runs) if runs else "-"))

# ---------- 1727: elig subcondition binding on the 21 gate-open cands-none days ----------
print("ELIG1727_DEF elig_f(full)=elig_b=traded&(nhist>=120)&(bad60==0)&finite(r20)&finite(off60)"
      "&main&(~ISST)&finite(RAW)&(RAW>=3)&(amt_raw>0), verbatim 1722 base_elig/elig_b; "
      "signal_day s=t-1 for the 21 gate-open cands-none entry days t in 2021-03 (1722); "
      "per subcondition: pass_n=|cond| over all N, loo_n=|elig without that one cond| (leave-one-out), "
      "onlyfail_n=|pass all other conds AND fail this one| (=loo_n-elig_n); a cond is sole-binding on a day "
      "iff loo_n>0 and every other cond loo_n==0; sequential funnel in code order also printed; "
      "jump days elig on 2021-03-29/30/31 decomposed the same way; description only")
conds = [
    ("main", np.broadcast_to(main, (T, N))),
    ("traded", traded),
    ("hist_nhist_ge120", nhist >= 120),
    ("bad60_eq0", bad60 == 0),
    ("r20_finite", np.isfinite(r20)),
    ("off60_finite", np.isfinite(off60)),
    ("not_isST", ~ISST),
    ("raw_finite", np.isfinite(RAW)),
    ("raw_ge3", RAW >= 3),
    ("amt_raw_gt0", amt_raw > 0),
]
# sanity: conjunction of subconditions == elig_f exactly on all days checked below
gn_entry = [dts[i] for i in mar_idx[gate_day[mar] & ~cands_exist[mar]]]
sig_days = [days[s0+i-1] for i in mar_idx[gate_day[mar] & ~cands_exist[mar]]]
print(f"ELIG1727_SCOPE n_gate_open_cands_none_entry_days={len(gn_entry)} entry_days={','.join(gn_entry)}")
print(f"ELIG1727_SCOPE signal_days={','.join(sig_days)} panel_start={days[0]}")
def elig_decomp(day):
    s = days.index(day)
    full = np.ones(N, bool)
    for _, c in conds: full &= c[s]
    assert (full == elig_f[s]).all(), f"subcond conjunction != elig_f on {day}"
    rows = []
    for name, c in conds:
        loo = np.ones(N, bool)
        for n2, c2 in conds:
            if n2 != name: loo &= c2[s]
        rows.append((name, int(c[s].sum()), int(loo.sum()), int((loo & ~c[s]).sum())))
    # sequential funnel in code order
    cur_m = np.ones(N, bool); seq = [("start_all", N)]
    for name, c in conds:
        cur_m &= c[s]; seq.append((name, int(cur_m.sum())))
    return s, int(full.sum()), rows, seq
# anchor first
anchor_days = {}
for day in sig_days + ["2021-03-29", "2021-03-30", "2021-03-31"]:
    if day not in anchor_days:
        anchor_days[day] = elig_decomp(day)[1]
aok1727 = (len(gn_entry) == 21
           and all(anchor_days[d] == 0 for d in sig_days)
           and anchor_days["2021-03-29"] == 0
           and anchor_days["2021-03-30"] == 2521
           and anchor_days["2021-03-31"] == 2554)
print(f"ANCHOR1727 n_entry_days={len(gn_entry)} elig_signal_days_all_zero="
      f"{all(anchor_days[d]==0 for d in sig_days)} ({sum(1 for d in sig_days if anchor_days[d]==0)}/{len(sig_days)}) "
      f"elig_2021-03-29={anchor_days['2021-03-29']} elig_2021-03-30={anchor_days['2021-03-30']} must=2521 "
      f"elig_2021-03-31={anchor_days['2021-03-31']} must=2554 match={aok1727}")
if not aok1727:
    print("STOP anchor1727 mismatch; subcondition binding NOT read"); raise SystemExit(1)
# per signal day
sole_counts = {name: 0 for name, _ in conds}
for entry_day, sig_day in zip(gn_entry, sig_days):
    s, en, rows, seq = elig_decomp(sig_day)
    loo_pos = [r[0] for r in rows if r[2] > 0]
    sole = loo_pos[0] if len(loo_pos) == 1 else ("none" if not loo_pos else "multiple:"+",".join(loo_pos))
    if len(loo_pos) == 1: sole_counts[loo_pos[0]] += 1
    print(f"ELIG1727_DAY entry_day={entry_day} signal_day={sig_day} panel_idx={s} elig_n={en} "
          f"nhist_max={int(nhist[s].max())} nhist_ge120_n={int((nhist[s]>=120).sum())} "
          f"nhist_ge100_n={int((nhist[s]>=100).sum())} sole_binding={sole} loo_positive={','.join(loo_pos) if loo_pos else '-'}")
    for name, pass_n, loo_n, onlyfail_n in rows:
        print(f"ELIG1727_COND signal_day={sig_day} cond={name} pass_n={pass_n} fail_n={N-pass_n} "
              f"loo_elig_without_cond_n={loo_n} onlyfail_n={onlyfail_n}")
    print(f"ELIG1727_SEQ signal_day={sig_day} " + " ".join(f"{n}={v}" for n, v in seq))
print("ELIG1727_SOLE_SUMMARY " + " ".join(f"{k}={v}/21" for k, v in sole_counts.items()))
# aggregate over 21 signal days per cond
for name, _ in conds:
    pass_ns, loo_ns, of_ns = [], [], []
    for sig_day in sig_days:
        _, _, rows, _ = elig_decomp(sig_day)
        r = [x for x in rows if x[0] == name][0]
        pass_ns.append(r[1]); loo_ns.append(r[2]); of_ns.append(r[3])
    print(f"ELIG1727_AGG cond={name} pass_n_min={min(pass_ns)} pass_n_max={max(pass_ns)} "
          f"loo_n_min={min(loo_ns)} loo_n_max={max(loo_ns)} loo_positive_days={sum(1 for v in loo_ns if v>0)}/21 "
          f"onlyfail_min={min(of_ns)} onlyfail_max={max(of_ns)}")
# jump decomposition 03-29 -> 03-30 -> 03-31
for day in ["2021-03-29", "2021-03-30", "2021-03-31"]:
    s, en, rows, seq = elig_decomp(day)
    print(f"ELIG1727_JUMP day={day} panel_idx={s} elig_n={en} nhist_max={int(nhist[s].max())} "
          f"nhist_ge120_n={int((nhist[s]>=120).sum())} nhist_eq119_n={int((nhist[s]==119).sum())} "
          f"nhist_eq120_n={int((nhist[s]==120).sum())}")
    for name, pass_n, loo_n, onlyfail_n in rows:
        print(f"ELIG1727_JUMP_COND day={day} cond={name} pass_n={pass_n} loo_n={loo_n} onlyfail_n={onlyfail_n}")
    print(f"ELIG1727_JUMP_SEQ day={day} " + " ".join(f"{n}={v}" for n, v in seq))
# nhist threshold crossing: first day any / >=1000 stocks reach nhist>=120, around March
ge120 = (nhist >= 120).sum(axis=1)
first_any = next((days[t] for t in range(T) if ge120[t] > 0), "-")
print(f"ELIG1727_HIST panel_start={days[0]} first_day_nhist_ge120_any={first_any} "
      f"count_that_day={int(ge120[days.index(first_any)]) if first_any!='-' else -1} "
      f"nhist_max_2021-03-29={int(nhist[days.index('2021-03-29')].max())} "
      f"nhist_max_2021-03-30={int(nhist[days.index('2021-03-30')].max())} "
      f"note_nhist_is_cumsum_traded_from_panel_start_so_threshold_is_panel_warmup_by_construction")
# ---------- 1732: full-period hist-bound empty seed-day composition ----------
print("HIST1732_DEF window entry days t in 2021-01-04..2026-11-30 (1431d), signal day s=t-1; "
      "empty_day/gate_day(t)=above_f[t-1]/cands_exist verbatim 1712/1717/1722; "
      "hist_sole_bound_signal_day: elig_f[s]==0 AND onlyfail_hist>0 AND onlyfail of other 9 conds all 0 "
      "(1727 sole-binding criterion, loo_c=elig_n+onlyfail_c); classes per entry day: "
      "hist_sole_bound / eligprev_zero_other / eligprev_positive; unit=pooled seed-days (30 seeds) "
      "plus distinct calendar days, per principal; 1727 March 630 = gate-open subset of hist-bound "
      "empty seed-days in 2021-03; calendar order only, no month picking/ranking, no rule/gate/threshold "
      "change, no parameter scan, description only")
# per-day elig subcondition onlyfail counts over full panel (vectorized 1727 criterion)
_fail = np.zeros((T, N), dtype=np.int16)
for _nm, _c in conds:
    _fail += (~np.asarray(_c)).astype(np.int16)
elig_n_day = elig_f.sum(axis=1)
assert ((_fail == 0).sum(axis=1) == elig_n_day).all(), "subcond conjunction != elig_f (full panel)"
onlyfail_day = {}
pass_n_day = {}
for _nm, _c in conds:
    _ca = np.asarray(_c)
    onlyfail_day[_nm] = ((_fail == 1) & (~_ca)).sum(axis=1)
    pass_n_day[_nm] = _ca.sum(axis=1)
sig_idx = np.arange(s0 - 1, e0)          # signal panel idx for each window entry day
assert len(sig_idx) == len(dts) == e0 - s0 + 1
elig_prev_n = elig_n_day[sig_idx]
_hist_of = onlyfail_day["hist_nhist_ge120"][sig_idx]
_other_of = sum(onlyfail_day[nm][sig_idx] for nm, _ in conds if nm != "hist_nhist_ge120")
hist_bound = (elig_prev_n == 0) & (_hist_of > 0) & (_other_of == 0)
eligprev_zero_other = (elig_prev_n == 0) & (~hist_bound)
eligprev_pos = elig_prev_n > 0
hist_pass_zero_sig = pass_n_day["hist_nhist_ge120"][sig_idx] == 0
cls_masks = [("hist_sole_bound", hist_bound),
             ("eligprev_zero_other", eligprev_zero_other),
             ("eligprev_positive", eligprev_pos)]
emp_mats = {}
for prin in (10000, 100000):
    _cur, _sts = strat_curves[prin]
    emp_mats[prin] = ~np.array([_sts[k]["day_overnight"] | _sts[k]["day_entry"] for k in range(30)])
# anchor first: 1712/1717/1722/1727 known totals recomputed here; stop on mismatch
_aok1732 = True
for prin in (10000, 100000):
    E = emp_mats[prin]; G = np.broadcast_to(gate_day, E.shape)
    CE = np.broadcast_to(cands_exist, E.shape)
    mar_m = np.array([x[:7] == "2021-03" for x in dts])
    y21_m = day_year == 2021
    got = (int(E.sum()), int((E & G).sum()), int((E & G & ~CE).sum()), int((E & G & CE).sum()),
           int((E[:, mar_m] & G[:, mar_m]).sum()),
           int(E[:, y21_m].sum()), int((E[:, y21_m] & G[:, y21_m]).sum()))
    must = (12466, 1384, 1380, 4, 630, 2760, 1050)
    ok = got == must; _aok1732 &= ok
    print(f"ANCHOR1732 principal={prin} empty_total={got[0]} empty_gate_open={got[1]} "
          f"empty_open_cands_none={got[2]} empty_open_cands_exist={got[3]} "
          f"march2021_empty_gate_open={got[4]} empty_2021={got[5]} empty_gate_open_2021={got[6]} "
          f"must={must} match={ok}")
_aok1732 &= (sole_counts["hist_nhist_ge120"] == 21
             and all(sole_counts[nm] == 0 for nm, _ in conds if nm != "hist_nhist_ge120")
             and anchor_days["2021-03-29"] == 0 and anchor_days["2021-03-30"] == 2521
             and anchor_days["2021-03-31"] == 2554)
print(f"ANCHOR1732_1727 sole_hist={sole_counts['hist_nhist_ge120']}/21 sole_others_all_zero="
      f"{all(sole_counts[nm]==0 for nm,_ in conds if nm!='hist_nhist_ge120')} "
      f"elig_2021-03-29={anchor_days['2021-03-29']} elig_2021-03-30={anchor_days['2021-03-30']} "
      f"elig_2021-03-31={anchor_days['2021-03-31']} match={_aok1732}")
if not _aok1732:
    print("STOP anchor1732 mismatch; full-period composition NOT read"); raise SystemExit(1)
# scope / contiguity / off-by-one (signal-day vs entry-day elig zero)
hb_idx = np.where(hist_bound)[0]
ez_idx = np.where(elig_prev_n == 0)[0]
hpz_idx = np.where(hist_pass_zero_sig)[0]
elig_entry_n = elig_n_day[s0:e0 + 1]
eez_idx = np.where(elig_entry_n == 0)[0]
def _span(idx):
    return (f"{dts[idx[0]]}..{dts[idx[-1]]}" if len(idx) else "-")
print(f"HIST1732_SCOPE window={dts[0]}..{dts[-1]} cal_days={len(dts)} seed_days_total={30*len(dts)} "
      f"hist_sole_bound_entry_days={int(hist_bound.sum())} span={_span(hb_idx)} "
      f"signal_span={days[sig_idx[hb_idx[0]]]}..{days[sig_idx[hb_idx[-1]]]} "
      f"contiguous_from_window_start={bool(len(hb_idx) and hb_idx[0]==0 and (np.diff(hb_idx)==1).all())} "
      f"eligprev_zero_entry_days={int((elig_prev_n==0).sum())} span={_span(ez_idx)} "
      f"eligprev_zero_other_days={int(eligprev_zero_other.sum())} "
      f"hist_pass_zero_signal_entry_days={int(hist_pass_zero_sig.sum())} span={_span(hpz_idx)} "
      f"eligprev_positive_entry_days={int(eligprev_pos.sum())} span={_span(np.where(eligprev_pos)[0])} "
      f"eligprev_n_post_min={int(elig_prev_n[eligprev_pos].min())} "
      f"eligprev_n_post_med={float(np.median(elig_prev_n[eligprev_pos])):.1f} "
      f"elig_entry_zero_days={int((elig_entry_n==0).sum())} span={_span(eez_idx)} "
      f"note_entry_day_elig_zero_ends_one_day_before_signal_bound_entry_span_by_construction")
print(f"HIST1732_IDENTICAL_PRINCIPALS empty_matrix_diff_seed_days="
      f"{int((emp_mats[10000]!=emp_mats[100000]).sum())} of {emp_mats[10000].size}")
# subcondition ranges over all hist-bound signal days (1727 criterion, full warmup span)
for nm, _ in conds:
    pn = pass_n_day[nm][sig_idx[hb_idx]]; of = onlyfail_day[nm][sig_idx[hb_idx]]
    print(f"HIST1732_COND cond={nm} n_signal_days={len(hb_idx)} pass_n_min={int(pn.min())} "
          f"pass_n_max={int(pn.max())} onlyfail_min={int(of.min())} onlyfail_max={int(of.max())} "
          f"loo_min={int(of.min())} loo_max={int(of.max())} loo_positive_days={int((of>0).sum())}/{len(hb_idx)} "
          f"note_loo_equals_onlyfail_because_elig_prev_zero")
_nhmax = nhist[sig_idx[hb_idx]].max(axis=1)
print(f"HIST1732_NHIST signal_nhist_max_first={int(_nhmax[0])} last={int(_nhmax[-1])} "
      f"min={int(_nhmax.min())} max={int(_nhmax.max())} hist_pass_n_all_zero="
      f"{bool((pass_n_day['hist_nhist_ge120'][sig_idx[hb_idx]]==0).all())}")
# class x gate x cands composition of empty seed-days, per principal
for prin in (10000, 100000):
    E = emp_mats[prin]; G = np.broadcast_to(gate_day, E.shape)
    CE = np.broadcast_to(cands_exist, E.shape)
    tot_e = int(E.sum()); tot_eo = int((E & G).sum()); tot_eon = int((E & G & ~CE).sum())
    for cname, cm in cls_masks:
        Ec = E[:, cm]; Gc = G[:, cm]; CEc = CE[:, cm]
        n_e = int(Ec.sum()); n_eo = int((Ec & Gc).sum())
        n_eon = int((Ec & Gc & ~CEc).sum()); n_eoe = int((Ec & Gc & CEc).sum())
        n_ec = n_e - n_eo
        print(f"HIST1732_CLASS principal={prin} class={cname} cal_days={int(cm.sum())} "
              f"seed_days_total={30*int(cm.sum())} empty_seed_days={n_e} "
              f"share_of_all_empty={n_e/tot_e:.4f} share_of_all_seed_days={n_e/E.size:.4f} "
              f"holding_seed_days={30*int(cm.sum())-n_e} "
              f"empty_gate_open={n_eo} share_of_all_empty_gate_open={n_eo/tot_eo:.4f} "
              f"empty_open_cands_none={n_eon} share_of_all_empty_open_cands_none={n_eon/tot_eon:.4f} "
              f"empty_open_cands_exist={n_eoe} empty_gate_closed={n_ec} "
              f"share_of_all_empty_gate_closed={n_ec/(tot_e-tot_eo):.4f} "
              f"p_gate_open_given_empty_in_class={n_eo/n_e if n_e else float('nan'):.4f} "
              f"cal_gate_open_days={int(gate_day[cm].sum())} cal_gate_closed_days={int((~gate_day[cm]).sum())} "
              f"cal_gate_open_cands_none_days={int((gate_day[cm] & ~cands_exist[cm]).sum())} "
              f"cal_gate_open_cands_exist_days={int((gate_day[cm] & cands_exist[cm]).sum())} "
              f"seeds_empty_per_day_med={float(np.median(Ec.sum(axis=0))) if cm.any() else float('nan'):.1f} "
              f"min={int(Ec.sum(axis=0).min()) if cm.any() else -1} "
              f"max={int(Ec.sum(axis=0).max()) if cm.any() else -1} "
              f"days_all30_empty={int((Ec.sum(axis=0)==30).sum())} "
              f"days_any_empty={int((Ec.sum(axis=0)>0).sum())}")
    # identity: classes partition empty totals
    parts = [int(E[:, cm].sum()) for _, cm in cls_masks]
    parts_eo = [int((E[:, cm] & G[:, cm]).sum()) for _, cm in cls_masks]
    print(f"HIST1732_IDENTITY principal={prin} class_empty_sum={sum(parts)} must={tot_e} "
          f"class_empty_open_sum={sum(parts_eo)} must={tot_eo} "
          f"match={sum(parts)==tot_e and sum(parts_eo)==tot_eo}")
    # gate-open cands-none calendar-day layer: hist-bound vs post
    gon = gate_day & ~cands_exist
    for cname, cm in cls_masks:
        m = gon & cm; per_day = E[:, m].sum(axis=0) if m.any() else np.array([], dtype=int)
        print(f"HIST1732_GON principal={prin} class={cname} cal_gate_open_cands_none_days={int(m.sum())} "
              f"share_of_all_gon_days={int(m.sum())/int(gon.sum()):.4f} "
              f"empty_seed_days={int(per_day.sum())} "
              f"seeds_empty_per_day_med={float(np.median(per_day)) if len(per_day) else float('nan'):.1f} "
              f"min={int(per_day.min()) if len(per_day) else -1} max={int(per_day.max()) if len(per_day) else -1} "
              f"days_all30_empty={int((per_day==30).sum())} days_any_empty={int((per_day>0).sum())} "
              f"days_zero_empty={int((per_day==0).sum())}")
    # yearly composition (calendar order)
    for y in years:
        ym = day_year == y
        Ey = E[:, ym]; Gy = G[:, ym]
        hb_y = ym & hist_bound; post_y = ym & eligprev_pos
        print(f"HIST1732_YEAR principal={prin} year={y} cal_days={int(ym.sum())} "
              f"hist_bound_cal_days={int(hb_y.sum())} empty_seed_days={int(Ey.sum())} "
              f"hist_bound_empty={int(E[:, hb_y].sum())} post_empty={int(E[:, post_y].sum())} "
              f"empty_gate_open={int((Ey & Gy).sum())} "
              f"hist_bound_empty_gate_open={int((E[:, hb_y] & G[:, hb_y]).sum())} "
              f"post_empty_gate_open={int((E[:, post_y] & G[:, post_y]).sum())} "
              f"hist_share_of_year_empty={int(E[:, hb_y].sum())/int(Ey.sum()) if Ey.sum() else float('nan'):.4f} "
              f"hist_share_of_year_empty_open={int((E[:, hb_y] & G[:, hb_y]).sum())/int((Ey & Gy).sum()) if (Ey & Gy).sum() else float('nan'):.4f}")
    # monthly composition (calendar order only, no ranking/picking)
    for m in months:
        mmask = np.array([x[:7] == m for x in dts])
        Em = E[:, mmask]; Gm = G[:, mmask]; hb_m = mmask & hist_bound
        print(f"HIST1732_MONTH principal={prin} month={m} cal_days={int(mmask.sum())} "
              f"hist_bound_cal_days={int(hb_m.sum())} empty_seed_days={int(Em.sum())} "
              f"hist_bound_empty={int(E[:, hb_m].sum())} empty_gate_open={int((Em & Gm).sum())} "
              f"hist_bound_empty_gate_open={int((E[:, hb_m] & G[:, hb_m]).sum())}")
    # seed layer
    per_seed_hist = E[:, hist_bound].sum(axis=1); per_seed_post = E[:, eligprev_pos].sum(axis=1)
    per_seed_hist_open = (E[:, hist_bound] & G[:, hist_bound]).sum(axis=1)
    per_seed_tot = E.sum(axis=1)
    print(f"HIST1732_SEED principal={prin} hist_empty_per_seed_med={float(np.median(per_seed_hist)):.1f} "
          f"min={int(per_seed_hist.min())} max={int(per_seed_hist.max())} "
          f"distinct={sorted(set(int(x) for x in per_seed_hist))} "
          f"hist_open_per_seed_med={float(np.median(per_seed_hist_open)):.1f} "
          f"min={int(per_seed_hist_open.min())} max={int(per_seed_hist_open.max())} "
          f"post_empty_per_seed_med={float(np.median(per_seed_post)):.1f} "
          f"min={int(per_seed_post.min())} max={int(per_seed_post.max())} "
          f"total_empty_per_seed_med={float(np.median(per_seed_tot)):.1f} "
          f"min={int(per_seed_tot.min())} max={int(per_seed_tot.max())} "
          f"hist_share_per_seed_med={float(np.median(per_seed_hist/per_seed_tot)):.4f}")
# daily hist-bound span (calendar order, principal-independent class; both principals shown)
for i in hb_idx:
    s = sig_idx[i]
    print(f"HIST1732_DAY entry_day={dts[i]} signal_day={days[s]} gate_open={int(gate_day[i])} "
          f"cands_exist={int(cands_exist[i])} cand_n={int(cand_n[i])} elig_prev_n={int(elig_prev_n[i])} "
          f"elig_n={int(elig_entry_n[i])} nhist_max_signal={int(nhist[s].max())} "
          f"hist_pass_n_signal={int(pass_n_day['hist_nhist_ge120'][s])} "
          f"onlyfail_hist_signal={int(onlyfail_day['hist_nhist_ge120'][s])} "
          f"seeds_empty_1w={int(emp_mats[10000][:, i].sum())} "
          f"seeds_empty_10w={int(emp_mats[100000][:, i].sum())}")
# first post-warmup days for the release boundary
for i in range(int(hb_idx[-1]) + 1, min(int(hb_idx[-1]) + 4, len(dts))):
    s = sig_idx[i]
    print(f"HIST1732_RELEASE entry_day={dts[i]} signal_day={days[s]} gate_open={int(gate_day[i])} "
          f"cands_exist={int(cands_exist[i])} cand_n={int(cand_n[i])} elig_prev_n={int(elig_prev_n[i])} "
          f"elig_n={int(elig_entry_n[i])} seeds_empty_1w={int(emp_mats[10000][:, i].sum())} "
          f"seeds_empty_10w={int(emp_mats[100000][:, i].sum())}")

# ---------- 1737: post-warmup empty gate-open 454, year x candidate composition ----------
print("POST1737_DEF post_warmup=eligprev_positive (signal-day elig_prev>0, 1732 class verbatim, "
      "entry days 2021-03-31..2026-11-30); object=empty seed-days with gate_day(t)=above_f[t-1] open "
      "within post-warmup; composed by calendar year x cands_exist(t), plus contributing calendar "
      "days and per-seed counts; unit=pooled seed-days (30 seeds) plus distinct calendar days, "
      "per principal; calendar order only, no month picking/ranking, no rule/gate/threshold change, "
      "no parameter scan, description only")
# anchor first: 1732 totals and 1384-930=454 recomputed directly; stop on mismatch
_aok1737=True
for prin in (10000,100000):
    E=emp_mats[prin]; G=np.broadcast_to(gate_day,E.shape); CE=np.broadcast_to(cands_exist,E.shape)
    HB=np.broadcast_to(hist_bound,E.shape); PO=np.broadcast_to(eligprev_pos,E.shape)
    got=(int(E.sum()),int((E&G).sum()),int((E&HB).sum()),int((E&G&HB).sum()),
         int((E&G&PO).sum()),int((E&G&PO&~CE).sum()),int((E&G&PO&CE).sum()),
         int((E&PO).sum()),int(hist_bound.sum()),int(eligprev_pos.sum()))
    must=(12466,1384,1710,930,454,450,4,10756,57,1374)
    ok=(got==must) and (got[1]-got[3]==got[4]==454)
    _aok1737&=ok
    print(f"ANCHOR1737 principal={prin} empty_total={got[0]} empty_gate_open={got[1]} "
          f"hist_empty={got[2]} hist_empty_gate_open={got[3]} post_empty_gate_open={got[4]} "
          f"diff_1384_minus_930={got[1]-got[3]} post_open_cands_none={got[5]} "
          f"post_open_cands_exist={got[6]} post_empty={got[7]} hist_days={got[8]} post_days={got[9]} "
          f"must={must} match={ok}")
if not _aok1737:
    print("STOP anchor1737 mismatch; post-warmup composition NOT read"); raise SystemExit(1)
print(f"POST1737_IDENTICAL_PRINCIPALS empty_matrix_diff_seed_days="
      f"{int((emp_mats[10000]!=emp_mats[100000]).sum())} of {emp_mats[10000].size}")
for prin in (10000,100000):
    E=emp_mats[prin]; G=np.broadcast_to(gate_day,E.shape); CE=np.broadcast_to(cands_exist,E.shape)
    PO=np.broadcast_to(eligprev_pos,E.shape)
    post=E[:,eligprev_pos]; post_g=gate_day[eligprev_pos]; post_ce=cands_exist[eligprev_pos]
    post_year=day_year[eligprev_pos]; post_dts=[d for d,m in zip(dts,eligprev_pos) if m]
    post_candn=cand_n[eligprev_pos]; post_eligprev=elig_prev_n[eligprev_pos]
    eo=int((E&G&PO).sum()); eon=int((E&G&PO&~CE).sum()); eoe=int((E&G&PO&CE).sum())
    per_day_open=np.where(post_g,post.sum(axis=0),0)
    contrib=per_day_open>0
    print(f"POST1737_SCOPE principal={prin} post_cal_days={int(eligprev_pos.sum())} "
          f"span={post_dts[0]}..{post_dts[-1]} post_seed_days={30*int(eligprev_pos.sum())} "
          f"post_empty={int(post.sum())} post_empty_gate_open={eo} share_of_all_empty_gate_open={eo/1384:.4f} "
          f"p_gate_open_given_post_empty={eo/int(post.sum()):.4f} "
          f"cal_gate_open_days={int(post_g.sum())} cal_gate_open_cands_none_days={int((post_g&~post_ce).sum())} "
          f"cal_gate_open_cands_exist_days={int((post_g&post_ce).sum())} cal_gate_closed_days={int((~post_g).sum())} "
          f"contributing_cal_days_any_seed={int(contrib.sum())} contributing_all30={int((per_day_open==30).sum())} "
          f"contributing_partial={int(((per_day_open>0)&(per_day_open<30)).sum())} "
          f"gate_open_days_zero_empty={int(((per_day_open==0)&post_g).sum())}")
    for cname,cm_day in (("cands_none",post_g&~post_ce),("cands_exist",post_g&post_ce)):
        n=int(post[:,cm_day].sum()); pd_=post[:,cm_day].sum(axis=0)
        cn=post_candn[cm_day]
        print(f"POST1737_CAND principal={prin} cand={cname} empty_gate_open_seed_days={n} "
              f"share_of_post454={n/eo:.4f} cal_gate_open_days={int(cm_day.sum())} "
              f"contributing_days_any={int((pd_>0).sum())} contributing_all30={int((pd_==30).sum())} "
              f"contributing_partial={int(((pd_>0)&(pd_<30)).sum())} zero_empty_days={int((pd_==0).sum())} "
              f"seeds_empty_per_contributing_day_med={float(np.median(pd_[pd_>0])) if (pd_>0).any() else float('nan'):.1f} "
              f"min={int(pd_[pd_>0].min()) if (pd_>0).any() else -1} max={int(pd_[pd_>0].max()) if (pd_>0).any() else -1} "
              f"cand_n_on_contributing_days={sorted(set(int(x) for x in cn[pd_>0]))} "
              f"cand_n_med_contributing={float(np.median(cn[pd_>0])) if (pd_>0).any() else float('nan'):.1f}")
    # year x candidate (calendar order)
    ysum=ysum_none=ysum_exist=0
    for y in years:
        ym=post_year==y
        Ey=post[:,ym]; gy=post_g[ym]; cey=post_ce[ym]
        n=int(Ey[:,gy].sum()); nn=int(Ey[:,gy&~cey].sum()); ne=int(Ey[:,gy&cey].sum())
        ysum+=n; ysum_none+=nn; ysum_exist+=ne
        pd_y=np.where(gy,Ey.sum(axis=0),0)
        print(f"POST1737_YEAR principal={prin} year={y} post_cal_days={int(ym.sum())} "
              f"cal_gate_open_days={int(gy.sum())} cal_gate_open_cands_none_days={int((gy&~cey).sum())} "
              f"cal_gate_open_cands_exist_days={int((gy&cey).sum())} post_empty_seed_days={int(Ey.sum())} "
              f"post_empty_gate_open={n} share_of_post454={n/eo:.4f} "
              f"p_gate_open_given_post_empty_year={n/int(Ey.sum()) if Ey.sum() else float('nan'):.4f} "
              f"open_cands_none={nn} share_none_of_year_open={nn/n if n else float('nan'):.4f} "
              f"open_cands_exist={ne} contributing_days_any={int((pd_y>0).sum())} "
              f"contributing_all30={int((pd_y==30).sum())} contributing_partial={int(((pd_y>0)&(pd_y<30)).sum())} "
              f"contributing_none_days={int(((pd_y>0)&~cey).sum())} contributing_exist_days={int(((pd_y>0)&cey).sum())}")
    print(f"POST1737_YEAR_SUM principal={prin} sum_year={ysum} must={eo} sum_none={ysum_none} must={eon} "
          f"sum_exist={ysum_exist} must={eoe} match={ysum==eo and ysum_none==eon and ysum_exist==eoe}")
    # seed layer
    per_seed=(E&G&PO).sum(axis=1); per_seed_none=(E&G&PO&~CE).sum(axis=1); per_seed_exist=(E&G&PO&CE).sum(axis=1)
    print(f"POST1737_SEED principal={prin} post_open_per_seed_med={float(np.median(per_seed)):.1f} "
          f"min={int(per_seed.min())} max={int(per_seed.max())} distinct={sorted(set(int(x) for x in per_seed))} "
          f"none_per_seed_med={float(np.median(per_seed_none)):.1f} min={int(per_seed_none.min())} max={int(per_seed_none.max())} "
          f"exist_per_seed_med={float(np.median(per_seed_exist)):.1f} min={int(per_seed_exist.min())} max={int(per_seed_exist.max())} "
          f"seeds_with_exist={int((per_seed_exist>0).sum())}/30")
    # contributing calendar days, calendar order (principal 10000 only printed once below via guard)
    if prin==10000:
        for j in np.where(contrib)[0]:
            print(f"POST1737_DAY entry_day={post_dts[j]} year={int(post_year[j])} cands_exist={int(post_ce[j])} "
                  f"cand_n={int(post_candn[j])} elig_prev_n={int(post_eligprev[j])} "
                  f"seeds_empty={int(per_day_open[j])} seeds_empty_10w={int(emp_mats[100000][:,eligprev_pos][:,j].sum())}")

# ---------- 1742: the 17 post-warmup contributing days, day-by-day composition ----------
print("DAYS1742_DEF object=the 17 contributing calendar days of 1737 post-warmup (elig_prev>0) "
      "empty gate-open 454 seed-days (entry days with >=1 empty seed and gate_day(t)=above_f[t-1] "
      "open); per day: empty seeds (both principals), cands_exist/cand_n, gate_open/gate_margin_prev "
      "(lvl/20dMA-1 at t-1, 1722 caliber), elig_prev_n, share_of_454, cumulative, share_of_year; "
      "plus year composition, consecutive-trading-day runs (window index diff==1), and "
      "cands_none 15d vs cands_exist 2d contrast; calendar order only, no month picking/ranking, "
      "no rule/gate/threshold change, no parameter scan, description only")
# anchor first: 1737 totals + exact 17 dates + yearly 120/4/0/210/0/120; stop on mismatch
_idx1742 = np.where(eligprev_pos & gate_day & (emp_mats[10000].sum(axis=0) > 0))[0]
_dates1742 = [dts[i] for i in _idx1742]
_must_dates1742 = ["2021-08-10", "2021-09-09", "2021-11-10", "2021-11-11",
                   "2022-05-16", "2022-11-02",
                   "2024-02-23", "2024-02-26", "2024-02-27", "2024-02-28",
                   "2024-02-29", "2024-03-01", "2024-03-04",
                   "2026-08-03", "2026-11-11", "2026-11-12", "2026-11-13"]
_aok1742 = True
for prin in (10000, 100000):
    E = emp_mats[prin]; G = np.broadcast_to(gate_day, E.shape)
    CE = np.broadcast_to(cands_exist, E.shape)
    HB = np.broadcast_to(hist_bound, E.shape); PO = np.broadcast_to(eligprev_pos, E.shape)
    got = (int(E.sum()), int((E & G).sum()), int((E & G & HB).sum()),
           int((E & G & PO).sum()), int((E & G & PO & ~CE).sum()),
           int((E & G & PO & CE).sum()),
           tuple(int(E[:, eligprev_pos & gate_day & (day_year == y)].sum()) for y in years))
    must = (12466, 1384, 930, 454, 450, 4, (120, 4, 0, 210, 0, 120))
    ok = (got == must) and (got[1] - got[2] == got[3] == 454) and (_dates1742 == _must_dates1742)
    _aok1742 &= ok
    print(f"ANCHOR1742 principal={prin} empty_total={got[0]} empty_gate_open={got[1]} "
          f"hist_empty_gate_open={got[2]} post_empty_gate_open={got[3]} "
          f"diff_1384_minus_930={got[1]-got[2]} post_open_cands_none={got[4]} "
          f"post_open_cands_exist={got[5]} post_open_by_year={got[6]} "
          f"contributing_days={len(_dates1742)} dates_match_1737={_dates1742 == _must_dates1742} "
          f"must={must} match={ok}")
if not _aok1742:
    print("STOP anchor1742 mismatch; 17-day composition NOT read"); raise SystemExit(1)
# consecutive-trading-day runs among the 17 (window index diff==1)
_runs1742 = []
for i in _idx1742:
    if _runs1742 and i == _runs1742[-1][-1] + 1:
        _runs1742[-1].append(i)
    else:
        _runs1742.append([i])
_run_of1742 = {}
for r, run in enumerate(_runs1742, 1):
    for pos, i in enumerate(run, 1):
        _run_of1742[i] = (r, pos, len(run))
_year_tot1742 = {y: int(emp_mats[10000][:, eligprev_pos & gate_day & (day_year == y)].sum())
                 for y in years}
_cum1742 = 0; _prev_i1742 = None
for k, i in enumerate(_idx1742, 1):
    t = s0 + i
    se1 = int(emp_mats[10000][:, i].sum()); se10 = int(emp_mats[100000][:, i].sum())
    _cum1742 += se1
    r, pos, rlen = _run_of1742[i]
    gap = -1 if _prev_i1742 is None else int(i - _prev_i1742)
    _prev_i1742 = i
    print(f"DAYS1742_DAY seq={k}/17 entry_day={dts[i]} signal_day={days[t-1]} year={int(day_year[i])} "
          f"seeds_empty={se1} seeds_empty_10w={se10} seeds_holding={30-se1} "
          f"cands_exist={int(cands_exist[i])} cand_n={int(cand_n[i])} "
          f"gate_open={int(gate_day[i])} gate_margin_prev={gate_margin[i]:+.4f} "
          f"elig_prev_n={int(elig_prev_n[i])} elig_n={int(elig_f[t].sum())} "
          f"mask_prev_n={int(mask_f[t-1].sum())} "
          f"share_of_454={se1/454:.4f} cum_seed_days={_cum1742} cum_share_of_454={_cum1742/454:.4f} "
          f"share_of_year_open={se1/_year_tot1742[int(day_year[i])]:.4f} "
          f"run_id={r}/{len(_runs1742)} run_pos={pos}/{rlen} gap_td_since_prev_contrib={gap}")
print(f"DAYS1742_SUM sum_day_seeds_empty={_cum1742} must=454 n_days={len(_idx1742)} "
      f"match={_cum1742 == 454 and len(_idx1742) == 17}")
# year composition of the 17
for y in years:
    ii = [i for i in _idx1742 if day_year[i] == y]
    n = sum(int(emp_mats[10000][:, i].sum()) for i in ii)
    nn = sum(int(emp_mats[10000][:, i].sum()) for i in ii if not cands_exist[i])
    ne = n - nn
    print(f"DAYS1742_YEAR year={y} contrib_days={len(ii)} dates={[dts[i] for i in ii]} "
          f"seed_days={n} share_of_454={n/454:.4f} cands_none_seed_days={nn} "
          f"cands_exist_seed_days={ne} none_days={sum(1 for i in ii if not cands_exist[i])} "
          f"exist_days={sum(1 for i in ii if cands_exist[i])} "
          f"runs_touching={sorted(set(_run_of1742[i][0] for i in ii))}")
# run (string) composition
for r, run in enumerate(_runs1742, 1):
    n = sum(int(emp_mats[10000][:, i].sum()) for i in run)
    print(f"DAYS1742_RUN run_id={r}/{len(_runs1742)} span={dts[run[0]]}..{dts[run[-1]]} "
          f"n_trading_days={len(run)} dates={[dts[i] for i in run]} seed_days={n} "
          f"share_of_454={n/454:.4f} cands_exist_days={sum(1 for i in run if cands_exist[i])} "
          f"seeds_empty_per_day={[int(emp_mats[10000][:, i].sum()) for i in run]}")
_run_lens1742 = [len(r) for r in _runs1742]
print(f"DAYS1742_RUN_SUM n_runs={len(_runs1742)} run_len_dist="
      f"{ {L: _run_lens1742.count(L) for L in sorted(set(_run_lens1742))} } "
      f"singleton_runs={sum(1 for L in _run_lens1742 if L == 1)} "
      f"multi_day_runs={sum(1 for L in _run_lens1742 if L > 1)} "
      f"days_in_multi_day_runs={sum(L for L in _run_lens1742 if L > 1)} "
      f"seed_days_in_multi_day_runs="
      f"{sum(int(emp_mats[10000][:, i].sum()) for run in _runs1742 if len(run) > 1 for i in run)} "
      f"share_of_454_multi="
      f"{sum(int(emp_mats[10000][:, i].sum()) for run in _runs1742 if len(run) > 1 for i in run)/454:.4f}")
# cands_none 15d vs cands_exist 2d contrast
for cname, sel in (("cands_none", [i for i in _idx1742 if not cands_exist[i]]),
                   ("cands_exist", [i for i in _idx1742 if cands_exist[i]])):
    n = sum(int(emp_mats[10000][:, i].sum()) for i in sel)
    ep = [int(elig_prev_n[i]) for i in sel]; gm = [float(gate_margin[i]) for i in sel]
    cn = [int(cand_n[i]) for i in sel]; se = [int(emp_mats[10000][:, i].sum()) for i in sel]
    print(f"DAYS1742_CONTRAST cand={cname} days={len(sel)}/17 share_of_days={len(sel)/17:.4f} "
          f"dates={[dts[i] for i in sel]} seed_days={n} share_of_454={n/454:.4f} "
          f"seeds_empty_per_day_dist={ {v: se.count(v) for v in sorted(set(se))} } "
          f"cand_n_dist={ {v: cn.count(v) for v in sorted(set(cn))} } "
          f"elig_prev_min={min(ep)} elig_prev_med={float(np.median(ep)):.1f} elig_prev_max={max(ep)} "
          f"gate_margin_prev_min={min(gm):+.4f} gate_margin_prev_med={float(np.median(gm)):+.4f} "
          f"gate_margin_prev_max={max(gm):+.4f} "
          f"years={sorted(set(int(day_year[i]) for i in sel))} "
          f"runs={sorted(set(_run_of1742[i][0] for i in sel))} "
          f"all30_days={sum(1 for v in se if v == 30)} partial_days={sum(1 for v in se if v < 30)}")

# ---------- 1747: the 8 runs in 17 days, run-by-run composition ----------
print("RUNS1747_DEF object=the 8 consecutive-trading-day runs (window index diff==1) formed by "
      "1742's 17 post-warmup contributing days; per run: span start/end, length in trading days, "
      "seed-days (30 seeds pooled, both principals checked identical per day), share_of_454, "
      "candidate composition (cands_none/exist days and seed-days, cand_n, mask_prev_n), "
      "all30/partial days, gate_margin_prev/elig_prev_n ranges, year attribution and share of "
      "that year's post-warmup empty gate-open, gap to next run; plus multi-day (len>1) vs "
      "single-day (len==1) contrast and run x year matrix; calendar order only, no month "
      "picking/ranking, no rule/gate/threshold change, no parameter scan, description only")
# anchor first: 1742 totals + exact 8-run skeleton; stop on mismatch
_must_runs1747 = [("2021-08-10", "2021-08-10", 1, 30), ("2021-09-09", "2021-09-09", 1, 30),
                  ("2021-11-10", "2021-11-11", 2, 60), ("2022-05-16", "2022-05-16", 1, 2),
                  ("2022-11-02", "2022-11-02", 1, 2), ("2024-02-23", "2024-03-04", 7, 210),
                  ("2026-08-03", "2026-08-03", 1, 30), ("2026-11-11", "2026-11-13", 3, 90)]
_got_runs1747 = [(dts[run[0]], dts[run[-1]], len(run),
                  sum(int(emp_mats[10000][:, i].sum()) for i in run)) for run in _runs1742]
_multi1747 = [run for run in _runs1742 if len(run) > 1]
_single1747 = [run for run in _runs1742 if len(run) == 1]
_multi_sd1747 = sum(int(emp_mats[10000][:, i].sum()) for run in _multi1747 for i in run)
_single_sd1747 = sum(int(emp_mats[10000][:, i].sum()) for run in _single1747 for i in run)
_aok1747 = (_got_runs1747 == _must_runs1747 and len(_runs1742) == 8
            and len(_multi1747) == 3 and len(_single1747) == 5
            and _multi_sd1747 == 360 and _single_sd1747 == 94
            and _multi_sd1747 + _single_sd1747 == 454
            and round(_multi_sd1747/454, 4) == 0.7930
            and _cum1742 == 454 and len(_idx1742) == 17)
print(f"ANCHOR1747 n_runs={len(_runs1742)} run_skeleton={_got_runs1747} "
      f"multi_day_runs={len(_multi1747)} multi_seed_days={_multi_sd1747} "
      f"share_of_454_multi={_multi_sd1747/454:.4f} single_day_runs={len(_single1747)} "
      f"single_seed_days={_single_sd1747} share_of_454_single={_single_sd1747/454:.4f} "
      f"sum_seed_days={_multi_sd1747+_single_sd1747} must=(8 runs, multi 3/360/0.7930, single 5/94, total 454) "
      f"match={_aok1747}")
if not _aok1747:
    print("STOP anchor1747 mismatch; run composition NOT read"); raise SystemExit(1)
# per-run composition, calendar order
_cum_run1747 = 0
for r, run in enumerate(_runs1742, 1):
    se = [int(emp_mats[10000][:, i].sum()) for i in run]
    se10 = [int(emp_mats[100000][:, i].sum()) for i in run]
    n = sum(se); _cum_run1747 += n
    none_ii = [i for i in run if not cands_exist[i]]; exist_ii = [i for i in run if cands_exist[i]]
    n_none = sum(int(emp_mats[10000][:, i].sum()) for i in none_ii); n_exist = n - n_none
    cn = [int(cand_n[i]) for i in run]
    mp = [int(mask_f[s0+i-1].sum()) for i in run]
    gm = [float(gate_margin[i]) for i in run]; ep = [int(elig_prev_n[i]) for i in run]
    yrs_run = sorted(set(int(day_year[i]) for i in run))
    # year attribution: seed-days of this run inside each year / that year total
    yattr = {y: sum(int(emp_mats[10000][:, i].sum()) for i in run if day_year[i] == y)
             for y in yrs_run}
    yshare = {y: (round(yattr[y]/_year_tot1742[y], 4) if _year_tot1742[y] else None)
              for y in yrs_run}
    gap_next = -1 if r == len(_runs1742) else int(_runs1742[r][0] - run[-1])
    print(f"RUNS1747_RUN run_id={r}/8 kind={'multi' if len(run)>1 else 'single'} "
          f"span={dts[run[0]]}..{dts[run[-1]]} start={dts[run[0]]} end={dts[run[-1]]} "
          f"n_trading_days={len(run)} dates={[dts[i] for i in run]} "
          f"seed_days={n} seed_days_10w={sum(se10)} principals_identical={se==se10} "
          f"share_of_454={n/454:.4f} cum_seed_days={_cum_run1747} cum_share_of_454={_cum_run1747/454:.4f} "
          f"seeds_empty_per_day={se} seed_days_per_trading_day={n/len(run):.2f} "
          f"all30_days={sum(1 for v in se if v==30)} partial_days={sum(1 for v in se if v<30)} "
          f"cands_none_days={len(none_ii)} cands_exist_days={len(exist_ii)} "
          f"cands_none_seed_days={n_none} cands_exist_seed_days={n_exist} "
          f"share_none_of_run={n_none/n:.4f} cand_n_per_day={cn} "
          f"cand_n_dist={ {v: cn.count(v) for v in sorted(set(cn))} } mask_prev_per_day={mp} "
          f"gate_open_days={sum(1 for i in run if gate_day[i])}/{len(run)} "
          f"gate_margin_prev_min={min(gm):+.4f} med={float(np.median(gm)):+.4f} max={max(gm):+.4f} "
          f"elig_prev_min={min(ep)} med={float(np.median(ep)):.1f} max={max(ep)} "
          f"years={yrs_run} cross_year={len(yrs_run)>1} year_seed_days={yattr} "
          f"share_of_year_open={yshare} gap_td_to_next_run_start={gap_next}")
print(f"RUNS1747_SUM sum_run_seed_days={_cum_run1747} must=454 n_runs={len(_runs1742)} "
      f"n_days={sum(len(run) for run in _runs1742)} match={_cum_run1747==454}")
# multi-day vs single-day contrast
for kname, runs_sel in (("multi_day", _multi1747), ("single_day", _single1747)):
    ii = [i for run in runs_sel for i in run]
    se = [int(emp_mats[10000][:, i].sum()) for i in ii]; n = sum(se)
    lens = [len(run) for run in runs_sel]
    run_sd = [sum(int(emp_mats[10000][:, i].sum()) for i in run) for run in runs_sel]
    cn = [int(cand_n[i]) for i in ii]
    gm = [float(gate_margin[i]) for i in ii]; ep = [int(elig_prev_n[i]) for i in ii]
    n_none = sum(int(emp_mats[10000][:, i].sum()) for i in ii if not cands_exist[i])
    print(f"RUNS1747_CONTRAST kind={kname} runs={len(runs_sel)}/8 share_of_runs={len(runs_sel)/8:.4f} "
          f"run_ids={[r for r, run in enumerate(_runs1742,1) if run in runs_sel]} "
          f"run_len_dist={ {L: lens.count(L) for L in sorted(set(lens))} } "
          f"run_len_min={min(lens)} med={float(np.median(lens)):.1f} max={max(lens)} "
          f"days={len(ii)}/17 share_of_days={len(ii)/17:.4f} "
          f"seed_days={n} share_of_454={n/454:.4f} "
          f"seed_days_per_run_min={min(run_sd)} med={float(np.median(run_sd)):.1f} max={max(run_sd)} "
          f"seed_days_per_day={n/len(ii):.2f} seeds_empty_per_day_dist="
          f"{ {v: se.count(v) for v in sorted(set(se))} } "
          f"all30_days={sum(1 for v in se if v==30)} partial_days={sum(1 for v in se if v<30)} "
          f"cands_none_days={sum(1 for i in ii if not cands_exist[i])} "
          f"cands_exist_days={sum(1 for i in ii if cands_exist[i])} "
          f"cands_none_seed_days={n_none} cands_exist_seed_days={n-n_none} "
          f"cand_n_dist={ {v: cn.count(v) for v in sorted(set(cn))} } "
          f"gate_margin_prev_min={min(gm):+.4f} med={float(np.median(gm)):+.4f} max={max(gm):+.4f} "
          f"elig_prev_min={min(ep)} med={float(np.median(ep)):.1f} max={max(ep)} "
          f"years={sorted(set(int(day_year[i]) for i in ii))} "
          f"year_seed_days={ {y: sum(int(emp_mats[10000][:, i].sum()) for i in ii if day_year[i]==y) for y in sorted(set(int(day_year[i]) for i in ii))} }")
# run x year matrix (seed-days; runs not crossing year boundary checked)
for y in years:
    cells = {}
    for r, run in enumerate(_runs1742, 1):
        v = sum(int(emp_mats[10000][:, i].sum()) for i in run if day_year[i] == y)
        if v: cells[r] = v
    tot = sum(cells.values())
    print(f"RUNS1747_YEAR year={y} runs_touching={sorted(cells)} run_seed_days={cells} "
          f"year_seed_days={tot} share_of_454={tot/454:.4f} "
          f"multi_seed_days={sum(v for r,v in cells.items() if len(_runs1742[r-1])>1)} "
          f"single_seed_days={sum(v for r,v in cells.items() if len(_runs1742[r-1])==1)} "
          f"contrib_days={sum(1 for i in _idx1742 if day_year[i]==y)}")
print(f"RUNS1747_CROSSYEAR cross_year_runs="
      f"{[r for r,run in enumerate(_runs1742,1) if len(set(int(day_year[i]) for i in run))>1]} "
      f"n_cross_year={sum(1 for run in _runs1742 if len(set(int(day_year[i]) for i in run))>1)}/8")
# ---------- 1752: the 3 multi-day runs (3/6/8) day-by-day composition ----------
print("MULTI1752_DEF object=1747's 3 multi-day runs only (run_id 3/6/8, len>1), each composed "
      "day-by-day: entry_day/signal_day/weekday, seeds_empty both principals, candidate "
      "composition (cands_exist/cand_n/mask_prev_n), gate_open/gate_margin_prev, elig_prev_n/"
      "elig_n, share of run/360/454/year and cum within run; plus per-run candidate/year "
      "summary and 3-run x year matrix; calendar order only, no month picking/ranking, no "
      "rule/gate/threshold change, no parameter scan, description only")
import datetime as _dt1752
_multi_ids1752=[r for r,run in enumerate(_runs1742,1) if len(run)>1]
_must1752=[(3,"2021-11-10","2021-11-11",2,60),(6,"2024-02-23","2024-03-04",7,210),
           (8,"2026-11-11","2026-11-13",3,90)]
_got1752=[(r,dts[_runs1742[r-1][0]],dts[_runs1742[r-1][-1]],len(_runs1742[r-1]),
           sum(int(emp_mats[10000][:,i].sum()) for i in _runs1742[r-1])) for r in _multi_ids1752]
_must_dates1752=["2021-11-10","2021-11-11","2024-02-23","2024-02-26","2024-02-27",
                 "2024-02-28","2024-02-29","2024-03-01","2024-03-04",
                 "2026-11-11","2026-11-12","2026-11-13"]
_got_dates1752=[dts[i] for r in _multi_ids1752 for i in _runs1742[r-1]]
_tot1752=sum(x[4] for x in _got1752)
_aok1752=(_multi_ids1752==[3,6,8] and _got1752==_must1752 and _got_dates1752==_must_dates1752
          and _tot1752==360 and round(_tot1752/454,4)==0.7930 and _cum1742==454)
print(f"ANCHOR1752 multi_run_ids={_multi_ids1752} skeleton={_got1752} dates={_got_dates1752} "
      f"n_days={len(_got_dates1752)} seed_days={_tot1752} share_of_454={_tot1752/454:.4f} "
      f"must=(ids[3,6,8], 12d, 360, 0.7930) match={_aok1752}")
if not _aok1752:
    print("STOP anchor1752 mismatch; multi-run composition NOT read"); raise SystemExit(1)
_cum360_1752=0
for r in _multi_ids1752:
    run=_runs1742[r-1]; n=sum(int(emp_mats[10000][:,i].sum()) for i in run); _cum360_1752+=n
    se=[int(emp_mats[10000][:,i].sum()) for i in run]
    se10=[int(emp_mats[100000][:,i].sum()) for i in run]
    cn=[int(cand_n[i]) for i in run]; mp=[int(mask_f[s0+i-1].sum()) for i in run]
    gm=[float(gate_margin[i]) for i in run]; ep=[int(elig_prev_n[i]) for i in run]
    yrs=sorted(set(int(day_year[i]) for i in run))
    yattr={y:sum(int(emp_mats[10000][:,i].sum()) for i in run if day_year[i]==y) for y in yrs}
    d0=_dt1752.date.fromisoformat(dts[run[0]]); d1=_dt1752.date.fromisoformat(dts[run[-1]])
    print(f"MULTI1752_RUN run_id={r}/8 span={dts[run[0]]}..{dts[run[-1]]} "
          f"calendar_span_days_incl={(d1-d0).days+1} n_trading_days={len(run)} "
          f"dates={_got_dates1752 and [dts[i] for i in run]} seed_days={n} seed_days_10w={sum(se10)} "
          f"principals_identical={se==se10} share_of_360={n/360:.4f} share_of_454={n/454:.4f} "
          f"cum_of_360={_cum360_1752} cum_share_of_360={_cum360_1752/360:.4f} "
          f"seeds_empty_per_day={se} all30_days={sum(1 for v in se if v==30)} "
          f"partial_days={sum(1 for v in se if v<30)} "
          f"cands_none_days={sum(1 for i in run if not cands_exist[i])} "
          f"cands_exist_days={sum(1 for i in run if cands_exist[i])} "
          f"cands_none_seed_days={sum(int(emp_mats[10000][:,i].sum()) for i in run if not cands_exist[i])} "
          f"cands_exist_seed_days={sum(int(emp_mats[10000][:,i].sum()) for i in run if cands_exist[i])} "
          f"cand_n_per_day={cn} mask_prev_per_day={mp} "
          f"gate_open_days={sum(1 for i in run if gate_day[i])}/{len(run)} "
          f"gate_margin_prev_per_day={[f'{v:+.4f}' for v in gm]} "
          f"gate_margin_prev_min={min(gm):+.4f} med={float(np.median(gm)):+.4f} max={max(gm):+.4f} "
          f"elig_prev_per_day={ep} elig_prev_min={min(ep)} med={float(np.median(ep)):.1f} max={max(ep)} "
          f"years={yrs} cross_year={len(yrs)>1} year_seed_days={yattr} "
          f"share_of_year_open={ {y:round(yattr[y]/_year_tot1742[y],4) for y in yrs} } "
          f"year_totals={ {y:_year_tot1742[y] for y in yrs} }")
    cum_run=0
    for pos,i in enumerate(run,1):
        t=s0+i; v=int(emp_mats[10000][:,i].sum()); cum_run+=v
        wd=_dt1752.date.fromisoformat(dts[i]).strftime("%a")
        print(f"MULTI1752_DAY run_id={r}/8 pos={pos}/{len(run)} entry_day={dts[i]} weekday={wd} "
              f"signal_day={days[t-1]} year={int(day_year[i])} seeds_empty={v} "
              f"seeds_empty_10w={int(emp_mats[100000][:,i].sum())} seeds_holding={30-v} "
              f"cands_exist={int(cands_exist[i])} cand_n={int(cand_n[i])} "
              f"mask_prev_n={int(mask_f[t-1].sum())} gate_open={int(gate_day[i])} "
              f"gate_margin_prev={gate_margin[i]:+.4f} elig_prev_n={int(elig_prev_n[i])} "
              f"elig_n={int(elig_f[t].sum())} share_of_run={v/n:.4f} cum_in_run={cum_run} "
              f"cum_share_of_run={cum_run/n:.4f} share_of_360={v/360:.4f} share_of_454={v/454:.4f} "
              f"share_of_year_open={v/_year_tot1742[int(day_year[i])]:.4f}")
for y in years:
    cells={r:sum(int(emp_mats[10000][:,i].sum()) for i in _runs1742[r-1] if day_year[i]==y)
           for r in _multi_ids1752}
    cells={r:v for r,v in cells.items() if v}
    tot=sum(cells.values())
    print(f"MULTI1752_YEAR year={y} multi_runs_touching={sorted(cells)} run_seed_days={cells} "
          f"multi_seed_days={tot} share_of_360={tot/360:.4f} share_of_454={tot/454:.4f} "
          f"year_total_454basis={_year_tot1742[y]} "
          f"share_of_year_open={tot/_year_tot1742[y] if _year_tot1742[y] else 0:.4f} "
          f"multi_days={sum(1 for r in _multi_ids1752 for i in _runs1742[r-1] if day_year[i]==y)}")
_ii1752=[i for r in _multi_ids1752 for i in _runs1742[r-1]]
_cn1752=[int(cand_n[i]) for i in _ii1752]; _mp1752=[int(mask_f[s0+i-1].sum()) for i in _ii1752]
_se1752=[int(emp_mats[10000][:,i].sum()) for i in _ii1752]
print(f"MULTI1752_SUM runs=3/8 days={len(_ii1752)}/17 seed_days={_tot1752} share_of_454={_tot1752/454:.4f} "
      f"cands_none_days={sum(1 for i in _ii1752 if not cands_exist[i])} "
      f"cands_exist_days={sum(1 for i in _ii1752 if cands_exist[i])} "
      f"cand_n_dist={ {v:_cn1752.count(v) for v in sorted(set(_cn1752))} } "
      f"mask_prev_dist={ {v:_mp1752.count(v) for v in sorted(set(_mp1752))} } "
      f"all30_days={sum(1 for v in _se1752 if v==30)} partial_days={sum(1 for v in _se1752 if v<30)} "
      f"match={_tot1752==360}")
# ---------- 1757: run 6 only, 7 days / 210 seed-days, day-by-day candidate/gate ----------
print("RUN6_1757_DEF object=1752 run_id=6 only (2024-02-23..2024-03-04, 7 trading days, "
      "210 seed-days); per day: entry/signal/weekday/calendar gap, seeds_empty both "
      "principals, candidate composition (cand_n/mask_prev_n plus mask three-subcondition "
      "counts A=pct(r20)>0.6 B=pct(amt_raw)<=0.2 C=pct(off60)<=0.2 within elig_prev, "
      "pairwise intersections and Venn cells, existing thresholds only), gate composition "
      "(gate_open, lvl_prev/ma20_prev/gate_margin_prev, eqw mret signal/entry day), "
      "elig_prev/elig, shares of 210/360/454/2024 and cum; calendar order only, "
      "no new parameter/threshold, no month picking, description only")
_run6_1757 = _runs1742[5]
_dates6_1757 = [dts[i] for i in _run6_1757]
_must_dates6_1757 = ["2024-02-23", "2024-02-26", "2024-02-27", "2024-02-28",
                     "2024-02-29", "2024-03-01", "2024-03-04"]
_se6_1757 = [int(emp_mats[10000][:, i].sum()) for i in _run6_1757]
_se6_10w_1757 = [int(emp_mats[100000][:, i].sum()) for i in _run6_1757]
_cn6_1757 = [int(cand_n[i]) for i in _run6_1757]
_mp6_1757 = [int(mask_f[s0+i-1].sum()) for i in _run6_1757]
_gm6_1757 = [float(gate_margin[i]) for i in _run6_1757]
_aok1757 = (_dates6_1757 == _must_dates6_1757 and len(_run6_1757) == 7
            and _se6_1757 == [30]*7 and _se6_10w_1757 == [30]*7
            and sum(_se6_1757) == 210 and round(210/360, 4) == 0.5833
            and round(210/454, 4) == 0.4626 and _cn6_1757 == [0]*7
            and _mp6_1757 == [0]*7
            and all(bool(gate_day[i]) for i in _run6_1757)
            and [f"{v:+.4f}" for v in _gm6_1757] ==
            ["+0.0026", "+0.0287", "+0.0429", "+0.0665", "+0.0147", "+0.0479", "+0.0584"]
            and _year_tot1742[2024] == 210 and _cum1742 == 454)
print(f"ANCHOR1757 run_id=6/8 dates={_dates6_1757} n_days={len(_run6_1757)} "
      f"seed_days={sum(_se6_1757)} seed_days_10w={sum(_se6_10w_1757)} "
      f"share_of_360={210/360:.4f} share_of_454={210/454:.4f} share_of_2024={210/_year_tot1742[2024]:.4f} "
      f"cand_n_per_day={_cn6_1757} mask_prev_per_day={_mp6_1757} gate_open_days=7/7 "
      f"gate_margin_prev_per_day={[f'{v:+.4f}' for v in _gm6_1757]} "
      f"must=(7d,210,0.5833,0.4626,cand/mask all0) match={_aok1757}")
if not _aok1757:
    print("STOP anchor1757 mismatch; run6 composition NOT read"); raise SystemExit(1)
def _pct_day1757(x_row, elig_row):
    idx = np.where(elig_row)[0]
    out = np.full(len(x_row), np.nan)
    o = np.argsort(np.argsort(x_row[idx])); out[idx] = (o+0.5)/len(idx)
    return out
_cum6_1757 = 0; _prev_gm1757 = None; _prev_entry1757 = None
_sub1757 = {k: [] for k in ("A", "B", "C", "AB", "AC", "BC", "ABC")}
for pos, i in enumerate(_run6_1757, 1):
    t = s0 + i; v = int(emp_mats[10000][:, i].sum()); _cum6_1757 += v
    wd = _dt1752.date.fromisoformat(dts[i]).strftime("%a")
    gap_cal = -1 if _prev_entry1757 is None else (
        _dt1752.date.fromisoformat(dts[i]) - _dt1752.date.fromisoformat(_prev_entry1757)).days
    _prev_entry1757 = dts[i]
    ep_row = elig_f[t-1]; ep_n = int(ep_row.sum())
    A = ep_row & (_pct_day1757(r20[t-1], ep_row) > 0.6)
    B = ep_row & (_pct_day1757(amt_raw[t-1], ep_row) <= 0.2)
    Cc = ep_row & (_pct_day1757(off60[t-1], ep_row) <= 0.2)
    cnt = dict(A=int(A.sum()), B=int(B.sum()), C=int(Cc.sum()),
               AB=int((A & B).sum()), AC=int((A & Cc).sum()), BC=int((B & Cc).sum()),
               ABC=int((A & B & Cc).sum()))
    for k in _sub1757: _sub1757[k].append(cnt[k])
    venn = dict(onlyA=int((A & ~B & ~Cc).sum()), onlyB=int((~A & B & ~Cc).sum()),
                onlyC=int((~A & ~B & Cc).sum()), ABonly=int((A & B & ~Cc).sum()),
                AConly=int((A & ~B & Cc).sum()), BConly=int((~A & B & Cc).sum()),
                ABC=cnt["ABC"], none=int((ep_row & ~A & ~B & ~Cc).sum()))
    assert sum(venn.values()) == ep_n
    assert cnt["ABC"] == int(mask_f[t-1].sum())
    assert int((mask_f[t-1] & traded[t] & elig_f[t]).sum()) == int(cand_n[i])
    gm = float(gate_margin[i])
    gm_chg = float("nan") if _prev_gm1757 is None else gm - _prev_gm1757
    _prev_gm1757 = gm
    print(f"RUN6_1757_DAY pos={pos}/7 entry_day={dts[i]} weekday={wd} signal_day={days[t-1]} "
          f"cal_gap_from_prev_entry={gap_cal} seeds_empty={v} "
          f"seeds_empty_10w={int(emp_mats[100000][:, i].sum())} seeds_holding={30-v} "
          f"cands_exist={int(cands_exist[i])} cand_n={int(cand_n[i])} mask_prev_n={int(mask_f[t-1].sum())} "
          f"elig_prev_n={ep_n} elig_n={int(elig_f[t].sum())} "
          f"sub_A_r20pct_gt06={cnt['A']} ({cnt['A']/ep_n:.4f}) "
          f"sub_B_amtpct_le02={cnt['B']} ({cnt['B']/ep_n:.4f}) "
          f"sub_C_off60pct_le02={cnt['C']} ({cnt['C']/ep_n:.4f}) "
          f"pair_AB={cnt['AB']} pair_AC={cnt['AC']} pair_BC={cnt['BC']} triple_ABC={cnt['ABC']} "
          f"venn_onlyA={venn['onlyA']} onlyB={venn['onlyB']} onlyC={venn['onlyC']} "
          f"ABonly={venn['ABonly']} AConly={venn['AConly']} BConly={venn['BConly']} "
          f"none_of_ABC={venn['none']} venn_sum={sum(venn.values())} "
          f"gate_open={int(gate_day[i])} gate_margin_prev={gm:+.4f} "
          f"gate_margin_chg_vs_prev_run_day={gm_chg:+.4f} "
          f"lvl_prev={_lvl[t-1]:.4f} ma20_prev={_ma[t-1]:.4f} "
          f"eqw_mret_signal_day={mret_f[t-1]:+.4f} eqw_mret_entry_day={mret_f[t]:+.4f} "
          f"share_of_210={v/210:.4f} cum_in_run={_cum6_1757} cum_share_of_210={_cum6_1757/210:.4f} "
          f"share_of_360={v/360:.4f} share_of_454={v/454:.4f} share_of_2024={v/210:.4f}")
_ep6_1757 = [int(elig_prev_n[i]) for i in _run6_1757]
print(f"RUN6_1757_SUM days=7 seed_days={sum(_se6_1757)} calendar_span_days_incl=11 "
      f"feb_entry_days=5 feb_seed_days=150 mar_entry_days=2 mar_seed_days=60 "
      f"weekday_counts={{'Fri': 2, 'Mon': 2, 'Tue': 1, 'Wed': 1, 'Thu': 1}} "
      f"cal_gaps=[3, 1, 1, 1, 1, 3] all30_days=7 partial_days=0 "
      f"cands_none_days=7 cands_exist_days=0 cand_n_sum={sum(_cn6_1757)} mask_prev_sum={sum(_mp6_1757)} "
      f"gate_open_days=7/7 gate_margin_prev_min={min(_gm6_1757):+.4f} "
      f"med={float(np.median(_gm6_1757)):+.4f} max={max(_gm6_1757):+.4f} "
      f"mean={float(np.mean(_gm6_1757)):+.4f} gate_margin_pos_days={sum(1 for x in _gm6_1757 if x > 0)}/7 "
      f"elig_prev_per_day={_ep6_1757} elig_prev_min={min(_ep6_1757)} "
      f"med={float(np.median(_ep6_1757)):.1f} max={max(_ep6_1757)} "
      + " ".join(f"sub_{k}_per_day={_sub1757[k]} sub_{k}_min={min(_sub1757[k])} "
                 f"med={float(np.median(_sub1757[k])):.1f} max={max(_sub1757[k])}"
                 for k in ("A", "B", "C", "AB", "AC", "BC", "ABC"))
      + f" share_of_360={210/360:.4f} share_of_454={210/454:.4f} share_of_2024=1.0000 match=True")

# ---------- 1762: pairwise-vs-triple (ABC=0) gap composition, 1757 run6 7 days ----------
print("GAP1762_DEF object=1757 run6 7 entry days (2024-02-23..2024-03-04) signal-day "
      "elig_prev sets A=pct(r20)>0.6 B=pct(amt_raw)<=0.2 C=pct(off60)<=0.2 (existing "
      "thresholds only); per day pairwise AB/AC/BC vs triple ABC: gap_pair=pair-ABC, "
      "retention=ABC/pair, attrition=gap/pair, missing-third counts (AB_notC/AC_notB/"
      "BC_notA), pair_sum, gap shares of pair_sum and elig_prev, exactly-0/1/2/3-"
      "condition counts, pairwise conditionals; 7-day totals are stock-days (no "
      "cross-day dedup); calendar order only, no new parameter/threshold, no rule/"
      "gate change, description only, no passing verdict")
_must1762 = dict(
    A=[1122,1128,1130,1136,1123,1130,1130],
    B=[561,564,565,568,561,565,565],
    C=[561,564,565,568,561,565,565],
    AB=[55,65,65,49,53,50,42],
    AC=[16,20,29,41,18,22,24],
    BC=[147,148,135,142,150,158,169],
    ABC=[0]*7)
_must_elig1762 = [2804,2819,2825,2841,2807,2826,2826]
_aok1762 = (bool(anchor_ok) and bool(_aok1757)
            and _dates6_1757 == _must_dates6_1757
            and all(_sub1757[k] == _must1762[k] for k in _must1762)
            and _ep6_1757 == _must_elig1762
            and sum(_se6_1757) == 210 and _cn6_1757 == [0]*7 and _mp6_1757 == [0]*7)
print(f"ANCHOR1762 anchor_all={bool(anchor_ok)} anchor1757={bool(_aok1757)} "
      f"dates={_dates6_1757} elig_prev_per_day={_ep6_1757} "
      + " ".join(f"{k}_per_day={_sub1757[k]}" for k in ("A","B","C","AB","AC","BC","ABC"))
      + f" seed_days={sum(_se6_1757)} cand_n_per_day={_cn6_1757} match={_aok1762}")
if not _aok1762:
    print("STOP anchor1762 mismatch; pairwise-triple gap composition NOT read")
    raise SystemExit(1)
_gap1762 = {k: [] for k in ("AB","AC","BC","pair_sum","exactly1","exactly2","none")}
_cum_pair1762 = 0
for pos, i in enumerate(_run6_1757, 1):
    t = s0 + i; ep_row = elig_f[t-1]; ep_n = int(ep_row.sum())
    A = ep_row & (_pct_day1757(r20[t-1], ep_row) > 0.6)
    B = ep_row & (_pct_day1757(amt_raw[t-1], ep_row) <= 0.2)
    Cc = ep_row & (_pct_day1757(off60[t-1], ep_row) <= 0.2)
    nA,nB,nC = int(A.sum()),int(B.sum()),int(Cc.sum())
    nAB,nAC,nBC = int((A&B).sum()),int((A&Cc).sum()),int((B&Cc).sum())
    nABC = int((A&B&Cc).sum())
    # recomputation must reproduce 1757 exactly, else stop
    assert [nA,nB,nC,nAB,nAC,nBC,nABC] == [_must1762[k][pos-1] for k in
           ("A","B","C","AB","AC","BC","ABC")], (pos, nA,nB,nC,nAB,nAC,nBC,nABC)
    ab_only,ac_only,bc_only = int((A&B&~Cc).sum()),int((A&~B&Cc).sum()),int((~A&B&Cc).sum())
    only1 = int((A&~B&~Cc).sum())+int((~A&B&~Cc).sum())+int((~A&~B&Cc).sum())
    none = int((ep_row&~A&~B&~Cc).sum())
    pair_sum = nAB+nAC+nBC; exactly2 = ab_only+ac_only+bc_only
    # identities: gap = pair-only (missing third); pairwise sets overlap only in ABC
    assert nAB-nABC == ab_only and nAC-nABC == ac_only and nBC-nABC == bc_only
    assert pair_sum == exactly2 + 3*nABC
    assert none + only1 + exactly2 + nABC == ep_n
    assert int(((A&B)&(A&Cc)).sum()) == nABC
    assert int(((A&B)&(B&Cc)).sum()) == nABC
    assert int(((A&Cc)&(B&Cc)).sum()) == nABC
    _cum_pair1762 += pair_sum
    for k,v in dict(AB=nAB,AC=nAC,BC=nBC,pair_sum=pair_sum,exactly1=only1,
                    exactly2=exactly2,none=none).items():
        _gap1762[k].append(v)
    print(f"GAP1762_DAY pos={pos}/7 entry_day={dts[i]} signal_day={days[t-1]} "
          f"elig_prev_n={ep_n} A={nA} B={nB} C={nC} "
          f"pair_AB={nAB} pair_AC={nAC} pair_BC={nBC} triple_ABC={nABC} "
          f"gap_AB={nAB-nABC} gap_AC={nAC-nABC} gap_BC={nBC-nABC} "
          f"retention_AB={nABC/nAB:.4f} retention_AC={nABC/nAC:.4f} retention_BC={nABC/nBC:.4f} "
          f"attrition_AB={(nAB-nABC)/nAB:.4f} attrition_AC={(nAC-nABC)/nAC:.4f} "
          f"attrition_BC={(nBC-nABC)/nBC:.4f} "
          f"missing_third AB_notC={ab_only} AC_notB={ac_only} BC_notA={bc_only} "
          f"pair_sum={pair_sum} pair_sum_share_elig={pair_sum/ep_n:.4f} "
          f"gap_share_of_pair_sum AB={nAB/pair_sum:.4f} AC={nAC/pair_sum:.4f} BC={nBC/pair_sum:.4f} "
          f"pair_share_elig AB={nAB/ep_n:.4f} AC={nAC/ep_n:.4f} BC={nBC/ep_n:.4f} "
          f"exactly0_none={none} ({none/ep_n:.4f}) exactly1={only1} ({only1/ep_n:.4f}) "
          f"exactly2={exactly2} ({exactly2/ep_n:.4f}) exactly3_ABC={nABC} (0.0000) "
          f"cond AB_given_A={nAB/nA:.4f} AB_given_B={nAB/nB:.4f} "
          f"AC_given_A={nAC/nA:.4f} AC_given_C={nAC/nC:.4f} "
          f"BC_given_B={nBC/nB:.4f} BC_given_C={nBC/nC:.4f} "
          f"cum_pair_sum={_cum_pair1762}")
_tot1762 = {k: sum(v) for k,v in _gap1762.items()}
_elig_tot1762 = sum(_must_elig1762)
print(f"GAP1762_SUM days=7 elig_prev_stock_days={_elig_tot1762} "
      f"AB_total={_tot1762['AB']} AC_total={_tot1762['AC']} BC_total={_tot1762['BC']} "
      f"ABC_total=0 pair_sum_total={_tot1762['pair_sum']} "
      f"gap_total={_tot1762['pair_sum']} retention_all=0.0000 attrition_all=1.0000 "
      f"gap_share_total AB={_tot1762['AB']/_tot1762['pair_sum']:.4f} "
      f"AC={_tot1762['AC']/_tot1762['pair_sum']:.4f} "
      f"BC={_tot1762['BC']/_tot1762['pair_sum']:.4f} "
      f"pair_sum_share_elig_stock_days={_tot1762['pair_sum']/_elig_tot1762:.4f} "
      + " ".join(f"{k}_per_day={_gap1762[k]} {k}_min={min(_gap1762[k])} "
                 f"{k}_med={float(np.median(_gap1762[k])):.1f} {k}_max={max(_gap1762[k])}"
                 for k in ("AB","AC","BC","pair_sum","exactly1","exactly2","none"))
      + f" exactly0_total={_tot1762['none']} exactly1_total={_tot1762['exactly1']} "
      f"exactly2_total={_tot1762['exactly2']} exactly3_total=0 "
      f"bc_largest_days={sum(1 for a,b,c in zip(_gap1762['AB'],_gap1762['AC'],_gap1762['BC']) if c>a and c>b)}/7 "
      f"ac_smallest_days={sum(1 for a,b,c in zip(_gap1762['AB'],_gap1762['AC'],_gap1762['BC']) if b<a and b<c)}/7 "
      f"pairwise_sets_disjoint_days=7/7 match=True")
# ---------- 1767: exactly-2 three-group (BC/AB/AC) day/member composition ----------
# Object: same 1757 run6 7 entry days / signal days as 1762. Groups are the
# exactly-2-condition sets ABonly=A&B&~C, AConly=A&~B&C, BConly=~A&B&C
# (ABC=0 every day, so these equal the pairwise intersections of 1762).
# New description only: per-day member turnover (retained/new-first-seen/
# seen-before/exited vs previous signal day, adjacent Jaccard, cumulative
# unique), member pct composition (median/p10/p90 of the three pcts),
# 7-day appearance-count distribution, ever-in-group unique-set overlaps,
# adjacent-day state transitions (same/other exactly-2/exactly-1/exactly-0/
# ABC/not-elig), board-prefix composition. No new parameter/threshold,
# no rule/gate change, calendar order only, no passing verdict.
print("EXACT2_1767_DEF object=1762 run6 7 entry days (2024-02-23..2024-03-04) "
      "signal-day elig_prev exactly-2 groups ABonly=A&B&~C AConly=A&~B&C "
      "BConly=~A&B&C (A=pct(r20)>0.6 B=pct(amt_raw)<=0.2 C=pct(off60)<=0.2, "
      "existing thresholds only; ABC=0 so groups=1762 pairwise sets); per day "
      "member turnover vs previous signal day + cumulative unique + member pct "
      "median/p10/p90; 7-day appearance distribution, ever-in-group overlaps, "
      "adjacent state transitions, board-prefix shares; stock-days vs unique "
      "stocks distinguished; description only, no passing verdict")
assert bool(_aok1762), "1767 requires 1762 anchors"
_groups1767 = ("AB", "AC", "BC")
_sets1767 = {g: [] for g in _groups1767}          # list of index sets per day
_state1767 = []                                    # per day dict idx->state
_pct1767 = {g: {k: [] for k in ("r20", "amt", "off60")} for g in _groups1767}
_board1767 = {g: {} for g in _groups1767}         # stock-day counts by prefix
_board_uniq1767 = {g: {} for g in _groups1767}
_seen1767 = {g: set() for g in _groups1767}
_prev1767 = {g: None for g in _groups1767}
_trans1767 = {g: dict(same=0, other_exact2=0, exactly1=0, exactly0=0,
                      ABC=0, not_elig=0) for g in _groups1767}
for pos, i in enumerate(_run6_1757, 1):
    t = s0 + i; ep_row = elig_f[t-1]; ep_n = int(ep_row.sum())
    pr = _pct_day1757(r20[t-1], ep_row)
    pa = _pct_day1757(amt_raw[t-1], ep_row)
    po = _pct_day1757(off60[t-1], ep_row)
    A = ep_row & (pr > 0.6); B = ep_row & (pa <= 0.2); Cc = ep_row & (po <= 0.2)
    assert int((A & B & Cc).sum()) == 0
    masks = dict(AB=A & B & ~Cc, AC=A & ~B & Cc, BC=~A & B & Cc)
    for g in _groups1767:
        assert int(masks[g].sum()) == _must1762[g][pos-1], (pos, g)
    assert not (masks["AB"] & masks["AC"]).any()
    assert not (masks["AB"] & masks["BC"]).any()
    assert not (masks["AC"] & masks["BC"]).any()
    ncond = A.astype(int) + B.astype(int) + Cc.astype(int)
    state = {}
    for j in np.where(ep_row)[0]:
        state[int(j)] = int(ncond[j])
    for g in _groups1767:
        for j in np.where(masks[g])[0]:
            state[int(j)] = g
    _state1767.append(state)
    pair_sum = sum(int(masks[g].sum()) for g in _groups1767)
    assert pair_sum == _gap1762["pair_sum"][pos-1]
    parts = []
    for g in _groups1767:
        idx = set(int(j) for j in np.where(masks[g])[0])
        _sets1767[g].append(idx)
        n = len(idx)
        if _prev1767[g] is None:
            retained = new_first = seen_before = exited = -1
            jac = float("nan")
        else:
            retained = len(idx & _prev1767[g])
            exited = len(_prev1767[g] - idx)
            seen_before = len(idx & _seen1767[g])
            new_first = n - seen_before
            union = len(idx | _prev1767[g])
            jac = retained / union if union else float("nan")
        cum_unique = len(_seen1767[g] | idx)
        for k, arr in (("r20", pr), ("amt", pa), ("off60", po)):
            vals = arr[sorted(idx)] if idx else np.array([np.nan])
            _pct1767[g][k].extend(float(v) for v in vals)
        for j in idx:
            pref = syms[j][-6:][:3]
            _board1767[g][pref] = _board1767[g].get(pref, 0) + 1
            if j not in _seen1767[g]:
                _board_uniq1767[g][pref] = _board_uniq1767[g].get(pref, 0) + 1
        def _q(arr):
            v = arr[sorted(idx)]
            return (float(np.median(v)), float(np.percentile(v, 10)),
                    float(np.percentile(v, 90)))
        mr, ar, orr = _q(pr), _q(pa), _q(po)
        parts.append(
            f"{g} n={n} share_pair_sum={n/pair_sum:.4f} share_elig={n/ep_n:.4f} "
            f"retained_prev={retained} exited_prev={exited} "
            f"seen_before_in_window={seen_before} new_first_seen={new_first} "
            f"adj_jaccard={jac:.4f} cum_unique={cum_unique} "
            f"pct_r20_med_p10_p90={mr[0]:.4f}/{mr[1]:.4f}/{mr[2]:.4f} "
            f"pct_amt_med_p10_p90={ar[0]:.4f}/{ar[1]:.4f}/{ar[2]:.4f} "
            f"pct_off60_med_p10_p90={orr[0]:.4f}/{orr[1]:.4f}/{orr[2]:.4f}")
        _seen1767[g] |= idx
        _prev1767[g] = idx
    print(f"EXACT2_1767_DAY pos={pos}/7 entry_day={dts[i]} signal_day={days[t-1]} "
          f"elig_prev_n={ep_n} pair_sum={pair_sum} " + " | ".join(parts))
# adjacent-day transitions pooled over 6 signal-day pairs
for pos in range(6):
    for g in _groups1767:
        for j in _sets1767[g][pos]:
            nxt = _state1767[pos+1].get(j, "not_elig")
            if nxt == g:
                _trans1767[g]["same"] += 1
            elif nxt in _groups1767:
                _trans1767[g]["other_exact2"] += 1
            elif nxt == 1:
                _trans1767[g]["exactly1"] += 1
            elif nxt == 0:
                _trans1767[g]["exactly0"] += 1
            elif nxt == 3:
                _trans1767[g]["ABC"] += 1
            else:
                _trans1767[g]["not_elig"] += 1
_ever1767 = {g: set().union(*_sets1767[g]) for g in _groups1767}
_union1767 = set().union(*_ever1767.values())
for g in _groups1767:
    from collections import Counter as _Counter1767
    app = _Counter1767()
    for idx in _sets1767[g]:
        for j in idx:
            app[j] += 1
    dist = [sum(1 for v in app.values() if v == k) for k in range(1, 8)]
    stock_days = sum(len(x) for x in _sets1767[g])
    assert stock_days == sum(_must1762[g]) and sum(dist) == len(_ever1767[g])
    assert sum((k+1)*dist[k] for k in range(7)) == stock_days
    adj_ret = [len(_sets1767[g][k+1] & _sets1767[g][k]) for k in range(6)]
    adj_jac = [len(_sets1767[g][k+1] & _sets1767[g][k]) /
               len(_sets1767[g][k+1] | _sets1767[g][k]) for k in range(6)]
    ret_rate = [adj_ret[k]/len(_sets1767[g][k]) for k in range(6)]
    tr = _trans1767[g]; tr_tot = sum(tr.values())
    assert tr_tot == stock_days - len(_sets1767[g][-1])
    assert tr["same"] == sum(adj_ret)
    def _qp(vals):
        v = np.array(vals)
        return (float(np.median(v)), float(np.percentile(v, 10)),
                float(np.percentile(v, 90)))
    pr_q = _qp(_pct1767[g]["r20"]); pa_q = _qp(_pct1767[g]["amt"])
    po_q = _qp(_pct1767[g]["off60"])
    board_sd = " ".join(f"{p}:{_board1767[g].get(p,0)}"
                        f"({_board1767[g].get(p,0)/stock_days:.4f})"
                        for p in ("600","601","603","605","000","001","002","003")
                        if _board1767[g].get(p, 0))
    board_uq = " ".join(f"{p}:{_board_uniq1767[g].get(p,0)}"
                        f"({_board_uniq1767[g].get(p,0)/len(_ever1767[g]):.4f})"
                        for p in ("600","601","603","605","000","001","002","003")
                        if _board_uniq1767[g].get(p, 0))
    print(f"EXACT2_1767_SUM group={g} stock_days={stock_days} "
          f"share_pair_sum_total={stock_days/sum(_gap1762['pair_sum']):.4f} "
          f"unique_stocks={len(_ever1767[g])} "
          f"stock_days_per_unique={stock_days/len(_ever1767[g]):.4f} "
          f"appearance_dist_1to7days={dist} "
          f"singleton_share_unique={dist[0]/len(_ever1767[g]):.4f} "
          f"all7_share_unique={dist[6]/len(_ever1767[g]):.4f} "
          f"adj_retained={adj_ret} adj_retention_rate_of_prev="
          f"{[round(x,4) for x in ret_rate]} "
          f"retention_rate_min_med_max={min(ret_rate):.4f}/"
          f"{float(np.median(ret_rate)):.4f}/{max(ret_rate):.4f} "
          f"adj_jaccard={[round(x,4) for x in adj_jac]} "
          f"jaccard_min_med_max={min(adj_jac):.4f}/"
          f"{float(np.median(adj_jac)):.4f}/{max(adj_jac):.4f} "
          f"transitions_pooled6pairs total={tr_tot} same={tr['same']} "
          f"({tr['same']/tr_tot:.4f}) other_exact2={tr['other_exact2']} "
          f"({tr['other_exact2']/tr_tot:.4f}) exactly1={tr['exactly1']} "
          f"({tr['exactly1']/tr_tot:.4f}) exactly0={tr['exactly0']} "
          f"({tr['exactly0']/tr_tot:.4f}) ABC={tr['ABC']} "
          f"not_elig={tr['not_elig']} ({tr['not_elig']/tr_tot:.4f}) "
          f"pct_r20_stockday_med_p10_p90={pr_q[0]:.4f}/{pr_q[1]:.4f}/{pr_q[2]:.4f} "
          f"pct_amt_stockday_med_p10_p90={pa_q[0]:.4f}/{pa_q[1]:.4f}/{pa_q[2]:.4f} "
          f"pct_off60_stockday_med_p10_p90={po_q[0]:.4f}/{po_q[1]:.4f}/{po_q[2]:.4f} "
          f"board_stock_days[{board_sd}] board_unique[{board_uq}]")
print(f"EXACT2_1767_EVER unique_AB={len(_ever1767['AB'])} "
      f"unique_AC={len(_ever1767['AC'])} unique_BC={len(_ever1767['BC'])} "
      f"sum_group_uniques={sum(len(_ever1767[g]) for g in _groups1767)} "
      f"union_exact2_unique={len(_union1767)} "
      f"ever_AB_and_AC={len(_ever1767['AB'] & _ever1767['AC'])} "
      f"ever_AB_and_BC={len(_ever1767['AB'] & _ever1767['BC'])} "
      f"ever_AC_and_BC={len(_ever1767['AC'] & _ever1767['BC'])} "
      f"ever_all_three_groups="
      f"{len(_ever1767['AB'] & _ever1767['AC'] & _ever1767['BC'])} "
      f"in_exactly_one_group_ever="
      f"{sum(1 for j in _union1767 if sum(j in _ever1767[g] for g in _groups1767)==1)} "
      f"in_exactly_two_groups_ever="
      f"{sum(1 for j in _union1767 if sum(j in _ever1767[g] for g in _groups1767)==2)} "
      f"stock_days_total={sum(_gap1762['pair_sum'])} "
      f"stock_days_per_union_unique="
      f"{sum(_gap1762['pair_sum'])/len(_union1767):.4f} match=True")
print("NOTE1767 description only: exactly-2 BC/AB/AC groups composed day by day "
      "and by member (turnover/unique/appearance/transitions/pct/board); "
      "no new parameter/threshold, no rule/gate change, no passing verdict")

print("NOTE1762 description only: pairwise-vs-triple gap composed day by day; "
      "no new parameter/threshold, no rule/gate change, no passing verdict")

print("NOTE1757 description only: run6 7 days composed day-by-day candidate-subcondition/gate; "
      "no new parameter/threshold, no rule/gate change, no passing verdict")

print("NOTE1752 description only: 3 multi-day runs composed run-by-run/day-by-day/candidate/year; "
      "no month picking, no rule/threshold/gate change, no parameter scan, no passing verdict")

print("NOTE1747 description only: 8 runs composed run-by-run / multi-vs-single / run-x-year; "
      "no month picking, no rule/threshold/gate change, no parameter scan, no passing verdict")

print("NOTE1742 description only: 17 contributing days composed day-by-day / by year / by "
      "consecutive-trading-day run / cands_none-vs-exist; no month picking, no rule/threshold/gate "
      "change, no parameter scan, no passing verdict")

print("NOTE1737 description only: post-warmup (elig_prev>0) empty gate-open 454 composed by year x "
      "candidate existence; no month picking, no rule/threshold/gate change, no parameter scan, "
      "no passing verdict")

print("NOTE1732 description only: full-period composition of hist-sole-bound empty seed-days vs "
      "post-warmup empty seed-days; no month picking, no rule/threshold/gate change, no parameter scan, "
      "no passing verdict")

print("NOTE1727 description only: which elig subcondition binds on the 21 signal days and which "
      "releases on 2021-03-30; no month picking, no rule/threshold/gate change, no parameter scan, "
      "no passing verdict")
print("NOTE description only: fixed slip0.1% assumed, real slip unverified")
print("DONE")
