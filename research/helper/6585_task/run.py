
REGISTRY={
 "548":{"version":"548-disclosure-template-v1","header":"template_version,code,report_period,eps_ttm_prev,eps_ttm_curr,pub_date,disclosure_timing,signal_date,is_revision,original_pub_date,revision_pub_date,revision_seq","dedup":"code+report_period","source":"6568/6573"},
 "632":{"version":"632-increase-template-v1","header":"template_version,code,bid_pub_date,increase_plan_pub_date,signal_date,interval_days,is_revision,original_pub_date,revision_pub_date,revision_seq","dedup":"code+bid_pub_date+increase_plan_pub_date","source":"6571/6580"},
}
VOID={"632-ledger-v1","",None}  # 6576占位已由6580销账；空版本fail-closed
def check(line,version):
    if version in VOID: return "REJECT void/empty"
    if line not in REGISTRY: return "REJECT unknown line"
    return "ACCEPT" if version==REGISTRY[line]["version"] else "REJECT mismatch"
cases=[("548","548-disclosure-template-v1","ACCEPT"),("632","632-increase-template-v1","ACCEPT"),
       ("632","632-ledger-v1","REJECT"),("548","632-increase-template-v1","REJECT"),
       ("632","548-disclosure-template-v1","REJECT"),("548","","REJECT"),("999","548-disclosure-template-v1","REJECT")]
ok=0
for line,v,exp in cases:
    got=check(line,v); passed=got.startswith(exp); ok+=passed
    print(f"[{'PASS' if passed else 'FAIL'}] line={line} version={v!r} -> {got}")
assert len({r["version"] for r in REGISTRY.values()})==2
assert all(r["header"].split(",")[0]=="template_version" for r in REGISTRY.values())
print("registry 548=548-disclosure-template-v1 dedup=code+report_period")
print("registry 632=632-increase-template-v1 dedup=code+bid_pub_date+increase_plan_pub_date void=632-ledger-v1")
print(f"6585 登记表合成校验 {ok}/{len(cases)}，只登记不接源纸面0/30")
print("formal_pass=0")
assert ok==len(cases)
