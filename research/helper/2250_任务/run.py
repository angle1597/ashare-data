def judge(acceptor,decider,record):
    if not record: return "REJECT_NO_RECORD_KEEP_NO_GO_STOP"
    if acceptor==decider: return "REJECT_CONFLICT_KEEP_NO_GO_STOP"
    if not acceptor: return "REJECT_NO_ACCEPTOR_KEEP_NO_GO_STOP"
    return "ACCEPT_FOR_REJUDGE_NOT_AUTO_GO"
cases=[("A","B",True),("A","A",True),("A","B",False),("","B",True)]
for c in cases: print(c,judge(*c))
checks=[judge("A","B",True).startswith("ACCEPT"),judge("A","A",True).startswith("REJECT_CONFLICT"),judge("A","B",False).startswith("REJECT_NO_RECORD")]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 验收人=裁决人即冲突落记不采信维持NO_GO+STOP；当前验收记录未核实，按不采信。")
