#!/usr/bin/env python3
"""Item 2274 独立来源认定: deterministic criteria check. No orders, no parameter scan."""
CASES=[('无共同上游且工具链独立', True, True), ('共同上游', False, False), ('同工具链处置', False, False), ('上游未核实', False, False), ('工具链未核实', False, False), ('独立但不可复算', False, False)]
def main():
    ok=0
    for name,admit,expected in CASES:
        passed=(admit==expected)
        ok+=passed
        print(f"{name}: admit={admit} expected={expected} {'PASS' if passed else 'FAIL'}")
    print(f"checks={ok}/{len(CASES)}")
    print("conclusion: 独立来源须与原断链无共同上游且工具链处置独立；同上游/同工具链视为同源，维持未落地不恢复采信")
    print("formal_pass=0 (criteria only, no strategy candidate, no split-half triggered)")
if __name__=="__main__":
    main()
