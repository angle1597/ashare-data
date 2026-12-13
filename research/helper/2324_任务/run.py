#!/usr/bin/env python3
"""Item 2324: 工具链组件清单冻结判据. Decision-criterion only; no orders, no parameter scan."""
GATES=['清单在测量前冻结', '清单含测量与时钟源全部关键组件', '组件版本与校准源逐项记录', '清单哈希已记录', '冻结后无未留痕变更', '独立核实人异于清单编制人']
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
    print(f"item=2324 checks={ok}/{len(cases)} formal_pass=0 trials=1 param_scan=0")
    print("conclusion: 测量/时钟源组件清单未事前冻结则独立性不可判，维持未落地NO_GO+STOP；全门为真才ENABLE，任一为假或未核实即NO_GO+STOP。")
    assert ok==len(cases)
if __name__=="__main__": main()
