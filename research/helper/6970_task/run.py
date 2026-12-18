# 只读结论由本轮 get-run 实查填入：run 50338218005 status=queued conclusion=None
run={"id":50338218005,"status":"queued","conclusion":None,"created_at":"2026-12-18T16:27:52Z"}
close_6712_6725 = run["status"]=="completed" and run["conclusion"]=="success"
print(f"run={run['id']} status={run['status']} conclusion={run['conclusion']} created={run['created_at']}")
print(f"close_6712_6725={close_6712_6725} daily_bs=未核实 manual_trigger=no formal_pass=0")
assert not close_6712_6725
