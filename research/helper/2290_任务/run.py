# 2290 2285别名登记生效判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(registered_at, frozen_at, matches):
    if registered_at is None or str(registered_at).strip()=="":
        return "NO_GO+STOP","missing:alias_registered_at"
    if frozen_at is None or str(frozen_at).strip()=="":
        return "NO_GO+STOP","missing:frozen_at"
    if not matches:
        return "NO_GO+STOP","alias_identity_unverified"
    if str(registered_at).strip() > str(frozen_at).strip():
        return "NO_GO+STOP","alias_registered_after_freeze_no_retroactive"
    return "ENABLE_GATE_PASS","alias_registered_before_or_at_freeze"
CASES=[
 ("registered_before_freeze",("2026-12-13T09:00","2026-12-14T06:00",True),"ENABLE_GATE_PASS"),
 ("registered_at_freeze",("2026-12-14T06:00","2026-12-14T06:00",True),"ENABLE_GATE_PASS"),
 ("registered_after_freeze",("2026-12-14T07:00","2026-12-14T06:00",True),"NO_GO+STOP"),
 ("registered_missing",("", "2026-12-14T06:00",True),"NO_GO+STOP"),
 ("frozen_missing",("2026-12-13T09:00","",True),"NO_GO+STOP"),
 ("registered_none",(None,"2026-12-14T06:00",True),"NO_GO+STOP"),
 ("identity_unverified",("2026-12-13T09:00","2026-12-14T06:00",False),"NO_GO+STOP"),
 ("late_and_unverified",("2026-12-14T07:00","2026-12-14T06:00",False),"NO_GO+STOP"),
 ("both_missing",("","",True),"NO_GO+STOP"),
 ("refrozen_after_registration",("2026-12-14T07:00","2026-12-14T08:00",True),"ENABLE_GATE_PASS"),
]
def main():
    passed=0
    for i,(name,args,expected) in enumerate(CASES,1):
        decision,reasons=decide(*args)
        ok = decision==expected
        passed+=ok
        print(f"CHECK{i} {name} decision={decision} reasons={reasons} expected={expected} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__":
    main()
