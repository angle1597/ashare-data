#!/usr/bin/env python3
"""5023 62台账逐年审计(续5017): seed0 913已平仓按入场年笔数/净均/周t/胜率+两段,
判2026段0.8494走弱是笔数密度还是单笔构成. formal_pass=0审计项,不改候选状态.

口径注: 5017的逐年/两段终值(如2026=0.8494)是30种子在各独立窗口(新资金)重跑的
终值中位, 不是seed0台账的段收益; 本脚本台账分解(seed0, 入场年分组)只能判构成
方向, 不能逐位分解0.8494. 周t: 按入场ISO周等权(周内笔净收益均值)再对周序列
做单样本t, 持仓重叠使周序列非独立, t仅描述性.
"""
import csv, datetime, math, pathlib, statistics, sys
from collections import defaultdict

CANDIDATES = [
    pathlib.Path(__file__).parent / "ledger_62_seed0.csv",
    pathlib.Path(__file__).parent.parent / "5017_62_ledger_export" / "ledger_62_seed0.csv",
    pathlib.Path.home() / "workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv",
]
src = next((p for p in CANDIDATES if p.exists()), None)
if src is None:
    print("HOLD ledger_62_seed0.csv not found in", [str(p) for p in CANDIDATES]); sys.exit(2)
print("LEDGER_SRC", src, "bytes", src.stat().st_size)
rows = list(csv.DictReader(open(src)))
closed = [r for r in rows if r["status"] == "closed"]
open_ = [r for r in rows if r["status"] != "closed"]
for r in closed:
    r["net"] = float(r["net_r_05"]); r["gross"] = float(r["gross_r"])
    r["entry"] = datetime.date.fromisoformat(r["entry_date"])
    r["exit"] = datetime.date.fromisoformat(r["exit_date"])
    r["week"] = r["entry"].isocalendar()[:2]
print(f"ROWS total={len(rows)} closed={len(closed)} open_excluded={len(open_)}")
net = [r["net"] for r in closed]
print(f"RECONCILE5017 net_mean={statistics.mean(net):.6f} net_med={statistics.median(net):.6f} "
      f"win={sum(x>0 for x in net)/len(net):.4f} gross_mean={statistics.mean([r['gross'] for r in closed]):.6f} "
      f"entry_weeks={len({r['week'] for r in closed})} entry_days={len({r['entry'] for r in closed})} "
      f"unique_codes={len({r['code'] for r in closed})} (5017: 913/0.009518/-0.000246/0.4984/0.014518/262/614/557)")
print(f"ENTRY_SPAN {min(r['entry'] for r in closed)}..{max(r['entry'] for r in closed)} "
      f"EXIT_SPAN {min(r['exit'] for r in closed)}..{max(r['exit'] for r in closed)}")

# 窗口暴露(5017口径): 全窗2021-01-04..2026-11-30; 逐年窗同5017 seg定义
BOUNDS = {2021: ("2021-01-04", "2021-12-31"), 2022: ("2022-01-01", "2022-12-31"),
          2023: ("2023-01-01", "2023-12-31"), 2024: ("2024-01-01", "2024-12-31"),
          2025: ("2025-01-01", "2025-12-31"), 2026: ("2026-01-01", "2026-11-30")}

def stats(rs, label, expo_years=None):
    n = len(rs); xs = [r["net"] for r in rs]
    wk = defaultdict(list)
    for r in rs: wk[r["week"]].append(r["net"])
    wmeans = [statistics.mean(v) for v in wk.values()]
    if len(wmeans) > 1 and statistics.pstdev(wmeans) > 0:
        wt = statistics.mean(wmeans) / (statistics.stdev(wmeans) / math.sqrt(len(wmeans)))
    else:
        wt = float("nan")
    wins = [x for x in xs if x > 0]; losses = [x for x in xs if x <= 0]
    d = dict(label=label, n=n, weeks=len(wk), entry_days=len({r["entry"] for r in rs}),
             net_mean=statistics.mean(xs), net_med=statistics.median(xs),
             win=len(wins)/n, gross_mean=statistics.mean([r["gross"] for r in rs]),
             sum_net=sum(xs), week_mean=statistics.mean(wmeans), week_t=wt,
             avg_win=statistics.mean(wins) if wins else float("nan"),
             avg_loss=statistics.mean(losses) if losses else float("nan"),
             tail_down=sum(x <= -0.10 for x in xs)/n, tail_up=sum(x >= 0.10 for x in xs)/n,
             tail_up20=sum(x >= 0.20 for x in xs)/n,
             defer=sum(int(r["defer_days"] or 0) > 0 for r in rs),
             mean_hold=statistics.mean([int(r["hold_days"]) for r in rs]),
             mean_cand=statistics.mean([int(r["cand_prev_day"]) for r in rs]))
    expo = f" n_per_year_expo={n/expo_years:.1f}" if expo_years else ""
    print(f"{label} n={n} share={n/len(closed):.3f}{expo} weeks={d['weeks']} entry_days={d['entry_days']} "
          f"n_per_week={n/d['weeks']:.2f} net_mean={d['net_mean']:+.6f} net_med={d['net_med']:+.6f} "
          f"win={d['win']:.4f} gross_mean={d['gross_mean']:+.6f} sum_net={d['sum_net']:+.4f} "
          f"week_mean={d['week_mean']:+.6f} week_t={wt:+.3f} avg_win={d['avg_win']:+.4f} avg_loss={d['avg_loss']:+.4f} "
          f"le-10%={d['tail_down']:.3f} ge+10%={d['tail_up']:.3f} ge+20%={d['tail_up20']:.3f} "
          f"defer={d['defer']} mean_hold={d['mean_hold']:.2f} mean_cand_prev={d['mean_cand']:.2f}")
    return d

