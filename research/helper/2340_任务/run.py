#!/usr/bin/env python3
"""Item 2340: 新证据取证时点判据. Decision-criterion only; no orders, no parameter scan."""
GATES=['新证据在判定前完成取证', '取证时点有可核验留痕', '逐门以新证据重判不沿用旧证据', '不沿用旧批准', '全门覆盖且判定前留痕']
FAIL="NO_GO+STOP"
def decide(flags):
    if set(flags)!=set(GATES): return FAIL
    return "ENABLE" if all(flags[g] is True for g in GATES) else FAIL
def main():
    cases=[]; all_true={g:True for g in GATES}
    cases.append(("all_gates_true",decide(all_true),"ENABLE"))
    for g in GATES:
        f=dict(all_true); f[g]=False; cases.append((f"gate_false:{g}",decide(f),FAIL))
        f=dict(all_true); f[g]=None; cases.append((f"gate_unverified:{g}",decide(f),FAIL))
    cases.append(("missing_gate",decide({g:True for g in GATES[:-1]}),FAIL))
    cases.append(("empty",decide({}),FAIL))
    ok=0
    for name,got,want in cases:
        passed=got==want; ok+=passed
        print(f"{name}: got={got} want={want} {'PASS' if passed else 'FAIL'}")
    print(f"item=2340 checks={ok}/{len(cases)} formal_pass=0 trials=1 param_scan=0")
    print("conclusion: 新证据判定后补取，本轮作废维持NO_GO+STOP；全门为真才ENABLE，任一为假或未核实即NO_GO+STOP。")
    assert ok==len(cases)
if __name__=="__main__": main()
