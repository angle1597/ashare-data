#!/usr/bin/env python3
"""2404 冷门八槽滚动样本外分半: 奇偶两半各做 2378 式滚动选参.

口径复用不重写:
- 2378 canonical 引擎: 门 above[s] (全主板等权水平>MA20), 入场 t=s+1 开盘
  (先开盘入场后收盘退出, 当日退出槽不参与当日入场), P=cumprod(1+Rc)
  Rc=|R|>25%置0, ent_adj=P[t-1]*O[t]/Cf[t-1], 8槽固定分区, 候选先过滤
  开盘可成交 (traded & O>0 & 开盘涨幅<9.5%) 剔已持仓 rng=default_rng((seed,t))
  shuffle; 价格/财报作用于 elig, 分位在 elig 内 (r20>0.6, amt<=0.2, off60<=0.2);
  eps_ge0=pubDate<=s 最新 epsTTM>=0 (无记录保留, NaN 不保留).
  18格=价格3/4/5 x 持5/10/20 x 财报off/eps; 逐年独立 seeds0-19;
  前3年逐年终值中位连乘 (0.5%) 选最高格测次年 (2024/25/26), 拼接.
  随机 mask:=基线 elig (3元/off) H=10; 固定基线=3元/10日/off.
- 2394 分半口径: 代码末位奇/偶子宇宙, elig 限半宇宙, 分位在半宇宙 elig 内
  重算, 门 above 用全主板 (不改), 等权/随机同半宇宙.
- 每半独立选参: 训练只用该半训练年数据.
验收: 固定基线全期 (seeds0-29, 0.5%) 奇/偶终值中位须复现 2394 的
  1.8033/2.2007 (4位小数容差 0.00015), 同半等权全期复现 1.3569/1.3691.
判定 (预先定义, 只判滚动OOS): 每半成立 = 拼接中位连乘 > 同半等权连乘
  且按周 t vs等权 >0 (方向); 显著性 p<0.05 另报为弱点, 不升级/不撤销
  2394 过线候选宣称. 不扫新阈值, 不换分半方式. 纸面回测, 不动真钱.
试验数 = 18格 x 6年 x 2半 + 6次选择 = 222 (另验收全期基线/随机 2半各1组).
数据 cache_full5_v2.npz + bs_aligned_v2.npz + fin_bs.csv.gz, sha256 assert.
"""
import os, json, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
EXP_SHA = {
    f"{W}/data/cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
    f"{W}/bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf",
    f"{W}/data/fin_bs.csv.gz": "a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e",
}
for p, exp in EXP_SHA.items():
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(f"SHA256 {p} {h}")
    assert h == exp, f"SHA mismatch STOP {p}"

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])  # 1=奇 0=偶 (2394)
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
P = np.cumprod(1 + Rc, axis=0)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
      f"full={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("CANONICAL gate=above[s]_full_mainboard entry_open_before_exit_close "
      "P=cumprod(1+Rc_trunc) ent_adj=P[t-1]*O[t]/Cf[t-1] slots=8_fixed_partition "
      "cand_prefilter_exec held_removed rng=default_rng((seed,t)).shuffle "
      "full_seeds=0-29 yearly_seeds=0-19 price_fin_in_elig pct_within_half_elig "
      "split=code_last_digit eqw_rand_same_half")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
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
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
# 门: 全主板 (2378/2394 原定义, 分半不改)
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
# 同半等权 (2394: main&半&traded&~bad; t>0 条件在 s0 之后无影响)
def half_mret(par):
    m = main & (parity == par)[None, :] & traded & ~bad & (np.arange(T)[:, None] > 0)
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])

