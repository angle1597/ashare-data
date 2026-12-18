#!/usr/bin/env python3
# 只读实查结果由2026-12-19 01:48 PAT get-run与本地核查取得后固化；本脚本复算判定，不再发请求。
queued_min=80.1; prev=69.4; status="queued"
label="延迟未判卡死" if status=="queued" else "改判"
lines=["HELPER 7006 fetch-daily queued超时标签升级判定",f"queued_min={queued_min} prev7001={prev} status={status} label={label}","6712/6725可信度未核实 不取消不手动触发 formal_pass=0"]
assert queued_min>prev
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
