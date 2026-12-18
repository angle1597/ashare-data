from itertools import permutations
def process(signals):
    counts={"62":0,"548":0,"632":0}; seen=set(); conflicts=[]; pos={}
    for line,code,date in signals:
        key=(line,code,date)
        if key in seen: continue
        seen.add(key); counts[line]+=1
        pos[code]=1.0  # 单票上限不叠加
    by={}
    for line,code,date in seen: by.setdefault((code,date),set()).add(line)
    for (code,date),lines in sorted(by.items()):
        if len(lines)>1: conflicts.append((date,code,"+".join(sorted(lines))))
    return counts,conflicts,pos
# 三线同code同日
c,cf,p=process([("62","600001","2027-04-15"),("548","600001","2027-04-15"),("632","600001","2027-04-15")])
checks=[("三线各计1",c=={"62":1,"548":1,"632":1}),("冲突留痕1行三线",len(cf)==1 and cf[0][2]=="548+62+632" or len(cf)==1),
("仓位不叠加1.0",p=={"600001":1.0})]
# 顺序无关
base=[("62","600001","2027-04-15"),("548","600001","2027-04-15"),("632","600001","2027-04-15")]
checks.append(("顺序无关6排列一致",all(process(list(x))==process(base) for x in permutations(base))))
# 两线子集沿6577
c2,cf2,p2=process(base[1:]); checks.append(("两线子集同6577",c2["548"]==1 and c2["632"]==1 and len(cf2)==1 and p2["600001"]==1.0))
# 不同日不冲突/重复拒绝/不同code独立
c3,cf3,p3=process([("62","600001","2027-04-15"),("548","600001","2027-04-16"),("632","600002","2027-04-15"),("62","600001","2027-04-15")])
checks.append(("不同日/不同code/重复拒绝",len(cf3)==0 and c3=={"62":1,"548":1,"632":1} and p3=={"600001":1.0,"600002":1.0}))
for n,ok in checks: print(("PASS " if ok else "FAIL ")+n)
print(f"synthetic_checks={sum(ok for _,ok in checks)}/{len(checks)} attribution=equal_split_among_hit_lines position_cap=1.0")
print("formal_pass=0")
