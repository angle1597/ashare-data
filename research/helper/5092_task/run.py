#!/usr/bin/env python3
"""5092: 2026段5-6月回撤逐周构成审计(续5087),只审计,不立新规则/不扫阈值。
口径完全沿5087: 台账5062 seed0已平仓913笔; 周等权指数=按entry_date ISO周分组,
周收益=该周入场笔(gross_r-cost)等权均值,净值按有入场周连乘(非8槽真实组合)。
焦点: 5087中log贡献77.7%的两月 = 周一月2026-05(W20-W22)+2026-06(W23-W27),
共8个入场周; 脚本断言其入场笔集合=入场月2026-05/06的笔集合(边界无错位)。
同期等权沿5066: 9y缓存主板/含退市/PIT isST[t-1]/|R|<=0.25坏值剔除/每日等权再平衡,
粗调收盘前向填充。两种对齐: (a)日历月/日历周等权收益; (b)逐笔匹配持有期等权
(entry_date收盘后至exit_date收盘的日等权连乘,与台账gross_r的持有窗对齐)。
同期随机: 每笔在其entry日合格池(主板/非ST[t-1]/价>=3/入出场价有限)中独立抽1只,
持至该笔exit_date,毛收益=Cf[exit]/Cf[entry]-1,扣0.5%成本; seed=5092,2000次,
只作对照分布。formal_pass=0(审计预期)。
"""
import csv, math, os, statistics as st
from collections import defaultdict
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.environ.get("LEDGER_62", os.path.normpath(os.path.join(
    HERE, "..", "..", "helper-20261216-1317", "5062_task", "ledger_62_seed0.csv")))
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
assert max(abs(float(r["net_r_05"]) - (float(r["gross_r"]) - 0.005)) for r in closed) < 1e-9
print(f"ledger={LEDGER}")
print(f"ledger rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")
for r in closed:
    r["_gross"] = float(r["gross_r"]); r["_net"] = float(r["net_r_05"])
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])
    r["_month"] = r["entry_date"][:7]

def wk_mon(w): return date.fromisocalendar(w[0], w[1], 1)
def wk_sun(w): return date.fromisocalendar(w[0], w[1], 7)
def weekly(cost=0.005):
    wk = defaultdict(list)
    for r in closed: wk[r["_wk"]].append(r["_gross"] - cost)
    out, nav = [], 1.0
    for w in sorted(wk):
        wr = st.mean(wk[w]); nav *= 1 + wr
        out.append(dict(wk=w, ret=wr, nav=nav, n=len(wk[w])))
    return out
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")
def stats(rs, label):
    net = [r["_net"] for r in rs]; hits = [x for x in net if x > 0]; losses = [x for x in net if x < 0]
    wk = defaultdict(list)
    for r in rs: wk[r["_wk"]].append(r["_net"])
    wm = [st.mean(v) for v in wk.values()]
    pf = sum(hits)/abs(sum(losses)) if losses else float("nan")
    g = st.mean([r["_gross"] for r in rs])
    print(f"{label}: n={len(rs)} weeks={len(wk)} net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"gross_mean={g:+.6f} cost0.25%={g-0.0025:+.6f} cost0.5%={g-0.005:+.6f} cost1%={g-0.01:+.6f} "
          f"winrate={len(hits)/len(rs):.4f} hit={len(hits)} loss={len(losses)} "
          f"avg_hit={st.mean(hits) if hits else float('nan'):+.6f} avg_loss={st.mean(losses) if losses else float('nan'):+.6f} PF={pf:.4f} "
          f"ge10={sum(x>=0.10 for x in net)} le-10={sum(x<=-0.10 for x in net)} "
          f"week_t={tstat(wm):+.4f} neg_weeks={sum(x<0 for x in wm)}/{len(wm)} net_sum={sum(net):+.4f}")
    return wm

S = weekly()
sidx = {s["wk"]: i for i, s in enumerate(S)}
peak_wk, trough_wk = (2026, 6), (2026, 47)
seg_log = math.log(S[sidx[trough_wk]]["nav"]/S[sidx[peak_wk]]["nav"])
focus_wks = [s for s in S if wk_mon(s["wk"]).isoformat()[:7] in ("2026-05", "2026-06")
             and peak_wk < s["wk"] <= trough_wk]
