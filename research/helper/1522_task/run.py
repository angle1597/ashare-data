#!/usr/bin/env python3
# Inherited 1517: 40 counters=10 fields x4 kinds; dry-run injection only
fields=[f"f{i}" for i in range(10)]; kinds=["trigger","rollback","falsepos","miss"]
def run(inject_field=None, inject_kind=None):
    c={ (f,k):0 for f in fields for k in kinds}
    for f in fields: c[(f,"trigger")]+=1; c[(f,"rollback")]+=1
    if inject_field: c[(inject_field,inject_kind)]+=1
    return c
base=run(); assert len(base)==40 and sum(base.values())==20
lines=["1522 counter false-alarm/miss injection dry-run (no real fetch, not implemented)"]
for kind in ["falsepos","miss"]:
    affected=[]
    for f in fields:
        c=run(f,kind)
        diff=[k for k in c if c[k]!=base[k]]
        affected.append(len(diff))
        assert diff==[(f,kind)]
    lines.append(f"inject {kind}: 10 single-field trials, each affects exactly {affected[0]} counter, other 39 unchanged, isolation=10/10")
lines.append("double_inject_same_field: falsepos+miss on f0 affects 2 counters, other 38 unchanged")
c=run("f0","falsepos"); c[("f0","miss")]+=1
lines.append(f"check changed={sum(1 for k in c if c[k]!=base[k])} unchanged={sum(1 for k in c if c[k]==base[k])}")
lines.append("real_fetch=0 implemented=False new_params=0 formal_pass=False")
print("\n".join(lines))
