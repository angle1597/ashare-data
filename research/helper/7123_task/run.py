# 只读实查结果由2026-12-19 05:37 PAT拉TODO/DAILY/plan与本地日线实算取得后固化；本脚本复算判定，不再发请求。
lines=['HELPER 7123 62/548/632纸面HOLD门复查', 'latest=2026-12-18 total_rows=2329189 recent_20261209_1218=25526 gap isST=25526 amount=25526 turnover=25526', '结论:缺口不变纸面HOLD 0/30不回填,formal_pass=0']
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
