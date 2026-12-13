"""1675: next-month performance after gate full-off months, description only.
Six full-off months from 1670 (2021-10, 2024-06/07, 2026-06/07/10):
next calendar month strategy (62 slip0.1% single-stock, 10k/100k) and
equal-weight returns. Engine/gate/mask/elig verbatim from 1670/1667;
monthly return defs verbatim from 1671. Anchors first, stop if mismatch:
flat 0.25/0.5/1% medians 2.9899/2.3442/1.4380; slip0.1% lot 10k/100k
medians 2.4260/2.7549; full-off list must equal 1670 six months.
n=6 events, not independent (two next months are themselves full-off);
small-sample description only, no rule, no threshold scan, no verdict.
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



# ---------- anchors (1670/1667 caliber, must reproduce first) ----------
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
CURVES, STS = {}, {}
for prin, must in [(10000.0, 2.4260), (100000.0, 2.7549)]:
    tag = f"slip01_lot_{int(prin)}"
    cur, sts, fees = run_cell(cands_f, "real_lot", (prin, 0.001))
    CURVES[int(prin)], STS[int(prin)] = cur, sts
    o = report(tag, cur, mret_f, sts); fee_report(tag, fees)
    ok = abs(o["med"]-must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK full_{tag} med={o['med']:.4f} must={must:.4f} match={ok}")
    rcur, rsts, rfees = run_cell(cands_r, "real_lot", (prin, 0.001))
    rand = report(f"rand_slip01_lot_{int(prin)}", rcur, mret_f, rsts)
    fee_report(f"rand_slip01_lot_{int(prin)}", rfees)
    print(f"RAND_INCR principal={int(prin)} incr={o['med']-rand['med']:.4f} "
          f"ratio={o['med']/rand['med']:.4f} strat_med={o['med']:.4f} rand_med={rand['med']:.4f}")
for mo, g_must, c_must in [("2026-06", 0, 0), ("2026-07", 0, 0), ("2026-11", 3, 0)]:
    idx = [i for i, x in enumerate(dts) if x[:7] == mo]
    g = int(sum(1 for i in idx if above_f[s0+i-1]))
    c = int(sum(1 for i in idx if cands_f[s0+i] is not None))
    ok = (g == g_must and c == c_must); anchor_ok &= ok
    print(f"ANCHOR_CHECK zero_month {mo} gate_open={g}/{len(idx)} must_gate={g_must} "
          f"cand_days={c}/{len(idx)} must_cand={c_must} match={ok}")
print(f"ANCHOR_ALL match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; next-month NOT read"); raise SystemExit(1)

# ---------- 1675: next month after gate full-off months (description only) ----------
# Monthly defs verbatim from 1671: ret_seed = month_end_NAV/prev_month_end_NAV-1;
# eqw_ret = prod(1+mret[t], t in month)-1; excess_seed = ret_seed - eqw_ret.
print("MONTHLY_DEF ret_seed=month_end_NAV/prev_month_end_NAV-1; "
      "eqw_ret=prod(1+mret[t] in month)-1; excess_seed=ret_seed-eqw_ret; "
      "med/p10/p90/mean/frac_pos across seeds0-29; intra_mdd_seed="
      "min(NAV/runmax-1) on [prev_month_end]+month dailies, median; "
      "entries/exits=median seed count in month")
months = sorted({x[:7] for x in dts})
def month_idx(mo):
    return [i for i, x in enumerate(dts) if x[:7] == mo]
def gate_cand(mo):
    idx = month_idx(mo); tt = [s0+i for i in idx]
    g = int(sum(1 for t in tt if above_f[t-1]))
    cd = int(sum(1 for t in tt if cands_f[t] is not None))
    mk = int(sum(1 for t in tt if mask_f[t].any()))
    return len(idx), g, cd, mk
full_off = [mo for mo in months if gate_cand(mo)[1] == 0]
EXPECTED = ["2021-10", "2024-06", "2024-07", "2026-06", "2026-07", "2026-10"]
print(f"GATE_FULL_OFF n={len(full_off)} months={','.join(full_off)} "
      f"expected={','.join(EXPECTED)} match={full_off == EXPECTED}")
if full_off != EXPECTED:
    print("STOP full-off list mismatch vs 1670"); raise SystemExit(1)

def month_stats(mo, prin):
    idx = month_idx(mo); cur = CURVES[prin]
    prev = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
    ret = cur[:, idx[-1]]/prev - 1
    eqw = float(np.prod(1+mret_f[s0+idx[0]:s0+idx[-1]+1]) - 1)
    exc = ret - eqw
    mdds = []
    for k in range(len(cur)):
        seq = np.concatenate([[prev[k]], cur[k, idx]])
        mdds.append(float((seq/np.maximum.accumulate(seq)-1).min()))
    ent = [sum(1 for x in st["entry_dates"] if x[:7] == mo) for st in STS[prin]]
    exi = [sum(1 for x in st["exit_dates"] if x[:7] == mo) for st in STS[prin]]
    return dict(ret=ret, eqw=eqw, exc=exc, mdd=np.array(mdds),
                ent=ent, exi=exi, nd=len(idx),
                span=f"{dts[idx[0]]}..{dts[idx[-1]]}")

def show(tag, mo, prin):
    s = month_stats(mo, prin); nd, g, cd, mk = gate_cand(mo)
    r, e = s["ret"], s["exc"]
    print(f"{tag} principal={prin} month={mo} ndays={nd} {s['span']} "
          f"gate_open={g}/{nd} cand_days={cd}/{nd} mask_nonempty={mk}/{nd} "
          f"ret_med={np.median(r):.4f} ret_p10={np.percentile(r,10):.4f} "
          f"ret_p90={np.percentile(r,90):.4f} ret_mean={r.mean():.4f} "
          f"frac_pos={(r>0).mean():.4f} eqw_ret={s['eqw']:.4f} "
          f"excess_med={np.median(e):.4f} excess_p10={np.percentile(e,10):.4f} "
          f"excess_p90={np.percentile(e,90):.4f} excess_mean={e.mean():.4f} "
          f"frac_excess_pos={(e>0).mean():.4f} intra_mdd_med={np.median(s['mdd']):.4f} "
          f"entries_med={np.median(s['ent']):.0f} entries_range={min(s['ent'])}-{max(s['ent'])} "
          f"exits_med={np.median(s['exi']):.0f} exits_range={min(s['exi'])}-{max(s['exi'])}")
    return s

print(f"DATA_END {dts[-1]} months={months[0]}..{months[-1]} n_months={len(months)}")
next_rows = {10000: [], 100000: []}
for mo in EXPECTED:
    i = months.index(mo)
    nxt = months[i+1] if i+1 < len(months) else None
    print(f"EVENT full_off={mo} next_month={nxt if nxt else 'NONE_beyond_sample'}")
    for prin in (10000, 100000):
        show("FULL_OFF_MONTH", mo, prin)
        if nxt is not None:
            next_rows[prin].append((mo, nxt, show("NEXT_MONTH", nxt, prin)))
        else:
            print(f"NEXT_MONTH principal={prin} month=NONE beyond_sample data_end={dts[-1]}")

# small-sample descriptive aggregate over the 6 events (NOT independent:
# 2024-06->07 and 2026-06->07 next months are themselves full-off)
for prin in (10000, 100000):
    rows = next_rows[prin]
    meds = np.array([np.median(s["ret"]) for _, _, s in rows])
    eqws = np.array([s["eqw"] for _, _, s in rows])
    excs = np.array([np.median(s["exc"]) for _, _, s in rows])
    print(f"NEXT_AGG principal={prin} n_events={len(rows)} "
          f"next_months={','.join(n for _, n, _ in rows)} "
          f"ret_med_of_meds={np.median(meds):.4f} ret_mean_of_meds={meds.mean():.4f} "
          f"ret_min_med={meds.min():.4f} ret_max_med={meds.max():.4f} "
          f"pos_by_med={int((meds>0).sum())}/{len(rows)} zero_by_med={int((meds==0).sum())}/{len(rows)} "
          f"eqw_med={np.median(eqws):.4f} eqw_mean={eqws.mean():.4f} "
          f"eqw_pos={int((eqws>0).sum())}/{len(rows)} "
          f"excess_med_of_meds={np.median(excs):.4f} excess_mean_of_meds={excs.mean():.4f} "
          f"excess_pos_by_med={int((excs>0).sum())}/{len(rows)}")
    # pooled seed-months (6*30, seeds repeat across events: descriptive only)
    pooled = np.concatenate([s["ret"] for _, _, s in rows])
    pooled_e = np.concatenate([s["exc"] for _, _, s in rows])
    print(f"NEXT_POOLED principal={prin} n_seed_months={len(pooled)} "
          f"ret_med={np.median(pooled):.4f} ret_p10={np.percentile(pooled,10):.4f} "
          f"ret_p90={np.percentile(pooled,90):.4f} ret_mean={pooled.mean():.4f} "
          f"frac_pos={(pooled>0).mean():.4f} frac_zero={(pooled==0).mean():.4f} "
          f"excess_med={np.median(pooled_e):.4f} frac_excess_pos={(pooled_e>0).mean():.4f}")

# context baseline: all calendar months 2021-04..2026-11 (skip hist warmup
# 2021-01..03 per 1670), same monthly defs; description only, no test/rule
base_months = [mo for mo in months if mo >= "2021-04"]
for prin in (10000, 100000):
    meds, eqws, excs = [], [], []
    for mo in base_months:
        s = month_stats(mo, prin)
        meds.append(np.median(s["ret"])); eqws.append(s["eqw"])
        excs.append(np.median(s["exc"]))
    meds, eqws, excs = map(np.array, (meds, eqws, excs))
    print(f"BASELINE_ALLMONTHS principal={prin} n_months={len(base_months)} "
          f"span={base_months[0]}..{base_months[-1]} "
          f"ret_med_of_meds={np.median(meds):.4f} ret_mean_of_meds={meds.mean():.4f} "
          f"ret_p10_of_meds={np.percentile(meds,10):.4f} ret_p90_of_meds={np.percentile(meds,90):.4f} "
          f"pos_by_med={int((meds>0).sum())}/{len(base_months)} zero_by_med={int((meds==0).sum())}/{len(base_months)} "
          f"eqw_med={np.median(eqws):.4f} eqw_mean={eqws.mean():.4f} eqw_pos={int((eqws>0).sum())}/{len(base_months)} "
          f"excess_med_of_meds={np.median(excs):.4f} excess_mean_of_meds={excs.mean():.4f} "
          f"excess_pos_by_med={int((excs>0).sum())}/{len(base_months)}")
print("NOTE n=6 events, two next months are themselves gate full-off "
      "(2024-07, 2026-07) so events overlap/are not independent; "
      "all six next months exist in sample (last 2026-11, data ends 2026-11-30); "
      "small sample description only, no rule, no threshold scan, no passing verdict")
print("DONE")
