#!/usr/bin/env python3
"""4969 548 披露季结构审计（续 4964）。

机制一句：548 是季报 epsTTM 负转正披露事件，若正漂移只在 10-11 月
Q3 披露季入场样本里、非 10-11 月样本 mean/周 t 塌陷，则证据是披露季
结构红利而非全年可重复信号；逐年占比看 59.7% 集中是跨年常态还是单年偶发。

口径对账（题面矛盾，先澄清再算）：
- 4964 sideways 134 笔中 10-11 月 80 笔 = 59.7%，故非 10-11 月 = 54 笔，
  不是题面所写 60 笔；60 笔是 4964 剔前 5 大周后的残余（60 笔/25 周），
  与非披露季是两个不同集合（脚本算二者交集对账）。
- 故按可核实定义做：sideways 内 10-11 月 vs 非 10-11 月；注意非 10-11 月
  含 4 月/8 月其他披露季入场，不能等同纯「非披露季」，另附
  4+8+10+11 月 vs 其余月份作对照。另附全 548（153 笔）同口径对照并标注。
- 周 t 同 4964：入场 ISO 年-周分组，周收益=该周（子样本内）net_ret_05
  等权 mean，周 t=周均值/(周 sd(ddof=1)/sqrt(周数))；跨月周在子样本内
  只取该子样本的笔。只审计不立过滤，formal_pass=0。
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
    wm = statistics.fmean(wmeans)
    wsd = statistics.stdev(wmeans) if len(wmeans) > 1 else float("nan")
    wt = wm / (wsd / math.sqrt(len(wmeans))) if len(wmeans) > 1 else float("nan")
    return dict(n=len(rows), s=sum(rets), mean=statistics.fmean(rets),
                med=statistics.median(rets),
                wr=sum(1 for x in rets if x > 0), sd=statistics.stdev(rets),
                weeks=len(byw), wm=wm, wsd=wsd, wt=wt,
                lo=min(rets), hi=max(rets),
                d0=min(r["entry_date"] for r in rows),
                d1=max(r["entry_date"] for r in rows))


def show(label, rows):
    a = stats(rows)
    print(f"{label}: n={a['n']} 入场{a['d0']}..{a['d1']} sum={a['s']:+.6f} "
          f"mean={a['mean']:+.6f} 中位={a['med']:+.6f} 胜率={a['wr']}/{a['n']}"
          f"({a['wr']/a['n']:.1%}) sd={a['sd']:.6f} min={a['lo']:+.6f} max={a['hi']:+.6f} "
          f"周数={a['weeks']} 周均值={a['wm']:+.6f} 周sd={a['wsd']:.6f} 周t={a['wt']:+.4f}")
    return a


def main():
    rows = list(csv.DictReader(SRC.open()))
    print(f"源台账总行数={len(rows)}")
    all548 = [r for r in rows if r["candidate_id"] == "548"]
    side = [r for r in all548 if r["regime"] == "sideways"]
    print(f"全548={len(all548)}笔 regime分布={dict(Counter(r['regime'] for r in all548))} "
          f"sideways={len(side)}笔")
    assert len(all548) == 153 and len(side) == 134

    def month(r):
        return int(r["entry_date"][5:7])

    in1011 = [r for r in side if month(r) in (10, 11)]
    out1011 = [r for r in side if month(r) not in (10, 11)]
    print("\n== 口径对账（题面 59.7% 与 60 笔）==")
    print(f"sideways 10-11月={len(in1011)}/{len(side)}={len(in1011)/len(side):.1%} "
          f"非10-11月={len(out1011)}笔（134-80=54，非60）")
    assert len(in1011) == 80 and len(out1011) == 54
    # 4964 剔前5大周残余 60 笔
    sizes = Counter(wk(r) for r in side)
    top5 = [w for w, _ in sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0]))[:5]]
    resid60 = [r for r in side if wk(r) not in set(top5)]
    inter = [r for r in resid60 if month(r) not in (10, 11)]
    print(f"4964前5大周={[(w, sizes[w]) for w in top5]} 剔后残余={len(resid60)}笔")
    print(f"残余60 ∩ 非10-11月54 = {len(inter)}笔；残余60中10-11月={len(resid60)-len(inter)}笔；"
          f"非10-11月54中属前5大周={len(out1011)-len(inter)}笔")
    assert len(resid60) == 60
    print("结论: 题面「非披露季60笔」口径矛盾——60是剔簇残余、非10-11月实为54笔，"
          "两集合仅部分重叠；以下按可核实定义（10-11 vs 非10-11）审计。")
    print(f"sideways月份分布={dict(sorted(Counter(month(r) for r in side).items()))}")
    print(f"非10-11月54笔月份分布={dict(sorted(Counter(month(r) for r in out1011).items()))}")
    print(f"全548月份分布={dict(sorted(Counter(month(r) for r in all548).items()))} "
          f"全548中10-11月={sum(1 for r in all548 if month(r) in (10,11))}笔"
          f"({sum(1 for r in all548 if month(r) in (10,11))/len(all548):.1%}) "
          f"非sideways中10-11月={sum(1 for r in all548 if r['regime']!='sideways' and month(r) in (10,11))}笔")

    print("\n== sideways 内 10-11月 vs 非10-11月（主口径，net@0.5%）==")
    a_all = show("sideways全134", side)
    a_in = show("10-11月", in1011)
    a_out = show("非10-11月", out1011)
    print(f"mean差(10-11减非)={a_in['mean']-a_out['mean']:+.6f} "
          f"周均值差={a_in['wm']-a_out['wm']:+.6f}（未算正式差t：簇相关+只审计）")
    print(f"净和占比: 10-11月sum占sideways净和={a_in['s']/a_all['s']:.1%} "
          f"非10-11月={a_out['s']/a_all['s']:.1%}")

    print("\n== 附对照A: sideways 披露季四月(4+8+10+11) vs 其余月份 ==")
    disc = [r for r in side if month(r) in (4, 8, 10, 11)]
    nondisc = [r for r in side if month(r) not in (4, 8, 10, 11)]
    show("4+8+10+11月", disc)
    show("其余月份(纯非披露季)", nondisc)
    print(f"其余月份分布={dict(sorted(Counter(month(r) for r in nondisc).items()))}")

    print("\n== 附对照B: 全548 同口径（标注：含bear15+bull4，非4964样本）==")
    show("全548", all548)
    show("全548 10-11月", [r for r in all548 if month(r) in (10, 11)])
    show("全548 非10-11月", [r for r in all548 if month(r) not in (10, 11)])

    print("\n== 逐年: sideways 10-11月占比稳定性 + 两组 mean ==")
    shares = []
    for y in sorted({int(r["entry_date"][:4]) for r in side}):
        yr = [r for r in side if int(r["entry_date"][:4]) == y]
        yi = [r for r in yr if month(r) in (10, 11)]
        yo = [r for r in yr if month(r) not in (10, 11)]
        share = len(yi) / len(yr)
        shares.append(share)
        def fmt(rs):
            if not rs:
                return "n=0"
            a = stats(rs)
            return (f"n={a['n']} mean={a['mean']:+.6f} 中位={a['med']:+.6f} "
                    f"胜率={a['wr']}/{a['n']} 周数={a['weeks']} 周t={a['wt']:+.4f}")
        print(f"{y}: 全{len(yr)}笔 10-11月{len(yi)}笔占比={share:.1%} | 10-11月 {fmt(yi)} | 非10-11月 {fmt(yo)}")
    print(f"逐年占比: min={min(shares):.1%} max={max(shares):.1%} "
          f"简单平均={statistics.fmean(shares):.1%} sd={statistics.stdev(shares):.1%} "
          f"加权(总)={len(in1011)/len(side):.1%}")
    print("\n== 逐年: 全548 10-11月占比（对照标注）==")
    for y in sorted({int(r["entry_date"][:4]) for r in all548}):
        yr = [r for r in all548 if int(r["entry_date"][:4]) == y]
        yi = [r for r in yr if month(r) in (10, 11)]
        print(f"{y}: 全{len(yr)}笔 10-11月{len(yi)}笔占比={len(yi)/len(yr):.1%} "
              f"regime={dict(Counter(r['regime'] for r in yr))}")

    print("\nformal_pass=0 只审计不立过滤（不立「只做10-11月/避开非披露季」规则）")


if __name__ == "__main__":
    main()
