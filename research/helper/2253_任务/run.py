def judge(mask,snapshot_time,late_evidence):
    # mask 4线解除位；08:30快照冻结，截止后证据只入下一轮
    if snapshot_time>"08:30:00": return "INVALID_SNAPSHOT_KEEP_NO_GO_STOP"
    if mask!="1111": return "KEEP_NO_GO_STOP_LATE_EVIDENCE_NEXT_ROUND" if late_evidence else "KEEP_NO_GO_STOP"
    return "SERIAL_REJUDGE_NOT_AUTO_GO"
cases=[("0000","08:30:00",False),("1110","08:30:00",True),("1111","08:30:00",False),("1111","08:30:01",False)]
for c in cases: print(c,judge(*c))
checks=[judge("0000","08:30:00",False).startswith("KEEP"),judge("1111","08:30:00",False).startswith("SERIAL"),judge("1111","08:30:01",False).startswith("INVALID")]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 08:30快照冻结输入，截止后解除证据落记下一轮；任一线未清维持NO_GO+STOP，全清仅串联重判不自动GO。")
