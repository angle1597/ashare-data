#!/usr/bin/env python3
# 3029 MID入账台账复核入台账: 台账/规格核对脚本，只打印结论字段，不抓取、不回测。
rows = [('来源', '3024 MID入账台账一致性复核结论行'), ('冲突', '0'), ('复活状态', 'BLOCKED'), ('状态', '只台账，不救活')]
for k, v in rows:
    print(f"{k}={v}")
print("formal_pass=0")
print("conclusion=MID入账复核入台账冲突0、复活BLOCKED，只台账不救活，formal_pass=0。")
