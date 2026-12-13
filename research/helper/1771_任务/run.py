"""1771 cold-pool parameter neighbourhood: price floor 2/3/4 x ST-history earnings-distress proxy f0/f250/fever (earnings field absent, unverified) x float-mcap-proxy pct cap 0.2/0.5/1.0 (true mcap absent, unverified), 27 cells, engine verbatim from 1765_task/run.py head, baseline anchor must match. Description only, no optimum, no passing verdict (292). Data ends 2026-11-30."""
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
# ---------- 1771: cold-pool parameter neighbourhood (description only) ----------
# Grid pre-declared here before any cell is read: price floor {2,3,4} x
# ST-history proxy {f0,f250,fever} x float-mcap-proxy pct cap {0.2,0.5,1.0}
# = 27 parameter cells. Baseline cell (3,120,1.0) must reproduce 1765 anchors.
# NO earnings/financial field and NO market-cap field exist in the engine data
# (cache_full5_v2: OHLCV; bs_aligned_v2: isST/amt/close_bs) -- both dimensions
# below are labelled proxies, unverified as earnings/market-cap:
#  - "fin proxy" = ST-history tier: f0 exclude current isST only (baseline),
#    f250 also exclude any isST in prior 250d, fever exclude any isST since
#    panel start 2020-09-28 (lookback truncated there). ST is a distress/loss
#    flag, NOT an earnings threshold. Earnings threshold: unverified.
#  Pilot note: a first 27-cell grid using nhist>=120/250/500 as fin proxy was
#  discarded before delivery because nhist counts from panel start, so h500
#  had no 2021 trades (calendar truncation confound). Those 27 pilot cells
#  still count toward trials examined: total 54 param cells seen.
#  - "mcap proxy" = float-mcap proxy = 20d mean amt(yuan)/(20d mean turn%/100),
#    turn from turn_aligned_v2.npz; used ONLY as within-elig cross-sectional
#    percentile cap, so any constant unit scale cancels. True total mcap: unverified.
# Gate (above_f) and EW control fixed at full-universe 1765 caliber for all cells.
# Neighbourhood description only: no optimum picked, no passing verdict (292:
# no split-half run, so no cell may be reported as passing candidate).
import time
_t0 = time.time()
turn_d = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)
assert list(turn_d["days"]) == days and list(turn_d["syms"]) == syms
TURN = turn_d["turn"].astype(float)
_tok = np.isfinite(TURN) & (TURN > 0)
turn20 = np.where(rsum(_tok, 20) > 0,
                  rsum(np.where(_tok, TURN, 0.0), 20) / np.maximum(rsum(_tok, 20), 1),
                  np.nan)
amt20_yuan = amt_raw * 100.0  # amt_raw = mean(amt/100); restore yuan scale
mcap_proxy = np.where(np.isfinite(turn20) & (turn20 > 0) & (amt20_yuan > 0),
                      amt20_yuan / (turn20 / 100.0), np.nan)
print(f"PROXY1771 turn_finite_pos_frac={_tok.mean():.4f} "
      f"mcap_proxy_finite_frac={np.isfinite(mcap_proxy).mean():.4f} "
      f"mcap_proxy_med_yi={np.nanmedian(mcap_proxy)/1e8:.2f} "
      f"note=proxy_only_true_mcap_and_earnings_unverified")
mret_f, above_f, elig_f, mask_f = half_setup(None)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")

_cache = {}
st250 = rsum(ISST, 250); st_ever = np.cumsum(ISST, 0)
def cell_masks(price, fin):
    key = (price, fin)
    if key in _cache: return _cache[key]
    fin_ok = np.ones_like(ISST) if fin == 0 else (st250 == 0 if fin == 250 else st_ever == 0)
    elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) \
        & np.isfinite(off60) & main & (~ISST) & fin_ok & np.isfinite(RAW) \
        & (RAW >= price) & (amt_raw > 0)
    mask_base = elig & (pct_within(r20, elig) > 0.6) \
        & (pct_within(amt_raw, elig) <= 0.2) & (pct_within(off60, elig) <= 0.2)
    mcap_pct = pct_within(np.log(mcap_proxy), elig)
    _cache[key] = (elig, mask_base, mcap_pct)
    return _cache[key]

