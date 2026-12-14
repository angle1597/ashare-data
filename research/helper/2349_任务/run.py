#!/usr/bin/env python3
"""Item 2349: 2344版本重跑一致性判据. Decision-criterion only; no orders, no parameter scan, no code change."""
GATES=['版本变更后重新冻结', '重跑输入与冻结版本一致', '重跑哈希与冻结基线一致', '哈希比对判定前留痕', '无未处置哈希不一致']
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
    print(f"item=2349 checks={ok}/{len(cases)} formal_pass=0 trials=1 param_scan=0")
    print("conclusion: 版本变更重冻结后重跑哈希不一致，维持未落地NO_GO+STOP；全门为真才ENABLE，任一为假或未核实即NO_GO+STOP。")
    assert ok==len(cases)
if __name__=="__main__": main()
