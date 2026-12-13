"""1777 random control: same K=1 holding count, same gate/hold10/turnover mechanics,
random pick from full elig pool (1765 cands_r) vs 62 single-ticket mask pick (cands_f),
expanded from existing 30 seeds (k=0..29, bit-identical rng(k,t) shuffle engine) to
1000 seeds (k=0..999 = existing 30 + 970 new), terminal quantiles only.
Cells: strat/rand(1765 elig any gate day)/rand2(same-opportunity-days: elig pool only
on days mask cands exist, primary same-turnover control) x {flat (trade returns reused
for 0.25/0.5/1% tiers), real_lot slip0.1% 1w, real_lot slip0.1% 10w} = 9x1000=9000 paths.
0 parameter search. Description only, no passing verdict (292: no split-half here).
Anchors (first-30 medians from 1765) must match or script stops. Data ends 2026-11-30.
Engine/features/gate/mask/elig verbatim from 1765_task/run.py; passive per-day/trade
recording stripped (no calculation change, anchor-checked)."""
import os, time, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

T_START = time.time()
NSEED = 1000
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"window={days[s0]}..{days[e0]} ndays={e0-s0+1} nseed={NSEED} "
      f"(existing k=0..29 + new k=30..999)")

# ---------- shared features (1765 verbatim) ----------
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

def run_one(k, cands, kind, param, Hd=10):
    """1765 K=1 engine, passive recording stripped. kind='flat' param=cost (curve at
    that cost; closed trade returns + open factor returned for other tiers);
    kind='real_lot' param=(principal, slip). rng(k,t) shuffle, take first."""
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold = -1; ent = 0; exd = 0; pend = -1
    notional = 0.0; leftover = 0.0; buyfee = 0.0
    eq = np.zeros(e0-s0+1)
    ntr = att = blk = sub = nosub = decide = skip = entries = 0
    hold_days = pend_days = 0
    closed_rs = []; entry_ts = []
    def try_buy(i, t):
        nonlocal decide, skip, hold, ent, exd, notional, leftover, buyfee, entries
        decide += 1
        if kind == "flat":
            hold = i; ent = t; exd = t+Hd; entries += 1; entry_ts.append(t); return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0):
            skip += 1; return False
        sh = int(cash // (100*px*(1+slip)))
        while sh > 0 and sh*100*px*(1+slip) + buy_fees(sh*100*px*(1+slip), days[t]) > cash: sh -= 1
        if sh == 0:
            skip += 1; return False
        notional = sh*100*px
        buyfee = buy_fees(notional*(1+slip), days[t])
        leftover = cash - notional*(1+slip) - buyfee
        hold = i; ent = t; exd = t+Hd; entries += 1; entry_ts.append(t)
        return True
    for t in range(s0, e0+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold]/P[ent, hold]-1
            if kind == "flat":
                cash *= (1+r-param); closed_rs.append(float(r))
            else:
                sn = notional*(1+r)*(1-slip); sf = sell_fees(sn, days[t])
                cash = leftover + sn - sf
            hold = -1; ntr += 1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t)
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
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
    open_factor = float(P[e0, hold]/P[ent, hold]) if hold >= 0 else 1.0
    return eq, dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub, decide=decide,
                    skip=skip, entries=entries, hold_days=hold_days,
                    pend_days=pend_days, closed_rs=closed_rs,
                    open_factor=open_factor, open_at_end=int(hold >= 0), entry_ts=tuple(entry_ts))

