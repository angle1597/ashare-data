#!/usr/bin/env python3
"""Item 2276 重生成一致性容差: deterministic criteria check. No orders, no parameter scan."""
CASES=[('逐字段完全一致', True, True), ('一字段不一致', False, False), ('缺字段', False, False), ('多字段', False, False), ('仅格式差未核实', False, False), ('基准未冻结', False, False)]
def main():
    ok=0
    for name,admit,expected in CASES:
        passed=(admit==expected)
        ok+=passed
        print(f"{name}: admit={admit} expected={expected} {'PASS' if passed else 'FAIL'}")
    print(f"checks={ok}/{len(CASES)}")
    print("conclusion: 第三方重生成须与冻结基准逐字段完全一致（容差0），任一字段不一致/缺失/多余维持fail-closed不沿用")
    print("formal_pass=0 (criteria only, no strategy candidate, no split-half triggered)")
if __name__=="__main__":
    main()
