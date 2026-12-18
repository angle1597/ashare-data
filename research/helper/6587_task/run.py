
FORBIDDEN={"return","pnl","profit","net_return","收益","终值"}
def guard(count_cumulative,checkpoint):
    if FORBIDDEN & set(checkpoint): return "REJECT return field"
    if checkpoint.get("target_n")!=50: return "REJECT target_n!=50"
    n=checkpoint.get("n_counted")
    if not isinstance(n,int) or n<0 or count_cumulative<0: return "REJECT negative/non-int"
    if n!=count_cumulative: return "REJECT n_counted!=COUNT累计"
    return "ACCEPT"
cases=[(0,{"n_counted":0,"target_n":50},"ACCEPT"),(3,{"n_counted":3,"target_n":50},"ACCEPT"),
       (3,{"n_counted":2,"target_n":50},"REJECT"),(0,{"n_counted":1,"target_n":50},"REJECT"),
       (3,{"n_counted":3,"target_n":50,"pnl":0.1},"REJECT"),(3,{"n_counted":3,"target_n":49},"REJECT"),
       (-1,{"n_counted":-1,"target_n":50},"REJECT")]
ok=0
for c,cp,exp in cases:
    got=guard(c,cp); p=got.startswith(exp); ok+=p
    print(f"[{'PASS' if p else 'FAIL'}] COUNT累计={c} checkpoint={cp} -> {got}")
print("现真值引用6582: COUNT累计=0 n_counted=0/50 一致；只打印不改真账")
print(f"6587 W4衔接键守卫合成校验 {ok}/{len(cases)}")
print("formal_pass=0"); assert ok==len(cases)
