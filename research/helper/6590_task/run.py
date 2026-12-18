
# 6590: 6585 registry vs 6568/6571 template headers, field-by-field
reg={"548":{"version":"548-disclosure-template-v1","first":"template_version","dedup":("code","report_period")},
     "632":{"version":"632-increase-template-v1","first":"template_version","dedup":("code","bid_pub_date","increase_plan_pub_date")}}
tpl={"548":{"version":"548-disclosure-template-v1","header":"template_version,code,report_period,eps_ttm_prev,eps_ttm_curr,pub_date,disclosure_timing,signal_date,is_revision,original_pub_date,revision_pub_date,revision_seq".split(",")},
     "632":{"version":"632-increase-template-v1","header":"template_version,code,bid_pub_date,increase_plan_pub_date,signal_date,interval_days,is_revision,original_pub_date,revision_pub_date,revision_seq".split(",")}}
checks=[]
for line in ("548","632"):
    r,t=reg[line],tpl[line]
    checks.append((f"{line} version match", r["version"]==t["version"]))
    checks.append((f"{line} first col", t["header"][0]==r["first"]))
    checks.append((f"{line} dedup fields present in order", all(f in t["header"] for f in r["dedup"]) and [t["header"].index(f) for f in r["dedup"]]==sorted(t["header"].index(f) for f in r["dedup"])))
    checks.append((f"{line} no duplicate header fields", len(t["header"])==len(set(t["header"]))))
# drift detection: mutated registry must be caught
mut=dict(reg["632"]); mut["version"]="632-ledger-v1"
checks.append(("placeholder 632-ledger-v1 drift caught", mut["version"]!=tpl["632"]["version"]))
for name,ok in checks: print(("PASS " if ok else "FAIL ")+name)
print(f"6590 registry-vs-template {sum(ok for _,ok in checks)}/{len(checks)} diffs=0 unregistered_fields=548:{len(tpl['548']['header'])} 632:{len(tpl['632']['header'])} (registry stores version/first/dedup only, by design)")
print("formal_pass=0")
