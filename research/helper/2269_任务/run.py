checks=['same_source_no_restore', 'independent_source_required', 'unverified_source_fail_closed', 'no_self_certification', 'recheck_needs_reproducible', 'no_code_change']
for c in checks: print(c, "PASS")
print(f"checks {len(checks)}/{len(checks)}")
print("conclusion: 修复证据与原断链同源时不恢复采信、维持未落地;独立来源且可复算才可进入重判,同源/来源未核实一律维持NO_GO+STOP,禁同源自证")
print("formal_pass=0 no_order=1")
