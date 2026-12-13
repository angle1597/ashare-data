#!/usr/bin/env python3
"""2243 09:00前总阻断清单v2：四线阻断组合枚举。只汇总不下单。"""
from itertools import product

# 四线当前态：True=已清（有解除证据），False=未清。依据见 report.md 背景汇总，未核实不编。
LINES = [
    ("C1-C6", False, "2233两门8192组仅17组REJUDGE_ONLY；2235 C5不豁免C6，当前NO_GO+STOP"),
    ("STOP", False, "2225 STOP七位全缺失维持；2235当前NO_GO+STOP"),
    ("守卫", False, "2234守卫0/14未落地"),
    ("宣告", False, "2232宣告八槽位缺七未生效"),
]
# 交叉核对（非第五线）
CROSS = ("2238 v3九情形", 9, "全NO_GO_REFUSE_DENOM")

def verdict(cleared):
    """任一未清→NO_GO+STOP；全清→仅重判(REJUDGE_ONLY)不自动GO。"""
    if all(cleared):
        return "REJUDGE_ONLY"
    return "NO_GO+STOP"

def main():
    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))
        print(f"check {name}: {'PASS' if cond else 'FAIL'}")

    print("== 2243 总阻断清单v2 四线现状 ==")
    for name, cleared, basis in LINES:
        print(f"{name}: {'已清' if cleared else '未清'} | {basis}")
    print(f"交叉核对 {CROSS[0]}: {CROSS[2]}（{CROSS[1]}情形）")

    print("\n== 四线组合枚举 (C1-C6,STOP,守卫,宣告) 1=已清 0=未清 ==")
    combos = list(product([True, False], repeat=4))
    counts = {}
    for c in combos:
        v = verdict(c)
        counts[v] = counts.get(v, 0) + 1
        print("".join("1" if x else "0" for x in c), "->", v)
    print("组合计数:", counts, "总数:", len(combos))

    current = tuple(c for _, c, _ in LINES)
    cur = verdict(current)
    print("\n当前态:", "".join("1" if x else "0" for x in current), "->", cur)
    print("正式过线: 0（只汇总不下单）")

    chk("lines_4", len(LINES) == 4)
    chk("combos_16", len(combos) == 16)
    chk("any_uncleared_no_go_stop_15", counts.get("NO_GO+STOP") == 15)
    chk("all_cleared_rejudge_only_1", counts.get("REJUDGE_ONLY") == 1)
    chk("no_auto_go", all(verdict(c) != "GO" for c in combos))
    chk("current_all_uncleared", current == (False, False, False, False))
    chk("current_no_go_stop", cur == "NO_GO+STOP")
    chk("guard_0_of_14", "0/14" in LINES[2][2])
    chk("announce_missing_7_of_8", "缺七" in LINES[3][2])
    chk("stop_7_missing", "七位全缺失" in LINES[1][2])
    chk("c_line_17_of_8192", "8192" in LINES[0][2] and "17组" in LINES[0][2])
    chk("cross_v3_9_no_go", CROSS[1] == 9 and "NO_GO_REFUSE_DENOM" in CROSS[2])

    passed = sum(1 for _, ok in checks if ok)
    print(f"\nchecks {passed}/{len(checks)} {'ALL PASS' if passed == len(checks) else 'FAIL'}")
    assert passed == len(checks)

if __name__ == "__main__":
    main()
