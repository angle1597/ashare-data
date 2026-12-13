#!/usr/bin/env python3
"""2283: 2278双人复算环境一致性判据（合成用例，非回测，不下单）。

规则: 双人复算须环境/版本/输入哈希一致且结果哈希一致才启用(判据层);
任一不一致或未记录(含空字符串/空白/None,含双方同缺) = 维持 NO_GO+STOP。
本脚本只判据,不下单,不产生正式过线结论。全部用例为合成,标注 SYNTHETIC。
"""
FIELDS = ["env", "version", "input_hash", "result_hash"]

def _norm(v):
    if v is None:
        return None
    s = str(v).strip()
    return s if s else None

def decide(a, b):
    """a,b: dict with FIELDS. Return (decision, reasons)."""
    reasons = []
    for f in FIELDS:
        va, vb = _norm(a.get(f)), _norm(b.get(f))
        if va is None or vb is None:
            reasons.append(f"missing:{f}")
        elif va != vb:
            reasons.append(f"mismatch:{f}")
    if reasons:
        return "NO_GO+STOP", reasons
    return "ENABLE_GATE_PASS", ["all_consistent"]

BASE = {"env": "syn-env-A", "version": "syn-ver-1", "input_hash": "syn-in-aaa", "result_hash": "syn-out-111"}

def variant(**kw):
    d = dict(BASE); d.update(kw); return d

CASES = [
    # (name, a, b, expected)
    ("all_consistent", BASE, dict(BASE), "ENABLE_GATE_PASS"),
    ("env_mismatch", BASE, variant(env="syn-env-B"), "NO_GO+STOP"),
    ("version_mismatch", BASE, variant(version="syn-ver-2"), "NO_GO+STOP"),
    ("input_hash_mismatch", BASE, variant(input_hash="syn-in-bbb"), "NO_GO+STOP"),
    ("result_hash_mismatch", BASE, variant(result_hash="syn-out-222"), "NO_GO+STOP"),
    ("env_missing_one_side", BASE, variant(env=None), "NO_GO+STOP"),
    ("version_missing_empty", BASE, variant(version=""), "NO_GO+STOP"),
    ("input_hash_missing_blank", BASE, variant(input_hash="   "), "NO_GO+STOP"),
    ("result_hash_missing_one_side", variant(result_hash=None), BASE, "NO_GO+STOP"),
    ("both_missing_result_hash", variant(result_hash=None), variant(result_hash=""), "NO_GO+STOP"),
    ("multi_mismatch_env_and_result", BASE, variant(env="syn-env-B", result_hash="syn-out-222"), "NO_GO+STOP"),
]

def main():
    print("SYNTHETIC 2283 dual-recompute env/version/input/result consistency gate; not backtest; no order")
    print(f"FIELDS {','.join(FIELDS)}")
    passed = 0
    for i, (name, a, b, expected) in enumerate(CASES, 1):
        decision, reasons = decide(a, b)
        ok = decision == expected
        passed += ok
        print(f"CHECK{i} {name} decision={decision} expected={expected} reasons={','.join(reasons)} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
    print("CONCLUSION enable_only_if_env_version_input_hash_and_result_hash_all_consistent_and_recorded; any_mismatch_or_missing=NO_GO+STOP; gate_only_no_order")
    assert passed == len(CASES), "synthetic checks failed"

if __name__ == "__main__":
    main()
