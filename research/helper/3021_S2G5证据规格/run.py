"""3021 TO补证S2G5证据规格：桌面核对复跑，只核对不抓取不回测。"""
order=[f'S{s}G{g}' for s in range(1,8) for g in range(1,7)]
assert len(order)==42 and order[10]=='S2G5', order[10]
print('funnel: 42格 -> 第11格',order[10],'| 已补证 0/42 | G5定义未核实 | MID BLOCKED')
print("formal_pass=0")
