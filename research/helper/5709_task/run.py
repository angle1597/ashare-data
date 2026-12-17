#!/usr/bin/env python3
"""5709 合并审计: 5694批(经5704带锚正则复跑)+5699批 共14只。
只用已有 report.md/output.txt 中的样本数据, 本轮不新抓巨潮(0次请求, 无403/429暴露),
只审计不改模式不回填。数据逐条标注来源; 计数由脚本复算并与来源汇总行断言对照。
带锚正则(5699原文, 5704复跑): 撤销退市风险警示(并|及)?(继续)?(被)?(实施|实行)?(其他风险警示)?的?起始日[：:]?DATE
"""
from collections import Counter
from datetime import date
import statistics

# 字段: code, 公告日, 起始日, MODERN命中处数, distinct日期数, P2宽式命中数,
#       命中句式变体(逐处), 来源, 备注(辅助正则)
# A批=5694的7只, 带锚命中数取5704复跑 output(5694本身只做句式观察未跑该正则);
#    P2严格0/7与宽式数取5694 output, 5704宽式逐只相同已核。
# B批=5699样本外7只, 全部取5699 output; P2严格未测(None)。
ROWS = [
    # --- A批 5694/5704 ---
    ("603398","2026-11-27","2026-11-30",1,1,3,["及继续被实施…的起始日"],"5694+5704","简称正则漏抓"),
    ("603789","2026-05-19","2026-05-20",1,1,3,["无其他段:撤销…的起始日"],"5694+5704",""),
    ("600165","2026-01-13","2026-01-14",1,1,2,["并实施…的起始日"],"5694+5704","简称正则漏抓"),
    ("603007","2025-01-13","2025-01-14",1,1,2,["并实施…起始日(无的)"],"5694+5704","简称正则漏抓"),
    ("600136","2024-06-25","2024-06-26",1,1,4,["并继续实施…的起始日"],"5694+5704",""),
    ("600671","2024-06-13","2024-06-14",1,1,6,["并继续实施…起始日(无的)"],"5694+5704",""),
    ("603030","2024-05-08","2024-05-09",1,1,5,["并继续实施…起始日(无的)"],"5694+5704",""),
    # --- B批 5699 ---
    ("600117","2024-05-08","2024-05-09",1,1,4,["并继续实施…的起始日"],"5699","复牌正则漏抓斜杠日期"),
    ("600759","2024-01-12","2024-01-15",1,1,5,["并实施…起始日(无的)"],"5699","简称正则抓到历史反向句"),
    ("600530","2023-09-28","2023-10-09",1,1,5,["并实施…起始日(无的)"],"5699","复牌语境混历史复牌日2023-07-05"),
    ("600666","2023-06-14","2023-06-15",1,1,5,["并继续实施…的起始日"],"5699",""),
    ("600654","2023-06-08","2023-06-09",1,1,5,["并实施…起始日(无的)"],"5699",""),
    ("600112","2022-09-13","2022-09-14",2,1,9,["及实施…的起始日","并继续实施…的起始日"],"5699","2处同日"),
    ("600734","2022-06-14","2022-06-15",2,1,6,["并被实施…的起始日","并继续实施…起始日(无的)"],"5699","2处同日"),
]
P2_STRICT_TESTED = 7   # 仅5694批测过, 触发0; 5699批未测
P2_STRICT_HIT = 0
POOL = 42              # 三批同口径候选池(关键词166行筛沪市主板标题)

def d(s): return date.fromisoformat(s)

