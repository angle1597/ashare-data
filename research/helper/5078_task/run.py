#!/usr/bin/env python3
"""5078 开盘价vs收盘价成交假设对比(62 seed0台账,formal_pass=0)。

台账 ../5062_task/ledger_62_seed0.csv(已平仓913笔,沿5062)。
价格: ~/workspace/18w-work/data/cache_full5_9y.npz 的 O/C(粗调/复权开/收,
      同一复权尺度;台账 gross_r 与 C_exit/C_entry-1 逐笔对账,见5062/5076)。
四组合(同一批913笔、同一入场/出场日期,只换成交价,不重选股/不重跑8槽引擎):
  CC 入场日收盘买/出场日收盘卖(台账原口径,基准对账)
  OC 入场日开盘买/出场日收盘卖(主对比)
  CO 入场日收盘买/出场日开盘卖(出场开盘敏感性)
  OO 入场日开盘买/出场日开盘卖(双开盘敏感性)
净收益 = 毛收益 - 0.005(台账 net_r_05 约定,逐笔核对);另报0.25%/1%净均(平移)。
指标: 净均/净中位/胜率/净和/入场ISO周等权周t(周内净均->周序列单样本t,
      5062口径;重叠持仓非独立,仅描述)、配对差(逐笔t+周配对t)、
      两段2021-23/2024-26、逐年、cap_ent加权净均(敏感性)。
可执行性计数: 入场开盘相对前收>=+9.8%(疑似涨停开盘,买入排队风险)、
      出场开盘相对前收<=-9.8%(疑似跌停开盘,卖出排队风险)、
      入场收盘相对前收>=+9.8%(原口径对照);O/C缺失与异常比值计数。
注意: 入场日为T+1(信号T日收盘后已知),入场开盘买时点上可执行;
      但候选/爆发日/槽位均按原收盘口径冻结,真改开盘成交的补位与终值未核实。
formal_pass=0,审计项,不报过线。
"""
import csv, hashlib, math, os, statistics as st
from collections import defaultdict
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


