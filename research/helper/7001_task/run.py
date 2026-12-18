#!/usr/bin/env python3
# 只读实查结果由2026-12-19 01:37 PAT get-run/list-runs与本地核查取得后固化；本脚本复算判定，不再发请求。
from datetime import datetime
created=datetime.fromisoformat("2026-12-18T16:27:52+00:00"); now=datetime.fromisoformat("2026-12-18T17:37:14+00:00")
mins=(now-created).total_seconds()/60
lines=["HELPER 7001 fetch-daily queued时长与阻塞标签判定",f"queued_minutes={mins:.1f} status=queued conclusion=None","recent_fetch_daily_durations=未核实(最新5条内仅本run) label=延迟未判卡死 6712/6725可信度=未核实 不取消不手动触发 formal_pass=0"]
assert 69<mins<70
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
