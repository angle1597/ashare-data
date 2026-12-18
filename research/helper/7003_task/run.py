#!/usr/bin/env python3
# 只读实查结果由2026-12-19 01:37 PAT get-run/list-runs与本地核查取得后固化；本脚本复算判定，不再发请求。
total=45; syn=21; summ=9; fetch=9; real=total-syn-summ-fetch
lines=["HELPER 7003 合成冻结增殖审计与停损",f"6955-6999 total={total} synthetic_freeze_drill={syn} share={syn/total:.2%} summary={summ} fetch_recheck={fetch} real_data_checks={real}","停损:只做真实数据事件/阻塞收口/判定日执行 不再新增纯合成冻结项 formal_pass=0"]
assert real==6
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
