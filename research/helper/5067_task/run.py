#!/usr/bin/env python3
"""5067 涨停买不进剔除前后对比(62池 seed0 台账).

台账: ../5062_task/ledger_62_seed0.csv (916行, 已平仓913 + 未平仓3)
日线: ~/workspace/18w-work/data/cache_full5_9y.npz (O/H/L/C, 2018-01-02..2026-12-08)
      + ~/workspace/18w-work/bs_aligned_9y.npz (时点 isST, days/syms 断言一致)
      (5066 所用9年缓存; data-3y 始2023-12-12 覆盖不了2021起入场, 不用)
入场口径: T信号、T+1收盘买 (5062/5017). 故"买不进"=入场日收盘仍封涨停.
判定(主口径 sealed_close): 入场日 C/前一交易日C-1 >= 涨停幅-0.002 且 C>=H-1e-9.
  涨停幅: 主板10%; isST(入场日时点)且日期<2026-07-06 时5%, 之后10%(ST限幅放宽).
  -0.002 为涨停价按分取整的容差(低价股取整可使实际涨幅低约0.1-0.2pp).
敏感性: 阈值-0.0005 / 一字板(L亦达阈值) / 日内触板(H达阈值, 收盘未封仍可收盘买, 仅误剔对照).
终值口径: 8槽链重建(5064法, cap_ent贪心匹配释放槽), 剔除=该槽跳过该笔不补位
  (真引擎会以次位候选补位, 无候选台账未核实); 未平仓按市值标记不扣成本(引擎口径).
formal_pass=0, 审计项, 不报过线.
"""
import csv, hashlib, math, os, statistics as st
from collections import Counter, defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

