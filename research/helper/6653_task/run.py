def reconcile(reg, ledger):
    # reg: date->trigger ; ledger: date->status ; trigger must equal status
    if set(reg)!=set(ledger): return "INVALID"
    return "VALID" if all(reg[d]==ledger[d] for d in reg) else "INVALID"
a={"2026-12-18":"present","2026-12-21":"missing"}
cases=[("全一致",reconcile(a,dict(a)),"VALID"),
("登记单边多出",reconcile(a,{"2026-12-18":"present"}),"INVALID"),
("账本单边多出",reconcile({"2026-12-18":"present"},a),"INVALID"),
("双空",reconcile({},{}),"VALID"),
("trigger不一致",reconcile(a,{"2026-12-18":"missing","2026-12-21":"missing"}),"INVALID"),
("在册一致",reconcile({"2026-12-21":"present"},{"2026-12-21":"present"}),"VALID"),
("缺版一致",reconcile({"2026-12-21":"missing"},{"2026-12-21":"missing"}),"VALID"),
("403状态不一致",reconcile({"2026-12-21":"stop403"},{"2026-12-21":"missing"}),"INVALID")]

ok=0
for name,got,want in cases:
    s='PASS' if got==want else 'FAIL'; ok+=got==want
    print(f'{name}|got={got}|want={want}|{s}')
print(f'cases={ok}/{len(cases)} formal_pass=0')
assert ok==len(cases)
