#!/usr/bin/env python3
"""4685: parse checked HELPER_TODO lines 4666-4680, classify into
pass / falsified-or-downgraded / pending, emit counts + insights_draft.md.
Read-only on TODO and sibling item reports; writes only insights_draft.md
next to this script. Classification mapping is explicit and auditable;
script verifies each id is present, checked (date-stamped check mark,
not a check mark inside a title), and formal_pass=0 before counting.
"""
import os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(BASE)
TODO = os.path.join(PARENT, "HELPER_TODO_push2.md")
IDS = list(range(4666, 4681))

# Explicit classification with reason (from each item's checked conclusion).
CLASS = {
    4666: ("pending", "首批入账前审计HOLD：日线缺9项台账字段拒绝入账，纸面0/30"),
    4667: ("pending", "纸面62/548均0/30，99判别无台账进度未核实HOLD"),
    4668: ("falsified", "W4邻域基准均值+0.23%中位-0.27%、rp60邻域转负不稳定，降级观察"),
    4669: ("falsified", "W4滑点0.3%起均值转负，成本脆弱，降级观察"),
    4670: ("pending", "W4容量仅全日成交额上界（1%参与率约421万/笔），开盘容量未核实"),
    4671: ("falsified", "滚动选参不稳定、2026样本外转负且差于固定参，W4衰减降级观察"),
    4672: ("pending", "K1口径校准：本地命中率0.2984%，0.221%/0.217%差仅与低价剔否/基准价口径同量级，全段未闭环"),
    4673: ("pending", "K2等权基准子样本毛终值1.1842、周t=0.61，2021全段未核实"),
    4674: ("falsified", "追买池收益被买不进的封死代理抬高，剔除后净均值更差，追买证伪"),
    4675: ("pending", "退市仅尾部代理88码、真退市名单未核实，剔除用未来信息不可交易"),
    4676: ("pending", "名称含ST口径无名称文件HOLD；isST 2026年与5%限幅破裂未核实、降级使用"),
    4677: ("falsified", "W4市值三分位非单调，事后分段不作选股门槛，降级"),
    4678: ("falsified", "单行业≤30%上限在稀疏池只等价强制降仓、不成分散，降级"),
    4679: ("falsified", "大盘下跌周事前档方向反转，无可交易过滤证据，证伪该过滤"),
    4680: ("falsified", "弱势空仓压等权回撤但叠W4毁掉低开反弹，不可叠加，证伪叠加版"),
}
LABELS = {"pass": "过线", "falsified": "证伪或降级", "pending": "待证"}

def main():
    text = open(TODO, encoding="utf-8").read()
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^(46\d\d)\.\s+(.*?)\s+✅\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s+(.*)$", line)
        if m and int(m.group(1)) in IDS:
            rows[int(m.group(1))] = {"title": m.group(2), "when": m.group(3),
                                     "conclusion": m.group(4).strip()}
    missing = [i for i in IDS if i not in rows]
    assert not missing, f"checked lines missing for {missing}"
    for i in IDS:
        assert "formal_pass=0" in rows[i]["conclusion"], f"{i} not formal_pass=0"
    # Cross-check sibling reports where present locally (4671-4680).
    report_checked = []
    for i in IDS:
        p = os.path.join(PARENT, f"{i}_item", "report.md")
        if os.path.exists(p):
            body = open(p, encoding="utf-8").read()
            assert "formal_pass=0" in body, f"{i} report lacks formal_pass=0"
            report_checked.append(i)
    counts = {k: 0 for k in LABELS}
    for i in IDS:
        counts[CLASS[i][0]] += 1
    assert sum(counts.values()) == len(IDS) == 15
    assert counts["pass"] == 0

    print(f"todo_file={TODO}")
    print(f"range=4666-4680 checked_lines_parsed={len(rows)}")
    print(f"local_reports_crosschecked={len(report_checked)} ids={report_checked}")
    print(f"todo_only_ids={[i for i in IDS if i not in report_checked]}")
    for k in ("pass", "falsified", "pending"):
        ids = [i for i in IDS if CLASS[i][0] == k]
        print(f"{k}({LABELS[k]}) count={counts[k]} ids={ids}")
    print("formal_pass=0")
    for i in IDS:
        print(f"{i} [{LABELS[CLASS[i][0]]}] {rows[i]['when']} {rows[i]['conclusion']}")

    # INSIGHTS draft (not pushed, does not touch repo INSIGHTS).
    out = []
    out.append("# INSIGHTS 草案（4685，本批4666-4680汇总，未推送、未改仓库INSIGHTS）\n")
    out.append(f"口径：解析 HELPER_TODO_push2.md 中4666-4680打勾行{len(rows)}项"
               f"（4671-4680另有本地report交叉核对{len(report_checked)}份，4666-4670仅TODO行）；"
               f"过线{counts['pass']}项、证伪或降级{counts['falsified']}项、待证{counts['pending']}项，formal_pass=0。\n")
    for k in ("pass", "falsified", "pending"):
        out.append(f"## {LABELS[k]}清单（{counts[k]}项）\n")
        ids = [i for i in IDS if CLASS[i][0] == k]
        if not ids:
            out.append("- 无。本批无五线+奇偶分半双过候选，不报过线。\n")
        for i in ids:
            out.append(f"- {i}：{CLASS[i][1]}。TODO结论：{rows[i]['conclusion']}\n")
    out.append("## 跨项洞见（草案）\n")
    out.append("- W4/116线继续衰减且脆弱：邻域转负（4668）、滑点0.3%转负（4669）、"
               "滚动选参2026样本外转负（4671），维持观察/纸面，不升级、不调参救活。\n")
    out.append("- 过滤/约束叠加普遍不救W4：市值分段非单调（4677）、行业上限只降仓（4678）、"
               "大盘下跌周事前方向反转（4679）、弱势空仓毁低开反弹（4680）；新过滤须先给机制再测，不扫阈值。\n")
    out.append("- 可执行性口径决定结论：封死买不进抬高追买收益（4674），容量仅全日额上界、开盘未核实（4670）；"
               "后续任何候选先报封死剔除后与开盘容量，再谈收益。\n")
    out.append("- 数据缺口是待证主因：纸面台账字段缺9项且62/548均0/30（4666/4667）、名称文件缺失且isST 2026破裂未核实（4676）、"
               "真退市名单未核实（4675）；补数前相关结论一律未核实、fail-closed。\n")
    out.append("- 基准校准未闭环：K1本地命中率0.2984%与历史0.221%/0.217%口径差（4672）、"
               "K2等权子样本毛1.1842且2021全段未核实（4673）；五线门槛引用须注明子样本口径。\n")
    with open(os.path.join(BASE, "insights_draft.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("insights_draft=written")

if __name__ == "__main__":
    main()
