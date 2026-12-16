#!/usr/bin/env python3
"""4987 本批汇总: 4983-4986 打勾情况与过线候选状态。只汇总已推报告结论, 不新增回测。"""
items = [
    (4983, "4983_62_bull_202507_repeat", "62牛段2025-07同为少数票跨种子重复(479行仅19只代码/35笔,top1在29/30种子为同一笔000877 +0.2242占07月合并净和+0.2924,Jaccard 0.7111;剔top1后2025净均值中位+0.0316→+0.0282仍30/30正),双月簇两侧均非独立证据,formal_pass=0"),
    (4984, "4984_548_april_top3", "548 4月top3 sum+0.290545占4月74.8%/54笔净和31.3%,剔top3残余51笔(TODO笔误54)mean+0.012482/周t+2.2249不塌,但2024-2026段mean+0.003537/周t+1.2530,formal_pass=0"),
    (4985, "4985_top20_pos60_within", "Top20组内收紧逐周普遍:qo全分位上移(中位+5.90pp,43/48周超2024 pooled),qn地板抬升(p10+40.20pp/IQR收窄,33/48周超),只描述不作买信号,formal_pass=0"),
    (4986, "4986_632_outside_residual_years", "632簇外剔top1余27笔@0.5%字面3/6正年但n>=4正年在1%成本0/5全翻负、周t最高+0.582、累计mean-0.000981,无任一年稳健正残余,formal_pass=0"),
]
for n, d, c in items:
    print(f"{n} ✅ {c}（{d}）")
print("batch_done=4/4 formal_pass_new=0 passing_candidates=none_new")
print("paper_state: 62/548/632 HOLD 0/30, W4 observation only, no real money")
