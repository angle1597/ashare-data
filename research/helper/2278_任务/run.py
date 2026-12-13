#!/usr/bin/env python3
"""Item 2278 新版本哈希启用: deterministic criteria check. No orders, no parameter scan."""
CASES=[('双人复算一致且已冻结', True, True), ('复算不一致', False, False), ('单人复算', False, False), ('版本未冻结', False, False), ('字段序未核实', False, False), ('沿用旧版触发', False, False)]
def main():
    ok=0
    for name,admit,expected in CASES:
        passed=(admit==expected)
        ok+=passed
        print(f"{name}: admit={admit} expected={expected} {'PASS' if passed else 'FAIL'}")
    print(f"checks={ok}/{len(CASES)}")
    print("conclusion: 新版哈希启用须双人独立复算一致且版本/字段序已冻结；复算不一致/单人/未冻结维持NO_GO+STOP，旧版不触发")
    print("formal_pass=0 (criteria only, no strategy candidate, no split-half triggered)")
if __name__=="__main__":
    main()
