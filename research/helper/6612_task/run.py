# 6612 合成校验: 判定登记 vs 积累账本, 只打印不采集
def reconcile(registry, ledger):
    rd=[r["date"] for r in registry]; ld=[r["date"] for r in ledger]
    if len(rd)!=len(set(rd)) or len(ld)!=len(set(ld)): return "INVALID_DUP"
    if set(rd)!=set(ld): return "INVALID_REGISTRY_EXTRA" if set(rd)-set(ld) else "INVALID_LEDGER_EXTRA"
    led={r["date"]:r["status"] for r in ledger}
    for r in registry:
        want={"present":"TRIGGER_PRESENT","missing":"TRIGGER_MISSING","blocked403":"TRIGGER_BLOCKED403"}.get(led[r["date"]])
        if want is None or r["trigger"]!=want: return "INVALID_TRIGGER"
    return "OK"
G=lambda d,t: {"date":d,"trigger":t}; L=lambda d,s: {"date":d,"status":s}
d1,d2="2026-12-18","2026-12-21"
cases=[
 ([G(d1,"TRIGGER_PRESENT")],[L(d1,"present")],"OK"),
 ([G(d2,"TRIGGER_MISSING")],[L(d2,"missing")],"OK"),
 ([G(d2,"TRIGGER_BLOCKED403")],[L(d2,"blocked403")],"OK"),
 ([G(d2,"TRIGGER_PRESENT")],[L(d2,"missing")],"INVALID_TRIGGER"),
 ([G(d1,"TRIGGER_PRESENT"),G(d2,"TRIGGER_MISSING")],[L(d1,"present")],"INVALID_REGISTRY_EXTRA"),
 ([G(d1,"TRIGGER_PRESENT")],[L(d1,"present"),L(d2,"missing")],"INVALID_LEDGER_EXTRA"),
 ([G(d1,"TRIGGER_PRESENT"),G(d1,"TRIGGER_PRESENT")],[L(d1,"present")],"INVALID_DUP"),
 ([],[],"OK"),
]
ok=0
for i,(r,l,e) in enumerate(cases,1):
    g=reconcile(r,l); ok+=g==e; print(f"case{i}|expect={e}|got={g}")
print(f"synthetic={ok}/{len(cases)} key=date trigger_matches_status=1 single_side_extra_invalid=1 no_collection=1")
print("formal_pass=0"); assert ok==len(cases)
