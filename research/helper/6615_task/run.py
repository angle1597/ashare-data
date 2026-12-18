# 6615 合成校验: STOP登记键集合 vs 告警键集合对账, 只打印未到16:45不实查
def reconcile(reg, alerts):
    rk={(r["line"],tuple(sorted(r["missing"]))) for r in reg}
    ak={(a["line"],tuple(sorted(a["missing"]))) for a in alerts}
    if len(rk)!=len(reg) or len(ak)!=len(alerts): return "INVALID_DUP"
    if rk-ak: return "INVALID_REG_ONLY"
    if ak-rk: return "INVALID_ALERT_ONLY"
    return "VALID"
K=lambda line,missing: {"line":line,"missing":missing}
a=K("auc96",["2026-12-17"]); b=K("auc96",["2026-12-17","2026-12-18"])
cases=[([],[],"VALID"),([a],[a],"VALID"),([a,b],[b,a],"VALID"),
 ([a],[],"INVALID_REG_ONLY"),([],[a],"INVALID_ALERT_ONLY"),
 ([a,b],[a],"INVALID_REG_ONLY"),([a],[a,b],"INVALID_ALERT_ONLY"),
 ([a,a],[a],"INVALID_DUP")]
ok=0
for i,(r,al,e) in enumerate(cases,1):
    g=reconcile(r,al); ok+=g==e; print(f"case{i}|expect={e}|got={g}")
print(f"synthetic={ok}/{len(cases)} key=line+missing_set single_side_extra=INVALID no_live_check_before_1645=1")
print("formal_pass=0"); assert ok==len(cases)
