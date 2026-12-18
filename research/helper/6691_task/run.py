# 6691_task STOP次查新行登记去重守卫合成校验（合成副本，只打印，真账未碰）

reg=set()
def register(line,rd):
    if line not in (62,548,632): return "REJECT_BAD_LINE"
    if (line,rd) in reg: return "REJECT_DUP"
    reg.add((line,rd)); return "OK"
def review(line,rd):
    return "OK" if (line,rd) in reg else "INVALID_NO_REG"
cases=[
 ("次查新行登记62", register(62,"2026-12-21"), "OK"),
 ("同日另一line登记548", register(548,"2026-12-21"), "OK"),
 ("重复登记同键拒绝", register(62,"2026-12-21"), "REJECT_DUP"),
 ("已登记复核放行", review(62,"2026-12-21"), "OK"),
 ("未登记复核无效", review(632,"2026-12-21"), "INVALID_NO_REG"),
 ("非法line拒绝", register(999,"2026-12-21"), "REJECT_BAD_LINE"),
 ("INVALID日旧键不串次查", review(62,"2026-12-18"), "INVALID_NO_REG"),
 ("次查新键独立登记", register(62,"2026-12-22"), "OK"),
]

ok=0
for name,got,want in cases:
    passed = got==want
    ok+=passed
    print(f"{name}|got={got}|want={want}|{'PASS' if passed else 'FAIL'}")
print(f"synthetic={ok}/{len(cases)}")
print("formal_pass=0")
