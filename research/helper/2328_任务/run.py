#!/usr/bin/env python3
"""Item 2328: 差异留痕复核判据. Decision-criterion only; no orders, no parameter scan."""
GATES=['新旧结论差异逐项留痕', '留痕含字段旧值新值与理由', '复核人独立于留痕编制人', '复核覆盖全部差异项', '复核意见在判定前出具并留痕']
FAIL="NO_GO+STOP"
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
    print(f"item=2328 checks={ok}/{len(cases)} formal_pass=0 trials=1 param_scan=0")
    print("conclusion: 差异留痕未经独立复核，维持NO_GO+STOP；全门为真才ENABLE，任一为假或未核实即NO_GO+STOP。")
    assert ok==len(cases)
if __name__=="__main__": main()