focus = [r for r in closed if r["_wk"] in {s["wk"] for s in focus_wks}]
by_month = [r for r in closed if r["_month"] in ("2026-05", "2026-06")]
assert {r["seq"] for r in focus} == {r["seq"] for r in by_month}, "week-month != entry-month set"
may = [r for r in focus if r["_month"] == "2026-05"]; jun = [r for r in focus if r["_month"] == "2026-06"]
print(f"\n== focus 2026-05/06: weeks={[s['wk'] for s in focus_wks]} n={len(focus)} "
      f"entry {min(r['entry_date'] for r in focus)}..{max(r['entry_date'] for r in focus)} "
      f"exit {min(r['exit_date'] for r in focus)}..{max(r['exit_date'] for r in focus)} "
      f"uniq_codes={len({r['code'] for r in focus})} week_month_set_eq_entry_month_set=1")
print(f"seg_log(2026W06->W47)={seg_log:+.6f}")
for lab, rs in (("MAY", may), ("JUN", jun), ("MAYJUN", focus)):
    stats(rs, lab)
# 两月周连乘与成本三档(固定同8周)
for cost in (0.0025, 0.005, 0.01, 0.0):
    sc = weekly(cost); d = {s["wk"]: s for s in sc}
    f_may = math.prod(1+d[s["wk"]]["ret"] for s in focus_wks if wk_mon(s["wk"]).month == 5)
    f_jun = math.prod(1+d[s["wk"]]["ret"] for s in focus_wks if wk_mon(s["wk"]).month == 6)
    print(f"cost={cost:.4f}: may_factor={f_may:.6f} may_cum={f_may-1:+.6f} jun_factor={f_jun:.6f} "
          f"jun_cum={f_jun-1:+.6f} mayjun_factor={f_may*f_jun:.6f} mayjun_cum={f_may*f_jun-1:+.6f} "
          f"log_share_of_seg={math.log(f_may*f_jun)/seg_log if cost==0.005 else float('nan'):.4f} "
          f"nav_before_W20={sc[sidx[(2026,18)]]['nav']:.6f} nav_after_W27={d[(2026,27)]['nav']:.6f}")
# 注: W19无入场周, W18为5月前最后一入场周
print(f"nav_peak_W06={S[sidx[peak_wk]]['nav']:.6f} nav_W18={S[sidx[(2026,18)]]['nav']:.6f} "
      f"dd_W18_vs_peak={S[sidx[(2026,18)]]['nav']/S[sidx[peak_wk]]['nav']-1:+.6f} "
      f"nav_W27={S[sidx[(2026,27)]]['nav']:.6f} dd_W27_vs_peak={S[sidx[(2026,27)]]['nav']/S[sidx[peak_wk]]['nav']-1:+.6f} "
      f"nav_trough_W47={S[sidx[trough_wk]]['nav']:.6f} depth_seg={S[sidx[trough_wk]]['nav']/S[sidx[peak_wk]]['nav']-1:+.6f}")
mj_log = sum(math.log(1+s["ret"]) for s in focus_wks)
print(f"mayjun_log={mj_log:+.6f} log_share_of_seg={mj_log/seg_log:.4f}")

# ---- 等权(5066口径) ----
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
T, N = C.shape; didx = {x: i for i, x in enumerate(days)}
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1
R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
prev_fin = np.zeros_like(C, bool); prev_fin[1:] = np.isfinite(Cf[:-1])
valid = np.isfinite(C) & prev_fin & ~bad
ISST_prev = np.zeros_like(ISST); ISST_prev[1:] = ISST[:-1]
sel = main[None, :] & valid & ~ISST_prev
ew_daily = np.array([Rc[t, sel[t]].mean() if sel[t].any() else 0.0 for t in range(T)])
print(f"\nEW cache shape=({T},{N}) days {days[0]}..{days[-1]} mainboard={int(main.sum())}")
def ew_between(d0_excl, d1_incl):
    i0, i1 = didx[d0_excl], didx[d1_incl]
    return float(np.prod(1+ew_daily[i0+1:i1+1])-1), i1-i0
# 日历月等权: 月内交易日收益连乘(起点为上月末收盘)
for ym in ("2026-04", "2026-05", "2026-06", "2026-07"):
    idx = [i for i, x in enumerate(days) if x.startswith(ym)]
    print(f"EW calendar {ym}: days={len(idx)} {days[idx[0]]}..{days[idx[-1]]} "
          f"ret={float(np.prod(1+ew_daily[idx])-1):+.6f} elig_mean={sel[idx].sum(1).mean():.1f}")
