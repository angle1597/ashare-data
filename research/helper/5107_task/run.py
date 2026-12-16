#!/usr/bin/env python3
"""5107: 槽位口径逐年回撤审计(续5102),只审计,formal_pass=0,不立规则/不扫阈值。
沿5102口径: 8槽链匹配(cap_ent匹配空闲槽资金,各始0.125)、出场事件时点NAV
(在持槽按入场资金携带,无逐日MTM,持仓期内回撤低估)、周等权(ISO入场周净收益
均值连乘,点位=该周周一)/B(周和/8连乘),均为记账近似非真实组合。
扩展: 2021-2026逐年段累计(年基线NAV->年末NAV)与年内最大回撤(运行峰从年基线起,
峰谷日期/值),槽位/周等权/B并列;成本0.25/0.5/1%三档逐年段累计与最大回撤。
年基线=上年末前最后一个事件/周一点(2021无前点,基线=期初1.0;台账首入场
2021-03-31,2021非完整年;2026末点2026-11-30,12月未核实)。
断言对账5102: 2026槽位段累计-15.54%/最大回撤-30.36%、周等权-50.35%/-59.93%
(0.5%成本),槽位终值2.167654。
对照沿5102: 9y缓存主板/含退市/PIT isST[t-1]/|R|<=0.25坏值剔除,2026逐笔匹配
等权+同期随机(seed=5102,20000次)。
可复跑: LEDGER_62=~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv python3 run.py
(默认LEDGER即该绝对路径;9y缓存~/workspace/18w-work/)"""
import csv, math, os, statistics as st
from collections import defaultdict
from datetime import date
import numpy as np

LEDGER = os.environ.get("LEDGER_62", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"))
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
openr = [r for r in rows if r["status"] != "closed"]
assert max(abs(float(r["net_r_05"]) - (float(r["gross_r"]) - 0.005)) for r in closed) < 1e-9
print(f"ledger={LEDGER}")
print(f"ledger rows={len(rows)} closed={len(closed)} open={len(openr)} "
      f"entry {min(r['entry_date'] for r in rows)}..{max(r['entry_date'] for r in rows)} "
      f"exit {min(r['exit_date'] for r in rows)}..{max(r['exit_date'] for r in rows)}")
for i, r in enumerate(rows):
    r["_idx"] = i
    r["_gross"] = float(r["gross_r"]); r["_cap"] = float(r["cap_ent"])
    r["_net"] = r["_gross"] - 0.005
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])
    r["_year"] = r["entry_date"][:4]

def wk_mon(w): return date.fromisocalendar(w[0], w[1], 1)
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")

# ---- 8槽链匹配(沿5100/5102) ----
free = [(0.125, i) for i in range(8)]; chains = defaultdict(list); pending = []
maxerr = 0.0; unmatched = 0
for idx, r in enumerate(rows):
    still = []
    for ed, ca, slot in pending:
        (free.append((ca, slot)) if ed <= r["entry_date"] else still.append((ed, ca, slot)))
    pending = still
    j = min(range(len(free)), key=lambda k: abs(free[k][0]-r["_cap"]))
    err = abs(free[j][0]-r["_cap"]); maxerr = max(maxerr, err)
    if err > 1e-5: unmatched += 1
    slot = free.pop(j)[1]; r["_slot"] = slot; chains[slot].append(idx)
    if r["status"] == "closed":
        pending.append((r["exit_date"], r["_cap"]*(1+r["_gross"]-0.005), slot))
print(f"CHAINS lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")

def slot_series(tc):
    cap = {i: 0.125 for i in range(8)}; contrib = {}; exits = []
    for slot, idxs in chains.items():
        c = 0.125
        for idx in idxs:
            r = rows[idx]
            f = (r["_gross"]-tc) if r["status"] == "closed" else r["_gross"]
            contrib[idx] = c*f; c *= (1+f)
            exits.append((r["exit_date"], idx, c))
    exits.sort(key=lambda x: (x[0], x[1]))
    merged = []
    for d, idx, c in exits:
        cap[rows[idx]["_slot"]] = c
        if merged and merged[-1][0] == d: merged[-1] = (d, sum(cap.values()))
        else: merged.append((d, sum(cap.values())))
    return merged, sum(cap.values()), contrib

def weekly(cost=0.005):
    wk = defaultdict(list)
    for r in closed: wk[r["_wk"]].append(r["_gross"]-cost)
    out, nav, navB = [], 1.0, 1.0
    for w in sorted(wk):
        wr = st.mean(wk[w]); nav *= 1+wr; navB *= 1+sum(wk[w])/8
        out.append(dict(wk=w, ret=wr, nav=nav, navB=navB, n=len(wk[w]), tot=sum(wk[w]),
                        mon=wk_mon(w).isoformat()))
    return out

