# 2365 2360类型清单变更判据：全门合取 fail-closed，只判据不下单
GATES=['同源类型清单事前冻结', '清单变更逐项留痕', '变更后重新冻结清单', '按新清单重查全覆盖', '无沿用旧清单结论']
def judge(s):
    if not isinstance(s,dict) or not s: return "NO_GO+STOP"
    return "ENABLE" if all(s.get(g) is True for g in GATES) else "NO_GO+STOP"
def main():
    full={g:True for g in GATES}; cases=[("all_true",full,"ENABLE")]
    for g in GATES:
        c=dict(full); c[g]=False; cases.append((f"false:{g}",c,"NO_GO+STOP"))
    for g in GATES:
        c=dict(full); c[g]=None; cases.append((f"unverified:{g}",c,"NO_GO+STOP"))
    for g in GATES:
        c=dict(full); del c[g]; cases.append((f"missing:{g}",c,"NO_GO+STOP"))
    cases += [("empty",{},"NO_GO+STOP"),("all_false",{g:False for g in GATES},"NO_GO+STOP")]
    ok=0
    for name,s,exp in cases:
        got=judge(s); passed=got==exp; ok+=passed
        print(f"{name} -> {got} expected={exp} {'PASS' if passed else 'FAIL'}")
    print(f"checks {ok}/{len(cases)}")
    print("正式过线 0（判据项，非策略候选，五线/分半不适用）")
    assert ok==len(cases)
if __name__=="__main__": main()
