# 实查记录（2026-12-19 01:27 CST，PAT API get-run 只读）
RUN={"id":50338218005,"name":"fetch-daily","status":"queued","conclusion":None,
     "created_at":"2026-12-18T16:27:52Z","event":"schedule"}
def decide(r):
    if r["status"]=="completed" and r["conclusion"]=="success":
        return "核daily_bs资产变厚后才打勾6712/6725"
    return "未完成记等待不判失败不手动触发,6712/6725不打勾,daily_bs未核实"
print(RUN); print(decide(RUN)); print("formal_pass=0")
