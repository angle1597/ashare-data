#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1997 R2公告窄口:剔除涨停买不进,报告实际可成交样本数(纸面,不下单)。

冻结口径(承第4/7/8/103项与1398):ctrl_change+earn_up两格,信号日T,
T+1开盘买(严格当日,不顺延捡回),持5日收盘卖(跌停/无收盘顺延<=60日,
T+1可执行);候选日PIT非ST、前收>=3。
本项唯一新口径:入场日开盘涨幅>=9.5%(主板涨停价附近)一律判涨停买不进
并剔除,不分一字/非一字、不顺延;1398曾顺延一字且计非一字涨停开可买,
本项与之对照。成本0.25/0.5/1%三档。0个新参数被选中(9.5%为既有封板判定阈)。
数据:helper942扩展面板(至2026-12-11,12-09..11 isST占位未核实)+
04-ann classified公告表(2021-2026,12月未分类未用未核实)。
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
O, C, H, L, isST, Cf = p.O, p.C, p.H, p.L, p.ISST, p.Cf
days, syms, T, N = p.days, p.syms, p.T, p.N
di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
Rday = np.zeros((T, N)); Rday[1:] = Cf[1:] / Cf[:-1] - 1; Rday[~np.isfinite(Rday)] = 0
print(f"ITEM1997 PANEL {days[0]}..{days[-1]} T={T} N={N}")

def exit_idx(en, i, h=5):
    ex = en + h
    for _ in range(60):
        if ex >= T: return None
        if np.isfinite(C[ex, i]) and Rday[ex, i] > -0.095: return ex
        ex += 1
    return None

cl = pd.concat([pd.read_parquet(f) for f in
                sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],
               ignore_index=True)
print("ANN_CLASSIFIED", cl.shape, cl.category.value_counts().to_dict(),
      "cols", list(cl.columns))

frames, funnels, excluded_frames = {}, {}, {}
for cat, tag in (("ctrl_change", "ctrl"), ("earn_up", "earn")):
    e = cl[cl.category == cat].copy()
    raw = len(e)
    e["code6"] = e.code.astype(str).str.zfill(6)
    e = e.sort_values("disclose_ts").drop_duplicates(["code6", "signal_date"], keep="first")
    f = dict(raw=raw, dedup_code_signal=len(e), not_in_calendar_or_universe=0,
             no_t1_or_no_open=0, prev_lt3_or_ST=0, limitup_unbuyable=0,
             limitup_oneword=0, limitup_non_oneword=0, fillable_pre_exit=0,
             exit_void=0, final=0)
    rows, exrows = [], []
    for _, r in e.iterrows():
        sd = str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci:
            f["not_in_calendar_or_universe"] += 1; continue
        t0, i = di[sd], ci[r.code6]; t = t0 + 1
        if t >= T or not np.isfinite(O[t, i]) or O[t, i] <= 0:
            f["no_t1_or_no_open"] += 1; continue
        prev, o = Cf[t - 1, i], O[t, i]
        if not np.isfinite(prev) or prev < 3 or isST[t, i]:
            f["prev_lt3_or_ST"] += 1; continue
        gap = o / prev - 1
        ex = exit_idx(t, i)
        rec = dict(category=cat, code=r.code6, signal_date=sd, entry_date=days[t],
                   entry_idx=t, exit_idx=ex if ex is not None else -1, stock_idx=i,
                   gap=float(gap), ret5=float(C[ex, i] / o - 1) if ex is not None else np.nan)
        if gap >= 0.095:
            f["limitup_unbuyable"] += 1
            if np.isfinite(H[t, i]) and H[t, i] == L[t, i]:
                f["limitup_oneword"] += 1
            else:
                f["limitup_non_oneword"] += 1
            exrows.append(rec); continue
        f["fillable_pre_exit"] += 1
        if ex is None:
            f["exit_void"] += 1; continue
        rows.append(rec)
    tr = pd.DataFrame(rows).sort_values("signal_date") \
        .drop_duplicates(["code", "entry_date"], keep="first").reset_index(drop=True)
    f["dup_code_entry_removed"] = len(rows) - len(tr)
    f["final"] = len(tr)
    tr["year"] = tr.entry_date.str[:4].astype(int)
    tr["week"] = pd.to_datetime(tr.entry_date).dt.strftime("%G-W%V")
    frames[tag], funnels[tag] = tr, f
    excluded_frames[tag] = pd.DataFrame(exrows)
    print(f"FUNNEL1997 {tag} {f} weeks={tr.week.nunique()} entry {tr.entry_date.min()}..{tr.entry_date.max()}")

