#!/usr/bin/env python3
"""Item 2342: 复核意见分歧裁定判据. Decision-criterion only; no orders, no parameter scan."""
GATES=['复核意见分歧逐项留痕', '分歧经独立裁定人裁定', '裁定人在判定前出具裁定', '裁定理由经独立复核', '无未消解分歧']
FAIL="fail-closed"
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
    print(f"item=2342 checks={ok}/{len(cases)} formal_pass=0 trials=1 param_scan=0")
    print("conclusion: 理由复核分歧未裁定，维持fail-closed；全门为真才ENABLE，任一为假或未核实即fail-closed。")
    assert ok==len(cases)
if __name__=="__main__": main()