def seg_stats(series, start, end_excl=None):
    """段[start,end_excl): 基线=start前末点(无则期初1.0),段累计=段末/基线-1,
    段内最大回撤运行峰从基线起。返回dict。"""
    prior = [p for p in series if p[0] < start]
    base = prior[-1] if prior else (f"{int(start[:4])-1}-12-31*", 1.0)
    seg = [base] + [p for p in series if p[0] >= start and (end_excl is None or p[0] < end_excl)]
    peak = seg[0]; mdd = 0.0; pair = (seg[0], seg[0])
    for d, v in seg:
        if v > peak[1]: peak = (d, v)
        if v/peak[1]-1 < mdd: mdd, pair = v/peak[1]-1, (peak, (d, v))
    seg_peak = max(seg, key=lambda p: p[1]); seg_trough = min(seg, key=lambda p: p[1])
    return dict(base=base, end=seg[-1], cum=seg[-1][1]/base[1]-1, mdd=mdd, pair=pair,
                seg_peak=seg_peak, seg_trough=seg_trough, npts=len(seg)-1)

def fmt(label, s):
    return (f"{label}: base={s['base'][0]}({s['base'][1]:.6f}) end={s['end'][0]}({s['end'][1]:.6f}) "
            f"cum={s['cum']:+.6f} maxDD={s['mdd']:+.6f} peak={s['pair'][0][0]}({s['pair'][0][1]:.6f}) "
            f"trough={s['pair'][1][0]}({s['pair'][1][1]:.6f}) seg_peak={s['seg_peak'][0]}({s['seg_peak'][1]:.6f}) "
            f"seg_trough={s['seg_trough'][0]}({s['seg_trough'][1]:.6f}) npts={s['npts']}")

YEARS = list(range(2021, 2027))
series05, term05, contrib = slot_series(0.005)
S05 = weekly(0.005)
wser05 = [(s["mon"], s["nav"]) for s in S05]; bser05 = [(s["mon"], s["navB"]) for s in S05]
print(f"\nTERMINAL slot@0.5%={term05:.6f} week_equal_final={S05[-1]['nav']:.6f} "
      f"B_final={S05[-1]['navB']:.6f} weeks={len(S05)} last_week_mon={S05[-1]['mon']}")

# ---- 逐年并列 @0.5% ----
print("\n== yearly segment cum / intra-year maxDD @0.5%: slot vs week_equal vs B ==")
yres = {}
for y in YEARS:
    a, b = f"{y}-01-01", f"{y+1}-01-01"
    sl, we, bb = seg_stats(series05, a, b), seg_stats(wser05, a, b), seg_stats(bser05, a, b)
    yres[y] = (sl, we, bb)
    print(fmt(f"YEAR{y} slot", sl))
    print(fmt(f"YEAR{y} week_equal", we))
    print(fmt(f"YEAR{y} B_sum/8", bb))
    rs = [r for r in closed if r["_year"] == str(y)]
    wk = defaultdict(list)
    for r in rs: wk[r["_wk"]].append(r["_net"])
    wm = [st.mean(v) for v in wk.values()]
    net = [r["_net"] for r in rs]
    pf = sum(x for x in net if x > 0)/abs(sum(x for x in net if x < 0))
    c = sum(contrib[r["_idx"]] for r in rs)
    sw = [s for s in S05 if s["wk"][0] == y]
    print(f"YEAR{y} sample: entry_closed={len(rs)} exit_events={sum(1 for r in rows if r['exit_date'][:4]==str(y))} "
          f"entry_iso_weeks={len(wk)} slot_contrib_entryyear={c:+.6f} net_mean={st.mean(net):+.6f} "
          f"net_med={st.median(net):+.6f} winrate={sum(x>0 for x in net)/len(net):.4f} PF={pf:.4f} "
          f"week_equal_t={tstat([s['ret'] for s in sw]):+.4f} B_t={tstat([s['tot']/8 for s in sw]):+.4f} "
          f"week_neg={sum(s['ret']<0 for s in sw)}/{len(sw)}")
for lab, k, term in (("slot", 0, term05), ("week_equal", 1, S05[-1]["nav"]), ("B_sum/8", 2, S05[-1]["navB"])):
    prod = math.prod(1+yres[y][k]["cum"] for y in YEARS)
    print(f"CHAINCHECK {lab}: prod_yearly_factors={prod:.6f} terminal={term:.6f} diff={prod-term:+.6f}")
    assert abs(prod-term) < 1e-6
print(f"OPEN contrib@0.5%(mark,no exit cost)={sum(contrib[r['_idx']] for r in openr):+.6f} "
      f"check 1+closed_contrib+open_contrib={1+sum(contrib[r['_idx']] for r in closed)+sum(contrib[r['_idx']] for r in openr):.6f} vs terminal={term05:.6f}")

