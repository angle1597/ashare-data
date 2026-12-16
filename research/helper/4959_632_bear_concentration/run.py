#!/usr/bin/env python3
"""4959 632熊段13笔集中度审计。

机制一句：632熊段mean若由极少数大赢笔或同一入场簇撑起，则它更像事件簇的反弹红利而非可重复的选股能力，集中度审计就是拆开看这13笔到底靠谁。
只审计不调参、不改候选状态，formal_pass=0。
数据源：4953 regime_trades.csv，筛 candidate_id=632 且 regime=bear，
断言 n=13、mean@0.5% 与 +0.1043 对账（四舍五入4位）。
贡献占比分母=段内净收益和（net_ret_05 之和，含负笔抵扣）；
另报占正收益和比例作对照，避免净和分母被负笔缩小而夸大。
"""
import csv, collections, statistics
from pathlib import Path

SRC = Path.home() / "workspace/goals/goal-4/hidden_files/helper-1007-1216/4953_regime_ledger_rerun/regime_trades.csv"

rows = list(csv.DictReader(open(SRC, newline="")))
print(f"source={SRC}")
print(f"header={list(rows[0].keys())} total_rows={len(rows)}")
sub = [r for r in rows if r["candidate_id"] == "632" and r["regime"] == "bear"]
for r in sub:
    r["net"] = float(r["net_ret_05"]); r["r60f"] = float(r["r60"])
sub.sort(key=lambda r: r["entry_date"])
n = len(sub)
nets = [r["net"] for r in sub]
net_sum = sum(nets); mean = net_sum / n
print(f"filter candidate_id=632 regime=bear n={n}")
assert n == 13, n
print(f"mean@0.5%={mean:+.6f} rounded4={mean:+.4f} target=+0.1043 match={round(mean,4)==0.1043}")
assert round(mean, 4) == 0.1043
print(f"net_sum={net_sum:+.6f} median={statistics.median(nets):+.6f} "
      f"win={sum(x>0 for x in nets)}/{n} win_rate={sum(x>0 for x in nets)/n:.4f} "
      f"min={min(nets):+.6f} max={max(nets):+.6f} sd={statistics.stdev(nets):.6f}")

print("\n== 逐笔（按入场日）==")
for i, r in enumerate(sub, 1):
    print(f"{i:2d} {r['entry_date']} {r['code']} r60={r['r60f']:+.6f} net@0.5%={r['net']:+.6f} "
          f"share_of_net_sum={r['net']/net_sum:+.4f}")

print("\n== 入场年月计数与贡献 ==")
by_ym = collections.defaultdict(list)
for r in sub: by_ym[r["entry_date"][:7]].append(r)
for ym in sorted(by_ym):
    g = by_ym[ym]; s = sum(r["net"] for r in g)
    print(f"{ym} n={len(g)} codes={','.join(r['code'] for r in g)} sum={s:+.6f} "
          f"mean={s/len(g):+.6f} share_of_net_sum={s/net_sum:+.4f}")
by_y = collections.defaultdict(list)
for r in sub: by_y[r["entry_date"][:4]].append(r)
for y in sorted(by_y):
    g = by_y[y]; s = sum(r["net"] for r in g)
    print(f"year {y} n={len(g)} sum={s:+.6f} mean={s/len(g):+.6f} share_of_net_sum={s/net_sum:+.4f}")

print("\n== 代码重复计数 ==")
cnt = collections.Counter(r["code"] for r in sub)
print(f"unique_codes={len(cnt)} trades={n}")
for code, c in cnt.most_common():
    if c > 1:
        dates = ",".join(r["entry_date"] for r in sub if r["code"] == code)
        s = sum(r["net"] for r in sub if r["code"] == code)
        print(f"dup {code} count={c} dates={dates} sum={s:+.6f} share_of_net_sum={s/net_sum:+.4f}")
print(f"singleton_codes={sum(1 for c in cnt.values() if c==1)}")

print("\n== 收益贡献集中度（按net降序）==")
desc = sorted(sub, key=lambda r: -r["net"])
pos_sum = sum(x for x in nets if x > 0); neg_sum = sum(x for x in nets if x < 0)
print(f"pos_n={sum(x>0 for x in nets)} pos_sum={pos_sum:+.6f} neg_n={sum(x<0 for x in nets)} neg_sum={neg_sum:+.6f}")
cum = 0.0
for i, r in enumerate(desc, 1):
    cum += r["net"]
    print(f"rank{i:2d} {r['entry_date']} {r['code']} net={r['net']:+.6f} "
          f"share_of_net_sum={r['net']/net_sum:+.4f} cum_share_of_net_sum={cum/net_sum:+.4f} "
          f"share_of_pos_sum={r['net']/pos_sum:+.4f}")
for k in (1, 2, 3, 5):
    s = sum(r["net"] for r in desc[:k])
    print(f"top{k} sum={s:+.6f} share_of_net_sum={s/net_sum:.4f} share_of_pos_sum={s/pos_sum:.4f} "
          f"codes={','.join(r['code']+'@'+r['entry_date'] for r in desc[:k])}")

print("\n== 剔除敏感性 ==")
for k in (1, 2, 3):
    rest = [r["net"] for r in desc[k:]]
    print(f"ex_top{k} n={len(rest)} sum={sum(rest):+.6f} mean={sum(rest)/len(rest):+.6f} "
          f"median={statistics.median(rest):+.6f} win_rate={sum(x>0 for x in rest)/len(rest):.4f}")
# leave-one-out 全范围
loo = [(sum(nets)-r["net"])/(n-1) for r in sub]
worst = sub[loo.index(min(loo))]; best = sub[loo.index(max(loo))]
print(f"leave_one_out_mean min={min(loo):+.6f} (剔 {worst['code']}@{worst['entry_date']} net={worst['net']:+.6f}) "
      f"max={max(loo):+.6f} (剔 {best['code']}@{best['entry_date']} net={best['net']:+.6f})")
# 最大入场月簇剔除
ym_max = max(by_ym, key=lambda ym: sum(r["net"] for r in by_ym[ym]))
rest = [r["net"] for r in sub if r["entry_date"][:7] != ym_max]
print(f"ex_max_month {ym_max} (n_removed={len(by_ym[ym_max])}) n={len(rest)} "
      f"sum={sum(rest):+.6f} mean={sum(rest)/len(rest):+.6f}")
# 2024-02簇单列（若存在）
for ym in sorted(by_ym):
    if len(by_ym[ym]) >= 3:
        rest = [r["net"] for r in sub if r["entry_date"][:7] != ym]
        print(f"ex_month {ym} n_removed={len(by_ym[ym])} rest_n={len(rest)} rest_mean={sum(rest)/len(rest):+.6f}")

late = [r["net"] for r in sub if r["entry_date"] >= "2024-07-01"]
print(f"entry>=2024-07-01 n={len(late)} sum={sum(late):+.6f} mean={sum(late)/len(late):+.6f}")

print("\nformal_pass=0 audit_only=1 no_param_change=1 candidate_status_unchanged=1")
