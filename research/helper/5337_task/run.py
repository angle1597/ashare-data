#!/usr/bin/env python3
"""5337 主板等权基准K2复跑: 最新本地面板重算2021-01~2026-11终值,
与5276 (ALL含退市毛1.3631) 及1.41-1.44带对账. 只记录事实.
口径沿5276: 主板前缀3446只含退市(消失代理), 日等权再平衡(当日traded&~bad
日均收益), |单日|>25%粗复权异常置0且剔当日成分, PIT逐日isST,
净成本=漂移换手模型. 另用更新的 data-3y (至2026-12-16, 同源v2+新浪补数)
对2026-11重叠段做交叉核对, 证明窗内无修订偏差. formal_pass=0."""
import os, gzip, csv, datetime as dt, math
from collections import defaultdict, Counter
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
s = days.index("2021-01-04")
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"panel source=~/workspace/18w-work/data/cache_full5_v2.npz+bs_aligned_v2.npz "
      f"T={T} N={N} {days[0]}..{days[-1]} panel_end={days[-1]} "
      f"window {days[s]}..{days[e]} days={e-s+1} prev_close={days[s-1]}")

def lag(m):
    o = np.zeros_like(m); o[1:] = m[:-1]; return o

nhist = np.cumsum(traded, 0)
surv = np.zeros(N, bool)
surv[np.where(traded[e - 19:e + 1].any(0))[0]] = True
VAR = {
    "ALL_incl_delisted": main & traded & ~bad,
    "price3_sameday": main & traded & ~bad & (Cf >= 3),
    "price3_lag1_PIT": main & traded & ~bad & lag(Cf >= 3),
    "FILT_sameday_nonST_p3": main & traded & ~bad & ~ISST & (Cf >= 3),
    "FILT_lag1_nonST_p3_PIT": main & traded & ~bad & lag(~ISST & (Cf >= 3)),
    "PIT_lag1_hist120": lag(main & traded & ~ISST & (Cf >= 3) & (nhist >= 120)) & traded & ~bad,
    "ALL_survivor_only": main & traded & ~bad & surv[None, :],
    "FILT_survivor_only": main & traded & ~bad & ~ISST & (Cf >= 3) & surv[None, :],
}

def series(mask, a=s, b=e):
    vals = np.zeros(b - a + 1); tos = np.zeros(b - a + 1); ns = np.zeros(b - a + 1, int)
    for i, t in enumerate(range(a, b + 1)):
        idx = np.where(mask[t])[0]; ns[i] = len(idx)
        if len(idx) == 0:
            continue
        r = Rc[t, idx]; vals[i] = r.mean()
        tos[i] = 0.5 * np.abs(1 / len(idx) - (1 / len(idx)) * (1 + r) / (1 + r.mean())).sum()
    return vals, tos, ns

win = slice(s, e + 1)
print(f"FUNNEL panel_syms={N} main_prefix={int(main.sum())} nonmain={int((~main).sum())}")
print(f"FUNNEL avg_daily main_traded={(main & traded)[win].sum(1).mean():.1f} "
      f"bad_absR25_excluded_avg={(main & traded & bad)[win].sum(1).mean():.2f} "
      f"ALL_avgN={VAR['ALL_incl_delisted'][win].sum(1).mean():.1f}")
print(f"FUNNEL avg_daily ST_among_ALL={(VAR['ALL_incl_delisted'] & ISST)[win].sum(1).mean():.1f} "
      f"price_lt3_among_ALL={(VAR['ALL_incl_delisted'] & (Cf < 3))[win].sum(1).mean():.1f} "
      f"FILT_sameday_avgN={VAR['FILT_sameday_nonST_p3'][win].sum(1).mean():.1f} "
      f"PIT_hist120_avgN={VAR['PIT_lag1_hist120'][win].sum(1).mean():.1f}")
print(f"FUNNEL survivor_last20d_traded_main={int((main & surv).sum())}/{int(main.sum())} "
      f"disappeared_proxy_main={int((main & ~surv).sum())} (窗末20日无成交代理,非官方退市名单)")

