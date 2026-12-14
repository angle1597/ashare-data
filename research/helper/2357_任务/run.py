# 2357 2352身份冻结变更判据: all gates true -> ENABLE, else fail-closed
GATES = ['身份变更逐项留痕', '变更后重新冻结身份', '按新身份重核独立性', '重核覆盖全部裁定/复核项', '无沿用旧身份结论']
def judge(state):
    if not isinstance(state, dict) or not state:
        return "fail-closed"
    if set(state.keys()) != set(GATES):
        return "fail-closed"
    return "ENABLE" if all(state[g] is True for g in GATES) else "fail-closed"
def main():
    checks = []
    full = {g: True for g in GATES}
    checks.append(("all_true", judge(full), "ENABLE"))
    for g in GATES:
        s = dict(full); s[g] = False
        checks.append((f"false:{g}", judge(s), "fail-closed"))
        s = dict(full); s[g] = None
        checks.append((f"unverified:{g}", judge(s), "fail-closed"))
        s = dict(full); del s[g]
        checks.append((f"missing:{g}", judge(s), "fail-closed"))
    checks.append(("empty", judge({}), "fail-closed"))
    checks.append(("none_input", judge(None), "fail-closed"))
    ok = all(got == exp for _, got, exp in checks)
    for name, got, exp in checks:
        print(f"{name}: {got} (expected {exp})")
    print(f"checks: {sum(1 for _,g,e in checks if g==e)}/{len(checks)} passed")
    print("verdict_without_evidence:", judge({}))
    print("formal_pass_candidates: 0")
    assert ok
if __name__ == "__main__":
    main()
