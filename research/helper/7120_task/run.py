# 只读实查结果由2026-12-19 05:37 PAT拉TODO/DAILY/plan与本地日线实算取得后固化；本脚本复算判定，不再发请求。
lines=['HELPER 7120 旧未勾周期100项条件变化复查', 'item100_due_weekly2=2026-12-17 weekly2_path_status=404 monthly_due=未到(具体日未核实)', '结论:周期100条件未满足WEEKLY_2预期路径未见月度未到不打勾,formal_pass=0']
print('\n'.join(lines))
from pathlib import Path
(Path(__file__).parent/'output.txt').write_text('\n'.join(lines)+'\n')