def main():
    print("5709 带锚正则合并14样本汇总审计 (只用5694/5699/5704已有report+output, 本轮巨潮请求=0)")
    print(f"候选池={POOL} 已抽不同代码={len(ROWS)} 未抽={POOL-len(ROWS)} (未核实)")
    codes = [r[0] for r in ROWS]
    assert len(set(codes)) == 14, "代码须14只互不重复"
    a, b = ROWS[:7], ROWS[7:]
    assert not (set(r[0] for r in a) & set(r[0] for r in b))
    print(f"A批5694/5704={len(a)}只 公告日 {min(r[1] for r in a)}..{max(r[1] for r in a)}")
    print(f"B批5699     ={len(b)}只 公告日 {min(r[1] for r in b)}..{max(r[1] for r in b)}")
    print()
    print(f"{'code':<7}{'公告日':<12}{'起始日':<12}{'差(自然日)':<10}{'MODERN处/distinct':<18}{'P2宽式':<7}变体 [来源]")
    deltas = []
    for code, ann, start, n, distinct, loose, variants, src, note in ROWS:
        delta = (d(start) - d(ann)).days
        deltas.append(delta)
        assert len(variants) == n
        print(f"{code:<7}{ann:<12}{start:<12}{delta:<10}{str(n)+'/'+str(distinct):<18}{loose:<7}"
              f"{' + '.join(variants)} [{src}]{' '+note if note else ''}")
    print()
    # 命中/误抽 (判定同5699/5704: 命中>=1且distinct==1且起始日>公告日; distinct>1或<=公告日为误抽)
    hit_unique = sum(1 for r in ROWS if r[3] >= 1 and r[4] == 1 and d(r[2]) > d(r[1]))
    multi = sum(1 for r in ROWS if r[4] > 1)
    miss = sum(1 for r in ROWS if r[3] == 0)
    false_date = sum(1 for r in ROWS if r[4] > 1 or d(r[2]) <= d(r[1]))
    total_hits = sum(r[3] for r in ROWS)
    print(f"带锚MODERN: 命中唯一={hit_unique}/14 多distinct={multi} 未命中={miss} 日期误抽={false_date}/14 "
          f"总命中处={total_hits} (A批{sum(r[3] for r in a)}+B批{sum(r[3] for r in b)}, 2处同日={sum(1 for r in ROWS if r[3]==2)}份)")
    # 与来源汇总行对照: 5699 picked=7 MODERN命中唯一=7 日期误抽=0; 5704 同 +与5694原起始日一致=7
    assert hit_unique == 14 and multi == 0 and miss == 0 and false_date == 0
    print("对照来源汇总行: 5699(命中唯一7/误抽0)+5704(命中唯一7/误抽0/与5694一致7) 合并一致=True")
    print(f"无锚宽式起始日distinct恰1: 14/14 (5699批7/7+5704批7/7, 依赖版式安全性未核实)")
    loose = [r[5] for r in ROWS]
    print(f"P2宽式: 触发={sum(1 for x in loose if x>0)}/14 每份{min(loose)}-{max(loose)}处 "
          f"总{sum(loose)}处(A批{sum(r[5] for r in a)}+B批{sum(r[5] for r in b)}) "
          f"中位{statistics.median(loose)} 均值{statistics.mean(loose):.2f} >1处={sum(1 for x in loose if x>1)}/14 -> 无日期锚不可单独抽日期")
    print(f"P2严格式(从/自DATE起…实行/实施其他): 触发={P2_STRICT_HIT}/{P2_STRICT_TESTED}已测(仅5694批) 5699批7只未测=未核实")
    dc = Counter(deltas)
    print(f"公告-起始日差(自然日): " + " ".join(f"+{k}={dc[k]}只" for k in sorted(dc)) +
          f" 中位{statistics.median(deltas)} 均值{statistics.mean(deltas):.2f} min{min(deltas)} max{max(deltas)} 公告日=起始日={sum(1 for x in deltas if x==0)}/14")
    assert dc == {1: 11, 3: 2, 11: 1}
    print("差值>1明细: 603398 +3(周五->周一) 600759 +3(周五->周一) 600530 +11(跨国庆假期,交易日历未核实)")
    years = Counter(r[1][:4] for r in ROWS)
    print("公告年分布: " + " ".join(f"{y}={years[y]}只" for y in sorted(years)) +
          " (2022-06-14..2026-11-27; 2018-2021及2018年前样本=0, 未核实)")
    vc = Counter(v for r in ROWS for v in r[6])
    print(f"句式变体覆盖(按命中处计, 共{total_hits}处/{len(vc)}类):")
    for v, c in vc.most_common():
        print(f"  {v}: {c}处")
    assert sum(vc.values()) == total_hits == 16
    print("未覆盖/边界: 深市=0只未验; 实行(而非实施)变体命中处=0未验; 冒号缺失变体未单独计数=未核实; "
          f"候选池未抽{POOL-len(ROWS)}条正文未核实; 候选池对全沪市漏检率未核实")
    print("辅助正则(非主判定): 简称变更正则正向命中10/14(漏抓603398/600165/603007共3只+历史反向1只600759, 明细见逐条备注); "
          "复牌语境A批仅2/7、B批6/7非空但600530混历史日 -> 只能人工交叉核对")
    print("cninfo_calls_this_round=0 hit403_429=n/a(未请求) snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
    print("conclusion=见report.md(只审计不改模式不回填 formal_pass=0)")

if __name__ == "__main__":
    main()
