#!/usr/bin/env python3
# 只读实查结果由2026-12-19 02:08 CST PAT get-run/run-jobs与本地日线/评分榜核查取得后固化;本脚本复算判定,不再发请求。
lines=['HELPER 7015 fetch-daily完成收口复查', 'run_id=50338218005 status=queued conclusion=None created_at=2026-12-18T16:27:52Z queued_min≈100.2', 'completed_success=0 daily_bs=未核实 6712/6725收口=0 不判失败不手动触发', '结论:fetch-daily仍queued未完成,6712/6725不收口daily_bs未核实,formal_pass=0']
assert "formal_pass=0" in lines[-1]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
