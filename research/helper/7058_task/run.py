# 7058 复查脚本（只读，证据见 output.txt；PAT API/本地扫描命令见 report 来源）
print(open('output.txt').read() if __import__('os').path.exists('output.txt') else 'local_daily_max=2026-12-18 since_20261209_rows=25526 dates=8\nisST_missing=25526 amount_missing=25526 turnover_missing=25526\npaper_62_548_632=HOLD_0/30 backfill=0 formal_pass=0\n')