CELLS = [(p, h, c) for p in (2, 3, 4) for h in (0, 250, 9999) for c in (0.2, 0.5, 1.0)]
print(f"GRID1771 param_cells={len(CELLS)} price=(2,3,4) fin_STproxy=(f0,f250,fever) "
      f"mcap_pct_cap=(0.2,0.5,1.0) per_cell=flat_costs(0.0025,0.005,0.01)+real_lot_1w_slip0.001 "
      f"seeds=30 paths_total={len(CELLS)*4*30} trial_count_param_cells={len(CELLS)} trials_examined_incl_discarded_pilot=54 "
      f"warning=max_over_27_correlated_cells_is_selection_biased_no_optimum_picked")
results = {}
for ci, (price, hist, cap) in enumerate(CELLS):
    elig, mask_base, mcap_pct = cell_masks(price, hist)
    mask = mask_base if cap >= 1.0 else mask_base & (mcap_pct <= cap)
    cands = cold_cands(mask, elig, above_f)
    tag = f"c{ci:02d}_p{price}_f{hist}_m{cap}"
    elig_med = float(np.median(elig[s0:e0].sum(1)))
    mask_med = float(np.median(mask[s0:e0].sum(1)))
    mask_mean = float(mask[s0:e0].sum(1).mean())
    cand_days = int(sum(1 for t in range(s0, e0) if cands[t] is not None))
    cov = float(np.isfinite(mcap_proxy[s0:e0][elig[s0:e0]]).mean()) if elig[s0:e0].any() else float("nan")
    print(f"FUNNEL1771 {tag} elig_med={elig_med:.0f} mask_med={mask_med:.0f} "
          f"mask_mean={mask_mean:.2f} cand_days={cand_days} mcap_proxy_cov_in_elig={cov:.4f}")
    row = dict(price=price, fin=hist, cap=cap, elig_med=elig_med, mask_med=mask_med,
               mask_mean=mask_mean, cand_days=cand_days, cov=cov)
    for cost in (0.0025, 0.005, 0.01):
        cur, sts, _ = run_cell(cands, "flat", cost)
        o = report(f"{tag}_flat{cost}", cur, mret_f, sts)
        row[f"flat{cost}"] = o
        row[f"trades_flat{cost}"] = float(np.median([x["ntr"] for x in sts]))
    cur, sts, fees = run_cell(cands, "real_lot", (10000.0, 0.001))
    o = report(f"{tag}_real1w", cur, mret_f, sts); fee_report(f"{tag}_real1w", fees)
    row["real1w"] = o; row["trades_real"] = float(np.median([x["ntr"] for x in sts]))
    results[(price, hist, cap)] = row
    b = row["flat0.005"]
    print(f"CELL1771 {tag} flat_med_025_05_1={row['flat0.0025']['med']:.4f}/"
          f"{b['med']:.4f}/{row['flat0.01']['med']:.4f} p10={b['p10']:.4f} p90={b['p90']:.4f} "
          f"mdd_med={b['mdd_med']:.4f} mdd_worst={b['mdd_worst']:.4f} "
          f"seg={b['segs'][0]:.4f}/{b['segs'][1]:.4f} "
          f"yrs={'/'.join(f'{y:.4f}' for y in b['yrs'])} "
          f"t0={b['t0_med']:.3f} teqw={b['t_eqw_med']:.3f} teqw_p10={b['t_eqw_p10']:.3f} "
          f"trades_med={row['trades_flat0.005']:.0f} real1w_med={o['med']:.4f} "
          f"real1w_p10={o['p10']:.4f} real1w_mdd={o['mdd_med']:.4f} "
          f"elapsed_s={time.time()-_t0:.1f}")
    if (price, hist, cap) == (3, 0, 1.0):
        ok = (abs(row["flat0.0025"]["med"]-2.9899) < 5e-5
              and abs(b["med"]-2.3442) < 5e-5
              and abs(row["flat0.01"]["med"]-1.4380) < 5e-5
              and abs(o["med"]-2.4260) < 5e-5)
        print(f"ANCHOR1771 baseline_p3_f0_m1.0 match={ok} "
              f"flat={row['flat0.0025']['med']:.4f}/{b['med']:.4f}/{row['flat0.01']['med']:.4f} "
              f"real1w={o['med']:.4f} must=2.9899/2.3442/1.4380/2.4260")
        if not ok:
            print("STOP anchor mismatch; heatmaps NOT read"); raise SystemExit(1)

