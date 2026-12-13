fields=[f"f{i}" for i in range(1,11)]; kinds=["trigger","rollback","falsepos","miss"]
counters={(f,k):0 for f in fields for k in kinds}
for f in fields:
    counters[(f,"trigger")]+=1; counters[(f,"rollback")]+=1  # dry-run linkage
assert len(counters)==40
print(f"counters={len(counters)} fields={len(fields)} kinds={len(kinds)}")
print(f"trigger_total={sum(v for (f,k),v in counters.items() if k=='trigger')} rollback_total={sum(v for (f,k),v in counters.items() if k=='rollback')}")
print(f"falsepos_total={sum(v for (f,k),v in counters.items() if k=='falsepos')} miss_total={sum(v for (f,k),v in counters.items() if k=='miss')}")
print("real_fetch=0 implemented=False new_params=0 formal_pass=False")
