# 2224 2220加层稿采纳验收判据（只判据不改模板）
slots={
 "E1_production_template_location": False,  # 生产模板落点未核实(2220:生产是否采纳未核实)
 "E2_replaced_sha": False,                  # 替换后sha无落盘证据
 "E3_31_all_reject_rerun_on_production": False,  # 2220重演在稿上,非生产模板
 "E4_legal6_not_rejected_on_production": False,
 "E5_acceptor_ne_author": False,            # 验收人未指派
 "E6_acceptance_timestamp_and_record": False,
}
def verdict(s):
    return "C6_SATISFIED" if all(s.values()) else "STOP_C6_NOT_SATISFIED"
checks=[]
def ck(name,cond):
    checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")
for k,v in slots.items(): print(f"SLOT {k} present={v}")
print("CURRENT",verdict(slots),"missing=",[k for k,v in slots.items() if not v])
ck("current_all_missing_stop", verdict(slots)=="STOP_C6_NOT_SATISFIED" and not any(slots.values()))
# 缺一不满足:逐位翻转
for k in slots:
    s=dict.fromkeys(slots,True); s[k]=False
    ck(f"missing_only_{k}_stop", verdict(s)=="STOP_C6_NOT_SATISFIED")
ck("all_present_satisfied", verdict(dict.fromkeys(slots,True))=="C6_SATISFIED")
# 稿上重演(2220:31全拒+合法6不误拒)不等于生产验收
ck("draft_rerun_not_production", slots["E3_31_all_reject_rerun_on_production"] is False)
p=sum(c for _,c in checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p==len(checks)
