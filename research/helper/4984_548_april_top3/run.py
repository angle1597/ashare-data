#!/usr/bin/env python3
"""4984 548 4月top3大笔年份/代码审计（续4979）。

机制一句：4979见4月top3占4月sum 74.8%；若非披露季54笔证据剔掉这3笔后
mean/周t塌陷，则该证据由少数大笔撑起、不可读作月份/季节结构；只审计不立过滤。
注：TODO原文「剔top3后54笔」算术上应为54-3=51笔，本脚本按51笔算并明示。

口径同4979：4953 regime_trades.csv，548 sideways非10-11月54笔，net_ret_05
（=毛收益-0.005，4948对账）；成本档由平移导出：0.25%档+0.0025、1%档-0.005。
周t=ISO年-周、周内等权mean、t=周均值/(周sd(ddof=1)/sqrt(周数))，子样本只取
子样本内笔；周数<3周t标未核实。formal_pass=0，试验数=1，只审计。
"""
import csv, hashlib, math, statistics
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

SRC = Path.home() / "workspace/goals/goal-4/hidden_files/helper-1007-1216/4953_regime_ledger_rerun/regime_trades.csv"

def wk(r):
    iso = date.fromisoformat(r["entry_date"]).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"

def stats(rows, shift=0.0):
    rets = [float(r["net_ret_05"]) + shift for r in rows]
    byw = defaultdict(list)
    for r in rows: byw[wk(r)].append(float(r["net_ret_05"]) + shift)
    wmeans = [statistics.fmean(v) for v in byw.values()]
    wm = statistics.fmean(wmeans) if wmeans else float("nan")
    wsd = statistics.stdev(wmeans) if len(wmeans) > 1 else float("nan")
    wt = wm / (wsd / math.sqrt(len(wmeans))) if len(wmeans) > 1 and wsd > 0 else float("nan")
    return dict(n=len(rows), s=sum(rets), mean=statistics.fmean(rets) if rets else float("nan"),
                med=statistics.median(rets) if rets else float("nan"),
                wr=sum(1 for x in rets if x > 0), weeks=len(byw), wm=wm, wt=wt)

def show(label, rows, total=None, shift=0.0):
    a = stats(rows, shift)
    share = f" 占54笔净和={a['s']/total:.1%}" if total else ""
    wt = f"周t={a['wt']:+.4f}" + (f"(未核实:周数{a['weeks']}<3)" if a["weeks"] < 3 else "")
    print(f"{label}: n={a['n']} sum={a['s']:+.6f}{share} mean={a['mean']:+.6f} "
          f"中位={a['med']:+.6f} 胜率={a['wr']}/{a['n']}({a['wr']/a['n']:.1%}) "
          f"周数={a['weeks']} 周均值={a['wm']:+.6f} {wt}")
    return a

