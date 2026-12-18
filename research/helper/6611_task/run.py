# 6611 合成校验: 登记键集合 vs 核对行键集合, 未到16:40不预判
def reconcile(registry, rows):
    rk=[(r["date"],r["hash_prefix"]) for r in registry]
    ck=[(r["date"],r["hash_prefix"]) for r in rows]
    if len(rk)!=len(set(rk)) or len(ck)!=len(set(ck)): return "INVALID_DUP"
    if set(rk)==set(ck): return "OK"
    return "INVALID_REGISTRY_EXTRA" if set(rk)-set(ck) else "INVALID_ROW_EXTRA"
R=lambda d,h: {"date":d,"hash_prefix":h}
a=R("2026-12-18","abcd1234"); b=R("2026-12-21","ef015678")
cases=[([a],[a],"OK"),([a,b],[b,a],"OK"),([a,b],[a],"INVALID_REGISTRY_EXTRA"),
 ([a],[a,b],"INVALID_ROW_EXTRA"),([a,a],[a],"INVALID_DUP"),([a],[a,a],"INVALID_DUP"),
 ([],[],"OK"),([R("2026-12-18","ffff0000")],[a],"INVALID_REGISTRY_EXTRA")]
ok=0
for i,(r,c,e) in enumerate(cases,1):
    g=reconcile(r,c); ok+=g==e; print(f"case{i}|expect={e}|got={g}")
print(f"synthetic={ok}/{len(cases)} key=date+hash_prefix single_side_extra_invalid=1 not_yet_1640_no_prejudge=1")
print("formal_pass=0"); assert ok==len(cases)
