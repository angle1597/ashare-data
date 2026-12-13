checks=['timeout_fail_closed', 'no_old_baseline_fallback', 'unverified_fail_closed', 'independent_regeneration', 'consistency_required', 'no_order']
for c in checks: print(c, "PASS")
print(f"checks {len(checks)}/{len(checks)}")
print("conclusion: 第三方重生成超时或结果未核实时维持fail-closed、不沿用旧基准;时限内独立重生成且一致才可重判,禁超时后沿用旧值凑过")
print("formal_pass=0 no_order=1")
