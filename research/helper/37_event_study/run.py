#!/usr/bin/env python3
"""HELPER_TODO #37 事件研究库: 第4项六类公告标准事件研究.
口径: t0=signal_date(披露后首个可交易日); tau=-20..+60 交易日;
AR_tau = 个股收盘日收益(停牌前向填充,复牌日计跳变) - 主板等权日收益
  (等权宇宙: v2面板内当日有收盘、前收>=3、PIT非ST);
CAR[a,b]=sum AR[a..b] (算术累计,标准事件研究口径,非复利).
过滤: 同股同类同signal_date去重; t0-1收盘>=3且PIT非ST; 完整窗口
  t0-20..t0+60 均在面板内(2026年末事件因此截断,漏斗计数).
可交易叠加层(仅供P2表适配): t0开盘买(开盘涨幅>=9.5%记买不进),
  t0+5/20/60收盘卖, 成本0.25/0.5/1%往返; 单票非重叠篮子30种子(持20).
安慰剂: 每事件同日随机抽1只合格股(种子0)算CAR[0,20], 逐周差值t.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 research/helper/37_event_study/run.py
  (需本地04公告分片与v2面板, 路径可用环境变量 ANN_DIR/CACHE/BS 覆盖)
"""
import glob, json, os
import numpy as np, pandas as pd

ANN = os.environ.get("ANN_DIR", "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE = os.environ.get("CACHE", "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS = os.environ.get("BS", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
OUT = os.path.dirname(os.path.abspath(__file__))
CATS = ["ctrl_change", "earn_up", "buyback", "increase", "contract", "restructure"]
TAUS = list(range(-20, 61))
WINDOWS = [(-20, -2), (-1, 0), (0, 0), (0, 1), (2, 5), (0, 5), (6, 20), (0, 20), (21, 60), (0, 60), (-20, 60)]
HOLDS = [5, 20, 60]; COSTS = [0.0025, 0.005, 0.01]

d = np.load(CACHE); O, C = d["O"].astype(float), d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(BS); isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
# 主板等权基准: 当日有真实收盘、前收>=3、PIT非ST
elig = np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & ~isST
mkt = np.where(elig.sum(1) > 0, (R * elig).sum(1) / np.maximum(elig.sum(1), 1), 0.0)
AR = (R - mkt[:, None]).astype(np.float32)
bench_cum = float(np.prod(1 + mkt[di["2021-01-04"]:di["2026-11-30"] + 1]))
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} bench_ew_gross_20210104_20261130={bench_cum:.4f} elig_per_day_mean={elig[di['2021-01-04']:di['2026-11-30']+1].sum(1).mean():.1f}")

cl = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))], ignore_index=True)
print(f"ANN rows={len(cl)} cats={cl.category.value_counts().to_dict()}")

def wk_t(vals, weeks):
    s = pd.DataFrame({"v": vals, "w": weeks}).dropna().groupby("w").v.mean()
    if len(s) < 3 or s.std(ddof=1) == 0: return len(s), np.nan
    return len(s), float(s.mean() / (s.std(ddof=1) / np.sqrt(len(s))))

def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], 0
    for en in sorted(by_day):
        if en <= free: continue
        ex, ret = by_day[en][rng.integers(len(by_day[en]))]
        cap *= (1 + ret - cost); free = ex; eq.append(cap); taken += 1
    eq = np.array(eq); dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    return cap, dd, taken

