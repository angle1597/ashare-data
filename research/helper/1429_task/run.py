#!/usr/bin/env python3
"""1429 DAILY_2026-12-13 increment five: merge 1420-1428 conclusions into the
prewrite DAILY (still prewrite, not final). Conclusions quoted verbatim from
HELPER_TODO check lines; no new backtest, no new parameters, paper only.
Usage: python3 run.py [path/to/DAILY_2026-12-13.md]  (default research/helper/DAILY_2026-12-13.md)
Idempotent: if section marker present, only verifies."""
import sys
LINES = {
1420:"信号密月不系统更差(56月Pearson-0.0798/Spearman-0.0052全不显著,n>10档81笔净均值-0.0013与2026衰减混杂),不设过滤无过线(1420_task)。",
1421:"CV>0.18右尾324/3165只(10.24%)成因为隐含股本向上阶跃(99.07%有>0.18阶跃)非停牌非价格跳变,右尾五分位同格0.7547差≥2格5.60%,外部股本未核实无过线(1421_task)。",
1422:"maskA4只差异只在eps层:仅sz001234 PIT epsTTM=0.4494>0入账,余3只epsTTM≤0剔除,三账防混记校验实测ok+5/5变异全抓,无过线(1422_task)。",
1423:"单票轮换主序W4>恐慌>冷门@0.5%终值1.7665回撤-0.5087两段2.7826/0.6639,6排列×三档18格全FAIL远逊组合2.6656,研究口径不进纸面无过线(1423_task)。",
1424:"1415-1419共5/5并入DAILY预写版,1420-1423列待填(本轮已交待增量五并入),正式过线仍0校验22/22(1424_task)。",
1425:"n>10档-0.13%为年代构成假象(63.0%笔数在2026年,剔2026后密度-净均值Pearson+0.0136),密度不带方向信息不设过滤无过线(1425_task)。",
1426:"右尾最大阶跃日期2024-26均匀散布无单月集中,五分位错格压2024/2026两端系cap2全窗中位数构造产物,阶跃后70.7%内部稳定但外部股本未核实,无过线(1426_task)。",
1427:"eps/maskA/W4三账空表25行(eps1只sz001234/maskA4只/W4 20只)防混记校验ok、变异12/12全抓,只预演不计数无过线(1427_task)。",
1428:"主序跳过808/964笔(83.8%)事后净均值+1.15%高于接受单+0.68%,冷门10日长占用为主因,事后描述不可交易主序仍FAIL无过线(1428_task)。",
}
MARK = "## 1420–1428 增量（1429 并入，仍预写版）"
def section():
    s = [MARK, "", "1420–1428 共 9/9 项已打勾并入，**正式过线候选仍为 0**，无过线候选上报。逐项结论原样引用 HELPER_TODO 打勾行，不改写：", ""]
    s += [f"- **{k}**：{v}" for k, v in LINES.items()]
    s += ["", "### 22:00 终版待填项（1429 更新）", "",
      "1. 1429 及当日后续项结论并入，正式过线计数复核（1420–1428 无过线，正式过线仍为 0）。",
      "2. 12-14 纸面首日就绪状态终版确认：执行人填实、竞价源实抓、isST 12-10/11 共42格补数（嫌疑 sh600818/sh603825）、prev_close_source 签核；1427 三账空表25行预演不计数、eps账仅sz001234勿混记，未核实逐项销账或保留，不得抹掉。",
      "3. 当日新数据/爬取状态（403/429 如有须记录，不绕限）；以终版时点实测为准，未核实写「未核实」。",
      "4. 标题由预写版改为终版并注明更新时间；未更新前不得当终版引用。正式过线仍为 0 时须明说无过线候选。", ""]
    return "\n".join(s)
path = sys.argv[1] if len(sys.argv) > 1 else "research/helper/DAILY_2026-12-13.md"
txt = open(path).read()
print(f"FUNNEL1429 daily_chars_before={len(txt)} items_to_merge=9 formal_pass=0")
if MARK in txt:
    print("MERGE1429 already_present=1 appended=0")
else:
    txt = txt.rstrip() + "\n\n" + section()
    open(path, "w").write(txt)
    print("MERGE1429 already_present=0 appended=1")
ok = sum(1 for v in LINES.values() if v in txt)
print(f"VERIFY1429 merged_lines={ok}/9 marker={'1' if MARK in txt else '0'} daily_chars_after={len(txt)}")
assert ok == 9 and MARK in txt
print("DONE1429 trials=0 new_params=0")
