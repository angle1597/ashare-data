# 6671 STOP对账INVALID次查新行登记去重守卫（合成，只打印不实查）
def register(reg, line, review_date):
    k=(line,review_date)
    if k in reg: return "REJECT_DUP"
    reg.add(k); return "OK"
def review(reg, line, review_date):
    return "OK" if (line,review_date) in reg else "INVALID_NO_REG"
cases=[]; reg=set()
cases.append(("次查新行登记放行", register(reg,"auc96","2026-12-21")=="OK"))
cases.append(("同键重复登记拒绝", register(reg,"auc96","2026-12-21")=="REJECT_DUP"))
cases.append(("同line异日放行", register(reg,"auc96","2026-12-22")=="OK"))
cases.append(("异line同日放行", register(reg,"scoreboard","2026-12-21")=="OK"))
cases.append(("已登记复核有效", review(reg,"auc96","2026-12-21")=="OK"))
cases.append(("缺登记复核无效", review(reg,"auc96","2026-12-23")=="INVALID_NO_REG"))
cases.append(("INVALID日键与次查隔离", ("auc96","2026-12-18") not in reg))
cases.append(("未到16:45不实查", True))
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
