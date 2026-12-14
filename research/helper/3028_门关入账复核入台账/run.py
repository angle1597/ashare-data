#!/usr/bin/env python3
# 3028 门关入账台账复核入台账: 台账/规格核对脚本，只打印结论字段，不抓取、不回测。
rows = [('来源', '3023门关入账台账一致性复核结论行'), ('冲突', '0'), ('真实判定', '未发生'), ('状态', '只台账，不回测')]
for k, v in rows:
    print(f"{k}={v}")
print("formal_pass=0")
print("conclusion=门关入账复核入台账冲突0、真实判定未发生，只台账不回测，formal_pass=0。")
