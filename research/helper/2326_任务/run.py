#!/usr/bin/env python3
"""Item 2326: 旧版引用扫描覆盖判据. Decision-criterion only; no orders, no parameter scan."""
GATES=['全部引用点已事前枚举', '扫描覆盖率等于全部引用点', '扫描未发现旧版本引用', '扫描工具与规则版本已冻结', '未解析引用数为零']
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
    print(f"item=2326 checks={ok}/{len(cases)} formal_pass=0 trials=1 param_scan=0")
    print("conclusion: 旧版引用扫描未覆盖全部引用点则覆盖不全，维持fail-closed；全门为真才ENABLE，任一为假或未核实即fail-closed。")
    assert ok==len(cases)
if __name__=="__main__": main()
