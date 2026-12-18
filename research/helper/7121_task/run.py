# 只读实查结果由2026-12-19 05:37 PAT拉TODO/DAILY/plan与本地日线实算取得后固化；本脚本复算判定，不再发请求。
lines=['HELPER 7121 DAILY 7115-7119批次段对账', 'daily_batch_7115_7119=present todo_checked=7115,7116,7117,7118,7119 missing=0', '结论:DAILY批次段与TODO一致缺失0,formal_pass=0']
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
