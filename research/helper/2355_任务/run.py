# 2355 2350同源判定标准判据: all gates true -> ENABLE, else NO_GO+STOP
GATES = ['同源判定标准事前冻结', '冻结时点早于核验', '标准覆盖人/工具/数据三类同源', '核验按冻结标准执行', '无事后改标准追认']
def judge(state):
    if not isinstance(state, dict) or not state:
        return "NO_GO+STOP"
    if set(state.keys()) != set(GATES):
        return "NO_GO+STOP"
    return "ENABLE" if all(state[g] is True for g in GATES) else "NO_GO+STOP"
def main():
    checks = []
    full = {g: True for g in GATES}
    checks.append(("all_true", judge(full), "ENABLE"))
    for g in GATES:
        s = dict(full); s[g] = False
        checks.append((f"false:{g}", judge(s), "NO_GO+STOP"))
        s = dict(full); s[g] = None
        checks.append((f"unverified:{g}", judge(s), "NO_GO+STOP"))
        s = dict(full); del s[g]
        checks.append((f"missing:{g}", judge(s), "NO_GO+STOP"))
    checks.append(("empty", judge({}), "NO_GO+STOP"))
    checks.append(("none_input", judge(None), "NO_GO+STOP"))
    ok = all(got == exp for _, got, exp in checks)
    for name, got, exp in checks:
        print(f"{name}: {got} (expected {exp})")
    print(f"checks: {sum(1 for _,g,e in checks if g==e)}/{len(checks)} passed")
    print("verdict_without_evidence:", judge({}))
    print("formal_pass_candidates: 0")
    assert ok
if __name__ == "__main__":
    main()