# ---------- stats ----------
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly_from(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def seg_year_medians(cur):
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

QS = [1, 5, 10, 25, 50, 75, 90, 95, 99]
def qstr(v):
    v = np.asarray(v, float)
    return " ".join(f"p{q}={np.percentile(v,q):.4f}" for q in QS) + \
           f" min={v.min():.4f} max={v.max():.4f} mean={v.mean():.4f}"

mret_f, above_f, elig_f, mask_f = half_setup(None)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")
cands_f = cold_cands(mask_f, elig_f, above_f)   # 62 mask pool
cands_r = cold_cands(elig_f, elig_f, above_f)   # random: same gate/timing, elig pool
cands_r2 = [cands_r[t] if cands_f[t] is not None else None for t in range(T)]
for nm, cd in [("mask", cands_f), ("elig_rand", cands_r), ("elig_rand2_sameopp", cands_r2)]:
    sizes = [len(cd[t]) for t in range(s0, e0) if cd[t] is not None]
    print(f"CANDS {nm} days_with_cands={len(sizes)} pool_size_med={np.median(sizes):.0f} "
          f"p10={np.percentile(sizes,10):.0f} p90={np.percentile(sizes,90):.0f} "
          f"min={min(sizes)} max={max(sizes)}")
eqw = np.cumprod(1+mret_f[s0:e0+1])
eqw_mdd = float((np.concatenate([[1.0], eqw]) /
                 np.maximum.accumulate(np.concatenate([[1.0], eqw]))-1).min())
we = weekly_from(eqw[None, :])[0]
print(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} nweeks={len(GROUPS)}")

CELLS = [("strat_flat", cands_f, "flat", 0.005),
         ("rand_flat", cands_r, "flat", 0.005),
         ("strat_lot_10000", cands_f, "real_lot", (10000.0, 0.001)),
         ("rand_lot_10000", cands_r, "real_lot", (10000.0, 0.001)),
         ("strat_lot_100000", cands_f, "real_lot", (100000.0, 0.001)),
         ("rand_lot_100000", cands_r, "real_lot", (100000.0, 0.001)),
         ("rand2_flat", cands_r2, "flat", 0.005),
         ("rand2_lot_10000", cands_r2, "real_lot", (10000.0, 0.001)),
         ("rand2_lot_100000", cands_r2, "real_lot", (100000.0, 0.001))]
# anchors: first-30 medians (1765 output) ; flat tiers checked via trade returns
ANCH = {"strat_flat": {0.0025: 2.9899, 0.005: 2.3442, 0.01: 1.4380},
        "strat_lot_10000": 2.4260, "strat_lot_100000": 2.7549,
        "rand_lot_10000": 0.7200, "rand_lot_100000": 0.8214}
RES = {}
anchor_ok = abs(eqw[-1]-1.3631) < 0.00005
def compute_cell(idx):
    import io, contextlib
    name, cands, kind, param = CELLS[idx]
    _buf = io.StringIO(); _aok = True
    with contextlib.redirect_stdout(_buf):
        t0 = time.time()
        curves = np.empty((NSEED, e0-s0+1)); sts = []
        for k in range(NSEED):
            eq, st = run_one(k, cands, kind, param)
            curves[k] = eq; sts.append(st)
        fin = curves[:, -1].copy()
        tiers = {}
        if kind == "flat":
            for cost in (0.0025, 0.005, 0.01):
                tiers[cost] = np.array([np.prod([1+r-cost for r in st["closed_rs"]],
                                                 initial=1.0)*st["open_factor"]
                                        for st in sts])
            recon = float(np.abs(tiers[0.005]-fin).max())
        else:
            recon = 0.0
        ext = np.hstack([np.ones((NSEED, 1)), curves])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly_from(curves)
        t_vs0 = w.mean(1)/(w.std(1, ddof=1)/np.sqrt(w.shape[1]))
        dw = w - we[None, :]
        t_vseqw = dw.mean(1)/(dw.std(1, ddof=1)/np.sqrt(dw.shape[1]))
        segs, yrs = seg_year_medians(curves)
        RES[name] = dict(fin=fin, tiers=tiers, mdd=mdd, sts=sts, segs=segs, yrs=yrs,
                         t_vs0=t_vs0, t_vseqw=t_vseqw)
        # anchor on first 30
        if name in ANCH:
            if isinstance(ANCH[name], dict):
                for cost, must in ANCH[name].items():
                    med30 = float(np.median(tiers[cost][:30]))
                    ok = abs(med30-must) < 0.00005; _aok &= ok
                    print(f"ANCHOR {name} flat{cost} first30_med={med30:.4f} must={must:.4f} match={ok}")
            else:
                med30 = float(np.median(fin[:30])); must = ANCH[name]
                ok = abs(med30-must) < 0.00005; _aok &= ok
                print(f"ANCHOR {name} first30_med={med30:.4f} must={must:.4f} match={ok}")
        print(f"CELL {name} nseed={NSEED} elapsed_s={time.time()-t0:.1f} recon_max_err={recon:.2e} "
              f"open_at_end_n={sum(st['open_at_end'] for st in sts)}")
        print(f"TERM {name} {qstr(fin)} frac_below1={(fin<1).mean():.4f} frac_ge2={(fin>=2).mean():.4f}")
        print(f"TERM30 {name} med={np.median(fin[:30]):.4f} p10={np.percentile(fin[:30],10):.4f} "
              f"p90={np.percentile(fin[:30],90):.4f} | TERM970NEW med={np.median(fin[30:]):.4f} "
              f"p10={np.percentile(fin[30:],10):.4f} p90={np.percentile(fin[30:],90):.4f}")
        for cost in (0.0025, 0.005, 0.01):
            if kind == "flat":
                v = tiers[cost]
                print(f"TIER {name} cost={cost} {qstr(v)} frac_below1={(v<1).mean():.4f} "
                      f"frac_ge2={(v>=2).mean():.4f}")
        print(f"MDD {name} {qstr(mdd)}")
        print(f"SEG {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} " +
              " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)) +
              " (segment/year medians over 1000 seeds, not multiplicative)")
        print(f"WKT {name} vs0 med={np.median(t_vs0):.3f} p10={np.percentile(t_vs0,10):.3f} "
              f"p90={np.percentile(t_vs0,90):.3f} frac_pos={(t_vs0>0).mean():.4f} | "
              f"vsEQW med={np.median(t_vseqw):.3f} p10={np.percentile(t_vseqw,10):.3f} "
              f"p90={np.percentile(t_vseqw,90):.3f} frac_pos={(t_vseqw>0).mean():.4f} nweeks={len(GROUPS)}")
        for f in ("ntr", "entries", "att", "blk", "sub", "nosub", "decide", "skip",
                  "hold_days", "pend_days"):
            v = np.array([st[f] for st in sts], float)
            print(f"TURN {name} {f} med={np.median(v):.0f} p10={np.percentile(v,10):.0f} "
                  f"p90={np.percentile(v,90):.0f} min={v.min():.0f} max={v.max():.0f} mean={v.mean():.2f}")
    return name, RES.pop(name), _buf.getvalue(), _aok
import multiprocessing as _mp
with _mp.get_context("fork").Pool(4) as _pool:
    for _nm, _res, _lines, _aok in _pool.map(compute_cell, range(len(CELLS))):
        RES[_nm] = _res; anchor_ok &= _aok; print(_lines, end="")
from collections import Counter as _Counter
for _nm in RES:
    _sch = _Counter(st["entry_ts"] for st in RES[_nm]["sts"])
    print(f"SCHED {_nm} distinct_entry_schedules={len(_sch)} "
          f"modal_schedule_share={_sch.most_common(1)[0][1]/NSEED:.4f} "
          f"modal_n_entries={len(_sch.most_common(1)[0][0])}")
print(f"ANCHOR_ALL match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; quantiles NOT read"); raise SystemExit(1)

# ---------- strat position inside random distribution + paired diff ----------
print("DEF1777 pctile_of_strat_med_in_rand = share of 1000 rand terminals <= strat "
      "1000-seed median (descriptive position only); paired diff = strat_k - rand_k "
      "same seed index k (arbitrary pairing: same rng seed label, different pools, "
      "not common random numbers); turnover equality is by construction K=1/gate/"
      "hold10/exit-deferral identical, realized trades differ via limit-up substitute/"
      "lot-skip/exit-deferral on the drawn stock")
for sname, rname in [("strat_flat", "rand2_flat"),
                     ("strat_lot_10000", "rand2_lot_10000"),
                     ("strat_lot_100000", "rand2_lot_100000"),
                     ("strat_flat", "rand_flat"),
                     ("strat_lot_10000", "rand_lot_10000"),
                     ("strat_lot_100000", "rand_lot_100000")]:
    sf, rf = RES[sname]["fin"], RES[rname]["fin"]
    if sname == "strat_flat":
        for cost in (0.0025, 0.005, 0.01):
            sv, rv = RES[sname]["tiers"][cost], RES[rname]["tiers"][cost]
            print(f"POS {sname}_vs_{rname} cost={cost} strat_med={np.median(sv):.4f} "
                  f"rand_med={np.median(rv):.4f} incr_med={np.median(sv)-np.median(rv):.4f} "
                  f"ratio_med={np.median(sv)/np.median(rv):.4f} "
                  f"pctile_strat_med_in_rand={(rv<=np.median(sv)).mean():.4f} "
                  f"pctile_strat_p10_in_rand={(rv<=np.percentile(sv,10)).mean():.4f} "
                  f"paired_frac_strat_gt_rand={(sv>rv).mean():.4f} "
                  f"paired_diff {qstr(sv-rv)}")
    else:
        print(f"POS {sname}_vs_{rname} strat_med={np.median(sf):.4f} rand_med={np.median(rf):.4f} "
              f"incr_med={np.median(sf)-np.median(rf):.4f} "
              f"ratio_med={np.median(sf)/np.median(rf):.4f} "
              f"pctile_strat_med_in_rand={(rf<=np.median(sf)).mean():.4f} "
              f"pctile_strat_p10_in_rand={(rf<=np.percentile(sf,10)).mean():.4f} "
              f"paired_frac_strat_gt_rand={(sf>rf).mean():.4f} "
              f"paired_diff {qstr(sf-rf)}")
    for f in ("ntr", "hold_days", "att", "skip"):
        sv = np.array([st[f] for st in RES[sname]["sts"]], float)
        rv = np.array([st[f] for st in RES[rname]["sts"]], float)
        print(f"TURNDIFF {sname}_minus_{rname} {f} strat_med={np.median(sv):.0f} "
              f"rand_med={np.median(rv):.0f} med_diff={np.median(sv-rv):.0f} "
              f"mean_diff={np.mean(sv-rv):.2f}")
print(f"TRIALS param_search=0 cells=9 seeds_per_cell={NSEED} paths_total={9*NSEED} "
      f"existing_seeds_reused=30 new_seeds=970 flat_tiers_from_same_paths=3 "
      f"total_elapsed_s={time.time()-T_START:.1f}")
print("NOTE1777 description only: seeds are repeated draws conditional on the "
      "pre-existing historically-screened rule/gate/universe, not independent "
      "strategy trials and not OOS; quantile position is not a significance or "
      "passing claim; no split-half in this item, no passing verdict (292); "
      "real slip 0.1% assumed, true slip unverified; EQW no cost, incl ST/low-price "
      "caliber per 1710; data ends 2026-11-30, 2026 is Jan-Nov")
