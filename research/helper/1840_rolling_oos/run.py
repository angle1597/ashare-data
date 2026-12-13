"""1840 rolling OOS yearly table for frozen 62 single-stock cold rule.
(a) fixed params yearly slices (pseudo-OOS, params saw full sample)
(b) rolling: test year Y in 2021..2026, train Y-3..Y-1, PREDECLARED grid
    r20_thr{0.5,0.6,0.7} x amt_thr{0.1,0.2,0.3} x off60_thr{0.1,0.2,0.3}=27,
    select by train median terminal (flat0.5%, 30 seeds), tie: closest to
    frozen (0.6,0.2,0.2) then lexicographic; test year standalone fresh cash,
    no lookback at test in selection. 2019/2020 test impossible: 9y panel
    starts 2018-01-02, 3y train unavailable -> marked untestable.
Panel: cache_full5_9y+bs_aligned_9y unified (2018-01-02..2026-11-30 used).
Anchor first on v2 via 1765 head exec: flat0.5 med must=2.3442 else stop.
No passing verdict (no split-half, 292)."""
import os, hashlib, itertools, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
for p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz"]:
    print(f"INPUT {p} sha256={hashlib.sha256(open(p,'rb').read()).hexdigest()[:16]} size={os.path.getsize(p)}")
print("GRID1840 r20{0.5,0.6,0.7} amt{0.1,0.2,0.3} off60{0.1,0.2,0.3} combos=27 "
      "select=train_median_flat0.005 tie=closest_frozen_then_lex folds=6 train_cells=162 test_cells=6")

# ---------- anchor on v2 (1765 head verbatim) ----------
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
_g = {}
exec(compile(_src.split("# ---------- anchors + full-universe")[0], "1765_head", "exec"), _g)
_mret, _above, _elig, _mask = _g["half_setup"](None)
_cur, _sts, _ = _g["run_cell"](_g["cold_cands"](_mask, _elig, _above), "flat", 0.005)
_amed = float(np.median(_cur[:, -1]))
print(f"ANCHOR1840 v2_flat0.005 med={_amed:.4f} must=2.3442 match={abs(_amed-2.3442)<5e-5}")
if abs(_amed - 2.3442) >= 5e-5:
    print("STOP anchor mismatch"); raise SystemExit(1)
# v2 fixed yearly slices for splice comparison
_dts = _g["dts"]
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(_dts) if int(x[:4]) == y]
    base = _cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(_cur))
    r = _cur[:, idx[-1]]/base
    print(f"V2SLICE1840 {y} med={np.median(r):.4f} p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f}")

# ---------- 9y unified panel, same logic as 1765 head ----------
d = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_9y.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")
# overlap consistency vs v2
dv = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
bv = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
db = {x: i for i, x in enumerate(days)}
ib = [db[x] for x in dv["days"]]
print(f"OVERLAP1840 syms_equal={list(dv['syms'])==syms} common_days={len(ib)} "
      f"C_neq_bothfinite={int((np.isfinite(dv['C'])&np.isfinite(C[ib])&(dv['C']!=C[ib])).sum())} "
      f"C_finite_9y_only={int((~np.isfinite(dv['C'])&np.isfinite(C[ib])).sum())} "
      f"C_finite_v2_only={int((np.isfinite(dv['C'])&~np.isfinite(C[ib])).sum())} "
      f"isST_neq={int((bv['isST']!=ISST[ib]).sum())} "
      f"amt_neq={int((np.isfinite(bv['amt'])&(bv['amt']!=AMTBS[ib])).sum())} "
      f"close_bs_neq={int((np.isfinite(bv['close_bs'])&(bv['close_bs']!=RAW[ib])).sum())}")

traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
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
elig = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, el):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
Pr, Pa, Po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
def make_mask(rthr, athr, othr):
    return elig & (Pr > rthr) & (Pa <= athr) & (Po <= othr)
FROZEN = (0.6, 0.2, 0.2)
mask_f = make_mask(*FROZEN)
for y in range(2018, 2027):
    ts = [t for t in range(T) if days[t][:4] == str(y) and days[t] <= "2026-11-30"]
    print(f"FUNNEL1840 {y} ndays={len(ts)} elig_med={np.median(elig[ts].sum(1)):.0f} "
          f"mask_frozen_med={np.median(mask_f[ts].sum(1)):.0f} gate_open={np.mean([above[t-1] for t in ts]):.4f} "
          f"ew={np.exp(np.log1p(mret[ts]).sum()):.4f}")

# ---------- engine (1765 run_one, window-parameterized) ----------
def buy_fees(notional, day):
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, notional*0.00025) + notional*tr
def sell_fees(sn, day):
    stamp = 0.001 if day < "2023-08-28" else 0.0005
    tr = 0.00002 if day < "2022-04-29" else 0.00001
    return max(5.0, sn*0.00025) + sn*(stamp+tr)

def cands_in(mask_, s, e):
    c = {}
    for t in range(s, e):
        if not above[t-1]: continue
        idx = np.where(mask_[t-1] & traded[t] & elig[t])[0]
        if len(idx): c[t] = idx
    return c

