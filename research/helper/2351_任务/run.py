#!/usr/bin/env python3
"""Item 2351: 2346复核意见分歧裁定判据. Decision-criterion only; no orders, no parameter scan."""
GATES=['分歧清单事前冻结', '裁定规则事前明确', '全部变更理由分歧已裁定', '裁定结论复核全覆盖', '无未裁定分歧']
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
    print(f"item=2351 checks={ok}/{len(cases)} formal_pass=0 trials=1 param_scan=0")
    print("conclusion: 变更理由复核分歧未裁定，维持fail-closed（NO_GO+STOP）；全门为真才ENABLE，任一为假、未核实或缺失即fail-closed。")
    assert ok==len(cases)
if __name__=="__main__": main()