print("\n-- BY_ENTRY_YEAR (primary) --")
yr = {}
for y in range(2021, 2027):
    a, b = BOUNDS[y]
    expo = (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days / 365.25
    yr[y] = stats([r for r in closed if r["entry"].year == y], f"YEAR {y}", expo)

print("\n-- TWO_SEGMENTS entry-year (5017 seg bounds: 2021-23 / 2024-26) --")
seg1 = stats([r for r in closed if r["entry"].year <= 2023], "SEG 2021-23")
seg2 = stats([r for r in closed if r["entry"].year >= 2024], "SEG 2024-26")

print("\n-- 2026 vs PRIOR --")
prior = stats([r for r in closed if r["entry"].year <= 2025], "PRIOR 2021-25")
stats([r for r in closed if r["entry"].year <= 2024], "PRIOR_EX2025 2021-24")
y26, y25 = yr[2026], yr[2025]
# 密度: 按窗口暴露年化笔数; 2021-25暴露=2021-01-04..2025-12-31
expo_prior = (datetime.date(2025, 12, 31) - datetime.date(2021, 1, 4)).days / 365.25
expo_26 = (datetime.date(2026, 11, 30) - datetime.date(2026, 1, 1)).days / 365.25
print(f"DENSITY n_per_expo_year prior2021-25={prior['n']/expo_prior:.1f} 2025={y25['n']:.0f} "
      f"2026={y26['n']/expo_26:.1f} ratio26_vs_prior={(y26['n']/expo_26)/(prior['n']/expo_prior):.3f} "
      f"weeks_per_expo_year prior={prior['weeks']/expo_prior:.1f} 2026={y26['weeks']/expo_26:.1f} "
      f"n_per_week prior={prior['n']/prior['weeks']:.2f} 2026={y26['n']/y26['weeks']:.2f}")
print(f"PER_TRADE net_mean prior={prior['net_mean']:+.6f} 2025={y25['net_mean']:+.6f} 2026={y26['net_mean']:+.6f} "
      f"diff26-prior={y26['net_mean']-prior['net_mean']:+.6f} win prior={prior['win']:.4f} 2026={y26['win']:.4f} "
      f"avg_win prior={prior['avg_win']:+.4f} 2026={y26['avg_win']:+.4f} avg_loss prior={prior['avg_loss']:+.4f} 2026={y26['avg_loss']:+.4f}")
# 算术分解(非复利): sum_net = n * net_mean; 反事实
print(f"DECOMP sum_net2026={y26['sum_net']:+.4f} = n{y26['n']} x mean{y26['net_mean']:+.6f}; "
      f"counterfactual_same_n_prior_mean={y26['n']*prior['net_mean']:+.4f}; "
      f"counterfactual_prior_density_n={prior['n']/expo_prior*expo_26:.0f} x mean2026={prior['n']/expo_prior*expo_26*y26['net_mean']:+.4f}")
# 2026逐月笔数/净均(看是否集中某段)
print("\n-- 2026 BY ENTRY MONTH --")
for m in range(1, 13):
    rs = [r for r in closed if r["entry"].year == 2026 and r["entry"].month == m]
    if rs:
        xs = [r["net"] for r in rs]
        print(f"2026-{m:02d} n={len(rs)} net_mean={statistics.mean(xs):+.6f} win={sum(x>0 for x in xs)/len(xs):.3f} sum_net={sum(xs):+.4f}")
    else:
        print(f"2026-{m:02d} n=0")

print("\n-- SENSITIVITY BY_EXIT_YEAR --")
for y in range(2021, 2027):
    rs = [r for r in closed if r["exit"].year == y]
    if rs: stats(rs, f"EXIT_YEAR {y}")
print("formal_pass=0")
