# 2292 2287复核接替交接判据 synthetic checks (SYNTHETIC, non-backtest)

FIELDS=["scope","evidence","open_issues","prior_conclusion"]
def decide(checklist, full_rerun):
    missing=[f for f in FIELDS if checklist.get(f) is None or str(checklist.get(f)).strip()==""]
    if missing:
        return "NO_GO+STOP","missing:"+",".join(missing)
    if not full_rerun:
        return "NO_GO+STOP","successor_no_full_rerun"
    return "ENABLE_GATE_PASS","handover_complete_full_rerun"
FULL={"scope":"s","evidence":"e","open_issues":"o","prior_conclusion":"c"}
def without(k):
    d=dict(FULL); d[k]=""; return d
CASES=[
 ("complete_and_rerun",(FULL,True),"ENABLE_GATE_PASS"),
 ("complete_no_rerun",(FULL,False),"NO_GO+STOP"),
 ("missing_scope",(without("scope"),True),"NO_GO+STOP"),
 ("missing_evidence",(without("evidence"),True),"NO_GO+STOP"),
 ("missing_open_issues",(without("open_issues"),True),"NO_GO+STOP"),
 ("missing_prior_conclusion",(without("prior_conclusion"),True),"NO_GO+STOP"),
 ("empty_checklist",({},True),"NO_GO+STOP"),
 ("blank_evidence",({**FULL,"evidence":"  "},True),"NO_GO+STOP"),
 ("none_scope",({**FULL,"scope":None},True),"NO_GO+STOP"),
 ("missing_and_no_rerun",(without("evidence"),False),"NO_GO+STOP"),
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