idx = [i for i, x in enumerate(days) if "2026-05-01" <= x <= "2026-06-30"]
print(f"EW calendar 2026-05-01..06-30: days={len(idx)} ret={float(np.prod(1+ew_daily[idx])-1):+.6f}")

# ---- 逐周表 + 逐笔匹配等权 ----
print("\n== weekly decomposition W20-W27 (0.5% cost) ==")
cum = 1.0
for s in focus_wks:
    rs = sorted([r for r in focus if r["_wk"] == s["wk"]], key=lambda r: r["_net"])
    cum *= 1+s["ret"]
    ew_cal_days = [i for i, x in enumerate(days)
                   if wk_mon(s["wk"]).isoformat() <= x <= wk_sun(s["wk"]).isoformat()]
    ew_cal = float(np.prod(1+ew_daily[ew_cal_days])-1) if ew_cal_days else float("nan")
    for r in rs:
        r["_ew_match"], r["_ew_days"] = ew_between(r["entry_date"], r["exit_date"])
    ew_match_mean = st.mean([r["_ew_match"] for r in rs])
    print(f"{s['wk']} {wk_mon(s['wk'])}..{wk_sun(s['wk'])}: n={s['n']} entry "
          f"{min(r['entry_date'] for r in rs)}..{max(r['entry_date'] for r in rs)} "
          f"week_ret={s['ret']:+.6f} med={st.median([r['_net'] for r in rs]):+.6f} "
          f"win={sum(r['_net']>0 for r in rs)}/{len(rs)} log={math.log(1+s['ret']):+.6f} "
          f"log_share_seg={math.log(1+s['ret'])/seg_log:.4f} log_share_mayjun={math.log(1+s['ret'])/mj_log:.4f} "
          f"cum_factor_from_W20={cum:.6f} nav={s['nav']:.6f} dd_vs_peak={s['nav']/S[sidx[peak_wk]]['nav']-1:+.6f} "
          f"worst={rs[0]['code']} {rs[0]['_net']:+.6f} best={rs[-1]['code']} {rs[-1]['_net']:+.6f} "
          f"EW_cal_week={ew_cal:+.6f} EW_match_mean={ew_match_mean:+.6f} diff_vs_EWmatch={s['ret']-ew_match_mean:+.6f}")
print("\n== all 21 trades sorted by entry_date,code ==")
for r in sorted(focus, key=lambda r: (r["entry_date"], r["code"])):
    print(f"{r['entry_date']} {r['code']} wk={r['_wk']} exit={r['exit_date']} hold={r['hold_days']} "
          f"defer={r['defer_days']} gross={r['_gross']:+.6f} net05={r['_net']:+.6f} "
          f"EW_match={r['_ew_match']:+.6f} excess_net_vs_EW={r['_net']-r['_ew_match']:+.6f} "
          f"cap_ent={r['cap_ent']} burst={r['burst_signal_day']} cand_prev={r['cand_prev_day']}")
print("\n== trades sorted by net05 ascending ==")
tot_loss = sum(r["_net"] for r in focus if r["_net"] < 0)
for i, r in enumerate(sorted(focus, key=lambda r: r["_net"]), 1):
    print(f"rank{i} {r['entry_date']} {r['code']} wk={r['_wk']} net05={r['_net']:+.6f} "
          f"share_of_gross_loss={r['_net']/tot_loss if r['_net']<0 else 0:.4f} EW_match={r['_ew_match']:+.6f}")
ns = sorted(r["_net"] for r in focus)
for k in (1, 2, 3, 5, 10):
    print(f"worst{k} sum={sum(ns[:k]):+.4f} share_of_gross_loss={sum(ns[:k])/tot_loss:.4f} "
          f"mean_excl_worst{k}={st.mean(ns[k:]):+.6f} n_excl={len(ns)-k}")
# 单笔周与最差周的描述性剔除(非规则)
for lab, drop in (("drop_W22_only", {(2026,22)}), ("drop_W23_only", {(2026,23)}),
                  ("drop_W22_W23", {(2026,22),(2026,23)})):
    f = math.prod(1+s["ret"] for s in focus_wks if s["wk"] not in drop)
    print(f"sensitivity {lab}: mayjun_factor_excl={f:.6f} cum={f-1:+.6f} weeks_left={8-len(drop)}")
single = [s for s in focus_wks if s["n"] == 1]
print(f"single_trade_weeks={[s['wk'] for s in single]} their_log_share_mayjun="
      f"{sum(math.log(1+s['ret']) for s in single)/mj_log:.4f} log_share_seg="
      f"{sum(math.log(1+s['ret']) for s in single)/seg_log:.4f}")
