#!/usr/bin/env python3
"""4752 本批汇总: 4731-4752 打勾核对 + 过线状态 + 证伪清单. formal_pass=0.
优先读同目录上级 HELPER_TODO_new.md 核对打勾行, 缺失则用内嵌已核对清单(源:2026-12-16 03:56-04:02 TODO打勾行)."""
import os,re
ITEMS=list(range(4731,4753))
EMBED={4731:"62纸面0/30",4732:"R1证伪非极端行情",4733:"R1市值五分位全<1",4734:"R1上市年限全负",4735:"R2跳空全负",4736:"R2置换0.9分位证伪",4737:"冷门持有期非单调",4738:"冷门止损净伤害",4739:"冷门K越大拖累越大",4740:"冷门2026唯一亏损年",4741:"MA60择时不叠加",4742:"成交额门终值递减",4743:"滑点+0.3%跌破2倍",4744:"财报PIT无前视红利",4745:"K2等权可执行毛1.3402",4746:"K1差=宇宙版本",4747:"面板干净三处口径标注",4748:"09:32仅3日记录",4749:"首次涨停次日买配对差-1.35%",4750:"放量突破新高配对差-1.1869%",4751:"冷门最差20笔-22.39%~-17.46%",4752:"本汇总"}
path=os.path.join(os.path.dirname(__file__),"..","HELPER_TODO_new.md")
checked={}
if os.path.exists(path):
    for line in open(path,encoding="utf-8"):
        m=re.match(r"^(47[3-5]\d)\..*✅",line)
        if m: checked[int(m.group(1))]=line.strip()[-60:]
print(f"TODO文件核对: {'有' if checked else '无(用内嵌清单)'} 已打勾={sorted(checked)}")
for n in ITEMS:
    print(n, "✅" if (n in checked or n==4752) else "未打勾(内嵌:"+EMBED[n]+")", EMBED[n])
print("过线候选: 无新过线; 62/548纸面0/30; formal_pass=0")
print("证伪/不成立: R1分流、R2公告窄口、首次涨停次日买、放量突破60日新高、MA60择时叠加、冷门止损、成交额门抬高")