def main():
    raw = SRC.read_bytes()
    print(f"源台账={SRC}")
    print(f"源台账sha256={hashlib.sha256(raw).hexdigest()} bytes={len(raw)}")
    rows = list(csv.DictReader(SRC.open()))
    all548 = [r for r in rows if r["candidate_id"] == "548"]
    side = [r for r in all548 if r["regime"] == "sideways"]
    out = [r for r in side if int(r["entry_date"][5:7]) not in (10, 11)]
    apr = [r for r in out if int(r["entry_date"][5:7]) == 4]
    rest = [r for r in out if int(r["entry_date"][5:7]) != 4]
    print(f"漏斗: 源台账总行数={len(rows)} 全548={len(all548)} sideways={len(side)} 非10-11月={len(out)} 4月={len(apr)} 余45={len(rest)}")
    assert (len(all548), len(side), len(out), len(apr), len(rest)) == (153, 134, 54, 9, 45)

    print("\n== 4979锚点复现 ==")
    a54 = show("非10-11月54笔", out)
    aapr = show("4月9笔", apr, a54["s"])
    assert abs(a54["mean"] - 0.017169) < 5e-7 and abs(a54["wt"] - 2.7866) < 5e-5
    assert abs(aapr["s"] - 0.388308) < 5e-7
    print("锚点断言通过: 54笔mean+0.017169/周t+2.7866, 4月sum+0.388308")
    total = a54["s"]

    apr_sorted = sorted(apr, key=lambda r: float(r["net_ret_05"]), reverse=True)
    top3 = apr_sorted[:3]
    print("\n== 4月top3逐笔构成 ==")
    cum = 0.0
    out_rank = {id(r): i for i, r in enumerate(sorted(out, key=lambda r: float(r["net_ret_05"]), reverse=True), 1)}
    for i, r in enumerate(top3, 1):
        v = float(r["net_ret_05"]); cum += v
        print(f"top{i}: code={r['code']} entry={r['entry_date']} 年={r['entry_date'][:4]} 周={wk(r)} "
              f"r60={float(r['r60']):+.6f} net={v:+.6f} 占4月sum={v/aapr['s']:.1%} "
              f"占54笔净和={v/total:.1%} 累计占4月={cum/aapr['s']:.1%} 在54笔内排名={out_rank[id(r)]}")
    atop3 = show("top3合计", top3, total)
    print(f"top3占4月sum={atop3['s']/aapr['s']:.1%} top3年份构成={dict(sorted(Counter(r['entry_date'][:4] for r in top3).items()))} "
          f"代码={[r['code'] for r in top3]} 代码去重={len({r['code'] for r in top3})}/3 周={sorted({wk(r) for r in top3})}")
    for y in sorted({r["entry_date"][:4] for r in top3}):
        yr = [r for r in top3 if r["entry_date"][:4] == y]
        ay = show(f"top3中{y}年", yr, total)
        print(f"  占4月sum={ay['s']/aapr['s']:.1%} 占top3sum={ay['s']/atop3['s']:.1%} 代码={[r['code'] for r in yr]}")
    # top3代码在全548/54笔中的复现
    for r in top3:
        print(f"代码{r['code']}: 全548出现={sum(1 for x in all548 if x['code']==r['code'])}次 "
              f"54笔内出现={sum(1 for x in out if x['code']==r['code'])}次 4月内出现={sum(1 for x in apr if x['code']==r['code'])}次")
    assert abs(atop3["s"]/aapr["s"] - 0.748) < 5e-4

    print("\n== 剔top3残余（TODO原文54笔系笔误: 54-3=51） ==")
    resid51 = [r for r in out if r not in top3]
    assert len(resid51) == 51
    show("4月剔top3残余6笔", apr_sorted[3:], total)
    a51 = show("54笔剔top3残余51笔", resid51, total)
    show("对照:剔4月余45笔", rest, total)
    show("对照:非10-11月全54笔(锚点)", out)
    print(f"对账: top3sum{atop3['s']:+.6f}+残余51sum{a51['s']:+.6f}={atop3['s']+a51['s']:+.6f} vs 54笔{total:+.6f}")
    assert abs(atop3["s"] + a51["s"] - total) < 1e-9
    print(f"残余51月份构成={dict(sorted(Counter(int(r['entry_date'][5:7]) for r in resid51).items()))} "
          f"逐年={dict(sorted(Counter(int(r['entry_date'][:4]) for r in resid51).items()))}")
    # 递进剔除敏感性（描述）
    for k in (1, 2, 3):
        show(f"54笔剔4月top{k}残余{54-k}笔", [r for r in out if r not in apr_sorted[:k]], total)

    print("\n== 残余51笔成本档（net_ret_05=毛-0.005平移导出） ==")
    for label, shift in (("0.25%", 0.0025), ("0.5%", 0.0), ("1%", -0.005)):
        show(f"残余51笔成本{label}", resid51, shift=shift)
    for label, shift in (("0.25%", 0.0025), ("1%", -0.005)):
        show(f"全54笔成本{label}(对照)", out, shift=shift)

    print("\n== 残余51笔两段（入场年<=2023 vs >=2024，描述） ==")
    show("残余51笔2021-2023段", [r for r in resid51 if int(r["entry_date"][:4]) <= 2023], total)
    show("残余51笔2024-2026段", [r for r in resid51 if int(r["entry_date"][:4]) >= 2024], total)
    print("\n== 残余51笔代码末位奇偶（描述，非过线判定） ==")
    show("残余51笔末位奇", [r for r in resid51 if int(r["code"][-1]) % 2 == 1], total)
    show("残余51笔末位偶", [r for r in resid51 if int(r["code"][-1]) % 2 == 0], total)

    print("\nformal_pass=0 只审计不立过滤 不改548纸面状态(0/30) 试验数=1")

if __name__ == "__main__":
    main()