res = {}
for k, m in VAR.items():
    vals, tos, ns = series(m)
    nav = np.cumprod(1 + vals)
    pk = np.maximum.accumulate(np.concatenate([[1.0], nav]))
    mdd = float((np.concatenate([[1.0], nav]) / pk - 1).min())
    res[k] = (vals, tos, ns, float(nav[-1]), mdd)
    nets = [float(nav[-1] * np.prod(1 - c * tos)) for c in (0.0025, 0.005, 0.01)]
    base = res.get("ALL_incl_delisted", (0, 0, 0, float(nav[-1])))[3]
    print(f"VAR {k:26s} gross={nav[-1]:.4f} net025/05/1={nets[0]:.4f}/{nets[1]:.4f}/{nets[2]:.4f} "
          f"mdd={mdd:.4f} avgN={ns.mean():.0f} empty={int((ns == 0).sum())} driftTO={tos.mean():.5f} "
          f"diff_vs_ALL_pp={(nav[-1] - base) * 100:+.2f} gross_in_band141_144={1.41 <= nav[-1] <= 1.44} "
          f"net05_in_band141_144={1.41 <= nets[1] <= 1.44}")

allg = res["ALL_incl_delisted"][3]
filt = res["FILT_sameday_nonST_p3"]
filt_net05 = filt[3] * float(np.prod(1 - 0.005 * filt[1]))
pitg = res["PIT_lag1_hist120"][3]
survg = res["ALL_survivor_only"][3]
print(f"ANCHOR5276 ALL gross={allg:.4f} vs5276记录1.3631 diff={allg - 1.3631:+.6f}")
print(f"ANCHOR5276 FILT_sameday gross={filt[3]:.4f} net05={filt_net05:.4f} vs5276记录1.5205/1.4320 "
      f"diff_gross={filt[3] - 1.5205:+.6f} diff_net05={filt_net05 - 1.4320:+.6f}")
print(f"ANCHOR5276 PIT gross={pitg:.4f} vs5276记录1.3524 diff={pitg - 1.3524:+.6f} "
      f"survivor gross={survg:.4f} vs5276记录1.4497 diff={survg - 1.4497:+.6f}")
assert abs(allg - 1.3631) < 5e-4 and abs(filt_net05 - 1.4320) < 5e-4
print(f"BAND gap_vs_ALL_pp low={(1.41 - allg) * 100:+.2f} high={(1.44 - allg) * 100:+.2f} "
      f"ALL_gross_in_band={1.41 <= allg <= 1.44} PIT_gross_in_band={1.41 <= pitg <= 1.44} "
      f"FILT_net05_in_band={1.41 <= filt_net05 <= 1.44} survivor_gross_in_band={1.41 <= survg <= 1.44} "
      f"survivor_vs_old_anchor144_pp={(survg - 1.44) * 100:+.2f}")
print(f"DECOMP log(FILT_sameday/ALL)={math.log(filt[3] / allg):.4f} "
      f"log(FILT_lag1/ALL)={math.log(res['FILT_lag1_nonST_p3_PIT'][3] / allg):.4f} "
      f"log(price3_sameday/price3_lag1)={math.log(res['price3_sameday'][3] / res['price3_lag1_PIT'][3]):.4f} "
      f"log(survivor/ALL)={math.log(survg / allg):.4f}")

# 起止日敏感性 (ALL日均值版毛): 证明带内读数可由任意起点产生
for a_lab, a in [("2021-01-04含首日", s), ("2021-01-05", days.index("2021-01-05")),
                 ("2021-02-01", days.index("2021-02-01"))]:
    for b_lab, b in [("2026-11-30", e),
                     ("2026-10-30", max(i for i, x in enumerate(days) if x <= "2026-10-30")),
                     (f"{days[-1]}面板末", T - 1)]:
        v, _, _ = series(VAR["ALL_incl_delisted"], a, b)
        g = float(np.prod(1 + v))
        print(f"WINDOW ALL {a_lab}..{b_lab} days={b-a+1} gross={g:.4f} in_band141_144={1.41 <= g <= 1.44}")

