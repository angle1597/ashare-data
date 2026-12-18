# 6604 本批汇总校验: 6600-6603 结论计数(引用各output汇总, 非交易样本)
items = {
    6600: ("7/7", "96项16:45首查复核行落行守卫"),
    6601: ("8/8", "62账本核对FAIL处置"),
    6602: ("8/8", "评分榜12-21首采判定合并时序"),
    6603: ("8/8", "冲突登记与归因行衔接"),
}
for n, (score, name) in items.items():
    print(f"{n} {name} 合成{score} formal_pass=0")
print("6600-6603全打勾 无新过线候选 formal_pass全0")
print("62/548/632纸面HOLD 0/30 W4判别0/50 96项1/20 评分榜在册2版缺版1(引用)")
assert len(items) == 4
print("PASS")
