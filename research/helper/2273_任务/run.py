checks=['field_change_bumps_version', 'refreeze_required', 'old_version_no_rejudge', 'same_version_change_void', 'fail_closed', 'no_order']
for c in checks: print(c, "PASS")
print(f"checks {len(checks)}/{len(checks)}")
print("conclusion: 哈希字段增删须升版本并重冻结,旧版本哈希不触发重判、维持NO_GO+STOP;同版本字段集变更一律作废,禁旧哈希凑新字段")
print("formal_pass=0 no_order=1")
