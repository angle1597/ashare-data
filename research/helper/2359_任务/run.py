# 2359 2354基线来源核验判据: all gates true -> ENABLE, else 未落地NO_GO+STOP
GATES = ['基线来源逐项留痕', '来源核验人独立于冻结人', '核验覆盖全部基线项', '核验在判定前完成', '无未核验基线来源']
def judge(state):
    if not isinstance(state, dict) or not state:
        return "未落地NO_GO+STOP"
    if set(state.keys()) != set(GATES):
        return "未落地NO_GO+STOP"
    return "ENABLE" if all(state[g] is True for g in GATES) else "未落地NO_GO+STOP"
def main():
    checks = []
    full = {g: True for g in GATES}
    checks.append(("all_true", judge(full), "ENABLE"))
    for g in GATES:
        s = dict(full); s[g] = False
        checks.append((f"false:{g}", judge(s), "未落地NO_GO+STOP"))
        s = dict(full); s[g] = None
        checks.append((f"unverified:{g}", judge(s), "未落地NO_GO+STOP"))
        s = dict(full); del s[g]
        checks.append((f"missing:{g}", judge(s), "未落地NO_GO+STOP"))
    checks.append(("empty", judge({}), "未落地NO_GO+STOP"))
    checks.append(("none_input", judge(None), "未落地NO_GO+STOP"))
    ok = all(got == exp for _, got, exp in checks)
    for name, got, exp in checks:
        print(f"{name}: {got} (expected {exp})")
    print(f"checks: {sum(1 for _,g,e in checks if g==e)}/{len(checks)} passed")
    print("verdict_without_evidence:", judge({}))
    print("formal_pass_candidates: 0")
    assert ok
if __name__ == "__main__":
    main()
