def reconcile(judgment, ledger):
    trig={(d,c) for d,c,t in judgment if t}
    untrig={(d,c) for d,c,t in judgment if not t}
    led=set(ledger)
    if led & untrig: return "INVALID_untriggered_in_ledger"
    if led - trig: return "INVALID_ledger_extra"
    if trig - led: return "INVALID_triggered_missing_ledger"
    return "OK"
J=[("2026-12-21","000001",1),("2026-12-21","000002",0)]
cases=[
 (J,[("2026-12-21","000001")],"OK"),
 (J,[("2026-12-21","000001"),("2026-12-21","000009")],"INVALID_ledger_extra"),
 (J,[],"INVALID_triggered_missing_ledger"),
 (J,[("2026-12-21","000001"),("2026-12-21","000002")],"INVALID_untriggered_in_ledger"),
]
ok=0
for j,l,exp in cases:
    got=reconcile(j,l); ok+=got==exp
    print("ledger=",l,"->",got,"expected",exp)
print(f"synthetic={ok}/{len(cases)} key=signal_date+code invalid_no_count_change formal_pass=0")
assert ok==len(cases)
