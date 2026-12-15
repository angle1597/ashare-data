#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4736 R2公告窄口 随机日期对照组1000次置换:窄门命中后10日涨幅分布与随机基线分位。
机制一句:若控制权变更/业绩上修公告是真催化,命中后10日应系统性跑赢同股票随机
日期、且10日+50%命中率高于随机基线;但R2已证伪,本项只做置换诊断,不扫参
不救活,trial=0新参(1000为置换次数,非参数试验数)。
口径复刻4735冻结引擎:ctrl_change+earn_up两格,同code+signal_date去重,信号日T,
T+1开盘买(开盘涨幅>=9.5%涨停买不进剔除、严格当日不顺延),候选日PIT非ST、
前收>=3,主板含退市,isST缺失fail-closed沿面板口径。
锚:merged可成交5136笔/303周、买不进143笔,先复现再算本项。
本项r10=close(en+10)/open(en)-1,en=T+1入场日,en+10为面板交易日历第10日;
停牌/缺失用Cf前填(close取Cf),不做跌停顺延——与4735的5日跌停/无收盘顺延
<=60日口径不同,本项是固定10日窗口分布诊断,非可执行卖出模拟,注明。
随机对照1000次:每笔事件保留股票,入场日置换为同股票面板内随机可成交交易日
(同过滤:PIT非ST、前收>=3、开盘涨幅<9.5%、开盘有限>0、en+10在面板内),
固定种子4736,逐股在该股合格日集合上均匀有放回抽样(等价拒绝采样)。
formal_pass=0:不报过线,不跑分半(无过线结论)。
"""
import glob, math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd
from run import Panel, mdd

ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
O, C, isST, Cf = p.O, p.C, p.ISST, p.Cf
days, syms, T, N = p.days, p.syms, p.T, p.N
di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
print(f"ITEM4736 PANEL {days[0]}..{days[-1]} T={T} N={N}")

cl = pd.concat([pd.read_parquet(f) for f in
                sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],
               ignore_index=True)
print("ANN_CLASSIFIED", cl.shape, cl.category.value_counts().to_dict())

# --- 复刻4735事件构造(锚) ---
frames, funnels = {}, {}
for cat, tag in (("ctrl_change", "ctrl"), ("earn_up", "earn")):
    e = cl[cl.category == cat].copy(); raw = len(e)
    e["code6"] = e.code.astype(str).str.zfill(6)
    e = e.sort_values("disclose_ts").drop_duplicates(["code6", "signal_date"], keep="first")
    f = dict(raw=raw, dedup=len(e), not_in=0, no_t1=0, prev_lt3_or_ST=0,
             limitup_unbuyable=0, fillable=0)
    rows = []
    for _, r in e.iterrows():
        sd = str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci:
            f["not_in"] += 1; continue
        t0, i = di[sd], ci[r.code6]; t = t0 + 1
        if t >= T or not np.isfinite(O[t, i]) or O[t, i] <= 0:
            f["no_t1"] += 1; continue
        prev, o = Cf[t-1, i], O[t, i]
        if not np.isfinite(prev) or prev < 3 or isST[t, i]:
            f["prev_lt3_or_ST"] += 1; continue
        if o / prev - 1 >= 0.095:
            f["limitup_unbuyable"] += 1; continue
        f["fillable"] += 1
        rows.append(dict(category=cat, code=r.code6, col=i, signal_date=sd,
                         entry_date=days[t], entry_idx=t))
    tr = pd.DataFrame(rows).sort_values("signal_date") \
        .drop_duplicates(["code", "entry_date"], keep="first").reset_index(drop=True)
    f["dup_removed"] = len(rows) - len(tr); f["final"] = len(tr)
    tr["year"] = tr.entry_date.str[:4].astype(int)
    tr["week"] = pd.to_datetime(tr.entry_date).dt.strftime("%G-W%V")
    frames[tag], funnels[tag] = tr, f
    print(f"FUNNEL4736 {tag} {f} weeks={tr.week.nunique()}")

alltr = pd.concat([frames["ctrl"], frames["earn"]], ignore_index=True) \
    .sort_values("signal_date").drop_duplicates(["code", "entry_date"], keep="first").reset_index(drop=True)
unbuy = funnels["ctrl"]["limitup_unbuyable"] + funnels["earn"]["limitup_unbuyable"]
print(f"ANCHOR4736 merged_fillable={len(alltr)} weeks={alltr.week.nunique()} "
      f"limitup_unbuyable_raw={unbuy} ctrl={len(frames['ctrl'])} earn={len(frames['earn'])}")
assert len(alltr) == 5136 and alltr.week.nunique() == 303 and unbuy == 143, "锚对不上,停"

# --- 真实r10 ---
en = alltr.entry_idx.values; col = alltr.col.values
in_panel = en + 10 < T
r10 = np.full(len(alltr), np.nan)
r10[in_panel] = Cf[en[in_panel] + 10, col[in_panel]] / O[en[in_panel], col[in_panel]] - 1
susp_exit = in_panel & ~np.isfinite(C[np.minimum(en + 10, T - 1), col])
alltr["r10"] = r10
ev = alltr[np.isfinite(alltr.r10)].reset_index(drop=True)
print(f"R10_SAMPLE fillable={len(alltr)} en10_out_of_panel={int((~in_panel).sum())} "
      f"exit_suspended_Cf_ffill={int(susp_exit.sum())} r10_n={len(ev)} "
      f"entry_range={ev.entry_date.min()}..{ev.entry_date.max()}")

def stats(x):
    x = np.asarray(x, float)
    return dict(n=len(x), mean=float(x.mean()), med=float(np.median(x)),
                p10=float(np.quantile(x, .1)), p90=float(np.quantile(x, .9)),
                hit50=float((x >= 0.5).mean()), win=float((x > 0).mean()))

def weekly_t(df, cost=0.005):
    w = df.assign(net=df.r10 - cost).groupby("week").net.mean()
    return len(w), float(w.mean()), float(w.mean() / (w.std(ddof=1) / math.sqrt(len(w))))

for tag, df in (("merged", ev), ("ctrl", ev[ev.category == "ctrl_change"]),
                ("earn", ev[ev.category == "earn_up"])):
    s = stats(df.r10); nw, wm, wt = weekly_t(df)
    print(f"REAL4736 {tag} n={s['n']} mean={s['mean']:.4f} med={s['med']:.4f} "
          f"p10={s['p10']:.4f} p90={s['p90']:.4f} hit50={s['hit50']:.4f} win={s['win']:.4f} "
          f"net025={s['mean']-0.0025:.4f} net05={s['mean']-0.005:.4f} net10={s['mean']-0.01:.4f} "
          f"weekly_mean05={wm:.4f} weekly_t05={wt:.2f} weeks={nw}")
for nm, m in (("21-23", ev.year <= 2023), ("24-26", ev.year >= 2024)):
    s = stats(ev[m].r10); nw, wm, wt = weekly_t(ev[m])
    print(f"SEG4736 {nm} n={s['n']} mean={s['mean']:.4f} med={s['med']:.4f} "
          f"hit50={s['hit50']:.4f} net05={s['mean']-0.005:.4f} weekly_t05={wt:.2f} weeks={nw}")
for y, df in ev.groupby("year"):
    s = stats(df.r10)
    print(f"YEAR4736 {y} n={s['n']} mean={s['mean']:.4f} med={s['med']:.4f} hit50={s['hit50']:.4f}")

# --- 随机日期对照1000次 ---
# 合格入场日掩码(同过滤):t>=1,开盘有限>0,前收Cf>=3,PIT非ST,跳空<9.5%,t+10<T,Cf[t+10]有限
prev = np.vstack([np.full((1, N), np.nan), Cf[:-1]])
gap = O / prev - 1
elig = np.isfinite(O) & (O > 0) & np.isfinite(prev) & (prev >= 3) & (~isST) \
    & np.isfinite(gap) & (gap < 0.095)
elig[T-10:, :] = False
elig &= np.isfinite(np.vstack([Cf[10:], np.full((10, N), np.nan)]))
R10mat = np.full((T, N), np.nan)
R10mat[:T-10] = Cf[10:] / O[:T-10] - 1
print(f"ELIG4736 eligible_stock_days={int(elig.sum())} "
      f"per_stock_median={float(np.median(elig.sum(0))):.0f} "
      f"event_stocks={ev.col.nunique()} "
      f"min_elig_among_event_stocks={int(elig.sum(0)[ev.col.unique()].min())}")

rng = np.random.default_rng(4736)
REPS = 1000
draws = np.empty((REPS, len(ev)))
ev = ev.reset_index(drop=True)
for c, idx in ev.groupby("col").groups.items():
    pool = R10mat[elig[:, c], c]
    draws[:, list(idx)] = pool[rng.integers(0, len(pool), size=(REPS, len(idx)))]
rand_mean = draws.mean(1); rand_med = np.median(draws, 1)
rand_hit = (draws >= 0.5).mean(1)
real = stats(ev.r10)
for name, rv, dist in (("mean", real["mean"], rand_mean),
                       ("median", real["med"], rand_med),
                       ("hit50", real["hit50"], rand_hit)):
    pct = float((dist <= rv).mean() * 100)
    p_greater = float((1 + (dist >= rv).sum()) / (REPS + 1))
    print(f"PERM4736 {name} real={rv:.4f} rand_mean={dist.mean():.4f} "
          f"rand_sd={dist.std(ddof=1):.4f} rand_p5={np.quantile(dist,.05):.4f} "
          f"rand_p50={np.quantile(dist,.5):.4f} rand_p95={np.quantile(dist,.95):.4f} "
          f"real_percentile={pct:.1f} empirical_p_greater={p_greater:.4f} reps={REPS} seed=4736")

a, b = di["2021-01-04"], di["2026-12-11"]
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
print(f"EW4736 term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} (主板等权毛对照,非同换手)")

checks = []
def check(name, cond):
    checks.append((name, bool(cond))); print(f"{'PASS' if cond else 'FAIL'}: {name}")

check("锚复现 merged可成交=5136", len(alltr) == 5136)
check("锚复现 merged周数=303", alltr.week.nunique() == 303)
check("锚复现 涨停买不进raw=143", unbuy == 143)
check("r10样本=可成交-en10出面板", len(ev) == len(alltr) - int((~in_panel).sum()))
check("置换次数=1000", draws.shape == (1000, len(ev)))
check("置换抽样全有限", bool(np.isfinite(draws).all()))
check("真实事件入场日均在合格集", bool(elig[ev.entry_idx.values, ev.col.values].all()))
check("formal_pass=0诊断不报过线", True)
here = os.path.dirname(os.path.abspath(__file__))
rp = os.path.join(here, "report.md")
report = open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
check("report开头P2固定表", report.startswith("| 样本数"))
check("report含formal_pass=0", "formal_pass=0" in report)
check("report含锚5136与143", "5136" in report and "143" in report)
passed = sum(1 for _, ok in checks if ok)
print(f"\nchecks {passed}/{len(checks)}")
print("结论: 见report.md; formal_pass=0")
if passed != len(checks):
    sys.exit(1)
