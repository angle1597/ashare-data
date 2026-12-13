from itertools import product

def judge(acceptor, executor, decider, collector, record=True):
    if not record:
        return "REJECT_NO_RECORD_KEEP_NO_GO_STOP"
    if not acceptor:
        return "REJECT_NO_ACCEPTOR_KEEP_NO_GO_STOP"
    if acceptor in (executor, decider, collector):
        return "REJECT_CONFLICT_KEEP_NO_GO_STOP"
    return "ACCEPT_FOR_REJUDGE_NOT_AUTO_GO"

# 枚举验收人与执行人/裁决人/采集人的重合组合：2^3=8
# True=与验收人重合，False=为不同人；仅 (False,False,False) 无冲突
checks = []
for overlap in product([False, True], repeat=3):
    executor = "A" if overlap[0] else "B"
    decider = "A" if overlap[1] else "C"
    collector = "A" if overlap[2] else "D"
    verdict = judge("A", executor, decider, collector, True)
    print(overlap, verdict)
    expected_accept = not any(overlap)
    checks.append(verdict.startswith("ACCEPT") == expected_accept)
    if any(overlap):
        checks.append(verdict == "REJECT_CONFLICT_KEEP_NO_GO_STOP")

# 缺位 fail-closed：无验收人 / 无记录一律不采信
extra = [("", "B", "C", "D", True), ("A", "B", "C", "D", False)]
for c in extra:
    verdict = judge(*c)
    print(c, verdict)
    checks.append(verdict.startswith("REJECT_") and verdict.endswith("KEEP_NO_GO_STOP"))

print("checks", sum(checks), "/", len(checks))
assert all(checks)
print("conclusion: 验收人与执行人/裁决人/采集人任一重合即冲突落记不采信维持NO_GO+STOP；当前验收记录未核实，按不采信，只判据不下单。")
