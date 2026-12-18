items=[("P1单写者授权",0),("P2追加接线dry-run",0),("P3日期级守卫",1),("P4缺行不回填",1),("P5当日isST齐备",0),("P6决策先于追加",-1),("P7哈希行数留痕",-1),("P8纸面HOLD 0/30",1),("P9失败入队",1)]
for k,v in items: print(k,{0:"未满足",1:"已满足",-1:"待落行时核"}[v])
print("append_allowed=0 blockers=P1,P2,P5 formal_pass=0")
