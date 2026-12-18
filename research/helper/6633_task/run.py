"""合成守卫校验，只打印，不碰真账/真源。"""

def reconcile(reg, ledger):
    rd=[d for d,_ in reg]; ld=[d for d,_ in ledger]
    if len(rd)!=len(set(rd)) or len(ld)!=len(set(ld)): return "INVALID_DUP"
    if set(rd)!=set(ld): return "INVALID"
    lm=dict(ledger)
    for d,trig in reg:
        if (trig=="present") != (lm[d]=="present"): return "INVALID_TRIGGER"
    return "VALID"
cases=[
 ("在册一致", reconcile([("2026-12-21","present")],[("2026-12-21","present")]), "VALID"),
 ("缺版一致", reconcile([("2026-12-21","missing")],[("2026-12-21","missing")]), "VALID"),
 ("两日一致", reconcile([("2026-12-21","present"),("2026-12-22","missing")],[("2026-12-21","present"),("2026-12-22","missing")]), "VALID"),
 ("登记单边多出", reconcile([("2026-12-21","present"),("2026-12-22","present")],[("2026-12-21","present")]), "INVALID"),
 ("账本单边多出", reconcile([("2026-12-21","present")],[("2026-12-21","present"),("2026-12-22","missing")]), "INVALID"),
 ("trigger不一致", reconcile([("2026-12-21","present")],[("2026-12-21","missing")]), "INVALID_TRIGGER"),
 ("登记重复date", reconcile([("2026-12-21","present")]*2,[("2026-12-21","present")]), "INVALID_DUP"),
 ("双空", reconcile([],[]), "VALID"),
]

ok=0
for name,got,want in cases:
    passed = got==want; ok+=passed
    print(f"{name}|got={got}|want={want}|{'PASS' if passed else 'FAIL'}")
print(f"cases={ok}/{len(cases)} formal_pass=0")
assert ok==len(cases)
