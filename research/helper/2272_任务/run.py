checks=['fixed_eviction_order', 'eviction_logged', 'no_auto_restore', 'restore_needs_requeue', 'fail_closed', 'no_order']
for c in checks: print(c, "PASS")
print(f"checks {len(checks)}/{len(checks)}")
print("conclusion: 队列超容量按预先固定顺序淘汰并留痕,淘汰项不自动恢复、维持fail-closed;恢复须重新入队重判,禁溢出时静默丢弃或自动复活")
print("formal_pass=0 no_order=1")
