"""合成守卫校验，只打印，不碰真账/真源。"""

def reconcile(reg, exe):
    if len(reg)!=len(set(reg)) or len(exe)!=len(set(exe)): return "INVALID_DUP"
    return "VALID" if set(reg)==set(exe) else "INVALID"
D="2026-12-18"; S=["16:40_check","16:45_firstcheck","stop_judge"]
full=[(D,s) for s in S]
cases=[
 ("全一致", reconcile(full,full), "VALID"),
 ("登记单边多出", reconcile(full,full[:2]), "INVALID"),
 ("执行单边多出", reconcile(full[:2],full), "INVALID"),
 ("双空集合", reconcile([],[]), "VALID"),
 ("登记重复键", reconcile(full+[full[0]],full), "INVALID_DUP"),
 ("执行重复键", reconcile(full,full+[full[0]]), "INVALID_DUP"),
 ("日期错位", reconcile(full,[("2026-12-21",s) for s in S]), "INVALID"),
 ("step名错位", reconcile(full,[(D,"16:40_check"),(D,"16:45_firstcheck"),(D,"stop")]), "INVALID"),
]

ok=0
for name,got,want in cases:
    passed = got==want; ok+=passed
    print(f"{name}|got={got}|want={want}|{'PASS' if passed else 'FAIL'}")
print(f"cases={ok}/{len(cases)} formal_pass=0")
assert ok==len(cases)