def run_win(k, cands, s, e, kind="flat", param=0.005, Hd=10):
    cash = 1.0 if kind == "flat" else float(param[0])
    slip = 0.0 if kind == "flat" else float(param[1])
    hold = -1; ent = 0; exd = 0; pend = -1
    notional = leftover = buyfee = 0.0
    eq = np.zeros(e-s+1); entries = blk = sub = 0
    def try_buy(i, t):
        nonlocal hold, ent, exd, notional, leftover, buyfee, entries
        if kind == "flat":
            hold, ent, exd = i, t, t+Hd; entries += 1; return True
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0): return False
        sh = int(cash // (100*px*(1+slip)))
        while sh > 0 and sh*100*px*(1+slip) + buy_fees(sh*100*px*(1+slip), days[t]) > cash: sh -= 1
        if sh == 0: return False
        notional = sh*100*px; buyfee = buy_fees(notional*(1+slip), days[t])
        leftover = cash - notional*(1+slip) - buyfee
        hold, ent, exd = i, t, t+Hd; entries += 1; return True
    for t in range(s, e+1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e):
            r = P[t, hold]/P[ent, hold]-1
            if kind == "flat": cash *= (1+r-param)
            else:
                sn = notional*(1+r)*(1-slip); cash = leftover + sn - sell_fees(sn, days[t])
            hold = -1
        if t < e:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i, pend = pend, -1; try_buy(i, t)
            if t in cands and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    blk += 1
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]; sub += 1
                else: try_buy(i, t)
        v = (cash*P[t, hold]/P[ent, hold] if kind == "flat"
             else leftover + notional*P[t, hold]/P[ent, hold]) if hold >= 0 else cash
        eq[t-s] = v if kind == "flat" else v/float(param[0])
    return eq, entries, blk, sub

def cell(mask_, s, e, kind="flat", param=0.005):
    c = cands_in(mask_, s, e)
    curves, ents = [], []
    for k in range(30):
        eq, en, _, _ = run_win(k, c, s, e, kind, param)
        curves.append(eq); ents.append(en)
    return np.array(curves), ents, len(c)

def win(y0, y1, end="2026-11-30"):
    s = min(i for i, x in enumerate(days) if x >= f"{y0}-01-01")
    e = max(i for i, x in enumerate(days) if x <= min(f"{y1}-12-31", end))
    return s, e

def summ(tag, curves, s, e, ents=None, cand=None):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    ew = float(np.prod(1+mret[s:e+1]))
    print(f"{tag} window={days[s]}..{days[e]} ndays={e-s+1} med={np.median(fin):.4f} "
          f"p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"frac_below1={(fin<1).mean():.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
          f"ew={ew:.4f} entries_med={np.median(ents) if ents else -1:.0f} cand_days={cand}")
    return fin, mdd, ew

# ---------- (a) fixed continuous 2019..2026-11-30, yearly slices ----------
sA, eA = win(2019, 2026)
for cost in (0.0025, 0.005, 0.01):
    cur, ents, cand = cell(mask_f, sA, eA, "flat", cost)
    summ(f"FIXEDCONT1840 flat{cost}", cur, sA, eA, ents, cand)
    if cost == 0.005:
        curA = cur
        for y in range(2019, 2027):
            idx = [i for i in range(sA, eA+1) if int(days[i][:4]) == y]
            li = [i-sA for i in idx]
            base = cur[:, li[0]-1] if li[0] > 0 else np.ones(len(cur))
            seg = cur[:, li]/base[:, None]
            ext = np.hstack([np.ones((len(cur), 1)), seg])
            mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
            fin = seg[:, -1]; ew = float(np.prod(1+mret[idx]))
            print(f"FIXEDSLICE1840 {y} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
                  f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} ew={ew:.4f}")
        for (y0, y1) in [(2021, 2023), (2024, 2026)]:
            idx = [i for i in range(sA, eA+1) if y0 <= int(days[i][:4]) <= y1]
            li = [i-sA for i in idx]
            r = cur[:, li[-1]]/cur[:, li[0]-1]
            print(f"FIXEDSEG1840 {y0}-{y1} med={np.median(r):.4f} p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f} "
                  f"ew={float(np.prod(1+mret[idx])):.4f}")
cur_lot, ents_lot, cand_lot = cell(mask_f, sA, eA, "real_lot", (10000.0, 0.001))
summ("FIXEDCONT1840 lot10000_slip0.001", cur_lot, sA, eA, ents_lot, cand_lot)
# fixed 2021-26 continuous on 9y (splice contrast vs v2 anchor 2.3442)
s21, e21 = win(2021, 2026)
cur21, ents21, cand21 = cell(mask_f, s21, e21, "flat", 0.005)
summ("FIXED9Y1840 2021-2026 flat0.005", cur21, s21, e21, ents21, cand21)
# weekly t for fixed continuous
def weekly_t(curves, s, e):
    dts = days[s:e+1]
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    groups = list(wk.groupby(wk).indices.values())
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    w = np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups] for k in range(len(curves))])
    ew_c = np.cumprod(1+mret[s:e+1]); ext_e = np.concatenate([[1.0], ew_c])
    we = np.array([ext_e[idx[-1]+1]/ext_e[idx[0]]-1 for idx in groups])
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(curves))]
    print(f"WKT1840 nweeks={len(groups)} t_vs0_med={np.median(t0):.3f} t_vsEW_med={np.median(te):.3f} "
          f"t_vsEW_p10={np.percentile(te,10):.3f} ew_term={ew_c[-1]:.4f}")
