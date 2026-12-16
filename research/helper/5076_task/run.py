#!/usr/bin/env python3
"""5076 价格门槛3/5/8元敏感性(62 seed0台账,formal_pass=0)。

台账无入场价字段,按 code+entry_date 从9年缓存取入场日收盘价,双口径并报:
  A) C         = cache_full5_9y.npz 的 C(粗调/复权收盘;台账 gross_r 与
                 C_exit/C_entry-1 逐笔吻合,引擎收益口径;原价>=3过滤疑似此口径)
  B) close_bs  = bs_aligned_9y.npz 的 close_bs(两小数、>=C,疑似未复权原始收盘;
                 与 data-3y 原始 close 的核对见 report,未完全核实,故双报不单选)
分档: <3 / [3,5) / [5,8) / >=8;门槛剔除: 保留价>=3 / >=5 / >=8 的子集。
指标: 笔数、净均/净中位(net_r_05,0.5%成本)、胜率、净和、入场ISO周等权周t
      (周内净均->周序列单样本t,5062口径;重叠持仓非独立,仅描述)。
剔除只是台账子集统计,不补位、不重选股、不重跑8槽引擎(真门槛变更会改变
候选与槽位占用,未核实)。formal_pass=0,审计项,不报过线。
"""
import csv, hashlib, math, os, statistics as st
from collections import defaultdict
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "5062_task", "ledger_62_seed0.csv")
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


print("ledger", os.path.normpath(LEDGER))
print("SHA cache_full5_9y", sha(P1))
print("SHA bs_aligned_9y", sha(P2))
d = np.load(P1); b = np.load(P2)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
assert [str(x)[:10] for x in b["days"]] == days and [str(s) for s in b["syms"]] == syms
di = {x: i for i, x in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
C = d["C"]; CB = b["close_bs"]  # npz lazy: load once, never index d["C"] in loop
print(f"panel {C.shape} {days[0]}..{days[-1]}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed" and r["net_r_05"] not in ("", None)]
print(f"rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")

miss = 0
for r in closed:
    r["net"] = float(r["net_r_05"]); r["gross"] = float(r["gross_r"])
    if r["entry_date"] not in di or r["exit_date"] not in di or r["code"] not in si:
        miss += 1; r["pC"] = r["pBS"] = float("nan"); continue
    i, j, k = di[r["entry_date"]], si[r["code"]], di[r["exit_date"]]
    r["pC"] = float(C[i, j]); r["pBS"] = float(CB[i, j])
    r["errC"] = abs(float(C[k, j]) / r["pC"] - 1 - r["gross"]) if r["pC"] > 0 else float("nan")
    r["errBS"] = abs(float(CB[k, j]) / r["pBS"] - 1 - r["gross"]) if r["pBS"] > 0 else float("nan")
ok = [r for r in closed if math.isfinite(r["pC"]) and r["pC"] > 0
      and math.isfinite(r["pBS"]) and r["pBS"] > 0]
print(f"price_matched={len(ok)}/{len(closed)} miss={miss}")
print(f"gross_reconcile C: med_err={st.median([r['errC'] for r in ok]):.3e} "
      f"max_err={max(r['errC'] for r in ok):.3e}")
print(f"gross_reconcile close_bs: med_err={st.median([r['errBS'] for r in ok]):.3e} "
      f"max_err={max(r['errBS'] for r in ok):.3e}")
for key in ("pC", "pBS"):
    ps = sorted(r[key] for r in ok)
    print(f"{key}: min={ps[0]:.4f} p25={ps[len(ps)//4]:.4f} med={st.median(ps):.4f} "
          f"p75={ps[3*len(ps)//4]:.4f} max={ps[-1]:.4f}")
ratio = [r["pC"] / r["pBS"] for r in ok]
print(f"C/close_bs: med={st.median(ratio):.6f} min={min(ratio):.6f} "
      f"share<0.99={sum(x < 0.99 for x in ratio)}/{len(ratio)}")


def stats(rs, label):
    if not rs:
        print(f"{label}: n=0"); return
    net = [r["net"] for r in rs]
    weeks = defaultdict(list)
    for r in rs:
        iso = date.fromisoformat(r["entry_date"]).isocalendar()
        weeks[(iso[0], iso[1])].append(r["net"])
    wm = [st.mean(v) for v in weeks.values()]
    wt = (st.mean(wm) / (st.stdev(wm) / math.sqrt(len(wm)))
          if len(wm) > 1 and st.stdev(wm) > 0 else float("nan"))
    print(f"{label}: n={len(net)} share={len(net)/len(ok):.4f} "
          f"net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"winrate={sum(x > 0 for x in net)/len(net):.4f} net_sum={sum(net):+.4f} "
          f"weeks={len(wm)} week_mean={st.mean(wm):+.6f} week_t={wt:+.4f} "
          f"ge10pct={sum(x >= 0.10 for x in net)} le-10pct={sum(x <= -0.10 for x in net)}")


BUCKETS = [("<3", lambda p: p < 3), ("3-5", lambda p: 3 <= p < 5),
           ("5-8", lambda p: 5 <= p < 8), (">=8", lambda p: p >= 8)]
for key, name in (("pC", "A_C_adjusted"), ("pBS", "B_close_bs")):
    print(f"\n== {name} buckets ==")
    for lab, f in BUCKETS:
        stats([r for r in ok if f(r[key])], f"{name} bucket {lab}")
    stats(ok, f"{name} ALL")
    print(f"== {name} thresholds (keep price>=thr, ledger subset, no refill) ==")
    for thr in (3, 5, 8):
        stats([r for r in ok if r[key] >= thr], f"{name} keep>={thr}")
        stats([r for r in ok if r[key] < thr], f"{name} drop<{thr}")

# cross-tab of bucket assignment between the two price definitions
def bucket(p):
    return "<3" if p < 3 else "3-5" if p < 5 else "5-8" if p < 8 else ">=8"
ct = defaultdict(int)
for r in ok:
    ct[(bucket(r["pC"]), bucket(r["pBS"]))] += 1
print("\ncrosstab (C_bucket, close_bs_bucket):", dict(sorted(ct.items())))
print(f"bucket_disagree={sum(v for (a, bb), v in ct.items() if a != bb)}/{len(ok)}")

# segments for threshold subsets (entry-year halves, descriptive)
print("\n== segments keep>=5 / keep>=8 (A_C) ==")
for thr in (5, 8):
    sub = [r for r in ok if r["pC"] >= thr]
    stats([r for r in sub if int(r["entry_date"][:4]) <= 2023], f"A keep>={thr} 2021-23")
    stats([r for r in sub if int(r["entry_date"][:4]) >= 2024], f"A keep>={thr} 2024-26")
    stats([r for r in sub if int(r["entry_date"][:4]) == 2026], f"A keep>={thr} 2026")

net = [r["net"] for r in ok]
print(f"\nreconcile: closed={len(ok)} net_mean={st.mean(net):.6f} net_med={st.median(net):.6f} "
      f"win={sum(x > 0 for x in net)/len(net):.4f} (5062: 913 / 0.009518 / -0.000246 / 0.4984)")
print("formal_pass=0")
