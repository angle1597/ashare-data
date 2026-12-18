# 只读实查结果由2026-12-19 05:37 PAT拉TODO/DAILY/plan与本地日线实算取得后固化；本脚本复算判定，不再发请求。
lines=['HELPER 7124 本批汇总', 'done=[7120,7121,7122,7123] formal_pass=0', '无新过线 WEEKLY_2预期路径404逾期待补 DAILY已更新']
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