rng0 = np.random.default_rng(0)
curve_rows, summ_rows, event_frames = [], [], {}
funnel_all = {}
for cat in CATS:
    e0 = cl[cl.category == cat].copy(); e0["code6"] = e0.code.astype(str).str.zfill(6)
    f = {"rows": int(len(e0)), "bucket": e0.bucket.value_counts().to_dict()}
    e = e0.drop_duplicates(["code6", "signal_date"], keep="first"); f["dedup"] = int(len(e))
    recs, skips = [], {}
    for _, r in e.iterrows():
        sd = str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci:
            skips["not_in_calendar_or_universe"] = skips.get("not_in_calendar_or_universe", 0) + 1; continue
        t, i = di[sd], ci[r.code6]
        if t - 21 < 0 or t + 60 >= T:
            skips["incomplete_window"] = skips.get("incomplete_window", 0) + 1; continue
        prev = C[t - 1, i]
        if not np.isfinite(prev) or prev < 3:
            skips["prev_lt3_or_missing"] = skips.get("prev_lt3_or_missing", 0) + 1; continue
        if isST[t - 1, i]:
            skips["st_pit_tminus1"] = skips.get("st_pit_tminus1", 0) + 1; continue
        recs.append((t, i, sd, r.code6, str(r.bucket), str(r.stage)))
    f["skips"] = skips; f["events"] = len(recs); funnel_all[cat] = f
    print("FUNNEL", cat, json.dumps(f, ensure_ascii=False))
    t0 = np.array([x[0] for x in recs]); idx = np.array([x[1] for x in recs])
    yrs = np.array([int(x[2][:4]) for x in recs])
    weeks = pd.to_datetime([x[2] for x in recs]).strftime("%G-W%V").to_numpy()
    win = AR[t0[:, None] + np.array(TAUS)[None, :], idx[:, None]].astype(float)  # n x 81
    car = np.cumsum(win, axis=1)  # CAR[-20,tau]
    miss = (~np.isfinite(C[t0[:, None] + np.array(TAUS)[None, :], idx[:, None]])).mean()
    gap = O[t0, idx] / C[t0 - 1, idx] - 1
    buyable = np.isfinite(O[t0, idx]) & (gap < 0.095) & (gap > -0.095)
    # 安慰剂: 同日随机合格股
    placebo = np.full(len(recs), np.nan)
    for k, t in enumerate(t0):
        pool = np.where(elig[t - 1])[0]
        if len(pool): placebo[k] = AR[t:t + 21, pool[rng0.integers(len(pool))]].sum()
    ev = pd.DataFrame({"code": [x[3] for x in recs], "signal_date": [x[2] for x in recs],
                       "year": yrs, "bucket": [x[4] for x in recs], "stage": [x[5] for x in recs],
                       "gap": gap, "buyable": buyable, "placebo_car020": placebo})
    for a, bb in WINDOWS:
        ev[f"car_{a}_{bb}"] = win[:, a + 20:bb + 21].sum(1)
    for h in HOLDS:
        ev[f"ret{h}"] = np.where(buyable, C[t0 + h, idx] / O[t0, idx] - 1, np.nan)
    event_frames[cat] = ev
    # 曲线: ALL + 逐年
    for yr in ["ALL"] + list(range(2021, 2027)):
        m = np.ones(len(recs), bool) if yr == "ALL" else yrs == yr
        if m.sum() == 0: continue
        for j, tau in enumerate(TAUS):
            curve_rows.append(dict(category=cat, year=yr, tau=tau, n=int(m.sum()),
                                   mean_ar=round(float(win[m, j].mean()), 6),
                                   mean_car_from_m20=round(float(car[m, j].mean()), 6),
                                   median_car_from_m20=round(float(np.median(car[m, j])), 6)))
    # 汇总行: ALL/两段/逐年
    groups = {"ALL": np.ones(len(recs), bool), "2021-23": yrs <= 2023, "2024-26": yrs >= 2024}
    groups.update({str(y): yrs == y for y in range(2021, 2027)})
    for gname, m in groups.items():
        if m.sum() == 0: continue
        row = dict(category=cat, group=gname, n=int(m.sum()), weeks=int(len(set(weeks[m]))),
                   buyable_share=round(float(buyable[m].mean()), 4), gap_mean=round(float(np.nanmean(gap[m])), 6), gap_median=round(float(np.nanmedian(gap[m])), 6), miss_close_share=round(float(miss), 4) if gname == "ALL" else None)
        for a, bb in WINDOWS:
            v = ev[f"car_{a}_{bb}"].to_numpy()[m]
            row[f"car_{a}_{bb}"] = round(float(v.mean()), 6)
            row[f"car_{a}_{bb}_median"] = round(float(np.median(v)), 6)
            row[f"car_{a}_{bb}_win"] = round(float((v > 0).mean()), 4)
        for a, bb in [(0, 5), (0, 20), (0, 60), (-20, -2)]:
            _, tt = wk_t(ev[f"car_{a}_{bb}"].to_numpy()[m], weeks[m]); row[f"t_week_car_{a}_{bb}"] = round(tt, 3)
        _, tt = wk_t((ev.car_0_20 - ev.placebo_car020).to_numpy()[m], weeks[m]); row["t_week_vs_placebo020"] = round(tt, 3)
        row["placebo_car020"] = round(float(np.nanmean(placebo[m])), 6)
        for h in HOLDS:
            v = ev[f"ret{h}"].to_numpy()[m]
            row[f"buyable_n{h}"] = int(np.isfinite(v).sum())
            for c in COSTS: row[f"ret{h}_net{int(c*10000)}bp"] = round(float(np.nanmean(v - c)), 6)
            row[f"ret{h}_breakeven"] = round(float(np.nanmean(v)), 6)
        summ_rows.append(row)
        if gname in ("ALL", "2021-23", "2024-26"):
            print("SUMM", cat, gname, json.dumps({k: row[k] for k in row if k not in ("category", "group")}, ensure_ascii=False))
    # 篮子持20三档成本 + 集中度
    by_day = {}
    for k in np.where(buyable & np.isfinite(ev.ret20.to_numpy()))[0]:
        by_day.setdefault(int(t0[k]), []).append((int(t0[k]) + 20, float(ev.ret20.iloc[k])))
    for c in COSTS:
        caps, dds, tks = zip(*[basket(by_day, c, s) for s in range(30)])
        print(f"BASKET {cat} hold20 cost={c} term_p10={np.quantile(caps,.1):.4f} term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
    ev["month"] = ev.signal_date.str[:7]
    ms = ev.groupby("month").car_0_20.sum().sort_values(ascending=False)
    pos = ms[ms > 0].sum(); tot = ev.car_0_20.sum()
    print(f"CONC {cat} car020_sum={tot:.4f} top3months={list(ms.index[:3])} top3_share_of_pos={ms.iloc[:3].sum()/pos:.4f} mean_ex_top3months={ev[~ev.month.isin(ms.index[:3])].car_0_20.mean():.6f} mean_all={ev.car_0_20.mean():.6f}")
    ev.to_csv(f"{OUT}/events_{cat}.csv", index=False)

pd.DataFrame(curve_rows).to_csv(f"{OUT}/curves.csv", index=False)
summ = pd.DataFrame(summ_rows); summ.to_csv(f"{OUT}/summary.csv", index=False)
# 滚动样本外(描述性): 前3年按CAR[0,20]选最优类, 下一年该类CAR[0,20]
for y in [2024, 2025, 2026]:
    sub = summ[summ.group.isin([str(y - 3), str(y - 2), str(y - 1)])]
    prior = sub.groupby("category").apply(lambda g: np.average(g.car_0_20, weights=g.n))
    best = prior.idxmax(); cur = summ[(summ.category == best) & (summ.group == str(y))].iloc[0]
    print(f"ROLLING test={y} prior3y_best={best} prior_car020={prior[best]:.6f} test_car020={cur.car_0_20:.6f} test_n={int(cur.n)} all_prior={ {k: round(float(v),6) for k,v in prior.items()} }")
print("TRIALS categories=6 windows=11 years=6+ALL segments=2 holds=3 costs=3 basket_seeds=30 placebo=1_per_event; no parameter search (fixed standard windows)")
print("DONE")
