# 2302 2297模板版本升级迁移判据 synthetic checks (SYNTHETIC, non-backtest)

def decide(list_ver, current_ver, items_complete):
    if list_ver is None or str(list_ver).strip()=="":
        return "NO_GO+STOP","missing:list_template_version"
    if current_ver is None or str(current_ver).strip()=="":
        return "NO_GO+STOP","missing:current_template_version"
    if str(list_ver).strip()!=str(current_ver).strip():
        return "NO_GO+STOP","template_upgraded_list_not_migrated_fail_closed"
    if not items_complete:
        return "NO_GO+STOP","items_incomplete"
    return "ENABLE_GATE_PASS","template_aligned_items_complete"
CASES=[
 ("aligned_complete",("v2","v2",True),"ENABLE_GATE_PASS"),
 ("old_template",("v1","v2",True),"NO_GO+STOP"),
 ("aligned_incomplete",("v2","v2",False),"NO_GO+STOP"),
 ("missing_list",("","v2",True),"NO_GO+STOP"),
 ("missing_current",("v2","",True),"NO_GO+STOP"),
 ("none_list",(None,"v2",True),"NO_GO+STOP"),
 ("old_incomplete",("v1","v2",False),"NO_GO+STOP"),
 ("aligned_v3",("v3","v3",True),"ENABLE_GATE_PASS"),
]
def main():
    passed=0
    for i,(name,args,expected) in enumerate(CASES,1):
        decision,reasons=decide(*args)
        ok=decision==expected; passed+=ok
        print(f"CHECK{i} {name} decision={decision} reasons={reasons} expected={expected} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__":
    main()