# ---- eps_ge0 PIT (2378 原样) ----
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", usecols=["code", "pubDate", "statDate", "epsTTM"])
fin["pubDate"] = fin["pubDate"].astype(str); fin["statDate"] = fin["statDate"].astype(str)
fin = fin.sort_values(["code", "pubDate", "statDate"]).drop_duplicates(["code", "pubDate"], keep="last")
print(f"FIN rows_after_dedup={len(fin)} codes={fin['code'].nunique()} "
      f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
eps = np.full((T, N), np.nan); has_rec = np.zeros((T, N), bool)
sym_idx = {s: i for i, s in enumerate(syms)}; days_arr = np.array(days); matched = 0
for code, g in fin.groupby("code", sort=False):
    sym = code.replace(".", "")
    if sym not in sym_idx: continue
    matched += 1
    k = np.searchsorted(g["pubDate"].values, days_arr, side="right") - 1
    vals = g["epsTTM"].values.astype(float)
    j = sym_idx[sym]
    has_rec[:, j] = k >= 0
    eps[:, j] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
eps_ok = (~has_rec) | (np.isfinite(eps) & (eps >= 0))
print(f"FIN matched_codes={matched}/{fin['code'].nunique()} syms_never_matched={int((~has_rec.any(0)).sum())} "
      f"has_rec_frac_sigwin={has_rec[s0-1:e0-1].mean():.4f} eps_ok_frac_sigwin={eps_ok[s0-1:e0-1].mean():.4f}")

open_gain = np.full_like(C, np.nan); open_gain[1:] = O[1:]/Cf[:-1]-1
exec_ok = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gain) & (open_gain < 0.095)

def cand_lists(mask):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask[s] & exec_ok[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_segment(cands, Hd, a, b, nsim):
    """2378 原样: entries a<=t<b open before close exits, curve a..b."""
    K = 8; nc = len(COSTS); curves = []; ntrs = []; nents = []
    costs = np.array(COSTS)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
        for t in range(a, b+1):
            if t < b and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if int(i) not in held]
                    if cl:
                        rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                        for j, i in zip(free, cl):
                            hold[j] = i; exd[j] = t+Hd; nent += 1
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                    cap[j] *= (P[t, i]/ent_adj[j] - costs)
                    hold[j] = -1; ntr += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-a] = v.sum(0)
        curves.append(eq); ntrs.append(ntr); nents.append(nent)
    return np.array(curves), np.array(ntrs), np.array(nents)

years = list(range(2021, 2027))
seg = {}
for y in years:
    idx = [i for i in range(s0, e0+1) if int(days[i][:4]) == y]
    seg[y] = (idx[0], idx[-1])
    print(f"SEGMENT {y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)}")

def summ(curves, ntrs, nents):
    fin_ = curves[:, -1, CI]
    ext = np.hstack([np.ones((len(curves), 1)), curves[:, :, CI]])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    med_curve = np.median(curves[:, :, CI], axis=0)
    extm = np.concatenate([[1.0], med_curve])
    return dict(med=float(np.median(fin_)), p10=float(np.percentile(fin_, 10)),
                p90=float(np.percentile(fin_, 90)),
                med_by_cost=[float(np.median(curves[:, -1, c])) for c in range(3)],
                p10_by_cost=[float(np.percentile(curves[:, -1, c], 10)) for c in range(3)],
                p90_by_cost=[float(np.percentile(curves[:, -1, c], 90)) for c in range(3)],
                mdd_seed_med=float(np.median(mdd)),
                mdd_med_curve=float((extm/np.maximum.accumulate(extm)-1).min()),
                mdd_worst=float(mdd.min()),
                trades_med=float(np.median(ntrs)), entries_med=float(np.median(nents)),
                fin=fin_, med_curve=med_curve)

def weekly(curve, a, b):
    dts = days[a:b+1]
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    groups = list(wk.groupby(wk).indices.values())
    ext = np.concatenate([[1.0], curve])
    return np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])

def tt(x, y):
    r = stats.ttest_rel(x, y)
    return float(r.statistic), float(r.pvalue), float(np.mean(x-y))

