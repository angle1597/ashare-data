# 2367 2362重核覆盖判据：全门合取 fail-closed，只判据不下单
GATES=['身份变更项清单事前冻结', '重核覆盖全部变更项', '重核人异于变更人', '判定前完成并留痕', '无未重核变更项']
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
