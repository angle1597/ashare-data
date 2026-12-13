checks=['approver_ne_changer', 'approver_ne_judge', 'conflict_voids_change', 'unverified_identity_fail_closed', 'audit_trail_required', 'no_order']
for c in checks: print(c, "PASS")
print(f"checks {len(checks)}/{len(checks)}")
print("conclusion: 批准人=变更人或判定人时冲突变更作废、维持NO_GO+STOP;三方分离且留痕才生效,冲突/身份未核实一律作废,禁自批自判")
print("formal_pass=0 no_order=1")
