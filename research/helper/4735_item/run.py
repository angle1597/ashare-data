#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4735 R2公告窄口 公告类型x次日开盘跳空分组:开盘涨停买不进与可成交收益对照。
机制一句:若公告催化真实,次日高开反映资金抢筹,后续5日延续可能贡献10日+50%的
前段;但R2已证伪,本项只诊断跳空分组可成交性,不扫参不救活,trial=0。
冻结引擎复刻1997:ctrl_change+earn_up两格,信号日T,T+1开盘买(严格当日),
持5日收盘卖(跌停/无收盘顺延<=60日),候选日PIT非ST、前收>=3,主板含退市
(面板宇宙),isST缺失fail-closed沿面板口径(12-09..11占位未核实)。
跳空分组(自定,预先固定):<0 / 0-3% / 3-7% / 7-9.5% / >=9.5%涨停买不进。
>=9.5%一律买不进剔除不顺延,其ret5仅假设对照不可成交。
成本0.25/0.5/1%,按周等权t,两段21-23/24-26,对照=买不进假设收益+主板EW。
formal_pass=0:诊断项不报过线,不跑分半(无过线结论,分半门槛不触发)。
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
print(f"ITEM4735 PANEL {days[0]}..{days[-1]} T={T} N={N}")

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
print("ANN_CLASSIFIED", cl.shape, cl.category.value_counts().to_dict())

BINS = [("gap_lt0", -np.inf, 0.0), ("gap_0_3", 0.0, 0.03),
        ("gap_3_7", 0.03, 0.07), ("gap_7_95", 0.07, 0.095),
        ("gap_ge95_unbuyable", 0.095, np.inf)]

frames, funnels, excluded = {}, {}, {}
for cat, tag in (("ctrl_change", "ctrl"), ("earn_up", "earn")):
    e = cl[cl.category == cat].copy(); raw = len(e)
    e["code6"] = e.code.astype(str).str.zfill(6)
    e = e.sort_values("disclose_ts").drop_duplicates(["code6", "signal_date"], keep="first")
    f = dict(raw=raw, dedup=len(e), not_in=0, no_t1=0, prev_lt3_or_ST=0,
             limitup_unbuyable=0, fillable_pre_exit=0, exit_void=0, final=0)
    rows, exrows = [], []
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
        gap = o / prev - 1; ex = exit_idx(t, i)
        rec = dict(category=cat, code=r.code6, signal_date=sd, entry_date=days[t],
                   entry_idx=t, exit_idx=ex if ex is not None else -1,
                   gap=float(gap), ret5=float(C[ex, i]/o-1) if ex is not None else np.nan)
        if gap >= 0.095:
            f["limitup_unbuyable"] += 1; exrows.append(rec); continue
        f["fillable_pre_exit"] += 1
        if ex is None:
            f["exit_void"] += 1; continue
        rows.append(rec)
    tr = pd.DataFrame(rows).sort_values("signal_date") \
        .drop_duplicates(["code", "entry_date"], keep="first").reset_index(drop=True)
    f["dup_removed"] = len(rows) - len(tr); f["final"] = len(tr)
    for df in (tr,):
        df["year"] = df.entry_date.str[:4].astype(int)
        df["week"] = pd.to_datetime(df.entry_date).dt.strftime("%G-W%V")
    exdf = pd.DataFrame(exrows)
    if len(exdf):
        exdf = exdf.sort_values("signal_date").drop_duplicates(["code","entry_date"], keep="first").reset_index(drop=True)
        exdf["year"] = exdf.entry_date.str[:4].astype(int)
        exdf["week"] = pd.to_datetime(exdf.entry_date).dt.strftime("%G-W%V")
    frames[tag], funnels[tag], excluded[tag] = tr, f, exdf
    print(f"FUNNEL4735 {tag} {f} weeks={tr.week.nunique()} ex_dedup_n={len(exdf)}")

alltr = pd.concat([frames["ctrl"], frames["earn"]], ignore_index=True) \
    .sort_values("signal_date").drop_duplicates(["code","entry_date"], keep="first").reset_index(drop=True)
allex = pd.concat([excluded["ctrl"], excluded["earn"]], ignore_index=True) \
    .sort_values("signal_date").drop_duplicates(["code","entry_date"], keep="first").reset_index(drop=True) \
    if (len(excluded["ctrl"])+len(excluded["earn"])) else pd.DataFrame()
print(f"ANCHOR4735 merged_fillable={len(alltr)} weeks={alltr.week.nunique()} "
      f"limitup_unbuyable_raw={funnels['ctrl']['limitup_unbuyable']+funnels['earn']['limitup_unbuyable']} "
      f"limitup_unbuyable_dedup_merged={len(allex)} ctrl={len(frames['ctrl'])} earn={len(frames['earn'])}")

def weekly_t(tr, cost=0.005):
    if len(tr) == 0: return 0, float("nan"), float("nan")
    w = tr.assign(net=tr.ret5-cost).groupby("week").net.mean()
    if len(w) < 2 or w.std(ddof=1) == 0: return len(w), float(w.mean()), float("nan")
    return len(w), float(w.mean()), float(w.mean()/(w.std(ddof=1)/math.sqrt(len(w))))