def heat(title, fixed, rows, cols, get):
    print(f"HEAT1771 {title} fixed={fixed} metric=flat0.005_terminal_median_30seeds")
    print("HEAT1771   " + " ".join(f"{c:>18}" for c in cols))
    for r in rows:
        print(f"HEAT1771 {r:>10} " + " ".join(f"{get(r, c):18.4f}" for c in cols))
heat("price_x_mcapcap", "f0", [2, 3, 4], ["mcap<=0.2", "mcap<=0.5", "mcap<=1.0"],
     lambda p, c: results[(p, 0, float(c.split("<=")[1]))]["flat0.005"]["med"])
heat("price_x_finSTproxy", "mcap<=1.0", [2, 3, 4], ["f0", "f250", "fever"],
     lambda p, c: results[(p, {"f0":0,"f250":250,"fever":9999}[c], 1.0)]["flat0.005"]["med"])
heat("finSTproxy_x_mcapcap", "price3", [0, 250, 9999], ["mcap<=0.2", "mcap<=0.5", "mcap<=1.0"],
     lambda h, c: results[(3, h, float(c.split("<=")[1]))]["flat0.005"]["med"])
for metric, lab in [("flat0.0025", "flat0.0025"), ("flat0.01", "flat0.01"), ("real1w", "real1w")]:
    print(f"HEAT1771 price_x_mcapcap_f0 metric={lab}_terminal_median")
    for p in (2, 3, 4):
        print(f"HEAT1771 p{p} " + " ".join(
            f"{results[(p,0,c)][metric]['med']:.4f}" for c in (0.2, 0.5, 1.0)))
meds = np.array([r["flat0.005"]["med"] for r in results.values()])
print(f"DIST1771 flat0.005_med_over_27cells min={meds.min():.4f} p25={np.percentile(meds,25):.4f} "
      f"med={np.median(meds):.4f} p75={np.percentile(meds,75):.4f} max={meds.max():.4f} "
      f"frac_ge2={(meds>=2).mean():.4f} frac_below1={(meds<1).mean():.4f} "
      f"note=distribution_only_max_cell_not_selected_not_a_candidate")
# one-at-a-time neighbourhood deltas vs baseline (description, no ranking claim)
base = results[(3, 0, 1.0)]["flat0.005"]["med"]
for key in [(2,0,1.0),(4,0,1.0),(3,250,1.0),(3,9999,1.0),(3,0,0.5),(3,0,0.2)]:
    r = results[key]
    print(f"OAT1771 cell={key} flat0.005_med={r['flat0.005']['med']:.4f} "
          f"delta_vs_baseline={r['flat0.005']['med']-base:+.4f} "
          f"ratio={r['flat0.005']['med']/base:.4f} mask_med={r['mask_med']:.0f} "
          f"trades_med={r['trades_flat0.005']:.0f}")
print("NOTE1771 description only: 27 correlated cells on same history/seeds, "
      "neighbourhood chosen after baseline known (post-hoc), max cell is "
      "selection-biased (multiple testing; cumulative prior trial count unverified); "
      "earnings threshold unverified (ST-history proxy is not profitability); 27 discarded pilot cells counted, 54 trials examined, true market "
      "cap unverified (float-mcap proxy percentile only); no optimum picked, no "
      "split-half, no passing verdict (292). Data ends 2026-11-30, 2026 is Jan-Nov.")
print(f"ELAPSED1771 total_s={time.time()-_t0:.1f}")
