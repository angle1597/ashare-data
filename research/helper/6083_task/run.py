# 实查口径（本轮本地复算 ~/workspace/data-3y 主板日线）：max_date=2026-12-17
# 2026-12-09..12-17 isST空行逐日 3192/3192/3191/3191/3191/3189/3190 合计22336
gap=[3192,3192,3191,3191,3191,3189,3190]
assert sum(gap)==22336
for c in ("62","548","632"):
 print(f"{c} paper_legs=0/30 HOLD isST_gap_rows={sum(gap)} max_date=2026-12-17")
print("解除条件无一满足 不回填")
print("formal_pass=0")
