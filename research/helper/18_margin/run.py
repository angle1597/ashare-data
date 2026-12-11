#!/usr/bin/env python3
"""HELPER_TODO #18 融资余额5日激增与暴跌的反向信号。

预先固定主格(4格): 信号日s融资余额RZYE的5日增幅 g5=RZYE[s]/RZYE[s-5]-1,
当日横截面下十分位(暴跌组,反向买入假设)与上十分位(激增组,镜像)各一格,
s次一交易日开盘买(margin T日数据次日晨发布,可用时点无前视),持5/10日收盘卖。
同股同组10交易日冷却(同一事件不重复计数,预先固定)。
口径: v2主板面板含退市,PIT真实ST剔除,入场前收>=3,开盘涨幅>=9.5%一字/涨停买不进剔除
(跌停开盘亦剔),卖出日跌停/停牌顺延,成本0.25/0.5/1%往返。
两融标的范围偏差: 仅融资融券标的(大市值高流动性子集)有信号,非全主板;对照随机组
取同日合格两融宇宙等权均值(随机抽1只期望),另报主板等权终值。
变体另列并计入count trials(见TRIALS)。最近财报亏损过滤无数据未做(未核实)。
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
数据: MARGIN_DIR默认 ~/workspace/helper05_work/data (第5项 margin_YYYY.parquet,2531602行,缺2021-06-30源站空)
"""
import glob, json, os
import numpy as np, pandas as pd

