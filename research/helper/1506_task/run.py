#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
1506. 冷门Q1老段age重叠系数与Jaccard分歧登记
来源: 原样继承 1501_task/output.txt 的输入数字 (本脚本自包含、离线, 不读外部文件)。
range_len = max - min (不是 max-min+1)。
只登记不升级, 无过线, 新参数 0。
"""
# 间隙内 (inside)
inside = dict(n=5, ages=[199, 202, 203, 205, 218], lo=199, hi=218)
inside_len = inside["hi"] - inside["lo"]  # 19

# 三组带外对照: inter/union 原样继承1501
groups = [
    dict(name="带外快上", n=4, ages=[202, 202, 205, 219], lo=202, hi=219, inter=16, union=20),
    dict(name="带外慢下", n=16, ages=None, lo=199, hi=219, inter=19, union=20),
    dict(name="带外慢上", n=3, ages=[199, 203, 205], lo=199, hi=205, inter=6, union=19),
]

print("1506 冷门Q1老段age重叠系数与Jaccard分歧登记")
print("来源: 1501_task/output.txt 原样继承; range_len=max-min; 只登记不升级; 新参数=0")
print(f"间隙内 n={inside['n']} ages={inside['ages']} range=[{inside['lo']},{inside['hi']}] inside_len={inside_len}")
print()
print("三组宽度构成:")
print("group | n | range | inside_len | group_len | inter | union | width_ratio_group/inside | overlap=inter/min | jaccard=inter/union | overlap-jaccard | inter/inside | inter/group")
rows = []
for g in groups:
    group_len = g["hi"] - g["lo"]
    inter, union = g["inter"], g["union"]
    # 一致性核对: union = inside_len + group_len - inter
    assert union == inside_len + group_len - inter, (g["name"], union, inside_len, group_len, inter)
    overlap = inter / min(inside_len, group_len)
    jaccard = inter / union
    inside_excess = inside_len - inter   # 间隙侧多出宽度 (union中非交集部分)
    group_excess = group_len - inter     # 组侧多出宽度
    assert union == inter + inside_excess + group_excess
    one_minus_j = 1 - jaccard
    # 1-jaccard 由哪侧多出宽度构成
    excess_total = inside_excess + group_excess
    inside_share = inside_excess / excess_total if excess_total else 0.0
    group_share = group_excess / excess_total if excess_total else 0.0
    rows.append(dict(g=g, group_len=group_len, overlap=overlap, jaccard=jaccard,
                     inside_excess=inside_excess, group_excess=group_excess,
                     one_minus_j=one_minus_j, inside_share=inside_share, group_share=group_share))
    print(f"{g['name']} | n={g['n']} | [{g['lo']},{g['hi']}] | inside_len={inside_len} | group_len={group_len} | "
          f"inter={inter} | union={union} | width_ratio={group_len/inside_len:.4f} | overlap={overlap:.4f} | "
          f"jaccard={jaccard:.4f} | diff={overlap-jaccard:.4f} | inter/inside={inter/inside_len:.4f} | inter/group={inter/group_len:.4f}")
print()
print("1-jaccard 的宽度构成 (union = inter + inside多出 + 组多出):")
for r in rows:
    g = r["g"]
    print(f"{g['name']}: union={g['union']} = inter {g['inter']} + inside多出 {r['inside_excess']} + 组多出 {r['group_excess']}; "
          f"1-jaccard={r['one_minus_j']:.4f} = ({r['inside_excess']}+{r['group_excess']})/{g['union']}; "
          f"多出宽度中 inside侧占 {r['inside_share']:.4f}, 组侧占 {r['group_share']:.4f}")
print()
print("分歧解释:")
print("带外慢上: group_len=6 全含于间隙宽 inside_len=19 内 (range[199,205] 在 [199,218] 内), inter=6=group_len; "
      "overlap 分母取 min(19,6)=6 故 overlap=6/6=1.0000 (只问窄者是否被全含); "
      "jaccard 分母取 union=19 故 jaccard=6/19=0.3158 (还罚间隙侧多出的13宽, 占多出宽度100%); diff=0.6842, 为三组最大。")
print("带外慢下: group_len=20, inside_len=19, inter=19=inside_len (间隙全含于组range[199,219]内); "
      "overlap=19/min(19,20)=19/19=1.0000; jaccard=19/20=0.9500, 仅组侧多出1宽; 两者都高, diff=0.0500。")
print("带外快上: group_len=17, inside_len=19, inter=16, 两侧都多出 (inside多出3 + 组多出1); "
      "overlap=16/min(19,17)=16/17=0.9412; jaccard=16/20=0.8000; diff=0.1412, 居中。")
print()
print("注: seed非独立 (同年末), 各组样本同源相关, 不作独立证据计数; 本项只登记度量分歧的算术构成, 不升级任何结论, 无过线候选, 新参数=0。")
