#!/usr/bin/env python3
"""4979 548非10-11月4月9笔集中度审计（续4974）。

机制一句：4974见4月9笔占54笔净和41.9%；若该月份集中只靠单笔撑起，则
「4月强」是单笔偶发而非月份结构；逐年/代码拆9笔、剔top1看4月残余、
剔4月看余45笔mean/周t，只审计不立过滤。

口径同4974：4953 regime_trades.csv，548 sideways非10-11月54笔，
net_ret_05；周t=ISO年-周、周内等权mean、t=周均值/(周sd(ddof=1)/sqrt(周数))，
子样本跨月周只取子样本内笔；周数<3周t标未核实。formal_pass=0，试验数1。
"""
import csv, math, statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

SRC = Path.home() / "workspace/goals/goal-4/hidden_files/helper-1007-1216/4953_regime_ledger_rerun/regime_trades.csv"

def wk(r):
    iso = date.fromisoformat(r["entry_date"]).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"

def stats(rows):
    rets = [float(r["net_ret_05"]) for r in rows]
    byw = defaultdict(list)
    for r in rows: byw[wk(r)].append(float(r["net_ret_05"]))
    wmeans = [statistics.fmean(v) for v in byw.values()]
    wm = statistics.fmean(wmeans) if wmeans else float("nan")
    wsd = statistics.stdev(wmeans) if len(wmeans) > 1 else float("nan")
    wt = wm / (wsd / math.sqrt(len(wmeans))) if len(wmeans) > 1 else float("nan")
    return dict(n=len(rows), s=sum(rets), mean=statistics.fmean(rets),
                med=statistics.median(rets), wr=sum(1 for x in rets if x > 0),
                weeks=len(byw), wm=wm, wt=wt)

def show(label, rows, total=None):
    a = stats(rows)
    share = f" 占54笔净和={a['s']/total:.1%}" if total else ""
    wt = f"周t={a['wt']:+.4f}" + (f"(未核实:周数{a['weeks']}<3)" if a["weeks"] < 3 else "")
    print(f"{label}: n={a['n']} sum={a['s']:+.6f}{share} mean={a['mean']:+.6f} "
          f"中位={a['med']:+.6f} 胜率={a['wr']}/{a['n']}({a['wr']/a['n']:.1%}) "
          f"周数={a['weeks']} 周均值={a['wm']:+.6f} {wt}")
    return a

def main():
    rows = list(csv.DictReader(SRC.open()))
    all548 = [r for r in rows if r["candidate_id"] == "548"]
    side = [r for r in all548 if r["regime"] == "sideways"]
    out = [r for r in side if int(r["entry_date"][5:7]) not in (10, 11)]
    apr = [r for r in out if int(r["entry_date"][5:7]) == 4]
    rest = [r for r in out if int(r["entry_date"][5:7]) != 4]
    print(f"源台账总行数={len(rows)} 全548={len(all548)} sideways={len(side)} 非10-11月={len(out)} 4月={len(apr)} 余={len(rest)}")
    assert (len(all548), len(side), len(out), len(apr), len(rest)) == (153, 134, 54, 9, 45)

    print("\n== 4974锚点复现 ==")
    a54 = show("非10-11月54笔", out)
    print(f"锚点对账: mean={a54['mean']:+.6f}(4974:+0.017169) 周t={a54['wt']:+.4f}(4974:+2.7866) "
          f"sum={a54['s']:+.6f} 中位={a54['med']:+.6f} 胜率={a54['wr']}/{a54['n']} 周数={a54['weeks']}")
    assert abs(a54["mean"] - 0.017169) < 5e-7 and abs(a54["wt"] - 2.7866) < 5e-5
    print("锚点断言通过")
    total = a54["s"]

    print("\n== 4月9笔总览 ==")
    aapr = show("4月9笔", apr, total)
    assert abs(aapr["s"] - 0.388308) < 5e-7 and abs(aapr["s"]/total - 0.419) < 5e-4

    print("\n== 4月9笔逐笔（按net降序）==")
    apr_sorted = sorted(apr, key=lambda r: float(r["net_ret_05"]), reverse=True)
    cum = 0.0
    for i, r in enumerate(apr_sorted, 1):
        v = float(r["net_ret_05"]); cum += v
        print(f"top{i}: code={r['code']} entry={r['entry_date']} 周={wk(r)} net={v:+.6f} "
              f"占4月sum={v/aapr['s']:.1%} 占54笔净和={v/total:.1%} 累计占4月={cum/aapr['s']:.1%}")
    codes = Counter(r["code"] for r in apr)
    print(f"代码去重={len(codes)}/9 重复代码={ {c:n for c,n in codes.items() if n>1} or '无' }")
    print(f"正笔数={sum(1 for r in apr if float(r['net_ret_05'])>0)}/9 负笔={[ (r['code'],r['entry_date'],float(r['net_ret_05'])) for r in apr if float(r['net_ret_05'])<=0 ]}")

    print("\n== 4月9笔逐年 ==")
    for y in sorted({int(r["entry_date"][:4]) for r in apr}):
        yr = [r for r in apr if int(r["entry_date"][:4]) == y]
        ay = show(f"{y}年4月", yr, total)
        print(f"  占4月sum={ay['s']/aapr['s']:.1%} 代码={[r['code'] for r in sorted(yr, key=lambda r: r['entry_date'])]} "
              f"日期={[r['entry_date'] for r in sorted(yr, key=lambda r: r['entry_date'])]} 周={sorted({wk(r) for r in yr})}")

    print("\n== 剔top1 / top2（描述，不挑笔）==")
    for k in (1, 2, 3):
        resid_apr = apr_sorted[k:]
        show(f"4月剔top{k}残余", resid_apr, total)
        print(f"  残余占4月sum={stats(resid_apr)['s']/aapr['s']:.1%}")
    top1 = apr_sorted[0]
    print(f"top1={top1['code']} {top1['entry_date']} net={float(top1['net_ret_05']):+.6f} "
          f"占4月sum={float(top1['net_ret_05'])/aapr['s']:.1%} 占54笔净和={float(top1['net_ret_05'])/total:.1%}")
    # 54笔剔top1（全样本敏感性）
    show("54笔剔4月top1", [r for r in out if r is not top1])

    print("\n== 剔4月后余45笔 ==")
    arest = show("余45笔(5/7/8/9月)", rest, total)
    print(f"月份构成={dict(sorted(Counter(int(r['entry_date'][5:7]) for r in rest).items()))} "
          f"逐年={dict(sorted(Counter(int(r['entry_date'][:4]) for r in rest).items()))}")
    assert abs(aapr["s"] + arest["s"] - total) < 1e-9
    print(f"对账: 4月sum{aapr['s']:+.6f}+余45sum{arest['s']:+.6f}={aapr['s']+arest['s']:+.6f} vs 54笔{total:+.6f}")

    print("\nformal_pass=0 只审计不立过滤 试验数=1")

if __name__ == "__main__":
    main()
