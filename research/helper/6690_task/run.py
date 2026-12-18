# 6690_task 双时点次日新行登记去重守卫合成校验（合成副本，只打印，真账未碰）

reg=set()
def register(date,step):
    if step not in ("16:40","16:45"): return "REJECT_BAD_STEP"
    if (date,step) in reg: return "REJECT_DUP"
    reg.add((date,step)); return "OK"
def execute(date,step):
    return "OK" if (date,step) in reg else "INVALID_NO_REG"
cases=[
 ("次日新行登记16:40", register("2026-12-21","16:40"), "OK"),
 ("同日另一step登记16:45", register("2026-12-21","16:45"), "OK"),
 ("重复登记同键拒绝", register("2026-12-21","16:40"), "REJECT_DUP"),
 ("已登记执行放行", execute("2026-12-21","16:40"), "OK"),
 ("未登记执行无效", execute("2026-12-22","16:40"), "INVALID_NO_REG"),
 ("非法step拒绝", register("2026-12-22","09:32"), "REJECT_BAD_STEP"),
 ("INVALID日旧键不串次日", execute("2026-12-18","16:40"), "INVALID_NO_REG"),
 ("次日新键独立登记", register("2026-12-22","16:40"), "OK"),
]

ok=0
for name,got,want in cases:
    passed = got==want
    ok+=passed
    print(f"{name}|got={got}|want={want}|{'PASS' if passed else 'FAIL'}")
print(f"synthetic={ok}/{len(cases)}")
print("formal_pass=0")
