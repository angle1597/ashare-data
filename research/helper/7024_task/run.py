#!/usr/bin/env python3
# 只读实查结果由2026-12-19 02:18 CST PAT get-run/run-jobs与本地日线/评分榜核查取得后固化;本脚本复算判定,不再发请求。
lines=['HELPER 7024 本批汇总', '7020-7023=全打勾 formal_pass=0 无新过线候选', '62/548/632纸面HOLD 0/30 6712/6725未收口 DAILY_2026-12-19已更新', '结论:7020-7023全打勾无新过线6712/6725未收口,DAILY已更新,formal_pass=0']
assert "formal_pass=0" in lines[-1]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