MARGIN_DIR = os.environ.get("MARGIN_DIR", "/home/hatch/workspace/helper05_work/data")
CACHE = os.environ.get("CACHE", "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS = os.environ.get("BS", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
OUT = os.path.dirname(os.path.abspath(__file__))
HOLDS = [5, 10, 20]; COSTS = [0.0025, 0.005, 0.01]
ENTRY_MIN, ENTRY_MAX = "2021-01-04", "2026-11-30"

d = np.load(CACHE); O, C, H, L = (d[k].astype(float) for k in "OCHL")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(BS); isST = b["isST"].astype(bool); amt = b["amt"].astype(float)
assert list(b["days"]) == days and list(b["syms"]) == syms
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
Rday = np.zeros((T, N)); Rday[1:] = Cf[1:] / Cf[:-1] - 1; Rday[~np.isfinite(Rday)] = 0

# ---- 融资余额矩阵 ----
RZ = np.full((T, N), np.nan); rows = bad_date = bad_code = 0
for f in sorted(glob.glob(f"{MARGIN_DIR}/margin_20??.parquet")):
    df = pd.read_parquet(f, columns=["DATE", "SCODE", "RZYE"]); rows += len(df)
    ti = df.DATE.astype(str).str[:10].map(di); ii = df.SCODE.astype(str).str.zfill(6).map(ci)
    bad_date += int(ti.isna().sum()); bad_code += int(ii.isna().sum())
    m = ti.notna() & ii.notna()
    RZ[ti[m].astype(int), ii[m].astype(int)] = df.RZYE[m].astype(float)
funnel = {"margin_rows": rows, "date_outside_panel": bad_date, "code_not_in_mainboard_panel": bad_code,
          "filled_cells": int(np.isfinite(RZ).sum()), "codes_with_margin": int(np.isfinite(RZ).any(0).sum()),
          "panel_T_N": [T, N]}
print("FUNNEL_DATA", json.dumps(funnel, ensure_ascii=False))

def gmat(k):
    g = np.full((T, N), np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        g[k:] = RZ[k:] / RZ[:-k] - 1
    g[~(RZ > 0)] = np.nan
    return g

# ---- 收益矩阵: entry日开盘买, entry+h收盘卖(跌停/停牌顺延<=60日) ----
def ret_matrix(h, base):  # base: 入场价矩阵(O或C)
    ex = np.minimum(np.arange(T)[:, None] + h, T - 1) * np.ones((1, N), int)
    for _ in range(60):
        bad = (~np.isfinite(C[ex, np.arange(N)[None, :]])) | (Rday[ex, np.arange(N)[None, :]] <= -0.095)
        bad &= ex < T - 1
        if not bad.any(): break
        ex = ex + bad
    ok = (np.arange(T)[:, None] + h < T) & np.isfinite(C[ex, np.arange(N)[None, :]]) & np.isfinite(base) & (base > 0)
    r = np.where(ok, C[ex, np.arange(N)[None, :]] / np.where(ok, base, 1) - 1, np.nan)
    return r, np.where(ok, ex, -1)

RET, EXI = {}, {}
for h in HOLDS:
    RET[h], EXI[h] = ret_matrix(h, O)
RET["nc5"], EXI["nc5"] = ret_matrix(5, C)  # 变体:入场日收盘买持5

# 入场合格矩阵(entry日): 前收>=3,非ST,开盘有效,开盘涨幅(-9.5%,9.5%)
prev = np.vstack([np.full((1, N), np.nan), C[:-1]])
gap = O / prev - 1
tradable = np.isfinite(prev) & (prev >= 3) & (~isST) & np.isfinite(O) & (O > 0) & (gap > -0.095) & (gap < 0.095)
entry_ok_day = np.array([ENTRY_MIN <= x <= ENTRY_MAX for x in days])

def extract(mask, g, cooldown=10):
    """mask[s,i]信号日s; entry=s+1。返回trades df + 漏斗计数。"""
    last = np.full(N, -10**9); recs = []
    cnt = {"signal_raw": 0, "after_cooldown": 0, "entry_not_tradable": 0, "kept": 0}
    for s in range(T - 1):
        e = s + 1
        if not entry_ok_day[e]: continue
        idx = np.where(mask[s])[0]; cnt["signal_raw"] += len(idx)
        idx = idx[s - last[idx] > cooldown]; cnt["after_cooldown"] += len(idx)
        last[idx] = s
        keep = idx[tradable[e, idx]]; cnt["entry_not_tradable"] += len(idx) - len(keep); cnt["kept"] += len(keep)
        for i in keep:
            recs.append((s, e, i, g[s, i]))
    tr = pd.DataFrame(recs, columns=["s_idx", "entry_idx", "stock_idx", "g"])
    if len(tr):
        tr["code"] = [syms[i][-6:] for i in tr.stock_idx]
        tr["signal_date"] = [days[s] for s in tr.s_idx]; tr["entry_date"] = [days[e] for e in tr.entry_idx]
        tr["gap"] = gap[tr.entry_idx, tr.stock_idx]; tr["entry_amt"] = amt[tr.entry_idx, tr.stock_idx]
        for h in HOLDS + ["nc5"]:
            tr[f"ret{h}"] = RET[h][tr.entry_idx, tr.stock_idx]
            tr[f"exit{h}_idx"] = EXI[h][tr.entry_idx, tr.stock_idx]
        tr["year"] = tr.entry_date.str[:4].astype(int)
        tr["week"] = pd.to_datetime(tr.entry_date).dt.strftime("%G-W%V")
        tr["month"] = tr.entry_date.str[:7]
    return tr, cnt

def stats(s):
    s = pd.Series(s).dropna()
    if len(s) == 0: return dict(n=0)
    return dict(n=int(len(s)), mean=round(float(s.mean()), 4), median=round(float(s.median()), 4),
                win=round(float((s > 0).mean()), 4), p10=round(float(s.quantile(.1)), 4),
                p90=round(float(s.quantile(.9)), 4))

def weekly_t(df, col):
    w = df.groupby("week")[col].mean()
    t = float(w.mean() / (w.std(ddof=1) / np.sqrt(len(w)))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan
    return dict(weeks=int(len(w)), weekly_mean=round(float(w.mean()), 4), t=round(t, 3))

g5 = gmat(5)
qlo = np.nanquantile(g5, 0.1, axis=1); qhi = np.nanquantile(g5, 0.9, axis=1)
funnel["g5_valid_cells"] = int(np.isfinite(g5).sum())
funnel["q10_threshold_median"] = round(float(np.nanmedian(qlo)), 4)
funnel["q90_threshold_median"] = round(float(np.nanmedian(qhi)), 4)
groups = {"lo_暴跌组": g5 <= qlo[:, None], "hi_激增组": g5 >= qhi[:, None]}
TR = {}
for name, mask in groups.items():
    TR[name], cnt = extract(mask, g5); funnel[name] = cnt
    print("FUNNEL", name, json.dumps(cnt, ensure_ascii=False), "trades", len(TR[name]))
print("FUNNEL_ALL", json.dumps(funnel, ensure_ascii=False))

# ---- 对照: 同日合格两融宇宙等权均值(随机抽1期望) ----
elig = tradable & np.vstack([np.zeros((1, N), bool), np.isfinite(g5[:-1])])  # entry日: s=e-1有g5
ctrl_daily = {}
for h in [5, 10]:
    r = np.where(elig, RET[h], np.nan)
    ctrl_daily[h] = np.nanmean(r, axis=1)
res = {"funnel": funnel, "event": {}, "yearly": {}, "segments": {}, "control_weekly": {}}
for name, tr in TR.items():
    for h in [5, 10]:
        col = f"ret{h}"; key = f"{name}_hold{h}"
        res["event"][key] = {f"cost{c}": stats(tr[col] - c) for c in COSTS}
        res["event"][key]["gross"] = stats(tr[col])
        res["event"][key]["breakeven_cost"] = round(float(tr[col].mean()), 4)
        res["event"][key]["weekly_net05"] = weekly_t(tr.assign(x=tr[col] - 0.005), "x")
        res["yearly"][key] = {str(y): stats(g[col] - 0.005) for y, g in tr.groupby("year")}
        res["segments"][key] = {"2021-23": stats(tr[tr.year <= 2023][col] - 0.005),
                                "2024-26": stats(tr[tr.year >= 2024][col] - 0.005)}
        diff = tr[col].values - ctrl_daily[h][tr.entry_idx.values]
        res["control_weekly"][key] = dict(event_mean_diff=round(float(np.nanmean(diff)), 4),
                                          **weekly_t(tr.assign(diff=diff), "diff"))
        print("CELL", key, json.dumps(res["event"][key], ensure_ascii=False))
        print("YEARLY", key, json.dumps(res["yearly"][key], ensure_ascii=False))
        print("SEG", key, json.dumps(res["segments"][key], ensure_ascii=False))
        print("CTRL_WEEKLY", key, json.dumps(res["control_weekly"][key], ensure_ascii=False))

# ---- 组合层: 单票非重叠篮子30种子 + 同日随机两融对照篮子 ----
def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], []
    for en in sorted(by_day):
        if en <= free: continue
        exs, rs = by_day[en]; j = int(rng.integers(0, len(rs)))
        cap *= 1 + rs[j] - cost; eq.append(cap); free = int(exs[j]); taken.append((en, rs[j]))
    eq = np.array(eq); dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    seg = {nm: float(np.prod([1 + r - cost for en, r in taken if m(int(days[en][:4]))])) if taken else np.nan
           for nm, m in (("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024))}
    return cap, dd, len(taken), seg

port = {}
for name, tr in TR.items():
    for h in [5, 10]:
        key = f"{name}_hold{h}"; sub = tr.dropna(subset=[f"ret{h}"])
        by_day = {int(en): (g[f"exit{h}_idx"].values, g[f"ret{h}"].values) for en, g in sub.groupby("entry_idx")}
        ctrl_day = {}
        for en in by_day:
            idx = np.where(elig[en] & np.isfinite(RET[h][en]))[0]
            if len(idx): ctrl_day[en] = (EXI[h][en, idx], RET[h][en, idx])
        port[key] = {}
        for c in COSTS:
            runs = [basket(by_day, c, s) for s in range(30)]; terms = np.array([r[0] for r in runs])
            port[key][f"cost{c}"] = dict(terminal_median=round(float(np.median(terms)), 4),
                p10=round(float(np.percentile(terms, 10)), 4), p90=round(float(np.percentile(terms, 90)), 4),
                maxdd_median=round(float(np.median([r[1] for r in runs])), 4),
                n_trades_median=int(np.median([r[2] for r in runs])),
                seg_median={k: round(float(np.median([r[3][k] for r in runs])), 4) for k in ("2021-23", "2024-26")})
        cruns = [basket(ctrl_day, 0.005, 1000 + s) for s in range(30)]
        port[key]["random_margin_control_cost0.005"] = dict(
            terminal_median=round(float(np.median([r[0] for r in cruns])), 4),
            p10=round(float(np.percentile([r[0] for r in cruns], 10)), 4),
            p90=round(float(np.percentile([r[0] for r in cruns], 90)), 4),
            maxdd_median=round(float(np.median([r[1] for r in cruns])), 4))
        print("PORT", key, json.dumps(port[key], ensure_ascii=False))
res["portfolio_single_stock"] = port

# 主板等权基准(日等权,非ST,前收>=3,不扣成本)
ew = []
for t in range(1, T):
    if not (ENTRY_MIN <= days[t] <= ENTRY_MAX): continue
    ok = (~isST[t]) & np.isfinite(C[t - 1]) & (C[t - 1] >= 3) & np.isfinite(C[t])
    ew.append(float(np.mean(C[t, ok] / C[t - 1, ok] - 1)))
res["mainboard_ew_terminal_gross"] = round(float(np.prod(1 + np.array(ew))), 4)
print("EW_TERMINAL", res["mainboard_ew_terminal_gross"], "days", len(ew))

# ---- 变体(另列,计trials) + 十分位梯度诊断 ----
variants = {}
def var_cell(label, mask, g, col="ret5"):
    tr, cnt = extract(mask, g)
    variants[label] = dict(funnel=cnt, net05=stats(tr[col] - 0.005),
                           weekly_net05=weekly_t(tr.assign(x=tr[col] - 0.005), "x") if len(tr) else {})
    print("VARIANT", label, json.dumps(variants[label], ensure_ascii=False))
    return tr

for q in (0.05, 0.20):
    lo = np.nanquantile(g5, q, axis=1); hi = np.nanquantile(g5, 1 - q, axis=1)
    var_cell(f"q{int(q*100)}_lo_hold5", g5 <= lo[:, None], g5)
    var_cell(f"q{int(q*100)}_hi_hold5", g5 >= hi[:, None], g5)
for k in (3, 10):
    gk = gmat(k); lo = np.nanquantile(gk, 0.1, axis=1); hi = np.nanquantile(gk, 0.9, axis=1)
    var_cell(f"lookback{k}_lo_hold5", gk <= lo[:, None], gk)
    var_cell(f"lookback{k}_hi_hold5", gk >= hi[:, None], gk)
var_cell("abs_le_-20pct_lo_hold5", g5 <= -0.20, g5)
var_cell("abs_ge_+20pct_hi_hold5", g5 >= 0.20, g5)
for name, tr in TR.items():  # hold20 / 次日收盘买 / 剔最好5%
    variants[f"{name}_hold20"] = dict(net05=stats(tr.ret20 - 0.005),
        weekly_net05=weekly_t(tr.assign(x=tr.ret20 - 0.005), "x"))
    variants[f"{name}_nextclose_hold5"] = dict(net05=stats(tr.retnc5 - 0.005),
        weekly_net05=weekly_t(tr.assign(x=tr.retnc5 - 0.005), "x"))
    net = tr.ret5 - 0.005
    variants[f"{name}_hold5_ex_best5pct"] = dict(net05=stats(net[net <= net.quantile(.95)]))
    for lab in (f"{name}_hold20", f"{name}_nextclose_hold5", f"{name}_hold5_ex_best5pct"):
        print("VARIANT", lab, json.dumps(variants[lab], ensure_ascii=False))
res["variants"] = variants

dec = {}
qs = np.nanquantile(g5, np.arange(0, 1.01, 0.1), axis=1)  # (11,T)
for dcl in range(10):
    mask = (g5 >= qs[dcl][:, None]) & (g5 <= qs[dcl + 1][:, None]) if dcl == 9 else \
           (g5 >= qs[dcl][:, None]) & (g5 < qs[dcl + 1][:, None])
    tr, cnt = extract(mask, g5)
    dec[f"decile{dcl+1}"] = dict(n=int(tr.ret5.notna().sum()), net05=stats(tr.ret5 - 0.005),
                                 g5_median=round(float(tr.g.median()), 4) if len(tr) else None)
    print("DECILE", dcl + 1, json.dumps(dec[f"decile{dcl+1}"], ensure_ascii=False))
res["decile_gradient_hold5"] = dec
res["trials"] = dict(main_cells=4, variant_cells=len(variants), decile_diagnostic_cells=10,
                     total_this_item=4 + len(variants) + 10)
print("TRIALS", json.dumps(res["trials"], ensure_ascii=False))

# ---- 滚动样本外: 前3年4主格选最优mean net05,测下一年 ----
oos = {}
cells = [(name, h) for name in TR for h in (5, 10)]
for y in (2024, 2025, 2026):
    means = {f"{n}_hold{h}": float((TR[n][(TR[n].year >= y - 3) & (TR[n].year < y)][f"ret{h}"] - 0.005).mean())
             for n, h in cells}
    best = max(means, key=means.get); bn, bh = best.rsplit("_hold", 1)
    oos[str(y)] = dict(train_means={k: round(v, 4) for k, v in means.items()}, chosen=best,
                       test=stats(TR[bn][TR[bn].year == y][f"ret{bh}"] - 0.005),
                       fixed_lo_hold5_test=stats(TR["lo_暴跌组"][TR["lo_暴跌组"].year == y].ret5 - 0.005))
print("ROLLING_OOS", json.dumps(oos, ensure_ascii=False)); res["rolling_oos"] = oos

# ---- 集中度/容量/市场状态/最好最差(两组hold5) ----
ewr = np.zeros(T)
for t in range(1, T):
    ok = (~isST[t]) & np.isfinite(C[t - 1]) & (C[t - 1] >= 3) & np.isfinite(C[t])
    ewr[t] = float(np.mean(C[t, ok] / C[t - 1, ok] - 1)) if ok.any() else 0.0
ewcum = np.cumprod(1 + ewr)
for name, tr in TR.items():
    net = tr.ret5 - 0.005
    bym = net.groupby(tr.month).sum().sort_values(ascending=False); pos = bym[bym > 0].sum()
    conc = dict(total_net_sum=round(float(net.sum()), 4),
        top3_months={k: round(float(v), 4) for k, v in bym.head(3).items()},
        top3_share_of_positive_months=round(float(bym.head(3).sum() / pos), 4) if pos > 0 else None,
        mean_ex_top3_months=round(float(net[~tr.month.isin(bym.head(3).index)].mean()), 4))
    print("CONC", name, json.dumps(conc, ensure_ascii=False)); res.setdefault("concentration", {})[name] = conc
    cap = dict(entry_amt_median=float(tr.entry_amt.median()), entry_amt_p10=float(tr.entry_amt.quantile(.1)),
               max_buy_1pct_of_median_amt=float(tr.entry_amt.median() * 0.01))
    print("CAPACITY", name, json.dumps(cap, ensure_ascii=False)); res.setdefault("capacity", {})[name] = cap
    tr2 = tr.assign(mkt20=[ewcum[max(int(en) - 1, 0)] / ewcum[max(int(en) - 21, 0)] - 1 for en in tr.entry_idx])
    med = float(tr.entry_amt.median())
    mkt = {"mkt20_lt_-3pct": stats(tr2[tr2.mkt20 < -0.03].ret5 - 0.005),
           "mkt20_-3_to_3pct": stats(tr2[(tr2.mkt20 >= -0.03) & (tr2.mkt20 <= 0.03)].ret5 - 0.005),
           "mkt20_gt_3pct": stats(tr2[tr2.mkt20 > 0.03].ret5 - 0.005),
           "amt_below_median": stats(tr2[tr2.entry_amt < med].ret5 - 0.005),
           "amt_above_median": stats(tr2[tr2.entry_amt >= med].ret5 - 0.005)}
    print("MKT_STATE", name, json.dumps(mkt, ensure_ascii=False)); res.setdefault("market_state_hold5", {})[name] = mkt
    srt = tr.sort_values("ret5"); cols = ["code", "signal_date", "entry_date", "g", "gap", "ret5", "ret10"]
    res[f"worst10_{name}"] = srt.head(10)[cols].round(4).to_dict("records")
    res[f"best10_{name}"] = srt.tail(10)[cols].round(4).to_dict("records")
    print("WORST10", name, json.dumps(res[f"worst10_{name}"], ensure_ascii=False))
    print("BEST10", name, json.dumps(res[f"best10_{name}"], ensure_ascii=False))

alltr = pd.concat([tr.assign(group=name) for name, tr in TR.items()], ignore_index=True)
alltr[["group", "code", "signal_date", "entry_date", "g", "gap", "entry_amt", "ret5", "ret10", "ret20", "retnc5"]] \
    .round(6).to_csv(f"{OUT}/trades.csv.gz", index=False, compression="gzip")
json.dump(res, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1)
print("DONE trades", len(alltr), {k: len(v) for k, v in TR.items()})
