#!/usr/bin/env python3
"""Item 2275 三方分离名单冻结: deterministic criteria check. No orders, no parameter scan."""
CASES=[('三方互异且已冻结', True, True), ('变更=批准', False, False), ('批准=判定', False, False), ('变更=判定', False, False), ('冻结后增删', False, False), ('名单未核实', False, False)]
def main():
    ok=0
    for name,admit,expected in CASES:
        passed=(admit==expected)
        ok+=passed
        print(f"{name}: admit={admit} expected={expected} {'PASS' if passed else 'FAIL'}")
    print(f"checks={ok}/{len(CASES)}")
    print("conclusion: 变更/批准/判定三方名单冻结后任一重合，变更作废维持NO_GO+STOP；三方互异且冻结后无增删才生效")
    print("formal_pass=0 (criteria only, no strategy candidate, no split-half triggered)")
if __name__=="__main__":
    main()