neg_wks = [s for s in focus_wks if s["ret"] < 0]
print(f"neg_weeks={len(neg_wks)}/8 pos_weeks={8-len(neg_wks)}/8 "
      f"week_ret_mean={st.mean([s['ret'] for s in focus_wks]):+.6f} week_t={tstat([s['ret'] for s in focus_wks]):+.4f}")

# ---- 对照: 匹配等权差值t + 同期随机 ----
diffs = [r["_net"]-r["_ew_match"] for r in focus]
ewm = [r["_ew_match"] for r in focus]
wk_diff = []
for s in focus_wks:
    rs = [r for r in focus if r["_wk"] == s["wk"]]
    wk_diff.append(s["ret"]-st.mean([r["_ew_match"] for r in rs]))
print(f"\n== control EW matched holding window ==")
print(f"EW_match mean={st.mean(ewm):+.6f} med={st.median(ewm):+.6f} "
      f"62net_mean={st.mean([r['_net'] for r in focus]):+.6f} diff_mean={st.mean(diffs):+.6f} "
      f"diff_med={st.median(diffs):+.6f} paired_t_trade={tstat(diffs):+.4f} n={len(diffs)} "
      f"excess_pos={sum(x>0 for x in diffs)}/{len(diffs)}")
print(f"weekly diff vs EWmatch mean={st.mean(wk_diff):+.6f} t={tstat(wk_diff):+.4f} n_weeks=8 "
      f"diffs={[round(x,6) for x in wk_diff]}")
for lab, rs in (("MAY", may), ("JUN", jun)):
    dd = [r["_net"]-r["_ew_match"] for r in rs]
    print(f"{lab} EW_match_mean={st.mean([r['_ew_match'] for r in rs]):+.6f} diff_mean={st.mean(dd):+.6f} "
          f"paired_t={tstat(dd):+.4f} n={len(rs)}")
rng = np.random.default_rng(5092); REPS = 2000
pools = []
for r in focus:
    i0, i1 = didx[r["entry_date"]], didx[r["exit_date"]]
    pool = np.where(main & ~ISST_prev[i0] & np.isfinite(C[i0]) & np.isfinite(Cf[i0])
                    & np.isfinite(Cf[i1]) & (Cf[i0] >= 3))[0]
    pools.append((pool, Cf[i1, pool]/Cf[i0, pool]-1-0.005))
    print(f"random pool {r['entry_date']} {r['code']}: pool_n={len(pool)}")
obs_mean = st.mean([r["_net"] for r in focus])
obs_factor = math.prod(1+s["ret"] for s in focus_wks)
wk_of = [r["_wk"] for r in focus]
rand_means, rand_factors = [], []
for _ in range(REPS):
    draws = [float(rets[rng.integers(len(rets))]) for _, rets in pools]
    rand_means.append(st.mean(draws))
    bywk = defaultdict(list)
    for w, x in zip(wk_of, draws): bywk[w].append(x)
    rand_factors.append(math.prod(1+st.mean(bywk[s["wk"]]) for s in focus_wks))
for lab, arr, obs in (("rand_mean_net05", rand_means, obs_mean),
                      ("rand_week_index_factor", rand_factors, obs_factor)):
    a = np.array(arr)
    print(f"{lab}: reps={REPS} mean={a.mean():+.6f} med={np.median(a):+.6f} "
          f"p10={np.quantile(a,0.10):+.6f} p90={np.quantile(a,0.90):+.6f} "
          f"obs={obs:+.6f} share_rand_le_obs={float((a<=obs).mean()):.4f} "
          f"diff_obs_minus_randmean={obs-a.mean():+.6f}")

# ---- P2上下文: 全期/两段/逐年(沿5087口径) ----
print("\n== context full ledger ==")
stats(closed, "ALL")
stats([r for r in closed if r["entry_date"][:4] in ("2021","2022","2023")], "SEG2021-23")
stats([r for r in closed if r["entry_date"][:4] in ("2024","2025","2026")], "SEG2024-26")
for y in sorted({r["entry_date"][:4] for r in closed}):
    stats([r for r in closed if r["entry_date"].startswith(y)], f"Y{y}")
allret = [s["ret"] for s in S]
print(f"ALL week_t={tstat(allret):+.4f} weeks={len(S)} final_nav={S[-1]['nav']:.6f}")
print("formal_pass=0")
