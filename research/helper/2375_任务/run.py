#!/usr/bin/env python3
"""2375 (canonical rerun): cold-pool parameter neighbourhood heatmap.

Grid: price floor raw close_bs >= 3/4/5 yuan x earnings tier
(off / eps_ge0 / eps_gt0_strict) x hold 5/10/20 days = 27 cells (trials=27).
Main cost 0.5%; baseline cell (3 yuan / off / hold10) also reported at
0.25/0.5/1% (same trades, cost settled at sale); random control
mask := baseline elig, hold10. Seeds 0-29. No parameter selection, no
split-half, so NO cell may be called a passing candidate. Highest cell =
full-sample peak only, not adoptable.

Canonical engine (unified with 2374/2376/2377/2378; baseline cell terminal
median at 0.5% must agree across all five):
  * signal day s, entry t=s+1 at OPEN; market gate above[s]
    (main-board equal-weight level > its 20d mean, evaluated on s);
  * entries first at open t, exits after at close t: a slot exiting at
    close t does NOT take part in entry at open t;
  * adjusted price P = cumprod(1+Rc), Rc = close returns with |R|>25%
    zeroed; ent_adj = P[t-1]*O[t]/Cf[t-1]; exit/mark ratio = P[x]/ent_adj;
  * 8 slots, fixed partition (each slot starts 1/8, compounds on its own);
    candidates pre-filtered executable at open t (traded & O>0 finite &
    open gain O[t]/Cf[t-1]-1 < 9.5%), already-held names removed, then
    rng = default_rng((seed, t)); rng.shuffle(candidates), fill free slots
    in slot order;
  * exit at t+H close, deferred while limit-down-sealed / suspended,
    forced exit at window end e0; cost deducted at sale: cap *= ratio-cost.
  * price threshold AND earnings tier both act on elig; the cold-pool
    percentiles (r20 pct>0.6, amt_raw pct<=0.2, off60 pct<=0.2) are computed
    within that (price x earnings) elig:
      off            : no earnings filter
      eps_ge0        : latest disclosed epsTTM (pubDate<=s) >= 0,
                       no record -> retained; NaN eps -> dropped
      eps_gt0_strict : epsTTM > 0, no record -> dropped
    fin_bs.csv.gz code sh.600000 -> sh600000; same code+pubDate duplicates
    resolved to latest statDate.
Entries t in [2021-01-04, 2026-11-27] (signals 2020-12-31..2026-11-26),
NAV window 2021-01-04..2026-11-30. Features follow 1640_task/run.py
(r20, off60, amt_raw 20d mean of amt/100, bad60, nhist, PIT isST, main
board incl. delisted).
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
F_PANEL = f"{W}/data/cache_full5_v2.npz"
F_BS = f"{W}/bs_aligned_v2.npz"
F_FIN = f"{W}/data/fin_bs.csv.gz"
for f in (F_PANEL, F_BS, F_FIN):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    print(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F_PANEL, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F_BS, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003")
                 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04")
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
PRICES = (3, 4, 5); FINS = ("off", "eps_ge0", "eps_gt0_strict"); HOLDS = (5, 10, 20)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1} "
      f"entries={days[s0]}..{days[e0-1]} signals={days[s0-1]}..{days[e0-2]}")
print("TRIALS grid_cells=27 main_cost=0.005 baseline_costs=0.0025/0.005/0.01 "
      "plus_random_control=1 seeds=0-29 no_selection no_split_half")

# ---------- shared features (1640 verbatim) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
    out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS / 100.0, 0.0), 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
base_elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20)
             & np.isfinite(off60) & main & (~ISST))
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o + 0.5) / len(idx)
    return Pp
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
print(f"GATE above[s] open_signal_days={int(above[s0-1:e0-1].sum())}/{e0-s0} "
      f"(signals {days[s0-1]}..{days[e0-2]})")

# ---------- PIT earnings panel: latest epsTTM with pubDate <= s ----------
fin = pd.read_csv(F_FIN, usecols=["code", "pubDate", "statDate", "epsTTM"])
fin["pubDate"] = fin["pubDate"].astype(str); fin["statDate"] = fin["statDate"].astype(str)
fin = fin.sort_values(["code", "pubDate", "statDate"]).drop_duplicates(
    ["code", "pubDate"], keep="last")
print(f"FIN rows_after_dedup={len(fin)} codes={fin['code'].nunique()} "
      f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
      f"epsTTM_nan={int(fin['epsTTM'].isna().sum())} "
      f"dup_code_pubDate_resolved_to_latest_statDate")
eps = np.full((T, N), np.nan); has_rec = np.zeros((T, N), bool)
sym_idx = {s: i for i, s in enumerate(syms)}; days_arr = np.array(days); matched = 0
for code, g in fin.groupby("code", sort=False):
    sym = code.replace(".", "")
    if sym not in sym_idx:
        continue
    matched += 1
    k = np.searchsorted(g["pubDate"].values, days_arr, side="right") - 1
    vals = g["epsTTM"].values.astype(float)
    j = sym_idx[sym]
    has_rec[:, j] = k >= 0
    eps[:, j] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
print(f"FIN matched_codes={matched}/{fin['code'].nunique()} panel_syms={N} "
      f"syms_never_matched={int((~has_rec.any(0)).sum())}")
fin_ok = {
    "off": np.ones((T, N), bool),
    "eps_ge0": (~has_rec) | (np.isfinite(eps) & (eps >= 0)),
    "eps_gt0_strict": has_rec & np.isfinite(eps) & (eps > 0),
}

# executable at entry t: traded & O finite >0 & open gain < 9.5%
open_gain = np.full_like(C, np.nan)
open_gain[1:] = O[1:] / Cf[:-1] - 1
executable = traded & np.isfinite(O) & (O > 0) & np.isfinite(Cf) & (Cf > 0) \
    & np.isfinite(open_gain) & (open_gain < 0.095)

# ---------- candidate masks per price x fin (both act on elig) ----------
SIG = slice(s0 - 1, e0 - 1)  # signal days s for entries t in [s0, e0)
def entry_lists(mask):
    """entry t -> executable candidate idx (gate above[s], s=t-1)."""
    entry_cands = [None] * T
    cand_gate = cand_exec = days_with = 0
    for t in range(s0, e0):
        s = t - 1
        if not above[s]:
            continue
        idx = np.where(mask[s])[0]
        cand_gate += len(idx)
        if len(idx):
            idx = idx[executable[t, idx]]
            cand_exec += len(idx)
            if len(idx):
                entry_cands[t] = idx; days_with += 1
    return entry_cands, int(cand_gate), int(cand_exec), int(days_with)

combos = {}   # (price, fin) -> dict(entry_cands, funnel counts)
elig_by_combo = {}
mask_by_combo = {}
for price in PRICES:
    for fin_name in FINS:
        elig = base_elig & np.isfinite(RAW) & (RAW >= price) & (amt_raw > 0) \
            & fin_ok[fin_name]
        elig_by_combo[(price, fin_name)] = elig
        mask = (elig & (pct_within(r20, elig) > 0.6)
                & (pct_within(amt_raw, elig) <= 0.2)
                & (pct_within(off60, elig) <= 0.2))
        mask_by_combo[(price, fin_name)] = mask
        entry_cands, cand_gate, cand_exec, days_with = entry_lists(mask)
        combos[(price, fin_name)] = dict(entry_cands=entry_cands,
                                         cand_gate=cand_gate,
                                         cand_exec=cand_exec,
                                         days_with=days_with)
        exec_med = np.median([len(entry_cands[t]) for t in range(s0, e0)
                              if entry_cands[t] is not None])
        print(f"FUNNEL price>={price} fin={fin_name} "
              f"elig_stockdays_signalwindow={int(elig[SIG].sum())} "
              f"elig_per_day_med={np.median(elig[SIG].sum(1)):.0f} "
              f"cand_stockdays_signalwindow={int(mask[SIG].sum())} "
              f"cand_per_day_med={np.median(mask[SIG].sum(1)):.0f} "
              f"cand_stockdays_gateopen={cand_gate} "
              f"executable_stockdays={cand_exec} "
              f"entry_days_with_cands={days_with} "
              f"exec_per_entryday_med={exec_med:.0f}")
    ge = mask_by_combo[(price, "eps_ge0")]; st_ = mask_by_combo[(price, "eps_gt0_strict")]
    gate_sig = np.zeros(T, bool); gate_sig[s0-1:e0-1] = above[s0-1:e0-1]
    print(f"EPS_TIER_DIFF price>={price} "
          f"ge0_minus_strict_cand_stockdays_gateopen="
          f"{int((ge & ~st_ & gate_sig[:, None]).sum())} "
          f"strict_minus_ge0_cand_stockdays_gateopen="
          f"{int((st_ & ~ge & gate_sig[:, None]).sum())} "
          f"(elig differs by tier, percentiles recomputed within each elig)")

# random control: mask := baseline elig (price3, off), same gate/entry
rand_entry, rc_gate, rc_exec, rc_days = entry_lists(elig_by_combo[(3, "off")])
print(f"FUNNEL random_control mask=baseline_elig_price3_off "
      f"cand_stockdays_gateopen={rc_gate} executable_stockdays={rc_exec} "
      f"entry_days_with_cands={rc_days}")

# ---------- canonical engine: 8 fixed-partition slots ----------
def run_one(entry_cands, Hd, seed, K=8):
    cap = np.full((K, 3), 1.0 / K)
    hold = [-1] * K; ent_adj = [0.0] * K; exd = [0] * K
    eq = np.zeros((e0 - s0 + 1, 3)); ntr = 0; entries = 0
    costs = np.array(COSTS)
    for t in range(s0, e0 + 1):
        # 1) entries at open t (slots exiting at close t still busy)
        if t < e0 and entry_cands[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in entry_cands[t] if int(i) not in held]
                if cl:
                    rng = np.random.default_rng((seed, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t + Hd; entries += 1
                        ent_adj[j] = P[t - 1, i] * O[t, i] / Cf[t - 1, i]
        # 2) exits at close t
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                cap[j] *= (P[t, i] / ent_adj[j] - costs)
                hold[j] = -1; ntr += 1
        # 3) mark at close
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * P[t, hold[j]] / ent_adj[j]
        eq[t - s0] = v.sum(0)
    return eq, ntr, entries

def run_cell(entry_cands, Hd):
    """30 seeds, each cell run independently. Returns (curves[30,ndays,3], trades)."""
    curves, trades = [], []
    for seed in range(30):
        eq, ntr, _ = run_one(entry_cands, Hd, seed)
        curves.append(eq); trades.append(ntr)
    return np.array(curves), trades

# ---------- stats ----------
dts = days[s0:e0 + 1]
def seg_year(cur05):
    segs, yrs = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur05[:, idx[0] - 1] if idx[0] > 0 else np.ones(len(cur05))
        segs.append(float(np.median(cur05[:, idx[-1]] / base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur05[:, idx[0] - 1] if idx[0] > 0 else np.ones(len(cur05))
        yrs.append(float(np.median(cur05[:, idx[-1]] / base)))
    return segs, yrs

def cell_stats(curves, trades):
    out = {"by_cost": {}}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext / np.maximum.accumulate(ext, 1) - 1).min(1)
        out["by_cost"][str(cost)] = dict(
            med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
            p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
            mdd_worst=float(mdd.min()))
    segs, yrs = seg_year(curves[:, :, 1])
    out.update(segs=segs, yrs=yrs, trades_med=float(np.median(trades)),
               both_segs_gt1=bool(segs[0] > 1 and segs[1] > 1))
    return out

grid = []
curves_store = {}
for price in PRICES:
    for fin_name in FINS:
        combo = combos[(price, fin_name)]
        for h in HOLDS:
            curves, trades = run_cell(combo["entry_cands"], h)
            curves_store[(price, fin_name, h)] = curves
            st = cell_stats(curves, trades)
            b = st["by_cost"]["0.005"]
            row = dict(price=price, fin=fin_name, hold=h,
                       med=b["med"], p10=b["p10"], p90=b["p90"],
                       mdd_med=b["mdd_med"], mdd_worst=b["mdd_worst"],
                       seg1=st["segs"][0], seg2=st["segs"][1],
                       both_segs_gt1=st["both_segs_gt1"],
                       yrs=st["yrs"], trades_med=st["trades_med"],
                       cand_stockdays_gateopen=combo["cand_gate"],
                       executable_stockdays=combo["cand_exec"],
                       entry_days_with_cands=combo["days_with"])
            if (price, fin_name, h) == (3, "off", 10):
                row["by_cost"] = st["by_cost"]
            grid.append(row)
            print(f"CELL price>={price} fin={fin_name} hold={h} cost=0.005 "
                  f"med={b['med']:.4f} p10={b['p10']:.4f} p90={b['p90']:.4f} "
                  f"mdd_med={b['mdd_med']:.4f} seg2021-23={st['segs'][0]:.4f} "
                  f"seg2024-26={st['segs'][1]:.4f} both_gt1={st['both_segs_gt1']} "
                  f"yrs=" + "/".join(f"{y:.4f}" for y in st["yrs"]) +
                  f" trades_med={st['trades_med']:.0f} "
                  f"cand_stockdays={combo['cand_gate']} exec_stockdays={combo['cand_exec']}")

# ---------- heatmaps (text): median terminal 0.5%, * = both segments >1 ----------
for h in HOLDS:
    print(f"HEATMAP hold={h} median_terminal_cost0.005 (*=both_segs_gt1)")
    print("price\\fin " + " ".join(f"{f:>16}" for f in FINS))
    for price in PRICES:
        cells = []
        for fin_name in FINS:
            r = next(x for x in grid if x["price"] == price and x["fin"] == fin_name
                     and x["hold"] == h)
            cells.append(f"{r['med']:.4f}{'*' if r['both_segs_gt1'] else ' '}".rjust(16))
        print(f">={price}yuan  " + " ".join(cells))

meds = np.array([r["med"] for r in grid])
n_both = int(sum(r["both_segs_gt1"] for r in grid))
peak = max(grid, key=lambda r: r["med"]); trough = min(grid, key=lambda r: r["med"])
print(f"NEIGHBOURHOOD cells=27 med_min={meds.min():.4f} med_max={meds.max():.4f} "
      f"max_over_min={meds.max()/meds.min():.4f} cells_med_gt1={int((meds>1).sum())}/27 "
      f"cells_both_segs_gt1={n_both}/27 cells_p10_gt1={int(sum(r['p10']>1 for r in grid))}/27")
for h in HOLDS:
    sub = [r for r in grid if r["hold"] == h]
    print(f"NEIGHBOURHOOD hold={h} med_range={min(r['med'] for r in sub):.4f}.."
          f"{max(r['med'] for r in sub):.4f} both_segs_gt1="
          f"{sum(r['both_segs_gt1'] for r in sub)}/9")
print(f"PEAK_FULLSAMPLE_NOT_ADOPTABLE price>={peak['price']} fin={peak['fin']} "
      f"hold={peak['hold']} med={peak['med']:.4f} seg={peak['seg1']:.4f}/{peak['seg2']:.4f} "
      f"(27-cell full-sample maximum, selection-biased, do not adopt)")
print(f"TROUGH price>={trough['price']} fin={trough['fin']} hold={trough['hold']} "
      f"med={trough['med']:.4f} seg={trough['seg1']:.4f}/{trough['seg2']:.4f}")

# ---------- baseline cell detail: 3 / off / 10, three costs ----------
base = next(r for r in grid if r["price"] == 3 and r["fin"] == "off" and r["hold"] == 10)
for cost in COSTS:
    b = base["by_cost"][str(cost)]
    print(f"BASELINE price>=3 fin=off hold=10 cost={cost} med={b['med']:.4f} "
          f"p10={b['p10']:.4f} p90={b['p90']:.4f} mdd_med={b['mdd_med']:.4f} "
          f"mdd_worst={b['mdd_worst']:.4f} trades_med={base['trades_med']:.0f}")
print(f"BASELINE_SEG seg2021-23={base['seg1']:.4f} seg2024-26={base['seg2']:.4f} yrs=" +
      " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(base["yrs"])))

rand_curves, rand_trades = run_cell(rand_entry, 10)
rand_st = cell_stats(rand_curves, rand_trades)
for cost in COSTS:
    b = rand_st["by_cost"][str(cost)]
    print(f"RANDOM mask=baseline_elig hold=10 cost={cost} med={b['med']:.4f} "
          f"p10={b['p10']:.4f} p90={b['p90']:.4f} mdd_med={b['mdd_med']:.4f} "
          f"trades_med={rand_st['trades_med']:.0f}")
print(f"RANDOM_SEG seg2021-23={rand_st['segs'][0]:.4f} seg2024-26={rand_st['segs'][1]:.4f} yrs=" +
      " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(rand_st["yrs"])))

eqw = np.cumprod(1 + mret[s0:e0 + 1])
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext / np.maximum.accumulate(eqw_ext) - 1).min())
print(f"EQW mainboard_equalweight terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f}")

def weekly(curves2d):
    wk = (pd.Series(dts).str[:4] + "-"
          + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2))
    groups = list(wk.groupby(wk).indices.values())
    ext = np.hstack([np.ones((len(curves2d), 1)), curves2d])
    return (np.array([[ext[k][idx[-1] + 1] / ext[k][idx[0]] - 1 for idx in groups]
                      for k in range(len(curves2d))]), len(groups))

base_curves = curves_store[(3, "off", 10)]
w, nwk = weekly(base_curves[:, :, 1])
we, _ = weekly(eqw[None, :]); we = we[0]
wr, _ = weekly(rand_curves[:, :, 1])
t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(30)]
print(f"BASELINE_WEEKLY nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f} "
      f"wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
      f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f} "
      f"wk_t_vsRAND_med={np.median(tr):.3f} wk_t_vsRAND_p10={np.percentile(tr,10):.3f} "
      f"wk_t_vsRAND_p90={np.percentile(tr,90):.3f}")
print(f"BASELINE_INCR med_minus_random_med={base['med']-rand_st['by_cost']['0.005']['med']:.4f} "
      f"med_minus_eqw={base['med']-eqw[-1]:.4f}")

results = dict(
    task=2375, engine="canonical: gate above[s]; entry-open before exit-close; "
                       "ent_adj=P[t-1]*O[t]/Cf[t-1]; 8 fixed-partition slots; "
                       "rng=default_rng((seed,t)) shuffle after executable+held filter; "
                       "price & earnings tier in elig, percentiles within elig",
    nav_window=[days[s0], days[e0]], entry_window=[days[s0], days[e0 - 1]],
    signal_window=[days[s0 - 1], days[e0 - 2]], panel=[days[0], days[-1]],
    trials=dict(cells=27, main_cost=0.005, baseline_costs=[0.0025, 0.005, 0.01],
                random_control=1, seeds="0-29"),
    grid=grid, baseline=base,
    random=dict(by_cost=rand_st["by_cost"], segs=rand_st["segs"], yrs=rand_st["yrs"],
                trades_med=rand_st["trades_med"],
                cand_stockdays_gateopen=int(rc_gate), executable_stockdays=int(rc_exec)),
    eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd),
    baseline_weekly=dict(nweeks=int(nwk), wk_mean_med=float(np.median(w.mean(1))),
                         t_vs0_med=float(np.median(t0)), t_vs_eqw_med=float(np.median(te)),
                         t_vs_eqw_p10=float(np.percentile(te, 10)),
                         t_vs_eqw_p90=float(np.percentile(te, 90)),
                         t_vs_rand_med=float(np.median(tr)),
                         t_vs_rand_p10=float(np.percentile(tr, 10)),
                         t_vs_rand_p90=float(np.percentile(tr, 90))),
    neighbourhood=dict(cells_both_segs_gt1=n_both, med_min=float(meds.min()),
                       med_max=float(meds.max()),
                       peak=dict(price=peak["price"], fin=peak["fin"], hold=peak["hold"],
                                 med=peak["med"], seg1=peak["seg1"], seg2=peak["seg2"])),
)
with open(f"{OUT}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=1)
rows = []
for r in grid:
    row = {k: r[k] for k in ("price", "fin", "hold", "med", "p10", "p90", "mdd_med",
                             "mdd_worst", "seg1", "seg2", "both_segs_gt1", "trades_med",
                             "cand_stockdays_gateopen", "executable_stockdays",
                             "entry_days_with_cands")}
    for i, y in enumerate(r["yrs"]):
        row[f"yr{2021+i}"] = y
    rows.append(row)
pd.DataFrame(rows).to_csv(f"{OUT}/grid.csv", index=False)
print("WROTE results.json grid.csv")
print("NOTE canonical rerun: gate above[s] (not above[s-1]); entry at open before "
      "exit at close, exit-day slot not in that day's entry; "
      "ent_adj=P[t-1]*O[t]/Cf[t-1]; price & earnings tier both in elig with "
      "percentiles recomputed within elig; earnings pubDate is disclosure date, "
      "pubDate<=s incl. signal day (entry is next open, so evening disclosure is "
      "usable; intraday timing unverified); panel ends 2026-12-08, NAV window ends "
      "2026-11-30; epsTTM restatement/PIT purity unverified; open-auction fill at O "
      "with open-gain<9.5% assumed, slippage beyond fixed cost unverified; "
      "weekly t with overlapping holds overstates independence; "
      "rolling OOS unverified, see 2378; "
      "no split-half run, no cell is a passing candidate; paper only, no orders")
print("DONE2375")
