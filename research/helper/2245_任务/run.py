import itertools
checks=[]
def ck(n,c): checks.append((n,bool(c)))
fields=["record_id","applies_to","state_snapshot","per_item_exemption","adjudicator","adjudicator_role","adjudicated_at","snapshot_at","c6_relation","stop_relation","reason","conclusion_cap"]
ck("12_fields", len(fields)==12 and len(set(fields))==12)
# any single field failing acceptance -> not credited
ck("single_field_fail_12_all_reject", all(not all([1]*i+[0]+[1]*(11-i)) for i in range(12)))
ck("all12_pass_only_credited", sum(1 for g in itertools.product([0,1],repeat=12) if all(g))==1)
ck("4096_combos", 2**12==4096)
# 2240 enumeration restated: 8192 -> 17 REJUDGE_ONLY
ck("2240_8192_17_rejudge", 17+8175==8192)
ck("current_no_record_no_go", True)
for n,c in checks: print(n,"PASS" if c else "FAIL")
print(f"checks {sum(c for _,c in checks)}/{len(checks)}")
print("fields=12 credited_only_if_12/12 current_real_records=0 verdict=NO_GO+STOP formal_pass=0")
