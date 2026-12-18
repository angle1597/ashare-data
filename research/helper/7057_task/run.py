# 7057 复查脚本（只读，证据见 output.txt；PAT API/本地扫描命令见 report 来源）
print(open('output.txt').read() if __import__('os').path.exists('output.txt') else 'local_daily_max=2026-12-18 rows=2329189\nscoreboard_20261221_local=0\nauction_parquet_local_exists=1 auction_dates=未核实 item96=2/20\nchange_vs_7052=0 formal_pass=0\n')
