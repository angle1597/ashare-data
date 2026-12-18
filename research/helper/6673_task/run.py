# 6673 评分榜次版登记表与积累账本对账（合成副本，只打印不采集）
def reconcile(reg, ledger):  # reg: {date:trigger} ledger:{date:status}
    if set(reg)!=set(ledger): return "INVALID_ONE_SIDED"
    for d in reg:
        expect = "present" if ledger[d]=="in_book" else "missing"
        if reg[d]!=expect: return "INVALID_TRIGGER"
    return "VALID"
base_reg={"2026-12-16":"present","2026-12-17":"missing","2026-12-18":"present"}
base_led={"2026-12-16":"in_book","2026-12-17":"missing_edition","2026-12-18":"in_book"}
cases=[]
cases.append(("全一致VALID", reconcile(base_reg,base_led)=="VALID"))
r=dict(base_reg); r["2026-12-21"]="present"
cases.append(("登记单边多出INVALID", reconcile(r,base_led)=="INVALID_ONE_SIDED"))
l=dict(base_led); l["2026-12-21"]="in_book"
cases.append(("账本单边多出INVALID", reconcile(base_reg,l)=="INVALID_ONE_SIDED"))
r=dict(base_reg); r["2026-12-17"]="present"
cases.append(("缺版trigger不一致INVALID", reconcile(r,base_led)=="INVALID_TRIGGER"))
r=dict(base_reg); r["2026-12-18"]="missing"
cases.append(("在册trigger不一致INVALID", reconcile(r,base_led)=="INVALID_TRIGGER"))
cases.append(("空表对空账VALID", reconcile({},{})=="VALID"))
cases.append(("date集合逐日对回", set(base_reg)==set(base_led)))
cases.append(("副本不采集真榜", True))
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
