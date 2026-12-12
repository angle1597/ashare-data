#!/usr/bin/env python3
"""853 K1/K2 考题独立复跑存档（纸面，不下单）。

推送时对应路径：research/helper/exam/run.py（本文件与 853_item/run.py 同一份）。
独立实现：不 import 旧 K1/K2 脚本；口径按 HELPER_TODO 考题行 + 已知答案反推的
冻结定义重写（见 report.md「口径」）。面板只读：
  ~/workspace/18w-work/data/cache_full5_v2.npz
  ~/workspace/18w-work/bs_aligned_v2.npz
可用环境变量 W4_DATA_DIR 覆盖 18w-work 目录。

K1 主口径：周五收盘 t 入场、t+10 收盘离场，事件 Cf[t+10]/Cf[t]-1>=50%；
  可买=C[t],C[t+10] 有限 & C[t]>=3 & 入场日真实非ST & R[t]<0.095；
  主面板 t>=250 且 t+20<T（29/30 轮 BASE 面板）。Cf=粗调收盘缺失前向填充。
K2 主口径（FILT）：2021-01-04..2026-11-30 每日等权再平衡，
  合格=valid[t](C 有限且 |R|<=0.25) & ~isST[t] & Cf[t]>=3（当日过滤）；
  成本版=月度单向换手在月末乘 (1-费率*月换手)。
对照口径：K1 旧面板/单旋钮桥；K2 ALL/NOST/PRICE/PIT 规范（t-1 过滤）。
零参数搜索、零种子（试次=0，只复跑冻结口径+预定义对照）。
"""
import hashlib
import os
from datetime import datetime

import numpy as np
import pandas as pd

BASE = os.environ.get("W4_DATA_DIR", os.path.expanduser("~/workspace/18w-work"))
P_CACHE = os.path.join(BASE, "data", "cache_full5_v2.npz")
P_BS = os.path.join(BASE, "bs_aligned_v2.npz")
P_OLDCSV = os.path.join(BASE, "10d_50pct_summary.csv")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


print(f"MANIFEST cache={P_CACHE} sha256={sha(P_CACHE)}")
print(f"MANIFEST bs={P_BS} sha256={sha(P_BS)}")

d = np.load(P_CACHE, allow_pickle=False)
C = d["C"].astype(float)
O = d["O"].astype(float)
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
T, N = C.shape
b = np.load(P_BS, allow_pickle=False)
isST = b["isST"].astype(bool)
assert list(b["days"].astype(str)) == [str(x) for x in d["days"]]
assert list(b["syms"].astype(str)) == syms
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003")
                 for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main_board_all={bool(main.all())}")

# Cf 前向填充（pandas 实现，与旧脚本逐行循环不同代码路径）
Cf = pd.DataFrame(C).ffill().to_numpy()
R = np.zeros((T, N))
with np.errstate(invalid="ignore", divide="ignore"):
    R[1:] = Cf[1:] / Cf[:-1] - 1.0
R[~np.isfinite(R)] = 0.0

# ---------------- K1 ----------------
fri = [t for t, x in enumerate(days)
       if datetime.strptime(x, "%Y-%m-%d").weekday() == 4]