print("ledger", os.path.normpath(LEDGER))
print("SHA cache_full5_9y", sha(P1))
d = np.load(P1)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
di = {x: i for i, x in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
O = d["O"]; C = d["C"]; H = d["H"]; L = d["L"]
print(f"panel {C.shape} {days[0]}..{days[-1]} keys={list(d.files)}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed" and r["net_r_05"] not in ("", None)]
print(f"rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")

miss = 0
for r in closed:
    r["net_led"] = float(r["net_r_05"]); r["gross_led"] = float(r["gross_r"])
    r["cap"] = float(r["cap_ent"]) if r["cap_ent"] not in ("", None) else float("nan")
    if r["entry_date"] not in di or r["exit_date"] not in di or r["code"] not in si:
        miss += 1; continue
    i, j, k = di[r["entry_date"]], si[r["code"]], di[r["exit_date"]]
    r["o_ent"], r["c_ent"] = float(O[i, j]), float(C[i, j])
    r["o_exit"], r["c_exit"] = float(O[k, j]), float(C[k, j])
    r["c_prev_ent"] = float(C[i - 1, j]) if i > 0 else float("nan")
    r["c_prev_exit"] = float(C[k - 1, j]) if k > 0 else float("nan")
    r["h_ent"], r["l_ent"] = float(H[i, j]), float(L[i, j])
    r["h_exit"], r["l_exit"] = float(H[k, j]), float(L[k, j])

ok = [r for r in closed
      if all(math.isfinite(r.get(x, float("nan"))) and r[x] > 0
             for x in ("o_ent", "c_ent", "o_exit", "c_exit"))]
print(f"price_matched={len(ok)}/{len(closed)} miss_key={miss} "
      f"bad_price={len(closed)-len(ok)-miss}")

COMBOS = {
    "CC_close_buy_close_sell": lambda r: r["c_exit"] / r["c_ent"] - 1,
    "OC_open_buy_close_sell": lambda r: r["c_exit"] / r["o_ent"] - 1,
    "CO_close_buy_open_sell": lambda r: r["o_exit"] / r["c_ent"] - 1,
    "OO_open_buy_open_sell": lambda r: r["o_exit"] / r["o_ent"] - 1,
}
for r in ok:
    for name, f in COMBOS.items():
        r[name] = f(r) - 0.005  # net, 0.5% cost

# reconciliation vs ledger
err_g = [abs((r["CC_close_buy_close_sell"] + 0.005) - r["gross_led"]) for r in ok]
err_n = [abs(r["CC_close_buy_close_sell"] - r["net_led"]) for r in ok]
err_cost = [abs((r["gross_led"] - r["net_led"]) - 0.005) for r in ok]
print(f"reconcile CC vs ledger gross: med_err={st.median(err_g):.3e} max_err={max(err_g):.3e}")
print(f"reconcile CC vs ledger net  : med_err={st.median(err_n):.3e} max_err={max(err_n):.3e}")
print(f"ledger gross-net-0.005 max_err={max(err_cost):.3e}")


def week_t(rs, key):
    weeks = defaultdict(list)
    for r in rs:
        iso = date.fromisoformat(r["entry_date"]).isocalendar()
        weeks[(iso[0], iso[1])].append(r[key])
    wm = [st.mean(v) for v in weeks.values()]
    if len(wm) < 2 or st.stdev(wm) == 0:
        return len(wm), float("nan"), float("nan")
    return len(wm), st.mean(wm), st.mean(wm) / (st.stdev(wm) / math.sqrt(len(wm)))


def stats(rs, key, label):
    if not rs:
        print(f"{label}: n=0"); return
    net = [r[key] for r in rs]
    nw, wmean, wt = week_t(rs, key)
    capw = (sum(r["cap"] * r[key] for r in rs) / sum(r["cap"] for r in rs)
            if all(math.isfinite(r["cap"]) for r in rs) else float("nan"))
    print(f"{label}: n={len(net)} net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"winrate={sum(x > 0 for x in net)/len(net):.4f} net_sum={sum(net):+.4f} "
          f"weeks={nw} week_mean={wmean:+.6f} week_t={wt:+.4f} "
          f"ge10pct={sum(x >= 0.10 for x in net)} le-10pct={sum(x <= -0.10 for x in net)} "
          f"capw_mean={capw:+.6f} "
          f"net_mean_cost025={st.mean(net)+0.0025:+.6f} net_mean_cost100={st.mean(net)-0.005:+.6f}")


print("\n== four combos, full period, cost 0.5% ==")
for name in COMBOS:
    stats(ok, name, name)

print("\n== paired diff vs CC (per-trade and entry-week paired) ==")
for name in COMBOS:
    if name.startswith("CC"):
        continue
    for r in ok:
        r["diff"] = r[name] - r["CC_close_buy_close_sell"]
    diffs = [r["diff"] for r in ok]
    t_trade = st.mean(diffs) / (st.stdev(diffs) / math.sqrt(len(diffs)))
    nw, wmean, wt = week_t(ok, "diff")
    print(f"{name}-CC: diff_mean={st.mean(diffs):+.6f} diff_med={st.median(diffs):+.6f} "
          f"share_better={sum(x > 0 for x in diffs)/len(diffs):.4f} "
          f"trade_t={t_trade:+.4f} weeks={nw} week_diff_mean={wmean:+.6f} week_paired_t={wt:+.4f} "
          f"diff_p10={sorted(diffs)[len(diffs)//10]:+.6f} diff_p90={sorted(diffs)[9*len(diffs)//10]:+.6f}")

# decomposition: entry-day intraday and exit-day intraday
ent_intra = [r["c_ent"] / r["o_ent"] - 1 for r in ok]     # OC gains this vs CC (approx, scaled)
exit_intra = [r["c_exit"] / r["o_exit"] - 1 for r in ok]  # CO loses this vs CC (approx, scaled)
ent_gap = [r["o_ent"] / r["c_prev_ent"] - 1 for r in ok if r["c_prev_ent"] > 0]
exit_gap = [r["o_exit"] / r["c_prev_exit"] - 1 for r in ok if r["c_prev_exit"] > 0]
for lab, xs in (("entry_day_C_over_O-1", ent_intra), ("exit_day_C_over_O-1", exit_intra),
                ("entry_open_gap_vs_prevC", ent_gap), ("exit_open_gap_vs_prevC", exit_gap)):
    s = sorted(xs)
    print(f"{lab}: n={len(xs)} mean={st.mean(xs):+.6f} med={st.median(xs):+.6f} "
          f"p10={s[len(s)//10]:+.6f} p90={s[9*len(s)//10]:+.6f} "
          f"share_pos={sum(x > 0 for x in xs)/len(xs):.4f}")

print("\n== executability counts (open vs prev close) ==")
def cnt(pred):
    return sum(1 for r in ok if pred(r))
print(f"entry_open_gap>=+9.8%: {cnt(lambda r: r['o_ent']/r['c_prev_ent']-1 >= 0.098)}/{len(ok)}")
print(f"entry_open_gap>=+9.5%: {cnt(lambda r: r['o_ent']/r['c_prev_ent']-1 >= 0.095)}/{len(ok)}")
print(f"entry_close_gap>=+9.8% (CC baseline): {cnt(lambda r: r['c_ent']/r['c_prev_ent']-1 >= 0.098)}/{len(ok)}")
print(f"exit_open_gap<=-9.8%: {cnt(lambda r: r['o_exit']/r['c_prev_exit']-1 <= -0.098)}/{len(ok)}")
print(f"exit_open_gap<=-9.5%: {cnt(lambda r: r['o_exit']/r['c_prev_exit']-1 <= -0.095)}/{len(ok)}")
print(f"exit_close_gap<=-9.8% (CC baseline): {cnt(lambda r: r['c_exit']/r['c_prev_exit']-1 <= -0.098)}/{len(ok)}")
print(f"entry_day_O_eq_H_eq_L: {cnt(lambda r: r['o_ent']==r['h_ent']==r['l_ent'])}/{len(ok)}")
print(f"exit_day_O_eq_H_eq_L: {cnt(lambda r: r['o_exit']==r['h_exit']==r['l_exit'])}/{len(ok)}")
print(f"abs(entry_open_gap)>25%: {cnt(lambda r: abs(r['o_ent']/r['c_prev_ent']-1) > 0.25)}/{len(ok)}")
print(f"abs(exit_open_gap)>25%: {cnt(lambda r: abs(r['o_exit']/r['c_prev_exit']-1) > 0.25)}/{len(ok)}")

print("\n== segments 2021-23 / 2024-26 / 2026 (entry year) ==")
for lab, rs in (("2021-23", [r for r in ok if int(r["entry_date"][:4]) <= 2023]),
                ("2024-26", [r for r in ok if int(r["entry_date"][:4]) >= 2024]),
                ("2026", [r for r in ok if int(r["entry_date"][:4]) == 2026])):
    for name in COMBOS:
        stats(rs, name, f"{lab} {name}")

print("\n== by entry year ==")
for y in sorted({int(r["entry_date"][:4]) for r in ok}):
    rs = [r for r in ok if int(r["entry_date"][:4]) == y]
    for name in COMBOS:
        stats(rs, name, f"{y} {name}")

print("\nformal_pass=0")
