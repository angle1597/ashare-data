# 6618 合成校验: 统计行登记去重, 只打印不跑收益
def register(registry, row):
    key=(row["date"],row["valid_n"],row["invalid_n"])
    if key in registry: return "REJECT_DUP"
    registry.add(key); return "OK"
def usable(row, registry):
    return "VALID" if (row["date"],row["valid_n"],row["invalid_n"]) in registry else "INVALID_NO_REGISTRY"
R=lambda d,v,i: {"date":d,"valid_n":v,"invalid_n":i}
reg=set(); out=[]
out.append(register(reg,R("2026-12-18",1,1)))
out.append(register(reg,R("2026-12-18",1,1)))
out.append(register(reg,R("2026-12-18",2,1)))
out.append(register(reg,R("2026-12-21",1,1)))
out.append(usable(R("2026-12-18",1,1),reg))
out.append(usable(R("2026-12-18",9,9),reg))
out.append(usable(R("2026-12-22",1,1),reg))
out.append(register(reg,R("2026-12-21",1,1)))
exp=["OK","REJECT_DUP","OK","OK","VALID","INVALID_NO_REGISTRY","INVALID_NO_REGISTRY","REJECT_DUP"]
ok=0
for i,(g,e) in enumerate(zip(out,exp),1):
    ok+=g==e; print(f"case{i}|expect={e}|got={g}")
print(f"synthetic={ok}/{len(exp)} registry_key=date+valid_n+invalid_n dup=REJECT missing_registry=INVALID no_return_run=1")
print("formal_pass=0"); assert ok==len(exp)
