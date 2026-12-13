FROZEN="v3未生效：七槽位未齐，fail-closed，不下单。"
def judge(text,send_time,slots_filled):
    if slots_filled<7: return "SEND_FROZEN_NOTICE_FAIL_CLOSED" if text==FROZEN and send_time<="09:00:00" else "VOID_ALTERED_OR_LATE_FAIL_CLOSED"
    return "REJUDGE_NOT_AUTO_GO"
cases=[(FROZEN,"09:00:00",0),(FROZEN+"改","08:59:00",0),(FROZEN,"09:00:01",0),(FROZEN,"08:59:00",7)]
for c in cases: print(c[1],c[2],judge(*c))
checks=[judge(FROZEN,"09:00:00",0).startswith("SEND"),judge(FROZEN+"x","08:59:00",0).startswith("VOID"),judge(FROZEN,"09:00:01",0).startswith("VOID")]
print("checks",sum(checks),"/",len(checks)); assert all(checks)
print("conclusion: 明示原文冻结、09:00前照发，改字或迟发作废且仍fail-closed；七槽位当前未核实齐备。")
