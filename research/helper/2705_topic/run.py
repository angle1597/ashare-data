#!/usr/bin/env python3
"""2705 fail-closed解除条件打分表：汇总2696八项未清状态，只汇总不解除。
证据锚：本地2696/2697/2700 report.md关键词核对，缺锚即报错不编。"""
import pathlib, sys
W = pathlib.Path.home() / "workspace"
anchors = {
    "2696": (W/"2696_task/report.md", ["fail-closed解除还差的核对项", "amount/turnover延段仍全空",
             "历史逐日名称集不可得", "名称ST前缀=isST语义仅本窗验证", "历史已知段重构对账未做",
             "PDF字段抽取失败率未统计", "窗前公告生效残留只核候选2只",
             "原通道（baostock）恢复后交叉核对未做", "停牌无行股的isST格处理口径未定", "formal_pass=0"]),
    "2700": (W/"2700_task/2700_topic/report.md", ["出具条件仅2/6过", "formal_signal_issued=0", "HALT"]),
    "2697": (W/"2697_task/report.md", ["amount/turnover非零3191/3193", "不补历史",
             "turnoverratio与baostock turn等价性仍未核实"]),
}
for k,(p,keys) in anchors.items():
    t = p.read_text(encoding="utf-8")
    miss = [x for x in keys if x not in t]
    print(f"anchor {k} path={p} keys={len(keys)} missing={miss}")
    assert not miss, (k, miss)

# 编号, 项目, 状态, 证据, 还差什么, 责任数据源/责任方
rows = [
 (1,"amount/turnover延段全空","未清(部分进展)",
  "2696:12-09/10/11/14 amount_nonnull=0、turnover_nonnull=0;2697:12-14新浪快照主板amount/turnoverratio非零3191/3193但明示不补历史、等价性未核实;2700:C4 FAIL、止日2026-12-08",
  "12-09/10/11历史三日补源;新浪amount/turnoverratio与baostock amount/turn逐值等价核对;落盘入面板",
  "历史段:baostock原通道(或等价历史源,未核实);今后:新浪快照每日落盘"),
 (2,"历史逐日名称集不可得/公告枚举覆盖完整性未核实","未清",
  "2696:逐日对账只有当前名称锚141只,窗内成对入出集对差集不可见;巨潮column参数失效,宽词标题变体历史漏检率未核实",
  "历史逐日名称集来源或公告枚举全史覆盖完整性核实(漏检率量化)",
  "巨潮hisAnnouncement枚举+PDF;交易所历史简称(可得性未核实)"),
 (3,"名称ST前缀=isST语义仅本窗验证","未清",
  "2696:退市整理期「退市XX」简称不含ST、其baostock isST取值未核实;重组上市等非风险警示路径枚举未核实",
  "退市整理期样本isST取值核对;非风险警示状态变更路径枚举",
  "baostock isST定义/样本;巨潮公告"),
 (4,"历史已知段重构对账未做(全量前必过门)","未清",
  "2696:只做延段4日试算,已知段(如2026年内)逐日逐只对账未做;2700:重构集141未落盘、known掩码未更新",
  "已知段逐日重构 vs 面板已知isST(止12-08)逐只对账,差集逐只PDF解释",
  "本地面板已知isST + 巨潮公告全史枚举"),
 (5,"PDF字段抽取失败率未统计","未清",
  "2696:本窗主板4例PDF均可读(4/4),历史格式一致性与人工兜底量未核实;进展/叠加不toggle分类只本窗4例验证",
  "历史公告抽样抽取失败率统计;抽不出者人工兜底量与分类规则扩样验证",
  "巨潮static PDF样本"),
 (6,"窗前公告生效残留只核候选2只","未清",
  "2696:窗前周其余14条进展/叠加主板条目未逐只读PDF;12-01前公告延段内生效可能性未核实(生效滞后数日为假设)",
  "14条逐只PDF定生效日;更早公告生效滞后上界核实",
  "巨潮公告+PDF"),
 (7,"baostock原通道恢复后交叉核对未做","未清",
  "2696:重构集141与原通道延段isST逐只核对为解除前最后一道,通道未恢复;2700:路线1补拉验收门未过",
  "原通道恢复后延段isST逐只交叉核对(覆盖100%+重叠日逐值一致等验收门)",
  "baostock原通道(可达环境)"),
 (8,"停牌无行股isST格处理口径未定","未清",
  "2696:sz002717延段4日全无行等,无行日无格可填,「无行不填」与规则层缺行处理未定口径(未核实)",
  "口径裁定并写入正式管线规则层(缺行处理与漏斗打印)",
  "主控裁定+正式管线(非数据源问题)"),
]
cleared = [r for r in rows if r[2]=="已清"]
partial = [r for r in rows if "部分" in r[2]]
print(f"\nitems_total={len(rows)} cleared={len(cleared)} partial={len(partial)} uncleared={len(rows)-len(cleared)}")
for r in rows:
    print(f"[{r[0]}] {r[1]} | 状态={r[2]} | 证据={r[3]} | 还差={r[4]} | 责任={r[5]}")
print("\ncross_check_2700: formal_signal_conditions=2/6 PASS, formal_signal_issued=0, 明日09:32 HALT")
assert len(rows)==8 and len(cleared)==0
print("verdict: 解除还差8/8项(其中第1项部分进展), fail-closed维持, 本项只汇总不解除, formal_pass=0")
print("checks=3/3 anchors PASS")
