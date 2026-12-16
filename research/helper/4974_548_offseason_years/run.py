#!/usr/bin/env python3
"""4974 548非披露季54笔逐年构成（续4969）。

机制一句：若4969非10-11月54笔的正mean/周t只靠某一年撑起，则「非披露季
不塌陷」只是单年偶发而非跨年可重复证据；逐年拆n/sum/mean/周t与月份构成，
再剔最大贡献年看残余是否仍为正，只审计不立过滤。

口径：复用4969——4953 regime_trades.csv，candidate_id=548 sideways 134笔，
非10-11月54笔，net_ret_05（net@0.5%）；周t=ISO年-周分组、周内等权mean、
t=周均值/(周sd(ddof=1)/sqrt(周数))，子样本跨月周只取子样本内笔。
逐年周数<3的周t标未核实（样本周太少，不作证据）。formal_pass=0，试验数1。
"""
import csv
import math
import statistics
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
    for r in rows:
        byw[wk(r)].append(float(r["net_ret_05"]))
    wmeans = [statistics.fmean(v) for v in byw.values()]
    wm = statistics.fmean(wmeans) if wmeans else float("nan")
    wsd = statistics.stdev(wmeans) if len(wmeans) > 1 else float("nan")
    wt = wm / (wsd / math.sqrt(len(wmeans))) if len(wmeans) > 1 else float("nan")
    return dict(n=len(rows), s=sum(rets), mean=statistics.fmean(rets),
                med=statistics.median(rets),
                wr=sum(1 for x in rets if x > 0),
                weeks=len(byw), wm=wm, wsd=wsd, wt=wt)


def wt_str(a):
    if a["weeks"] < 3:
        return f"周t={a['wt']:+.4f}(未核实:周数{a['weeks']}<3)"
    return f"周t={a['wt']:+.4f}"


def show(label, rows, total_sum=None):
    a = stats(rows)
    share = f" sum占54笔净和={a['s']/total_sum:.1%}" if total_sum else ""
    print(f"{label}: n={a['n']} sum={a['s']:+.6f}{share} mean={a['mean']:+.6f} "
          f"中位={a['med']:+.6f} 胜率={a['wr']}/{a['n']}({a['wr']/a['n']:.1%}) "
          f"周数={a['weeks']} 周均值={a['wm']:+.6f} {wt_str(a)}")
    return a


def main():
    rows = list(csv.DictReader(SRC.open()))
    all548 = [r for r in rows if r["candidate_id"] == "548"]
    side = [r for r in all548 if r["regime"] == "sideways"]
    out = [r for r in side if int(r["entry_date"][5:7]) not in (10, 11)]
    print(f"源台账总行数={len(rows)} 全548={len(all548)} sideways={len(side)} 非10-11月={len(out)}")
    assert len(all548) == 153 and len(side) == 134 and len(out) == 54

    print("\n== 4969锚点复现 ==")
    a = show("非10-11月54笔", out)
    print(f"锚点对账: mean={a['mean']:+.6f}(4969:+0.017169) 周t={a['wt']:+.4f}(4969:+2.7866) "
          f"sum={a['s']:+.6f} 中位={a['med']:+.6f} 胜率={a['wr']}/{a['n']} 周数={a['weeks']}")
    assert abs(a["mean"] - 0.017169) < 5e-7, a["mean"]
    assert abs(a["wt"] - 2.7866) < 5e-5, a["wt"]
    print("锚点断言通过")

    total = a["s"]
    years = sorted({int(r["entry_date"][:4]) for r in out})
    print("\n== 逐年构成（非10-11月54笔，net@0.5%）==")
    ystats = {}
    for y in years:
        yr = [r for r in out if int(r["entry_date"][:4]) == y]
        ystats[y] = show(str(y), yr, total_sum=total)
        mc = dict(sorted(Counter(int(r["entry_date"][5:7]) for r in yr).items()))
        print(f"  {y}月份构成={mc} 入场周={sorted({wk(r) for r in yr})}")
    print(f"逐年n合计={sum(v['n'] for v in ystats.values())} sum合计={sum(v['s'] for v in ystats.values()):+.6f} "
          f"份额合计={sum(v['s'] for v in ystats.values())/total:.1%} "
          f"mean为正年份={sum(1 for v in ystats.values() if v['mean']>0)}/{len(ystats)} "
          f"周数>=3年份={sum(1 for v in ystats.values() if v['weeks']>=3)}/{len(ystats)}")
    assert sum(v["n"] for v in ystats.values()) == 54
    assert abs(sum(v["s"] for v in ystats.values()) - total) < 1e-9

    ymax = max(ystats, key=lambda y: ystats[y]["s"])
    print(f"\n== 剔最大贡献年 ==")
    print(f"最大贡献年={ymax} sum={ystats[ymax]['s']:+.6f} 占54笔净和={ystats[ymax]['s']/total:.1%} "
          f"n={ystats[ymax]['n']}({ystats[ymax]['n']/54:.1%}笔数)")
    resid = [r for r in out if int(r["entry_date"][:4]) != ymax]
    show(f"剔{ymax}残余", resid, total_sum=total)
    # 附: 逐年剔除敏感性（只描述，不挑年）
    print("逐年剔除残余(描述):")
    for y in years:
        rr = [r for r in out if int(r["entry_date"][:4]) != y]
        show(f"  剔{y}", rr)

    print("\n== 月份总构成（54笔）==")
    for m in sorted({int(r["entry_date"][5:7]) for r in out}):
        mr = [r for r in out if int(r["entry_date"][5:7]) == m]
        show(f"{m}月", mr, total_sum=total)
        print(f"  {m}月逐年={dict(sorted(Counter(int(r['entry_date'][:4]) for r in mr).items()))}")
    print(f"月份分布={dict(sorted(Counter(int(r['entry_date'][5:7]) for r in out).items()))}")

    print("\nformal_pass=0 只审计不立过滤 试验数=1")


if __name__ == "__main__":
    main()
