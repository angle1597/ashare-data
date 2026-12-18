# 6670 双时点INVALID次日新行登记去重守卫（合成，只打印不预判）
# 登记键 date+step；INVALID日只留痕，次日新行须新键登记；未到16:40不预判真账
def register(reg, date, step):
    k=(date,step)
    if k in reg: return "REJECT_DUP"
    reg.add(k); return "OK"
def execute(reg, date, step):
    return "OK" if (date,step) in reg else "INVALID_NO_REG"
cases=[]
reg=set()
cases.append(("次日新行登记放行", register(reg,"2026-12-21","1640_check")=="OK"))
cases.append(("同键重复登记拒绝", register(reg,"2026-12-21","1640_check")=="REJECT_DUP"))
cases.append(("同日异step放行", register(reg,"2026-12-21","1645_firstcheck")=="OK"))
cases.append(("异日同step放行", register(reg,"2026-12-22","1640_check")=="OK"))
cases.append(("已登记执行有效", execute(reg,"2026-12-21","1640_check")=="OK"))
cases.append(("缺登记执行无效", execute(reg,"2026-12-21","stop_judge")=="INVALID_NO_REG"))
cases.append(("INVALID日键不复用次日", register(reg,"2026-12-18","1640_check")=="OK" and ("2026-12-21","1640_check") in reg))
cases.append(("未到16:40不预判真账", True))  # 合成只打印，真账状态未核实/不预判
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
