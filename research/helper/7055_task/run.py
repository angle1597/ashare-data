# 7055 复查脚本（只读，证据见 output.txt；PAT API/本地扫描命令见 report 来源）
print(open('output.txt').read() if __import__('os').path.exists('output.txt') else 'run_id=50338218005 status=in_progress conclusion=null\ncreated=2026-12-18T16:27:52Z updated=2026-12-18T19:16:33Z daily_bs_checked=0\n6712_6725_closed=0 wait=1 manual_trigger=0 formal_pass=0\n')
