# 6610 合成校验: STOP告警登记键=line+missing集合, 未到16:45不实查
def check(alerts, registry):
    keys=[(a["line"],tuple(sorted(a["missing"]))) for a in alerts]
    if len(keys)!=len(set(keys)): return "REJECT_DUP_ALERT"
    reg=[(r["line"],tuple(sorted(r["missing"]))) for r in registry]
    if len(reg)!=len(set(reg)): return "REJECT_DUP_REGISTRY"
    if set(keys)!=set(reg): return "INVALID_UNREGISTERED" if set(keys)-set(reg) else "INVALID_ORPHAN_REGISTRY"
    return "OK"
A=lambda m,l="96": {"line":l,"missing":m}
cases=[
 ([A(["2026-12-17"])],[A(["2026-12-17"])],"OK"),
 ([A(["2026-12-17"]),A(["2026-12-17"])],[A(["2026-12-17"])],"REJECT_DUP_ALERT"),
 ([A(["2026-12-17"])],[],"INVALID_UNREGISTERED"),
 ([],[A(["2026-12-17"])],"INVALID_ORPHAN_REGISTRY"),
 ([A(["2026-12-17"])],[A(["2026-12-17"]),A(["2026-12-17"])],"REJECT_DUP_REGISTRY"),
 ([A(["2026-12-17","2026-12-16"])],[A(["2026-12-16","2026-12-17"])],"OK"),
 ([A(["2026-12-17"],l="62")],[A(["2026-12-17"])],"INVALID_UNREGISTERED"),
 ([],[],"OK"),
]
ok=0
for i,(a,r,e) in enumerate(cases,1):
    g=check(a,r); ok+=g==e; print(f"case{i}|expect={e}|got={g}")
print(f"synthetic={ok}/{len(cases)} registry_key=line+missing_set dup_rejected=1 unregistered_invalid=1 not_yet_1645_no_live_check=1")
print("formal_pass=0"); assert ok==len(cases)
