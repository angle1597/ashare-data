#!/usr/bin/env python3
"""Item 2327: 复核意见分歧判据. Decision-criterion only; no orders, no parameter scan."""
GATES=['分歧逐项留痕', '裁定人独立于提交人复核人批准人', '裁定理由与分歧一一对应', '裁定在判定前出具', '无未消解分歧']
FAIL="fail-closed"
def decide(flags):
    # flags: dict gate->True/False/None(未核实); any not-True fails closed
    if set(flags)!=set(GATES): return FAIL
    return "ENABLE" if all(flags[g] is True for g in GATES) else FAIL
def main():
    cases=[]
    all_true={g:True for g in GATES}
    cases.append(("all_gates_true",decide(all_true),"ENABLE"))
    for g in GATES:
        f=dict(all_true); f[g]=False
        cases.append((f"gate_false:{g}",decide(f),FAIL))
        f=dict(all_true); f[g]=None
        cases.append((f"gate_unverified:{g}",decide(f),FAIL))
    cases.append(("missing_gate",decide({g:True for g in GATES[:-1]}),FAIL))
    cases.append(("empty",decide({}),FAIL))
    ok=0
    for name,got,want in cases:
        passed=got==want; ok+=passed
        print(f"{name}: got={got} want={want} {'PASS' if passed else 'FAIL'}")
    print(f"item=2327 checks={ok}/{len(cases)} formal_pass=0 trials=1 param_scan=0")
    print("conclusion: 独立复核意见与消解理由分歧未消解，维持fail-closed；全门为真才ENABLE，任一为假或未核实即fail-closed。")
    assert ok==len(cases)
if __name__=="__main__": main()
