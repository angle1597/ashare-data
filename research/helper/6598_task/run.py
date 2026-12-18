# 6598: conflict-row registry guard linked to 6591 (synthetic)
from datetime import datetime, timedelta
def validate(registry, conflict_keys):
    keys=[(r["date"],r["code"]) for r in registry]
    if len(keys)!=len(set(keys)): return "REJECT dup registry date+code"
    for r in registry:
        if r["rule_version"]!="conflict-registry-v1": return "REJECT version"
        if len(set(r["lines"]))<2 or not set(r["lines"])<= {"62","548","632"}: return "REJECT lines"
        deadline=datetime.fromisoformat(r["date"])+timedelta(days=1,hours=9)
        if datetime.fromisoformat(r["registered_at"])>deadline: return "REJECT backfilled registration"
    if set(keys)!=set(conflict_keys): return "INVALID merged stats: registry mismatch"
    return "PASS"
D="2027-04-15"
reg=[{"date":D,"code":"SYN1","lines":("548","632"),"registered_at":"2027-04-15T16:40","rule_version":"conflict-registry-v1"}]
cases=[
 ("registered on time matches",reg,[(D,"SYN1")],"PASS"),
 ("registry missing invalidates",[],[(D,"SYN1")],"INVALID"),
 ("extra registry invalidates",reg,[],"INVALID"),
 ("backfilled registration rejected",[{**reg[0],"registered_at":"2027-04-17T10:00"}],[(D,"SYN1")],"REJECT"),
 ("duplicate registry rejected",reg+reg,[(D,"SYN1")],"REJECT"),
 ("single line rejected",[{**reg[0],"lines":("548",)}],[(D,"SYN1")],"REJECT"),
 ("deadline boundary ok",[{**reg[0],"registered_at":"2027-04-16T09:00"}],[(D,"SYN1")],"PASS"),
]
ok=0
for name,r,ck,exp in cases:
    got=validate(r,ck); good=got.startswith(exp); ok+=good
    print(f"{'PASS' if good else 'FAIL'} {name}: {got}")
print(f"6598 conflict registry guard {ok}/{len(cases)}")
print("formal_pass=0")