alltr = pd.concat([frames["ctrl"], frames["earn"]], ignore_index=True) \
    .sort_values("signal_date").drop_duplicates(["code", "entry_date"], keep="first").reset_index(drop=True)
cross_dup = len(frames["ctrl"]) + len(frames["earn"]) - len(alltr)
print(f"FUNNEL1997 merged final_fillable={len(alltr)} weeks={alltr.week.nunique()} "
      f"cross_category_dup_removed={cross_dup} "
      f"limitup_excluded_total={funnels['ctrl']['limitup_unbuyable']+funnels['earn']['limitup_unbuyable']}")

def weekly_t(tr, cost):
    w = tr.assign(net=tr.ret5 - cost).groupby("week").net.mean()
    return len(w), float(w.mean()), float(w.mean() / (w.std(ddof=1) / math.sqrt(len(w))))

_by_cache = {}
def basket(tr, cost, seed):
    key = id(tr)
    if key not in _by_cache:
        by = {}
        for en, ex, r in zip(tr.entry_idx, tr.exit_idx, tr.ret5):
            by.setdefault(int(en), []).append((int(ex), float(r)))
        _by_cache[key] = by
    by = _by_cache[key]
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], []
    for en in sorted(by):
        if en <= free: continue
        ex, r = by[en][int(rng.integers(0, len(by[en])))]
        cap *= 1 + r - cost; eq.append(cap); free = ex; taken.append((en, r))
    seg = {nm: float(np.prod([1 + r - cost for en, r in taken if m(int(days[en][:4]))]))
           for nm, m in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024))}
    yr = {y: float(np.prod([1 + r - cost for en, r in taken if int(days[en][:4]) == y]))
          for y in range(2021, 2027)}
    return cap, mdd(np.array(eq)), len(taken), seg, yr

results = {}
for tag, tr in (("ctrl", frames["ctrl"]), ("earn", frames["earn"]), ("merged", alltr)):
    for cost in (0.0025, 0.005, 0.01):
        nw, wm, wt = weekly_t(tr, cost)
        runs = [basket(tr, cost, s) for s in range(30)]
        terms = np.array([r[0] for r in runs])
        results[(tag, cost)] = dict(n=len(tr), weeks=nw, net_mean=float((tr.ret5 - cost).mean()),
            win=float(((tr.ret5 - cost) > 0).mean()), weekly_t=wt,
            term_med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
            p90=float(np.percentile(terms, 90)),
            mdd_med=float(np.median([r[1] for r in runs])),
            ntr_med=float(np.median([r[2] for r in runs])),
            seg21=float(np.median([r[3]["21-23"] for r in runs])),
            seg24=float(np.median([r[3]["24-26"] for r in runs])),
            yr={y: float(np.median([r[4][y] for r in runs])) for y in range(2021, 2027)})
        r = results[(tag, cost)]
        print(f"RESULT1997 {tag} cost={cost:.3%} n={r['n']} weeks={nw} net_mean={r['net_mean']:.4f} "
              f"win={r['win']:.4f} weekly_t={wt:.2f} term_med={r['term_med']:.4f} p10={r['p10']:.4f} "
              f"p90={r['p90']:.4f} mdd_med={r['mdd_med']:.4f} ntr_med={r['ntr_med']:.0f} "
              f"seg21-23={r['seg21']:.4f} seg24-26={r['seg24']:.4f} "
              + " ".join(f"yr{y}={r['yr'][y]:.4f}" for y in range(2021, 2027)))

for tag, tr in (("ctrl", frames["ctrl"]), ("earn", frames["earn"]), ("merged", alltr)):
    for nm, m in (("21-23", tr.year <= 2023), ("24-26", tr.year >= 2024)):
        sub = tr[m]
        print(f"SEG1997 {tag} {nm} n={len(sub)} net05_mean={float((sub.ret5-0.005).mean()):.4f}")
    print(f"YEAR1997 {tag} " + " ".join(
        f"{y}:n={int((tr.year==y).sum())},net05={float((tr[tr.year==y].ret5-0.005).mean()):.4f}"
        for y in range(2021, 2027)))

