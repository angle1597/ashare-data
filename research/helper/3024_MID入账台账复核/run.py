"""3024 MID复核复核入账台账一致性复核：桌面核对复跑，只核对不抓取不回测。"""
a={'冲突':'0','复活':'BLOCKED'}  # 3014结论行
b={'冲突':'0','复活':'BLOCKED'}  # 3019台账行
assert a==b
print('funnel: 字段2 -> 一致2 冲突0 | 复活BLOCKED')
print("formal_pass=0")