import numpy as np
print("ledger", os.path.normpath(LEDGER))
print("SHA cache_full5_9y", sha(P1)); print("SHA bs_aligned_9y ", sha(P2))
d = np.load(P1); b = np.load(P2)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
assert [str(x)[:10] for x in b["days"]] == days and [str(s) for s in b["syms"]] == syms
O, C, H, L = d["O"], d["C"], d["H"], d["L"]; ISST = b["isST"].astype(bool)
di = {x: i for i, x in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
print(f"panel {C.shape} {days[0]}..{days[-1]}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
openr = [r for r in rows if r["status"] != "closed"]
for r in rows:
    r["gross"] = float(r["gross_r"]); r["cap"] = float(r["cap_ent"])
    r["net05"] = float(r["net_r_05"]) if r["net_r_05"] else None
print(f"rows={len(rows)} closed={len(closed)} open={len(openr)} "
      f"entry {min(r['entry_date'] for r in rows)}..{max(r['entry_date'] for r in rows)} "
      f"exit_max={max(r['exit_date'] for r in closed)} uniq_codes={len({r['code'] for r in closed})}")

# ---- entry-day limit-up judgement ----
miss = Counter(); gap = Counter()
for r in rows:
    if r["code"] not in si: miss["code"] += 1; continue
    if r["entry_date"] not in di: miss["date"] += 1; continue
    t, j = di[r["entry_date"]], si[r["code"]]
    tp = t - 1
    while tp >= 0 and not np.isfinite(C[tp, j]): tp -= 1
    gap[t - tp] += 1
    r["t"], r["j"], r["tp"] = t, j, tp
    r["isST_entry"] = bool(ISST[t, j]); r["isST_prev"] = bool(ISST[t - 1, j])
    r["lim"] = 0.05 if (r["isST_entry"] and r["entry_date"] < "2026-07-06") else 0.10
    pc = C[tp, j]
    r["retC"] = C[t, j] / pc - 1; r["retH"] = H[t, j] / pc - 1
    r["retL"] = L[t, j] / pc - 1; r["retO"] = O[t, j] / pc - 1
    r["finite"] = bool(np.isfinite(C[t, j]) and np.isfinite(H[t, j]) and np.isfinite(L[t, j]))
    r["sealed"] = bool(r["finite"] and r["retC"] >= r["lim"] - 0.002 and C[t, j] >= H[t, j] - 1e-9)
    r["sealed_strict"] = bool(r["finite"] and r["retC"] >= r["lim"] - 0.0005 and C[t, j] >= H[t, j] - 1e-9)
    r["oneword"] = bool(r["finite"] and r["retL"] >= r["lim"] - 0.002)
    r["touch"] = bool(r["finite"] and r["retH"] >= r["lim"] - 0.002)
print(f"coverage miss={dict(miss)} prev_close_gap_days={dict(gap)} "
      f"finite_entry_OHLC={sum(r['finite'] for r in rows)}/{len(rows)}")
print(f"isST entry={sum(r['isST_entry'] for r in rows)} prev={sum(r['isST_prev'] for r in rows)} "
      f"entry_after_2026-07-06={sum(r['entry_date'] >= '2026-07-06' for r in rows)}")
for label, rs in [("closed", closed), ("open", openr), ("all", rows)]:
    print(f"{label}: sealed_close={sum(r['sealed'] for r in rs)} sealed_strict={sum(r['sealed_strict'] for r in rs)} "
          f"oneword={sum(r['oneword'] for r in rs)} intraday_touch_H={sum(r['touch'] for r in rs)} "
          f"max_retC={max(r['retC'] for r in rs):.6f} max_retH={max(r['retH'] for r in rs):.6f} "
          f"max_retO={max(r['retO'] for r in rs):.6f} max_retL={max(r['retL'] for r in rs):.6f}")
retC = sorted(r["retC"] for r in closed)
print("entry_retC_top10", [f"{x:.4%}" for x in retC[-10:]])
print("entry_retC_bins closed: " + " ".join(
    f">={th:.1%}:{(np.array(retC) >= th).sum()}" for th in (0.03, 0.05, 0.07, 0.08, 0.09, 0.095, 0.098)))
for r in sorted(closed, key=lambda r: -r["retC"])[:5]:
    print(f"TOPC {r['code']} {r['entry_date']} retC={r['retC']:.4%} retH={r['retH']:.4%} "
          f"isST={r['isST_entry']} net05={r['net05']:+.4%}")
for r in sorted([r for r in closed if r["touch"]], key=lambda r: r["entry_date"]):
    print(f"TOUCH(not sealed, close buyable) {r['code']} {r['entry_date']} retH={r['retH']:.4%} "
          f"retC={r['retC']:.4%} net05={r['net05']:+.4%}")
# gross reconstruction validates entry/exit close prices = engine panel
err = [abs(C[di[r["exit_date"]], r["j"]] / C[r["t"], r["j"]] - 1 - r["gross"]) for r in closed]
print(f"gross_recon max_err={max(err):.2e} mean_err={st.mean(err):.2e} n_err>1e-4={sum(e > 1e-4 for e in err)}")

# ---- slot chains (5064 method) for terminal caliber ----
def build_chains():
    free = [(0.125, i) for i in range(8)]; chains = defaultdict(list)
    maxerr = 0.0; unmatched = 0; pending = []
    for idx, r in enumerate(rows):
        still = []
        for ed, cap_after, slot in pending:
            if ed <= r["entry_date"]: free.append((cap_after, slot))
            else: still.append((ed, cap_after, slot))
        pending = still
        j = min(range(len(free)), key=lambda k: abs(free[k][0] - r["cap"]))
        errv = abs(free[j][0] - r["cap"]); maxerr = max(maxerr, errv)
        if errv > 1e-5: unmatched += 1
        slot = free.pop(j)[1]; r["slot"] = slot; chains[slot].append(idx)
        if r["status"] == "closed": pending.append((r["exit_date"], r["cap"] * (1 + r["net05"]), slot))
    return chains, maxerr, unmatched
chains, maxerr, unmatched = build_chains()
print(f"chains lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")

def terminal(total_cost, drop_key=None):
    term = 0.0
    for slot, idxs in chains.items():
        cap = 0.125
        for idx in idxs:
            r = rows[idx]
            if drop_key and r[drop_key]: continue  # slot idle, no refill (refill unverified)
            cap *= (1 + r["gross"] - total_cost) if r["status"] == "closed" else (1 + r["gross"])
        term += cap
    return term

def stats(rs, label):
    net = [r["net05"] for r in rs]
    weeks = defaultdict(list)
    for r in rs:
        iso = date.fromisoformat(r["entry_date"]).isocalendar(); weeks[(iso[0], iso[1])].append(r["net05"])
    wm = [st.mean(v) for v in weeks.values()]
    wt = st.mean(wm) / (st.stdev(wm) / math.sqrt(len(wm))) if len(wm) > 1 else float("nan")
    pf = sum(x for x in net if x > 0) / abs(sum(x for x in net if x < 0))
    print(f"{label}: n={len(net)} net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"win={sum(x > 0 for x in net)}/{len(net)}={sum(x > 0 for x in net)/len(net):.4f} "
          f"gross_mean={st.mean([r['gross'] for r in rs]):+.6f} PF={pf:.4f} net_sum={sum(net):+.4f} "
          f"weeks={len(wm)} week_t={wt:+.4f}")
    return net

print("\n== before/after sealed-close removal (closed, 0.5% cost) ==")
stats(closed, "BEFORE all_closed")
stats([r for r in closed if not r["sealed"]], "AFTER  drop_sealed_close")
stats([r for r in closed if r["sealed"]], "SEALED subset") if any(r["sealed"] for r in closed) else print("SEALED subset: n=0")
print("\n== sensitivity: intraday-touch removal (WRONG caliber for close-buy, reference only) ==")
stats([r for r in closed if r["touch"]], "TOUCH subset")
stats([r for r in closed if not r["touch"]], "AFTER  drop_touch")

print("\n== segments / yearly sealed counts (closed) ==")
for label, rs in [("2021-23", [r for r in closed if int(r["entry_date"][:4]) <= 2023]),
                  ("2024-26", [r for r in closed if int(r["entry_date"][:4]) >= 2024])]:
    stats(rs, label); print(f"  {label} sealed={sum(r['sealed'] for r in rs)} touch={sum(r['touch'] for r in rs)}")
for y in range(2021, 2027):
    rs = [r for r in closed if int(r["entry_date"][:4]) == y]
    if rs: print(f"year {y}: n={len(rs)} sealed={sum(r['sealed'] for r in rs)} touch={sum(r['touch'] for r in rs)} "
                 f"max_retC={max(r['retC'] for r in rs):.4%}")

print("\n== cost columns: seed0 terminal (slot chain, incl. open marked) before/after ==")
for tc in (0.0025, 0.005, 0.01):
    tb, ta, tt = terminal(tc), terminal(tc, "sealed"), terminal(tc, "touch")
    nets_b = [r["gross"] - tc for r in closed]
    nets_a = [r["gross"] - tc for r in closed if not r["sealed"]]
    print(f"cost={tc:.3%}: terminal_before={tb:.4f} after_drop_sealed={ta:.4f} diff={ta-tb:+.6f} "
          f"after_drop_touch_ref={tt:.4f} | trade net_mean before={st.mean(nets_b):+.6f} after={st.mean(nets_a):+.6f} "
          f"win before={sum(x>0 for x in nets_b)/len(nets_b):.4f} after={sum(x>0 for x in nets_a)/len(nets_a):.4f}")
print(f"reconcile terminal@0.5%={terminal(0.005):.6f} target5017_seed0=2.167650 diff={terminal(0.005)-2.167650:+.6f}")
print("formal_pass=0 DONE")
