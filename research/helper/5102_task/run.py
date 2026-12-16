#!/usr/bin/env python3
"""5102: 槽位口径2026回撤重构审计(续5097),只审计,formal_pass=0,不立规则/不扫阈值。
口径沿5097/5100: 台账5062 seed0(closed913+open3); 周等权指数=按entry ISO周分组,
周收益=该周入场笔(gross-cost)等权均值连乘(非8槽真实组合); B口径=周收益和/8连乘(近似)。
8槽真实权重重构沿5100链匹配: 8槽各始0.125,按cap_ent匹配空闲槽资金定槽位链,
槽资金逐笔*(1+gross-tc)(open不扣退出成本),组合NAV=8槽资金和。
  真实性: 入/出场时点权重与终值精确(与5100终值2.167650对账); 缺口: 台账无逐日
  持仓市值,事件时点NAV在持仓期内把在持槽按入场资金携带,故槽内回撤为出场事件
  口径,低估持仓期内逐日市值回撤,不冒充逐日MTM组合。
等权/随机对照沿5097: 9y缓存主板/含退市/PIT isST[t-1]/|R|<=0.25坏值剔除;
随机池=同入出场日合格池(主板/非ST[t-1]/价>=3/入出场价有限),seed=5102,20000次。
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
openr = [r for r in rows if r["status"] != "closed"]
assert max(abs(float(r["net_r_05"]) - (float(r["gross_r"]) - 0.005)) for r in closed) < 1e-9
print(f"ledger={LEDGER}")
print(f"ledger rows={len(rows)} closed={len(closed)} open_excluded_from_closed_stats={len(openr)}")
for r in rows:
    r["_gross"] = float(r["gross_r"]); r["_cap"] = float(r["cap_ent"])
    r["_net"] = r["_gross"] - 0.005
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])
    r["_month"] = r["entry_date"][:7]; r["_year"] = r["entry_date"][:4]

def wk_mon(w): return date.fromisocalendar(w[0], w[1], 1)
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")
def q(xs, p): return float(np.quantile(np.array(xs, float), p))

# ---- 8槽链匹配(沿5100) + 入场真实权重 ----
free = [(0.125, i) for i in range(8)]; chains = defaultdict(list); pending = []
maxerr = 0.0; unmatched = 0
for idx, r in enumerate(rows):
    still = []
    for ed, ca, slot in pending:
        (free.append((ca, slot)) if ed <= r["entry_date"] else still.append((ed, ca, slot)))
    pending = still
    nav_entry = sum(ca for ca, _ in free) + sum(ca for _, ca, _ in pending)
    r["_nav_entry"] = nav_entry; r["_w"] = r["_cap"]/nav_entry
    r["_conc"] = len(pending) + 1
    j = min(range(len(free)), key=lambda k: abs(free[k][0]-r["_cap"]))
    err = abs(free[j][0]-r["_cap"]); maxerr = max(maxerr, err)
    if err > 1e-5: unmatched += 1
    slot = free.pop(j)[1]; r["_slot"] = slot; chains[slot].append(idx)
    if r["status"] == "closed":
        pending.append((r["exit_date"], r["_cap"]*(1+r["_gross"]-0.005), slot))
print(f"CHAINS lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")

def slot_series(tc):
    """事件时点NAV: 每笔出场日更新该槽资金; 返回[(date,nav)],终值(含open标记),逐笔贡献,月末NAV"""
    cap = {i: 0.125 for i in range(8)}; events = []
    contrib = {}
    # 按出场日排序应用; 同槽链内出场序与入场序一致,逐槽推进保证资金链正确
    exits = []
    for slot, idxs in chains.items():
        c = 0.125
        for idx in idxs:
            r = rows[idx]
            f = (r["_gross"]-tc) if r["status"] == "closed" else r["_gross"]
            contrib[idx] = c*f; c *= (1+f)
            exits.append((r["exit_date"], idx, c))
    exits.sort(key=lambda x: (x[0], x[1]))
    for d, idx, c in exits:
        cap[rows[idx]["_slot"]] = c
        events.append((d, sum(cap.values())))
    # 合并同日: 取当日最后一点
    merged = []
    for d, nav in events:
        if merged and merged[-1][0] == d: merged[-1] = (d, nav)
        else: merged.append((d, nav))
    return merged, sum(cap.values()), contrib

def dd_stats(series, label, start="2026-01-01"):
    """series=[(date,nav)]含基线; 段内最大回撤(峰在谷前)+段峰/谷/末+距全期峰"""
    base = [p for p in series if p[0] < start][-1]
    seg = [base] + [p for p in series if p[0] >= start]
    peak_d, peak_v = seg[0]; mdd = 0.0; mdd_pair = (seg[0], seg[0])
    for d, v in seg:
        if v > peak_v: peak_d, peak_v = d, v
        dd = v/peak_v - 1
        if dd < mdd: mdd, mdd_pair = dd, ((peak_d, peak_v), (d, v))
    seg_peak = max(seg, key=lambda p: p[1]); seg_trough = min(seg, key=lambda p: p[1])
    all_peak = max([p for p in series if p[0] <= seg_trough[0]], key=lambda p: p[1])
    print(f"DD {label}: baseline={base[0]} nav={base[1]:.6f} seg_peak={seg_peak[0]} nav={seg_peak[1]:.6f} "
          f"seg_trough={seg_trough[0]} nav={seg_trough[1]:.6f} end={seg[-1][0]} nav={seg[-1][1]:.6f} "
          f"seg_factor_end/base={seg[-1][1]/base[1]:.6f} cum={seg[-1][1]/base[1]-1:+.6f} "
          f"maxDD_seg={mdd:+.6f} peak={mdd_pair[0][0]}({mdd_pair[0][1]:.6f}) trough={mdd_pair[1][0]}({mdd_pair[1][1]:.6f}) "
          f"trough_vs_alltime_peak={seg_trough[1]/all_peak[1]-1:+.6f} alltime_peak={all_peak[0]}({all_peak[1]:.6f}) "
          f"end_vs_seg_peak={seg[-1][1]/seg_peak[1]-1:+.6f}")
    return base, seg, mdd

def weekly(cost=0.005):
    wk = defaultdict(list)
    for r in closed: wk[r["_wk"]].append(r["_gross"]-cost)
    out, nav, navB = [], 1.0, 1.0
    for w in sorted(wk):
        wr = st.mean(wk[w]); nav *= 1+wr; navB *= 1+sum(wk[w])/8
        out.append(dict(wk=w, ret=wr, nav=nav, navB=navB, n=len(wk[w]), tot=sum(wk[w]),
                        mon=wk_mon(w).isoformat()))
    return out

# ---- 三成本: 槽位终值/2026回撤 vs 周等权/B ----
print("\n== cost columns: slot(true chains) vs week_equal vs B(sum/8) ==")
slot05 = None
for tc in (0.0025, 0.005, 0.01):
    series, term, contrib = slot_series(tc)
    if tc == 0.005: slot05 = (series, term, contrib)
    print(f"COST tc={tc:.4f} slot_terminal_incl_open_mark={term:.6f}")
    dd_stats(series, f"slot tc={tc:.4f}")
    S = weekly(tc)
    wser = [(s["mon"], s["nav"]) for s in S]; bser = [(s["mon"], s["navB"]) for s in S]
    dd_stats(wser, f"week_equal tc={tc:.4f}")
    dd_stats(bser, f"B_sum/8 tc={tc:.4f}")
    print(f"COST tc={tc:.4f} week_equal_final_nav={S[-1]['nav']:.6f} B_final_nav={S[-1]['navB']:.6f} weeks={len(S)}")
series, term, contrib = slot05
print(f"RECONCILE slot@0.5%={term:.6f} target5100=2.167650 diff={term-2.167650:+.6f}")

# 全期最大回撤(事件口径)三口径
print("\n== full-period maxDD (event/week points, descriptive) ==")
for lab, ser in (("slot", series),
                 ("week_equal", [(s["mon"], s["nav"]) for s in weekly()]),
                 ("B_sum/8", [(s["mon"], s["navB"]) for s in weekly()])):
    peak = ser[0]; mdd = 0.0; pair = (ser[0], ser[0])
    for d, v in ser:
        if v > peak[1]: peak = (d, v)
        if v/peak[1]-1 < mdd: mdd, pair = v/peak[1]-1, (peak, (d, v))
    print(f"FULLDD {lab}: maxDD={mdd:+.6f} peak={pair[0][0]}({pair[0][1]:.6f}) trough={pair[1][0]}({pair[1][1]:.6f}) end={ser[-1][0]}({ser[-1][1]:.6f})")

# ---- 2026样本与真实权重 ----
c26 = [r for r in closed if r["_year"] == "2026"]; o26 = [r for r in openr if r["_year"] == "2026"]
S = weekly(); w26 = [s for s in S if s["wk"][0] == 2026]
print(f"\n2026 closed_entry={len(c26)} open_entry={len(o26)} entry {min(r['entry_date'] for r in c26)}..{max(r['entry_date'] for r in c26)} "
      f"exit {min(r['exit_date'] for r in c26)}..{max(r['exit_date'] for r in c26)} entry_weeks={len(w26)} "
      f"single_trade_weeks={sum(s['n']==1 for s in w26)} week_n_dist={ {n: sum(s['n']==n for s in w26) for n in sorted({s['n'] for s in w26})} }")
for lab, rs in (("2026", c26), ("ALL_closed", closed)):
    w = [r["_w"] for r in rs]
    print(f"WEIGHT {lab}: n={len(rs)} w_mean={st.mean(w):.6f} w_med={st.median(w):.6f} w_p10={q(w,0.1):.6f} "
          f"w_p90={q(w,0.9):.6f} w_max={max(w):.6f} vs_1/8={0.125:.4f} conc_mean={st.mean([r['_conc'] for r in rs]):.4f} "
          f"conc_max={max(r['_conc'] for r in rs)} cap_ent_mean={st.mean([r['_cap'] for r in rs]):.6f}")
# 周等权隐含权重 vs 真实权重(2026逐笔)
wk_n = {s["wk"]: s["n"] for s in S}
ratios = [(1/wk_n[r["_wk"]])/r["_w"] for r in c26]
print(f"WEIGHT_RATIO 2026 week_equal_weight/true_w: med={st.median(ratios):.4f} mean={st.mean(ratios):.4f} "
      f"p90={q(ratios,0.9):.4f} max={max(ratios):.4f} share_ratio_gt2={sum(x>2 for x in ratios)}/{len(ratios)}")

# ---- 2026逐月并列 ----
print("\n== 2026 monthly: slot(event NAV month-end) vs week_equal/B (weeks by Monday month) ==")
def nav_at(series, d):
    v = 1.0
    for dd, nav in series:
        if dd <= d: v = nav
        else: break
    return v
prev_slot = nav_at(series, "2025-12-31")
slot_mrets = []
for m in range(1, 12):
    ym = f"2026-{m:02d}"; mend = f"2026-{m:02d}-31"
    slot_nav = nav_at(series, mend); slot_ret = slot_nav/prev_slot-1; slot_mrets.append(slot_ret)
    mw = [s for s in S if s["mon"][:7] == ym]
    wf = math.prod(1+s["ret"] for s in mw) if mw else float("nan")
    bf = math.prod(1+s["tot"]/8 for s in mw) if mw else float("nan")
    ent = [r for r in c26 if r["_month"] == ym]
    exi = [r for r in closed if r["exit_date"][:7] == ym]
    ent_contrib = sum(contrib[rows.index(r)] for r in ent) if ent else 0.0
    print(f"MONTH {ym} n_entry_closed={len(ent)} n_exit_closed={len(exi)} weeks_mon={len(mw)} "
          f"slot_nav_mend={slot_nav:.6f} slot_mret_exitbasis={slot_ret:+.6f} "
          f"week_equal_factor={wf:.6f} cum={wf-1:+.6f} B_factor={bf:.6f} cum={bf-1:+.6f} "
          f"entry_month_contrib={ent_contrib:+.6f} entry_net_mean={(st.mean([r['_net'] for r in ent]) if ent else float('nan')):+.6f}")
    prev_slot = slot_nav
print(f"MONTH slot_mret Jan-Nov: mean={st.mean(slot_mrets):+.6f} t={tstat(slot_mrets):+.4f} neg={sum(x<0 for x in slot_mrets)}/{len(slot_mrets)} "
      f"(Dec: no ledger entry/exit, NAV flat by construction, not verified beyond 2026-11-30)")
w26r = [s["ret"] for s in w26]; b26r = [s["tot"]/8 for s in w26]
print(f"WEEK2026 week_equal: weeks={len(w26)} ret_mean={st.mean(w26r):+.6f} t={tstat(w26r):+.4f} neg={sum(x<0 for x in w26r)}/{len(w26r)}")
print(f"WEEK2026 B_sum/8: ret_mean={st.mean(b26r):+.6f} t={tstat(b26r):+.4f} neg={sum(x<0 for x in b26r)}/{len(b26r)}")

# ---- 两段/逐年: 槽位贡献(入场年,精确可加) + 逐笔统计 ----
print("\n== segments/yearly (slot contrib by entry year @0.5%, exact additive) ==")
def stats(rs, label):
    net = [r["_net"] for r in rs]; hits = [x for x in net if x > 0]; losses = [x for x in net if x < 0]
    wk = defaultdict(list)
    for r in rs: wk[r["_wk"]].append(r["_net"])
    wm = [st.mean(v) for v in wk.values()]
    pf = sum(hits)/abs(sum(losses)) if losses else float("nan")
    print(f"{label}: n={len(rs)} weeks={len(wk)} net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"winrate={len(hits)/len(rs):.4f} PF={pf:.4f} week_t={tstat(wm):+.4f}")
for lab, ys in (("SEG2021-23", ("2021","2022","2023")), ("SEG2024-26", ("2024","2025","2026"))):
    rs = [r for r in closed if r["_year"] in ys]
    c = sum(contrib[rows.index(r)] for r in rs)
    print(f"{lab} slot_contrib_entryyear={c:+.6f}"); stats(rs, lab)
for y in sorted({r["_year"] for r in closed}):
    rs = [r for r in closed if r["_year"] == y]
    c = sum(contrib[rows.index(r)] for r in rs)
    print(f"Y{y} slot_contrib_entryyear={c:+.6f}"); stats(rs, f"Y{y}")
stats(closed, "ALL")
print(f"OPEN contrib@0.5%(mark, no exit cost)={sum(contrib[rows.index(r)] for r in openr):+.6f} "
      f"check 1+closed_contrib+open_contrib={1+sum(contrib[rows.index(r)] for r in closed)+sum(contrib[rows.index(r)] for r in openr):.6f} vs terminal={term:.6f}")

# ---- 对照: 2026逐笔匹配等权 + 同期随机(沿5097) ----
d = np.load(P1); b_ = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b_["isST"].astype(bool)
assert b_["days"].tolist() == days and b_["syms"].tolist() == syms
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
diffs = []
for r in c26:
    i0, i1 = didx[r["entry_date"]], didx[r["exit_date"]]
    ew = float(np.prod(1+ew_daily[i0+1:i1+1])-1); diffs.append(r["_net"]-ew); r["_ew"] = ew
print(f"CTRL2026 EW matched: n={len(c26)} net_mean={st.mean([r['_net'] for r in c26]):+.6f} "
      f"EW_mean={st.mean([r['_ew'] for r in c26]):+.6f} diff_mean={st.mean(diffs):+.6f} "
      f"paired_t={tstat(diffs):+.4f} excess_pos={sum(x>0 for x in diffs)}/{len(diffs)}")
rng = np.random.default_rng(5102); REPS = 20000
draws = []
for r in c26:
    i0, i1 = didx[r["entry_date"]], didx[r["exit_date"]]
    pool = np.where(main & ~ISST_prev[i0] & np.isfinite(C[i0]) & np.isfinite(Cf[i0])
                    & np.isfinite(Cf[i1]) & (Cf[i0] >= 3))[0]
    a = Cf[i1, pool]/Cf[i0, pool]-1-0.005
    draws.append(a[rng.integers(len(a), size=REPS)])
rand_means = np.column_stack(draws).mean(1); obs = st.mean([r["_net"] for r in c26])
print(f"CTRL2026 random same-entry/exit pools: reps={REPS} rand_mean={rand_means.mean():+.6f} "
      f"rand_med={np.median(rand_means):+.6f} p10={np.quantile(rand_means,0.1):+.6f} "
      f"p90={np.quantile(rand_means,0.9):+.6f} obs_trade_mean={obs:+.6f} "
      f"share_rand_le_obs={float((rand_means<=obs).mean()):.4f}")
print("\nNOTE slot NAV=event-time true 8-slot chains(cap_ent matched, terminal reconciled); "
      "no daily MTM in ledger, intra-holding drawdown understated; B=sum/8 and week_equal are accounting approximations")
print("NOTE monthly slot return is exit-basis (exits in month update NAV); week/B monthly by Monday month; timing bases differ, side-by-side only")
print("NOTE single seed0; 30-seed terminal median/p10/p90 and rolling OOS not verified")
print("formal_pass=0")