cells = [(p, h, f) for p in (3, 4, 5) for h in (5, 10, 20) for f in ("off", "eps")]
BASE = (3, 10, "off")
tests = [(2024, [2021, 2022, 2023]), (2025, [2022, 2023, 2024]), (2026, [2023, 2024, 2025])]
sigwin = slice(s0-1, e0-1)
print(f"FUNNEL gate_above_s_days={int(above[sigwin].sum())}/{e0-s0} signal_window={days[s0-1]}..{days[e0-2]} (full mainboard gate)")

HALVES = [("odd", 1, 1.8033, 1.3569), ("even", 0, 2.2007, 1.3691)]
results = dict(task="2404 cold8 rolling OOS split-half odd/even",
               trials="18 cells x 6 years x 2 halves + 6 selections = 222 (+ acceptance full baseline/rand per half)",
               halves={})
verdicts = {}

for hname, par, target_base, target_eqw in HALVES:
    print(f"===== HALF {hname} parity={par} main_n={int((main&(parity==par)).sum())} =====")
    pm = (parity == par)[None, :]
    elig_by, mask_by, funnel = {}, {}, {}
    for price in (3, 4, 5):
        for fin_name in ("off", "eps"):
            elig = base_elig & pm & np.isfinite(RAW) & (RAW >= price) & (amt_raw > 0)
            if fin_name == "eps": elig = elig & eps_ok
            elig_by[(price, fin_name)] = elig
            mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
                   & (pct_within(off60, elig) <= 0.2)
            mask_by[(price, fin_name)] = mask
            gate_cand = int(sum(mask[s].sum() for s in range(s0-1, e0-1) if above[s]))
            exec_sd = int(sum((mask[s] & exec_ok[s+1]).sum() for s in range(s0-1, e0-1) if above[s]))
            entry_days = int(sum(1 for s in range(s0-1, e0-1)
                                 if above[s] and (mask[s] & exec_ok[s+1]).any()))
            funnel[f"p{price}_{fin_name}"] = dict(
                elig_per_day_med=float(np.median(elig[sigwin].sum(1))),
                mask_per_day_med=float(np.median(mask[sigwin].sum(1))),
                elig_stockdays_sigwin=int(elig[sigwin].sum()),
                mask_stockdays_sigwin=int(mask[sigwin].sum()),
                gate_cand_stockdays=gate_cand, exec_stockdays=exec_sd,
                entry_days_with_exec=entry_days)
            print(f"FUNNEL {hname} price={price} fin={fin_name} elig_days_med={np.median(elig[sigwin].sum(1)):.0f} "
                  f"mask_days_med={np.median(mask[sigwin].sum(1)):.0f} elig_stockdays={int(elig[sigwin].sum())} "
                  f"mask_stockdays={int(mask[sigwin].sum())} gate_cand_stockdays={gate_cand} "
                  f"exec_stockdays={exec_sd} entry_days_with_exec={entry_days}")
    hmret = half_mret(par)
    eqw_year = {y: float(np.prod(1+hmret[seg[y][0]:seg[y][1]+1])) for y in years}
    eqw_curve_full = np.cumprod(1+hmret[s0:e0+1])
    print(f"EQW_YEAR {hname} " + " ".join(f"{y}={eqw_year[y]:.4f}" for y in years) +
          f" eqw_full_terminal={eqw_curve_full[-1]:.4f} target2394={target_eqw}")
    assert abs(eqw_curve_full[-1] - target_eqw) < 0.00015, "EQW acceptance mismatch STOP"

    cands_cache = {key: cand_lists(mask_by[key]) for key in mask_by}
    grid = {}
    for cell in cells:
        p, h, f = cell
        for y in years:
            a, b = seg[y]
            grid[(cell, y)] = summ(*run_segment(cands_cache[(p, f)], h, a, b, nsim=20))
        print(f"CELL {hname} price={p} H={h} fin={f} yearly_med_0.5=" +
              " ".join(f"{y}={grid[(cell,y)]['med']:.4f}" for y in years))
    rand_cands = cand_lists(elig_by[(3, "off")])
    rand_gate = int(sum(elig_by[(3, "off")][s].sum() for s in range(s0-1, e0-1) if above[s]))
    rand_exec = int(sum((elig_by[(3, "off")][s] & exec_ok[s+1]).sum()
                        for s in range(s0-1, e0-1) if above[s]))
    print(f"FUNNEL {hname} random mask=elig_price3_off_half gate_cand_stockdays={rand_gate} exec_stockdays={rand_exec}")
    rand_year = {}
    for y in years:
        a, b = seg[y]
        rand_year[y] = summ(*run_segment(rand_cands, 10, a, b, nsim=20))
        print(f"RAND {hname} {y} med={rand_year[y]['med']:.4f} p10={rand_year[y]['p10']:.4f} "
              f"p90={rand_year[y]['p90']:.4f} mdd_seed_med={rand_year[y]['mdd_seed_med']:.4f} "
              f"trades_med={rand_year[y]['trades_med']:g} entries_med={rand_year[y]['entries_med']:g}")

    rows = []
    for ty, train in tests:
        scored = sorted(((float(np.prod([grid[(cell, y)]["med"] for y in train])), cell)
                         for cell in cells), reverse=True)
        comp, cell = scored[0]; second = scored[1]
        ts = grid[(cell, ty)]; bs_ = grid[(BASE, ty)]
        base_train = float(np.prod([grid[(BASE, y)]["med"] for y in train]))
        print(f"SELECT {hname} test={ty} train={train} chosen=price{cell[0]}_H{cell[1]}_{cell[2]} "
              f"train_compound={comp:.4f} second=price{second[1][0]}_H{second[1][1]}_{second[1][2]}:{second[0]:.4f} "
              f"baseline_train_compound={base_train:.4f}")
        print(f"TEST {hname} {ty} chosen_med={ts['med']:.4f} p10={ts['p10']:.4f} p90={ts['p90']:.4f} "
              f"med_costs={[round(x,4) for x in ts['med_by_cost']]} mdd_seed_med={ts['mdd_seed_med']:.4f} "
              f"mdd_med_curve={ts['mdd_med_curve']:.4f} trades_med={ts['trades_med']:g} "
              f"entries_med={ts['entries_med']:g} eqw_half={eqw_year[ty]:.4f} "
              f"baseline_med={bs_['med']:.4f} baseline_p10={bs_['p10']:.4f} baseline_p90={bs_['p90']:.4f} "
              f"baseline_med_costs={[round(x,4) for x in bs_['med_by_cost']]} "
              f"rand_med={rand_year[ty]['med']:.4f} rand_p10={rand_year[ty]['p10']:.4f}")
        rows.append(dict(test_year=ty, train_years=train,
                         chosen=dict(price=cell[0], H=cell[1], fin=cell[2]),
                         train_compound=comp,
                         second=dict(price=second[1][0], H=second[1][1], fin=second[1][2],
                                     train_compound=second[0]),
                         baseline_train_compound=base_train,
                         test_med=ts["med"], test_p10=ts["p10"], test_p90=ts["p90"],
                         test_med_by_cost=ts["med_by_cost"], mdd_seed_med=ts["mdd_seed_med"],
                         mdd_med_curve=ts["mdd_med_curve"], trades_med=ts["trades_med"],
                         entries_med=ts["entries_med"], eqw=eqw_year[ty],
                         baseline_med=bs_["med"], baseline_p10=bs_["p10"],
                         baseline_p90=bs_["p90"], baseline_med_by_cost=bs_["med_by_cost"],
                         rand_med=rand_year[ty]["med"], rand_p10=rand_year[ty]["p10"],
                         _cell=cell))

    med_prod = float(np.prod([r["test_med"] for r in rows]))
    med_prod_costs = [float(np.prod([r["test_med_by_cost"][c] for r in rows])) for c in range(3)]
    seed_prod = np.prod(np.array([grid[(r["_cell"], r["test_year"])]["fin"] for r in rows]), axis=0)
    base_med_prod = float(np.prod([r["baseline_med"] for r in rows]))
    base_med_prod_costs = [float(np.prod([r["baseline_med_by_cost"][c] for r in rows])) for c in range(3)]
    base_seed_prod = np.prod(np.array([grid[(BASE, r["test_year"])]["fin"] for r in rows]), axis=0)
    rand_med_prod = float(np.prod([r["rand_med"] for r in rows]))
    rand_seed_prod = np.prod(np.array([rand_year[r["test_year"]]["fin"] for r in rows]), axis=0)
    eqw_prod = float(np.prod([r["eqw"] for r in rows]))
    print(f"SPLICE {hname} chosen med_prod={med_prod:.4f} med_prod_costs={[round(x,4) for x in med_prod_costs]} "
          f"seed_prod_med={np.median(seed_prod):.4f} seed_prod_p10={np.percentile(seed_prod,10):.4f} "
          f"seed_prod_p90={np.percentile(seed_prod,90):.4f}")
    print(f"SPLICE {hname} baseline med_prod={base_med_prod:.4f} med_prod_costs={[round(x,4) for x in base_med_prod_costs]} "
          f"seed_prod_med={np.median(base_seed_prod):.4f} seed_prod_p10={np.percentile(base_seed_prod,10):.4f} "
          f"seed_prod_p90={np.percentile(base_seed_prod,90):.4f} "
          f"rand_med_prod={rand_med_prod:.4f} rand_seed_prod_med={np.median(rand_seed_prod):.4f} eqw_prod={eqw_prod:.4f}")

    w_ch, w_eq, w_ba, w_ra = [], [], [], []
    for r in rows:
        ty = r["test_year"]; a, b = seg[ty]
        w_ch.append(weekly(grid[(r["_cell"], ty)]["med_curve"], a, b))
        w_ba.append(weekly(grid[(BASE, ty)]["med_curve"], a, b))
        w_ra.append(weekly(rand_year[ty]["med_curve"], a, b))
        w_eq.append(weekly(np.cumprod(1+hmret[a:b+1]), a, b))
    w_ch, w_eq, w_ba, w_ra = [np.concatenate(x) for x in (w_ch, w_eq, w_ba, w_ra)]
    t_eq, p_eq, d_eq = tt(w_ch, w_eq); t_ba, p_ba, d_ba = tt(w_ch, w_ba); t_ra, p_ra, d_ra = tt(w_ch, w_ra)
    print(f"WEEKLY_TEST {hname} nweeks={len(w_ch)} chosen_mean={w_ch.mean():.5f} eqw_mean={w_eq.mean():.5f} "
          f"baseline_mean={w_ba.mean():.5f} rand_mean={w_ra.mean():.5f}")
    print(f"WEEKLY_T {hname} vsEQW t={t_eq:.3f} p={p_eq:.4f} mean_diff={d_eq:.5f} | vsBASELINE t={t_ba:.3f} p={p_ba:.4f} "
          f"mean_diff={d_ba:.5f} | vsRAND t={t_ra:.3f} p={p_ra:.4f} mean_diff={d_ra:.5f}")
    holds = bool(med_prod > eqw_prod and t_eq > 0)
    verdicts[hname] = holds
    print(f"VERDICT_HALF {hname} splice_gt_eqw={med_prod > eqw_prod} ({med_prod:.4f} vs {eqw_prod:.4f}) "
          f"wk_t_vsEQW_gt0={t_eq > 0} (t={t_eq:.3f} p={p_eq:.4f}) holds={holds} "
          f"splice_gt_baseline={med_prod > base_med_prod} splice_gt_rand={med_prod > rand_med_prod}")

    # ---- fixed baseline + random full period seeds 0-29 (acceptance vs 2394) ----
    curves, ntrs, nents = run_segment(cands_cache[(3, "off")], 10, s0, e0, nsim=30)
    rcurves, rntrs, rnents = run_segment(rand_cands, 10, s0, e0, nsim=30)
    full = summ(curves, ntrs, nents); rfull = summ(rcurves, rntrs, rnents)
    dts_full = days[s0:e0+1]
    we = weekly(eqw_curve_full, s0, e0)
    t_seed_eq, t_seed_ra = [], []
    wr_seeds = [weekly(rcurves[k, :, CI], s0, e0) for k in range(30)]
    for k in range(30):
        wk_ = weekly(curves[k, :, CI], s0, e0)
        t_seed_eq.append(stats.ttest_rel(wk_, we).statistic)
        t_seed_ra.append(stats.ttest_rel(wk_, wr_seeds[k]).statistic)
    t_med_eq = stats.ttest_rel(weekly(full["med_curve"], s0, e0), we).statistic
    def ratio_med(cur, y0, y1):
        idx = [i for i, x in enumerate(dts_full) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        return float(np.median(cur[:, idx[-1]]/base))
    cur05 = curves[:, :, CI]
    segs_full = [ratio_med(cur05, 2021, 2023), ratio_med(cur05, 2024, 2026)]
    yrs_full = [ratio_med(cur05, y, y) for y in years]
    eqw_full_term = float(eqw_curve_full[-1])
    ext_eq = np.concatenate([[1.0], eqw_curve_full])
    eqw_mdd = float((ext_eq/np.maximum.accumulate(ext_eq)-1).min())
    for c, cost in enumerate(COSTS):
        fin_ = curves[:, -1, c]
        ext = np.hstack([np.ones((30, 1)), curves[:, :, c]])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        print(f"BASELINE_FULL {hname} cost={cost} med={np.median(fin_):.4f} p10={np.percentile(fin_,10):.4f} "
              f"p90={np.percentile(fin_,90):.4f} mdd_seed_med={np.median(mdd):.4f} "
              f"mdd_worst={mdd.min():.4f} trades_med={np.median(ntrs):g} entries_med={np.median(nents):g}")
    print(f"ACCEPTANCE {hname} baseline_full_0.5_med={full['med']:.4f} target2394={target_base} "
          f"diff={full['med']-target_base:+.6f} tol=0.00015")
    assert abs(full["med"] - target_base) < 0.00015, "Baseline acceptance mismatch STOP"
    print(f"BASELINE_FULL_SEG {hname} 2021-23={segs_full[0]:.4f} 2024-26={segs_full[1]:.4f} " +
          " ".join(f"{y}={v:.4f}" for y, v in zip(years, yrs_full)))
    print(f"BASELINE_FULL_WEEKLY {hname} nweeks={len(we)} t_vsEQW_seed_med={np.median(t_seed_eq):.3f} "
          f"t_vsEQW_med_curve={t_med_eq:.3f} t_vsRAND_seed_med={np.median(t_seed_ra):.3f}")
    for c, cost in enumerate(COSTS):
        fin_ = rcurves[:, -1, c]
        ext = np.hstack([np.ones((30, 1)), rcurves[:, :, c]])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        print(f"RAND_FULL {hname} cost={cost} med={np.median(fin_):.4f} p10={np.percentile(fin_,10):.4f} "
              f"p90={np.percentile(fin_,90):.4f} mdd_seed_med={np.median(mdd):.4f} "
              f"trades_med={np.median(rntrs):g} entries_med={np.median(rnents):g}")
    print(f"DIFF_FULL {hname} cost=0.005 baseline_med_minus_rand_med={full['med']-rfull['med']:+.4f} "
          f"baseline_med_minus_eqw={full['med']-eqw_full_term:+.4f}")
    print(f"EQW_FULL {hname} terminal={eqw_full_term:.4f} mdd={eqw_mdd:.4f}")

    results["halves"][hname] = dict(
        parity=par, main_n=int((main&(parity==par)).sum()), funnel=funnel,
        rolling=[{k: v for k, v in r.items() if not k.startswith("_")} for r in rows],
        splice=dict(chosen_med_prod=med_prod, chosen_med_prod_by_cost=med_prod_costs,
                    chosen_seed_prod_med=float(np.median(seed_prod)),
                    chosen_seed_prod_p10=float(np.percentile(seed_prod, 10)),
                    chosen_seed_prod_p90=float(np.percentile(seed_prod, 90)),
                    baseline_med_prod=base_med_prod, baseline_med_prod_by_cost=base_med_prod_costs,
                    baseline_seed_prod_med=float(np.median(base_seed_prod)),
                    baseline_seed_prod_p10=float(np.percentile(base_seed_prod, 10)),
                    baseline_seed_prod_p90=float(np.percentile(base_seed_prod, 90)),
                    rand_med_prod=rand_med_prod, rand_seed_prod_med=float(np.median(rand_seed_prod)),
                    eqw_prod=eqw_prod),
        weekly_test=dict(nweeks=int(len(w_ch)), t_vs_eqw=t_eq, p_vs_eqw=p_eq, diff_vs_eqw=d_eq,
                         t_vs_baseline=t_ba, p_vs_baseline=p_ba, diff_vs_baseline=d_ba,
                         t_vs_rand=t_ra, p_vs_rand=p_ra, diff_vs_rand=d_ra,
                         chosen_mean=float(w_ch.mean()), eqw_mean=float(w_eq.mean()),
                         baseline_mean=float(w_ba.mean()), rand_mean=float(w_ra.mean())),
        holds=holds,
        grid_yearly_med={f"p{p}_H{h}_{f}": {str(y): grid[((p, h, f), y)]["med"] for y in years}
                         for p, h, f in cells},
        grid_yearly_detail={f"p{p}_H{h}_{f}": {str(y): {k: grid[((p, h, f), y)][k]
                            for k in ("med", "p10", "p90", "med_by_cost", "mdd_seed_med",
                                      "mdd_med_curve", "trades_med", "entries_med")}
                            for y in years} for p, h, f in cells},
        rand_yearly={str(y): {k: rand_year[y][k] for k in
                              ("med", "p10", "p90", "mdd_seed_med", "trades_med", "entries_med")}
                     for y in years},
        eqw_yearly={str(y): eqw_year[y] for y in years},
        baseline_full=dict(seeds="0-29", med_by_cost=full["med_by_cost"],
                           p10_by_cost=full["p10_by_cost"], p90_by_cost=full["p90_by_cost"],
                           med=full["med"], p10=full["p10"], p90=full["p90"],
                           mdd_seed_med=full["mdd_seed_med"], mdd_med_curve=full["mdd_med_curve"],
                           mdd_worst=full["mdd_worst"], trades_med=full["trades_med"],
                           entries_med=full["entries_med"], segs=segs_full, yearly=yrs_full,
                           weekly_t_vs_eqw_seed_med=float(np.median(t_seed_eq)),
                           weekly_t_vs_eqw_med_curve=float(t_med_eq),
                           weekly_t_vs_rand_seed_med=float(np.median(t_seed_ra)),
                           nweeks=int(len(we)), target2394=target_base),
        rand_full=dict(seeds="0-29", med_by_cost=rfull["med_by_cost"], med=rfull["med"],
                       p10=rfull["p10"], p90=rfull["p90"], mdd_seed_med=rfull["mdd_seed_med"],
                       trades_med=rfull["trades_med"], entries_med=rfull["entries_med"]),
        eqw_full=dict(terminal=eqw_full_term, mdd=eqw_mdd, target2394=target_eqw),
    )

both = bool(verdicts.get("odd") and verdicts.get("even"))
print(f"VERDICT_BOTH odd_holds={verdicts.get('odd')} even_holds={verdicts.get('even')} both_hold={both}")
print("TRIALS 18 cells x 6 years x 2 halves + 6 selections = 222 (+ acceptance full baseline/rand per half); "
      "selection=max training compound per half (selection bias)")
print("NOTE verdict only on rolling OOS both-halves; does not upgrade/revoke 2394 passing-candidate claim")
results["both_hold"] = both
json.dump(results, open(f"{OUT}/results.json", "w"), indent=1, ensure_ascii=False)
print("DONE")
