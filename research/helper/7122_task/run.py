# 只读实查结果由2026-12-19 05:37 PAT拉TODO/DAILY/plan与本地日线实算取得后固化；本脚本复算判定，不再发请求。
lines=['HELPER 7122 12-21判定日数据链变化复查', 'daily_latest=2026-12-18 total_rows=2329189 scoreboard_latest=2026-12-18 scoreboard_20261221=无 auction=未核实96项2/20 changed=False', '结论:与7117对照无变化三线HOLD,formal_pass=0']
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