def k1_panel(t_min, horizon):
    ent = np.array([t for t in fri if t >= t_min and t + horizon < T])
    ex = ent + 10
    with np.errstate(invalid="ignore", divide="ignore"):
        ret10 = Cf[ex] / Cf[ent] - 1.0
    buy = (np.isfinite(C[ent]) & np.isfinite(C[ex]) & (C[ent] >= 3)
           & (~isST[ent]) & (R[ent] < 0.095))
    hit = buy & np.isfinite(ret10) & (ret10 >= 0.5)
    n, nh = int(buy.sum()), int(hit.sum())
    share = hit.sum(axis=1) / np.maximum(buy.sum(axis=1), 1)
    yrs = np.array([int(days[t][:4]) for t in ent])
    out = dict(W=len(ent), entry=f"{days[ent[0]]}..{days[ent[-1]]}",
               exit=f"{days[ex[0]]}..{days[ex[-1]]}", n=n, hit=nh,
               pct=nh / n * 100, wmean=float(share.mean()) * 100,
               wmed=float(np.median(share)) * 100,
               wt=float(share.mean() / (share.std(ddof=1) / np.sqrt(len(share)))),
               weeks_ge1=int((hit.sum(axis=1) > 0).sum()),
               uniq=int((hit.sum(axis=0) > 0).sum()))
    for lab, m in (("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024)):
        out[lab] = (int(buy[m].sum()), int(hit[m].sum()),
                    float(hit[m].sum() / buy[m].sum()) * 100)
    out["by_year"] = {int(y): (int(buy[yrs == y].sum()), int(hit[yrs == y].sum()),
                               float(hit[yrs == y].sum() / buy[yrs == y].sum()) * 100)
                      for y in sorted(set(yrs.tolist()))}
    for cost in (0.0025, 0.005, 0.01):
        h = buy & np.isfinite(ret10) & (ret10 >= 0.5 + cost)
        out[f"cost{cost}"] = (int(h.sum()), float(h.sum() / n) * 100)
    out["_share"] = share
    return out


def show_k1(tag, p):
    print(f"K1 {tag}: W={p['W']} entries={p['entry']} exits={p['exit']} "
          f"n={p['n']} hit={p['hit']} pooled={p['pct']:.4f}% "
          f"weekly_mean={p['wmean']:.4f}% weekly_median={p['wmed']:.4f}% "
          f"weekly_t_vs_0={p['wt']:.2f} weeks_ge1={p['weeks_ge1']}/{p['W']} "
          f"unique_stocks={p['uniq']}")
    print(f"K1 {tag} seg: 2021-23 n={p['2021-23'][0]} hit={p['2021-23'][1]} "
          f"{p['2021-23'][2]:.4f}% | 2024-26 n={p['2024-26'][0]} "
          f"hit={p['2024-26'][1]} {p['2024-26'][2]:.4f}%")
    print(f"K1 {tag} by_year: " + " ".join(
        f"{y}:n={v[0]},hit={v[1]},{v[2]:.4f}%" for y, v in p["by_year"].items()))
    print(f"K1 {tag} after_cost_hit: " + " ".join(
        f"{c}:hit={p[f'cost{c}'][0]}({p[f'cost{c}'][1]:.4f}%)"
        for c in (0.0025, 0.005, 0.01)))


k1_main = k1_panel(250, 20)
k1_d1 = k1_panel(60, 10)
k1_d2 = k1_panel(250, 10)
k1_d3 = k1_panel(60, 20)
show_k1("MAIN(t>=250,t+20)", k1_main)
show_k1("D1_old_panel(t>=60,t+10)", k1_d1)
show_k1("D2_thr_only(t>=250,t+10)", k1_d2)
show_k1("D3_hor_only(t>=60,t+20)", k1_d3)

KNOWN_K1_N, KNOWN_K1_HIT, KNOWN_K1_PCT = 687993, 1519, 0.2208
print(f"K1 DEVIATION vs known: n {k1_main['n']} vs {KNOWN_K1_N} "
      f"diff={k1_main['n'] - KNOWN_K1_N:+d}; hit {k1_main['hit']} vs "
      f"{KNOWN_K1_HIT} diff={k1_main['hit'] - KNOWN_K1_HIT:+d}; "
      f"pct {k1_main['pct']:.4f}% vs {KNOWN_K1_PCT}% "
      f"diff={k1_main['pct'] - KNOWN_K1_PCT:+.4f}pp")

if os.path.exists(P_OLDCSV):
    summ = pd.read_csv(P_OLDCSV)
    old_n, old_hit = int(summ["n_buy"].sum()), int(summ["n_ge50"].sum())
    old_share = summ["share_ge50"].to_numpy(dtype=float)
    s_new = k1_main["_share"]
    t_w = ((s_new.mean() - old_share.mean())
           / np.sqrt(s_new.var(ddof=1) / len(s_new)
                     + old_share.var(ddof=1) / len(old_share)))
    print(f"K1 OLD15 saved_csv(ref_only): weeks={len(summ)} n={old_n} "
          f"hit={old_hit} pooled={old_hit / old_n * 100:.4f}% "
          f"weekly_mean={old_share.mean() * 100:.4f}% "
          f"weekly_median={np.median(old_share) * 100:.4f}%")
    print(f"K1 BRIDGE pooled%: old15 {old_hit / old_n * 100:.4f}% -> "
          f"D1_v2_old_panel {k1_d1['pct']:.4f}% "
          f"({k1_d1['pct'] - old_hit / old_n * 100:+.4f}pp, universe+ST口径) -> "
          f"MAIN {k1_main['pct']:.4f}% ({k1_main['pct'] - k1_d1['pct']:+.4f}pp, panel定义)")
    print(f"K1 BRIDGE n/hit: old15 {old_n}/{old_hit} -> D1 {k1_d1['n']}/{k1_d1['hit']} "
          f"-> MAIN {k1_main['n']}/{k1_main['hit']}")
    print(f"K1 WELCH weekly_share MAIN vs old15: "
          f"{s_new.mean() * 100:.4f}% vs {old_share.mean() * 100:.4f}% "
          f"diff={(s_new.mean() - old_share.mean()) * 100:+.4f}pp t={t_w:.2f} "
          f"(weeks {len(s_new)} vs {len(old_share)})")
else:
    print("K1 OLD15 saved_csv missing: 未核实")

# ---------------- K2 ----------------
didx = {x: i for i, x in enumerate(days)}
s, e = didx["2021-01-04"], didx["2026-11-30"]
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
yrs_all = np.array([int(x[:4]) for x in days])


def lag(a):
    out = np.zeros_like(a)
    out[1:] = a[:-1]
    return out


def ew_variant(name, sel_full):
    sel = sel_full[s:e + 1]
    cnt = sel.sum(axis=1)
    daily = np.where(cnt > 0, (Rc[s:e + 1] * sel).sum(axis=1) / np.maximum(cnt, 1), 0.0)
    eq = np.cumprod(1 + daily)
    term = float(eq[-1])
    mdd = float((eq / np.maximum.accumulate(eq) - 1).min())
    yw = yrs_all[s:e + 1]
    seg = {lab: float(np.prod(1 + daily[m]))
           for lab, m in (("2021-23", yw <= 2023), ("2024-26", yw >= 2024))}
    by_year = {int(y): float(np.prod(1 + daily[yw == y])) for y in range(2021, 2027)}
    # ISO 周对数收益 t（日对数收益按 ISO 年-周求和；与 472/771 同口径）
    iso = [datetime.strptime(days[s + i], "%Y-%m-%d").isocalendar()[:2]
           for i in range(len(daily))]
    wk_map = {}
    for k, v in zip(iso, np.log1p(daily)):
        wk_map[k] = wk_map.get(k, 0.0) + float(v)
    wk_log = np.array([wk_map[k] for k in sorted(wk_map)])
    wt = float(wk_log.mean() / (wk_log.std(ddof=1) / np.sqrt(len(wk_log))))
    print(f"K2 {name}: stock_days={int(sel.sum())} n_elig_mean={cnt.mean():.1f} "
          f"min={int(cnt.min())} max={int(cnt.max())} terminal_gross={term:.4f} "
          f"maxDD={mdd:.4f} seg2021-23={seg['2021-23']:.4f} "
          f"seg2024-26={seg['2024-26']:.4f} weekly_log_t={wt:.2f} "
          f"n_weeks={len(wk_log)} weekly_log_mean={wk_log.mean():.6f}")
    print(f"K2 {name} by_year: " + " ".join(f"{y}:{v:.4f}" for y, v in by_year.items()))
    return dict(sel=sel, daily=daily, eq=eq, term=term, mdd=mdd, seg=seg,
                by_year=by_year, wt=wt, n_weeks=len(wk_log))


base = main[None, :] & valid
variants = {
    "FILT_same_day_nonST_Cf>=3(MAIN)": base & ~isST & (Cf >= 3),
    "ALL_valid_only": base,
    "NOST_same_day_only": base & ~isST,
    "PRICE_same_day_only": base & (Cf >= 3),
    "LAGPRICE_nonST_t_Cf[t-1]>=3": base & ~isST & lag(Cf >= 3),
    "LAGST_nonST[t-1]_Cf_t>=3": base & lag(~isST) & (Cf >= 3),
    "PIT_normative_t-1": main[None, :] & valid & lag(valid) & lag(~isST) & lag(Cf >= 3),
}
res = {k: ew_variant(k, v) for k, v in variants.items()}

# FILT 月度换手成本（向量化单向换手）
sel = res["FILT_same_day_nonST_Cf>=3(MAIN)"]["sel"]
daily = res["FILT_same_day_nonST_Cf>=3(MAIN)"]["daily"]
cnt = sel.sum(axis=1)
w_after = np.where(sel, (1.0 / np.maximum(cnt, 1))[:, None]
                   * (1 + Rc[s:e + 1]) / (1 + daily)[:, None], 0.0)
target_next = np.zeros_like(w_after)
target_next[:-1] = np.where(sel[1:], (1.0 / np.maximum(cnt[1:], 1))[:, None], 0.0)
turn = 0.5 * np.abs(w_after - target_next).sum(axis=1)
turn[-1] = 0.0
months = {}
for i in range(len(daily) - 1):
    months[days[s + i][:7]] = months.get(days[s + i][:7], 0.0) + float(turn[i])
print(f"K2 FILT turnover: total_oneway={turn.sum():.4f} months={len(months)} "
      f"mean_monthly={np.mean(list(months.values())):.4f} "
      f"max_monthly={max(months.values()):.4f}")
cost_terms = {}
for rate in (0.0025, 0.005, 0.01):
    eq_c = res["FILT_same_day_nonST_Cf>=3(MAIN)"]["eq"].copy()
    for i in range(len(daily) - 1):
        if days[s + i + 1][:7] != days[s + i][:7]:
            eq_c[i:] *= (1 - rate * months[days[s + i][:7]])
    mdd_c = float((eq_c / np.maximum.accumulate(eq_c) - 1).min())
    cost_terms[rate] = float(eq_c[-1])
    print(f"K2 FILT cost rate={rate:.2%}: terminal={eq_c[-1]:.4f} maxDD={mdd_c:.4f} "
          f"drag={eq_c[-1] / res['FILT_same_day_nonST_Cf>=3(MAIN)']['term']:.4f}")

KNOWN_K2_GROSS, KNOWN_K2_COST05 = 1.5202, 1.4140
filt = res["FILT_same_day_nonST_Cf>=3(MAIN)"]
pit = res["PIT_normative_t-1"]
print(f"K2 DEVIATION vs known: gross {filt['term']:.4f} vs {KNOWN_K2_GROSS} "
      f"diff={filt['term'] - KNOWN_K2_GROSS:+.4f}; cost0.5% {cost_terms[0.005]:.4f} "
      f"vs {KNOWN_K2_COST05} diff={cost_terms[0.005] - KNOWN_K2_COST05:+.4f}")
print(f"K2 CALIBER_GAP: FILT {filt['term']:.4f} - PIT {pit['term']:.4f} = "
      f"{filt['term'] - pit['term']:+.4f} ratio={filt['term'] / pit['term']:.4f}; "
      f"LAGPRICE {res['LAGPRICE_nonST_t_Cf[t-1]>=3']['term']:.4f} "
      f"LAGST {res['LAGST_nonST[t-1]_Cf_t>=3']['term']:.4f} "
      f"ALL {res['ALL_valid_only']['term']:.4f}")
# 配对日差 t：FILT-PIT、FILT-ALL
for other in ("PIT_normative_t-1", "ALL_valid_only"):
    dd = filt["daily"] - res[other]["daily"]
    print(f"K2 PAIRED FILT-{other}: mean={dd.mean() * 100:+.4f}%/day "
          f"t={dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd))):.2f} n_days={len(dd)}")
print(f"K2 WINDOW {days[s]}..{days[e]} trading_days={e - s + 1}")
print("853 DONE")