for k in ["ALL_incl_delisted", "FILT_sameday_nonST_p3", "PIT_lag1_hist120", "ALL_survivor_only"]:
    vals = res[k][0]; dd = days[s:e + 1]
    yr = {y: float(np.prod(1 + vals[[i for i, x in enumerate(dd) if int(x[:4]) == y]])) for y in range(2021, 2027)}
    seg = [float(np.prod(1 + vals[[i for i, x in enumerate(dd) if a <= int(x[:4]) <= b]]))
           for a, b in [(2021, 2023), (2024, 2026)]]
    wk = {}
    for i, t in enumerate(range(s, e + 1)):
        key = dt.date.fromisoformat(days[t]).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0) + math.log1p(vals[i])
    a = np.array([wk[x] for x in sorted(wk)])
    print(f"YEARLY {k} " + " ".join(f"{y}={yr[y]:.4f}" for y in yr) +
          f" | 2021-23={seg[0]:.4f} 2024-26={seg[1]:.4f} weekly_n={len(a)} "
          f"t={a.mean() / (a.std(ddof=1) / math.sqrt(len(a))):.4f}")

# 更新数据交叉核对: data-3y (2023-12-12起, 同源v2至2026-12-08 + 新浪补数至2026-12-16)
# 只核对2026-11重叠段ALL日均收益, 并报告其最大日期/窗后行数与来源构成.
p3 = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
if os.path.exists(p3):
    nov = defaultdict(list); max_date = ""; rows_after = 0; src_after = Counter(); rows_total = 0
    with gzip.open(p3, "rt", newline="") as f:
        for row in csv.DictReader(f):
            rows_total += 1
            dt_ = row["date"]
            if dt_ > max_date:
                max_date = dt_
            if dt_ > "2026-11-30":
                rows_after += 1; src_after[row.get("source", "")] += 1
            if "2026-11-01" <= dt_ <= "2026-11-30":
                try:
                    cl = float(row["close"]); pc = float(row["prev_close"]); vol = float(row["volume"] or 0)
                except (TypeError, ValueError):
                    continue
                if vol > 0 and pc > 0 and cl > 0:
                    r = cl / pc - 1
                    if abs(r) <= 0.25:
                        nov[dt_].append(r)
    panel_nov = {}
    vals_all = res["ALL_incl_delisted"][0]
    for i, t in enumerate(range(s, e + 1)):
        if "2026-11-01" <= days[t] <= "2026-11-30":
            panel_nov[days[t]] = float(vals_all[i])
    common = sorted(set(nov) & set(panel_nov))
    g_csv = float(np.prod([1 + float(np.mean(nov[x])) for x in common])) if common else float("nan")
    g_panel = float(np.prod([1 + panel_nov[x] for x in common])) if common else float("nan")
    max_daily_diff = max((abs(float(np.mean(nov[x])) - panel_nov[x]) for x in common), default=float("nan"))
    avg_n_csv = float(np.mean([len(nov[x]) for x in common])) if common else float("nan")
    print(f"NEWER_DATA file=~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz "
          f"rows_total={rows_total} max_date={max_date} rows_after_2026-11-30={rows_after} "
          f"source_after={dict(src_after)} note=2023-12-12起不能单独重算2021起窗口,窗后数据不改变窗内终值")
    print(f"NEWER_DATA_NOV2026 common_days={len(common)} {common[0] if common else 'none'}..{common[-1] if common else 'none'} "
          f"csv_ALL_gross_nov={g_csv:.6f} panel_ALL_gross_nov={g_panel:.6f} diff={g_csv - g_panel:+.6f} "
          f"max_abs_daily_mean_diff={max_daily_diff:.6f} csv_avgN={avg_n_csv:.1f}")
else:
    print("NEWER_DATA 未核实: data-3y文件不存在")

print("CAVEAT 粗复权|单日|>25%置0、分红未精确复权、消失代理非官方退市名单、旧锚1.44原始成分未核实;净成本为漂移换手模型非真实成交")
print("formal_pass=0 (K2基准复跑,只记录事实,无新候选,不报过线)")