# ---- 断言对账5102 (2026 @0.5%) ----
sl26, we26, _ = yres[2026]
assert round(sl26["cum"]*100, 2) == -15.54, sl26["cum"]
assert round(sl26["mdd"]*100, 2) == -30.36, sl26["mdd"]
assert round(we26["cum"]*100, 2) == -50.35, we26["cum"]
assert round(we26["mdd"]*100, 2) == -59.93, we26["mdd"]
assert abs(term05 - 2.167654) < 5e-7, term05
print(f"\nASSERT5102 OK: 2026 slot cum={sl26['cum']*100:.2f}% maxDD={sl26['mdd']*100:.2f}% "
      f"week_equal cum={we26['cum']*100:.2f}% maxDD={we26['mdd']*100:.2f}% terminal={term05:.6f}")

# ---- 成本三档逐年: 槽位/周等权/B 段累计与最大回撤 ----
print("\n== yearly cum/maxDD by cost: slot | week_equal | B ==")
for tc in (0.0025, 0.005, 0.01):
    ser, term, _ = slot_series(tc); S = weekly(tc)
    ws = [(s["mon"], s["nav"]) for s in S]; bs = [(s["mon"], s["navB"]) for s in S]
    print(f"COST tc={tc:.4f} slot_terminal_incl_open_mark={term:.6f} week_equal_final={S[-1]['nav']:.6f} B_final={S[-1]['navB']:.6f}")
    for y in YEARS:
        a, b = f"{y}-01-01", f"{y+1}-01-01"
        s1, s2, s3 = seg_stats(ser, a, b), seg_stats(ws, a, b), seg_stats(bs, a, b)
        print(f"COSTYEAR tc={tc:.4f} Y{y} slot_cum={s1['cum']:+.6f} slot_maxDD={s1['mdd']:+.6f} "
              f"week_cum={s2['cum']:+.6f} week_maxDD={s2['mdd']:+.6f} B_cum={s3['cum']:+.6f} B_maxDD={s3['mdd']:+.6f}")

# ---- 两段 + 全期最大回撤 @0.5% ----
print("\n== segments 2021-23 / 2024-26 and full-period maxDD @0.5% ==")
for lab, a, b in (("SEG2021-23", "2021-01-01", "2024-01-01"), ("SEG2024-26", "2024-01-01", None)):
    print(fmt(f"{lab} slot", seg_stats(series05, a, b)))
    print(fmt(f"{lab} week_equal", seg_stats(wser05, a, b)))
    print(fmt(f"{lab} B_sum/8", seg_stats(bser05, a, b)))
    ys = ("2021", "2022", "2023") if lab == "SEG2021-23" else ("2024", "2025", "2026")
    rs = [r for r in closed if r["_year"] in ys]
    wk = defaultdict(list)
    for r in rs: wk[r["_wk"]].append(r["_net"])
    print(f"{lab} sample: n={len(rs)} weeks={len(wk)} slot_contrib_entryyear={sum(contrib[r['_idx']] for r in rs):+.6f} "
          f"net_mean={st.mean([r['_net'] for r in rs]):+.6f} week_t={tstat([st.mean(v) for v in wk.values()]):+.4f}")
for lab, ser in (("slot", series05), ("week_equal", wser05), ("B_sum/8", bser05)):
    s = seg_stats(ser, "2021-01-01")
    print(f"FULLDD {lab}: maxDD={s['mdd']:+.6f} peak={s['pair'][0][0]}({s['pair'][0][1]:.6f}) "
          f"trough={s['pair'][1][0]}({s['pair'][1][1]:.6f}) end={s['end'][0]}({s['end'][1]:.6f}) cum_from_1={s['cum']:+.6f}")
allw = [s["ret"] for s in S05]
print(f"WEEKALL week_equal: weeks={len(allw)} ret_mean={st.mean(allw):+.6f} t={tstat(allw):+.4f} neg={sum(x<0 for x in allw)}/{len(allw)}")

# ---- 对照: 2026逐笔匹配等权 + 同期随机(沿5102) ----
c26 = [r for r in closed if r["_year"] == "2026"]
d = np.load(P1); b_ = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b_["isST"].astype(bool)
assert b_["days"].tolist() == days and b_["syms"].tolist() == syms
T, N = C.shape; didx = {x: i for i, x in enumerate(days)}
main = np.array([x[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for x in syms])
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
print("\nNOTE slot NAV=event-time true 8-slot chains(cap_ent matched); no daily MTM in ledger, "
      "intra-holding drawdown understated; week_equal/B are accounting approximations, timing bases differ (exit date vs entry-week Monday)")
print("NOTE 2021 partial (first entry 2021-03-31, baseline=initial 1.0); 2026 ends 2026-11-30, Dec not verified; open 3 marked gross, no exit cost")
print("NOTE single seed0; 30-seed terminal median/p10/p90 and rolling OOS not verified")
print("formal_pass=0")