# 被剔涨停样本的假设收益(不可成交,仅对照剔除影响)
for tag, ex in excluded_frames.items():
    ok = ex[np.isfinite(ex.ret5)] if len(ex) else ex
    print(f"EXCLUDED1997 {tag} n={len(ex)} hypothetical_ret5_mean="
          f"{float(ok.ret5.mean()) if len(ok) else float('nan'):.4f} (不可成交,仅对照)")

# 主板等权对照(毛,日再平衡,非同换手)
a, b = di["2021-01-04"], di["2026-12-11"]
dates = days[a:b + 1]
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
ew_rets = ew[1:] / ew[:-1] - 1
ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
print(f"EW1997 term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} "
      f"seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027)))

checks = []
def check(name, cond):
    checks.append((name, bool(cond))); print(f"{'PASS' if cond else 'FAIL'}: {name}")

for tag in ("ctrl", "earn"):
    f = funnels[tag]
    check(f"{tag}漏斗闭合 dedup=各剔除+final+dup",
          f["dedup_code_signal"] == f["not_in_calendar_or_universe"] + f["no_t1_or_no_open"]
          + f["prev_lt3_or_ST"] + f["limitup_unbuyable"] + f["exit_void"]
          + f["dup_code_entry_removed"] + f["final"])
    check(f"{tag}涨停剔除=一字+非一字",
          f["limitup_unbuyable"] == f["limitup_oneword"] + f["limitup_non_oneword"])
    check(f"{tag}可成交gap全<9.5%", bool((frames[tag].gap < 0.095).all()))
    check(f"{tag}入场=信号次一交易日",
          all(di[r.entry_date] == di[r.signal_date] + 1 for _, r in frames[tag].iterrows()))
    check(f"{tag}离场>入场且ret有限",
          bool((frames[tag].exit_idx > frames[tag].entry_idx).all()
               and np.isfinite(frames[tag].ret5).all()))
check("merged final=两格和-跨类去重",
      len(alltr) == len(frames["ctrl"]) + len(frames["earn"]) - cross_dup)
check("merged gap全<9.5%(无涨停买不进混入)", bool((alltr.gap < 0.095).all()))
check("三档成本终值中位单调递减(merged)",
      results[("merged", 0.0025)]["term_med"] > results[("merged", 0.005)]["term_med"]
      > results[("merged", 0.01)]["term_med"])
check("三档成本净均值单调递减(merged)",
      results[("merged", 0.0025)]["net_mean"] > results[("merged", 0.005)]["net_mean"]
      > results[("merged", 0.01)]["net_mean"])
check("实际可成交n>0且周数>0", len(alltr) > 0 and alltr.week.nunique() > 0)

here = os.path.dirname(os.path.abspath(__file__))
rp = os.path.join(here, "report.md")
report = open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
check("report开头P2固定表", report.startswith("| 样本数"))
check("report含可复跑命令", "python research/helper/1997_任务/run.py" in report)
check("report含实际可成交n", str(len(alltr)) in report)
check("report不称过线候选(未分半)", "过线候选" not in report.replace("不报过线候选", "").replace("无过线候选", ""))
passed = sum(1 for _, ok in checks if ok)
print(f"\nchecks {passed}/{len(checks)}")
m = results[("merged", 0.005)]
print(f"结论: R2剔涨停买不进{sum(funnels[t]['limitup_unbuyable'] for t in funnels)}笔后实际可成交"
      f"{len(alltr)}笔/{alltr.week.nunique()}周(ctrl{len(frames['ctrl'])}/earn{len(frames['earn'])}),"
      f"T+1开盘买持5三档终值中位{results[('merged',0.0025)]['term_med']:.4f}/"
      f"{m['term_med']:.4f}/{results[('merged',0.01)]['term_med']:.4f},周t@0.5%={m['weekly_t']:.2f},"
      f"R2维持证伪不报过线候选。")
if passed != len(checks):
    sys.exit(1)
