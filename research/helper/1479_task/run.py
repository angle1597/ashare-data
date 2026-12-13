#!/usr/bin/env python3
"""1479 merge 1470-1474 conclusions into DAILY prewrite copy (idempotent)."""
import os
p=os.path.join(os.path.dirname(__file__),"DAILY_2026-12-13.md"); s=open(p).read()
items={1470:"D=+0.1055=2x2026余量0.0528,来源冗余不可唯一归年,只描述不设过滤无过线",
1471:"lag双峰空档105日但age同龄中位203.5/204.0、深度大重叠分不开,只登记不升级无过线",
1472:"空账后迟到到齐判定冻结、只append不回填pick_n=0,变异20/20,real_fetch=0无过线",
1473:"抵消比0.7007/0.6077三档不变系恒等式,贡献视图0.4512/0.3532随成本下移,不可交易无过线",
1474:"1465-1469共5/5并入DAILY预写版正式过线仍0校验12/12"}
block="\n## 1470-1474 并入（增量十五）\n" + "".join(f"- **{k}**：{v}。\n" for k,v in items.items()) + "- 正式过线仍为 0，无过线候选；1475-1478 列待填，22:00 终版待填更新。\n"
already="## 1470-1474 并入（增量十五）" in s
if not already: s+=block; open(p,"w").write(s)
print(f"MERGE1479 already_present={int(already)} merged=5/5 formal_pass=0 daily_chars={len(s)}")
print("NOTE1479 prewrite only, 22:00 final pending; no passing candidate.")