weekly_t(curA, sA, eA)

# ---------- (a2) fixed standalone each year + (b) rolling selection ----------
GRID = list(itertools.product([0.5, 0.6, 0.7], [0.1, 0.2, 0.3], [0.1, 0.2, 0.3]))
masks = {g: make_mask(*g) for g in GRID}
print("UNTESTABLE1840 test2019 train2016-2018 unavailable panel_start=2018-01-02; "
      "test2020 train2017-2019 unavailable")
test_fin = {c: [] for c in (0.0025, 0.005, 0.01)}; test_lot = []
fixed_standalone = []
for Y in range(2019, 2027):
    s, e = win(Y, Y)
    cur, ents, cand = cell(mask_f, s, e, "flat", 0.005)
    fin, _, _ = summ(f"FIXEDYEAR1840 {Y}", cur, s, e, ents, cand)
    if Y >= 2021: fixed_standalone.append(fin)
for Y in range(2021, 2027):
    ts_, te_ = win(Y-3, Y-1); s, e = win(Y, Y)
    rows = []
    for g in GRID:
        cur, ents, cand = cell(masks[g], ts_, te_, "flat", 0.005)
        fin = cur[:, -1]
        rows.append((g, float(np.median(fin)), float(np.percentile(fin, 10))))
    best_med = max(r[1] for r in rows)
    near = [r for r in rows if r[1] >= best_med - 1e-12]
    near.sort(key=lambda r: (sum(abs(r[0][i]-FROZEN[i]) for i in range(3)), r[0]))
    sel = near[0][0]
    frozen_train = [r for r in rows if r[0] == FROZEN][0]
    rank_frozen = 1 + sum(1 for r in rows if r[1] > frozen_train[1] + 1e-12)
    meds = sorted(r[1] for r in rows)
    print(f"ROLL1840 test={Y} train={Y-3}-{Y-1} sel_r20={sel[0]} sel_amt={sel[1]} sel_off60={sel[2]} "
          f"train_med_sel={near[0][1]:.4f} train_p10_sel={near[0][2]:.4f} "
          f"train_med_frozen={frozen_train[1]:.4f} frozen_rank={rank_frozen}/27 "
          f"grid_train_med_min={meds[0]:.4f} grid_train_med_median={meds[13]:.4f} grid_train_med_max={meds[-1]:.4f} "
          f"n_tied_best={len(near)}")
    for g, md, p10 in sorted(rows, key=lambda r: -r[1]):
        print(f"GRID1840 test={Y} r20={g[0]} amt={g[1]} off60={g[2]} train_med={md:.4f} train_p10={p10:.4f}")
    for cost in (0.0025, 0.005, 0.01):
        cur, ents, cand = cell(masks[sel], s, e, "flat", cost)
        fin, _, _ = summ(f"ROLLTEST1840 {Y} flat{cost} sel={sel}", cur, s, e, ents, cand)
        test_fin[cost].append(fin)
    cur, ents, cand = cell(masks[sel], s, e, "real_lot", (10000.0, 0.001))
    fin, _, _ = summ(f"ROLLTEST1840 {Y} lot10000 sel={sel}", cur, s, e, ents, cand)
    test_lot.append(fin)

for label, arrs in [("ROLLCONCAT1840 flat0.0025", test_fin[0.0025]),
                    ("ROLLCONCAT1840 flat0.005", test_fin[0.005]),
                    ("ROLLCONCAT1840 flat0.01", test_fin[0.01]),
                    ("ROLLCONCAT1840 lot10000_yearreset", test_lot),
                    ("FIXEDSTANDALONE1840 2021-2026 flat0.005", fixed_standalone)]:
    fin = np.prod(np.array(arrs), axis=0)
    print(f"{label} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"frac_below1={(fin<1).mean():.4f} yearly_meds={[round(float(np.median(a)),4) for a in arrs]}")
ew_2126 = float(np.prod(1+mret[s21:e21+1]))
print(f"EW1840 2021-2026={ew_2126:.4f} 2019-2026={float(np.prod(1+mret[sA:eA+1])):.4f}")
print("NOTE1840 (a)=pseudo-OOS fixed params saw full sample; (b)=true rolling selection "
      "within predeclared 27-grid but grid/rule family itself chosen after seeing sample, "
      "so (b) is OOS only wrt the 3 thresholds, not wrt rule discovery; no split-half, no verdict")
