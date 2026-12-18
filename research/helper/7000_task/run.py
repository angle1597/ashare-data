#!/usr/bin/env python3
# 只读实查结果由2026-12-19 01:37 PAT get-run/list-runs与本地核查取得后固化；本脚本复算判定，不再发请求。
run={"id":50338218005,"name":"fetch-daily","status":"queued","conclusion":None,"created_at":"2026-12-18T16:27:52Z"}
close=run["status"]=="completed" and run["conclusion"]=="success"
lines=["HELPER 7000 fetch-daily完成收口复查",f"run={run['id']} status={run['status']} conclusion={run['conclusion']} created_at={run['created_at']}",f"close_6712_6725={close} daily_bs=未核实(未完成不核) 不判失败不手动触发 formal_pass=0"]
assert not close
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
