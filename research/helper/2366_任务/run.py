# 2366 2361重裁结论留痕判据：全门合取 fail-closed，只判据不下单
GATES=['重裁结论逐项留痕', '留痕含裁定人与时点', '留痕与分歧项一一对应', '留痕在判定前出具', '无无留痕重裁结论']
def judge(s):
    if not isinstance(s,dict) or not s: return "fail-closed"
    return "ENABLE" if all(s.get(g) is True for g in GATES) else "fail-closed"
def main():
    full={g:True for g in GATES}; cases=[("all_true",full,"ENABLE")]
    for g in GATES:
        c=dict(full); c[g]=False; cases.append((f"false:{g}",c,"fail-closed"))
    for g in GATES:
        c=dict(full); c[g]=None; cases.append((f"unverified:{g}",c,"fail-closed"))
    for g in GATES:
        c=dict(full); del c[g]; cases.append((f"missing:{g}",c,"fail-closed"))
    cases += [("empty",{},"fail-closed"),("all_false",{g:False for g in GATES},"fail-closed")]
    ok=0
    for name,s,exp in cases:
        got=judge(s); passed=got==exp; ok+=passed
        print(f"{name} -> {got} expected={exp} {'PASS' if passed else 'FAIL'}")
    print(f"checks {ok}/{len(cases)}")
    print("正式过线 0（判据项，非策略候选，五线/分半不适用）")
    assert ok==len(cases)
if __name__=="__main__": main()
