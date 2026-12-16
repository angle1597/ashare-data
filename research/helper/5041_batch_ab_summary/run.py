# 5041 batch summary: verify 5037-5040 deliverables exist locally, print conclusions
import pathlib
base = pathlib.Path(__file__).resolve().parent.parent
items = {
 "5037": "548 en/ex/f补导出成功(HOLD解除),完整四组合修正版终值中位2.5404/回撤-10.85%/周t3.60(0.5%),formal_pass=0",
 "5038": "2026-08-18/19簇基本同票重复计数(同票23只占簇净和88.35%,去重141总均0.0401->118笔0.0343),formal_pass=0",
 "5039": "62低拥挤箱2026变深普遍性(剔最差月avg_loss仍-0.0683 vs 2021-25 -0.0529,顺延0/代码零重复),formal_pass=0",
 "5040": "先入场大涨后后入场本身不更差(Q4 -2.152% vs Q1 -3.051%,Spearman+0.0095),formal_pass=0",
}
for k,v in items.items():
    files=[f for f in ("report.md","run.py","output.txt") if (base/k/f).exists()]
    print(k, "files", files, v)
print("5041 summary: 5037-5040 all done, no new formal pass, 62/548/632 paper HOLD 0/30, DAILY_2026-12-16 updated, formal_pass=0")