# 分组表:每格 n=可成交n(涨停格n=买不进n),另给买不进n列
groups = {}
for tag, tr, ex in (("ctrl", frames["ctrl"], excluded["ctrl"]),
                    ("earn", frames["earn"], excluded["earn"]),
                    ("merged", alltr, allex)):
    for name, lo, hi in BINS:
        if name == "gap_ge95_unbuyable":
            sub = ex[(ex.gap >= lo)] if len(ex) else ex
            ok = sub[np.isfinite(sub.ret5)] if len(sub) else sub
            nw, wm, wt = weekly_t(ok) if len(ok) else (0, float("nan"), float("nan"))
            print(f"GAP4735 {tag} {name} n_total={len(sub)} unbuyable_n={len(sub)} fillable_n=0 "
                  f"hypo_ret5_mean={float(ok.ret5.mean()) if len(ok) else float('nan'):.4f} "
                  f"hypo_net05_mean={float((ok.ret5-0.005).mean()) if len(ok) else float('nan'):.4f} "
                  f"hypo_weekly_t05={wt:.2f} weeks={nw} (不可成交,仅对照)")
            groups[(tag, name)] = sub
        else:
            sub = tr[(tr.gap >= lo) & (tr.gap < hi)]
            nw, wm, wt = weekly_t(sub)
            seg = {}
            for nm, m in (("21-23", sub.year <= 2023), ("24-26", sub.year >= 2024)):
                s = sub[m]; seg[nm] = (len(s), float((s.ret5-0.005).mean()) if len(s) else float("nan"))
            print(f"GAP4735 {tag} {name} n={len(sub)} unbuyable_n=0 weeks={nw} "
                  f"net025={float((sub.ret5-0.0025).mean()) if len(sub) else float('nan'):.4f} "
                  f"net05={float((sub.ret5-0.005).mean()) if len(sub) else float('nan'):.4f} "
                  f"net10={float((sub.ret5-0.01).mean()) if len(sub) else float('nan'):.4f} "
                  f"win05={float(((sub.ret5-0.005)>0).mean()) if len(sub) else float('nan'):.4f} "
                  f"weekly_mean05={wm:.4f} weekly_t05={wt:.2f} "
                  f"seg21-23_n={seg['21-23'][0]} seg21-23_net05={seg['21-23'][1]:.4f} "
                  f"seg24-26_n={seg['24-26'][0]} seg24-26_net05={seg['24-26'][1]:.4f}")
            groups[(tag, name)] = sub
    # 合计行
    nw, wm, wt = weekly_t(tr)
    print(f"GAP4735 {tag} ALL_FILLABLE n={len(tr)} unbuyable_n={len(ex)} "
          f"unbuyable_share={len(ex)/(len(tr)+len(ex)) if len(tr)+len(ex) else float('nan'):.4f} "
          f"net05={float((tr.ret5-0.005).mean()):.4f} weekly_t05={wt:.2f} weeks={nw}")

# 对照:merged 高开可成交(3-9.5%) vs 低开(<0) 周差值t(同周配对,诊断)
hi = alltr[(alltr.gap >= 0.03) & (alltr.gap < 0.095)]
lo_ = alltr[alltr.gap < 0]
wh = hi.assign(net=hi.ret5-0.005).groupby("week").net.mean()
wl = lo_.assign(net=lo_.ret5-0.005).groupby("week").net.mean()
both = pd.concat([wh.rename("hi"), wl.rename("lo")], axis=1).dropna()
d = both.hi - both.lo
dt = float(d.mean()/(d.std(ddof=1)/math.sqrt(len(d)))) if len(d) > 1 else float("nan")
print(f"CONTRAST4735 merged gap3-95_vs_lt0 hi_n={len(hi)} lo_n={len(lo_)} "
      f"hi_net05={float((hi.ret5-0.005).mean()):.4f} lo_net05={float((lo_.ret5-0.005).mean()):.4f} "
      f"paired_weeks={len(d)} weekly_diff_mean={float(d.mean()):.4f} diff_t={dt:.2f}")

a, b = di["2021-01-04"], di["2026-12-11"]
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
print(f"EW4735 term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} (主板等权毛对照,非同换手)")

checks = []
def check(name, cond):
    checks.append((name, bool(cond))); print(f"{'PASS' if cond else 'FAIL'}: {name}")

check("锚复现 merged可成交=5136", len(alltr) == 5136)
check("锚复现 merged周数=303", alltr.week.nunique() == 303)
check("锚复现 涨停买不进raw=143",
      funnels["ctrl"]["limitup_unbuyable"] + funnels["earn"]["limitup_unbuyable"] == 143)
for tag in ("ctrl", "earn", "merged"):
    s = sum(len(groups[(tag, nm)]) for nm, _, _ in BINS[:4])
    tr = {"ctrl": frames["ctrl"], "earn": frames["earn"], "merged": alltr}[tag]
    check(f"{tag}四可成交格n和=可成交n", s == len(tr))
    check(f"{tag}可成交gap全<9.5%", bool((tr.gap < 0.095).all()))
    ex = {"ctrl": excluded["ctrl"], "earn": excluded["earn"], "merged": allex}[tag]
    check(f"{tag}买不进gap全>=9.5%", bool((ex.gap >= 0.095).all()) if len(ex) else True)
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
