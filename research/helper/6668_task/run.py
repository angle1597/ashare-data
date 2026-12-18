# 6668 评分榜次版新行登记去重（合成，只打印；不采集）
def can_register(registry,row):
    if row["date"] in {r["date"] for r in registry}: return False
    return row["trigger"]==row["status"]  # trigger须与次版在册/缺版状态一致
reg=[{"date":"2026-12-21","trigger":"present","status":"present"}]
cases=[
 (can_register([],reg[0]),"次版首登记放行"),
 (not can_register(reg,{"date":"2026-12-21","trigger":"present","status":"present"}),"双登记拒绝"),
 (not can_register([],{"date":"2026-12-22","trigger":"present","status":"missing"}),"trigger与缺版不一致拒绝"),
 (can_register(reg,{"date":"2026-12-22","trigger":"missing","status":"missing"}),"次日缺版登记放行"),
 (not can_register(reg,{"date":"2026-12-21","trigger":"missing","status":"missing"}),"同日改判登记拒绝"),
 (can_register(reg,{"date":"2026-12-23","trigger":"present","status":"present"}),"隔日在册登记放行"),
 (not can_register([],{"date":"2026-12-22","trigger":"missing","status":"present"}),"trigger与在册不一致拒绝"),
 (len({r["date"] for r in reg})==1,"登记键date单行"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
