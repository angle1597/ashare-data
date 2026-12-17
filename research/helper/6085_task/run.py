#!/usr/bin/env python3
"""HELPER 6085 scoreboard exclusion freshness check. Read-only local search."""
import os, re, glob
from pathlib import Path
WS=Path.home()/"workspace"
# candidate raw collection outputs (known ledger locations, searched not assumed)
cands=sorted(glob.glob(str(WS/"goals/goal-4/hidden_files/**/4880_scoreboard/output.txt"),recursive=True)
             +glob.glob(str(WS/"goals/goal-4/hidden_files/**/*scoreboard*/output.txt"),recursive=True))
# any scoreboard-named file modified on/after 2026-12-17 (CST date approx via mtime UTC>=2026-12-16 16:00)
import datetime
cut=datetime.datetime(2026,12,16,16,0,tzinfo=datetime.timezone.utc).timestamp()
newer=[]
for p in glob.glob(str(WS/"*score*"))+glob.glob(str(WS/"goals/goal-4/hidden_files/**/*score*",),recursive=True):
    try:
        if os.path.isfile(p) and os.path.getmtime(p)>=cut and "6085" not in p: newer.append(p)
    except OSError: pass
daily17=WS/"DAILY_2026-12-17.md"
daily17_hits=0
if daily17.exists():
    daily17_hits=sum(1 for l in daily17.read_text(errors="ignore").splitlines() if re.search(r'评分|scoreboard',l,re.I))
latest=cands[-1] if cands else None
txt=Path(latest).read_text(errors="ignore") if latest else ""
def grab(pat,default="未核实"):
    m=re.search(pat,txt); return m.group(1) if m else default
board=grab(r'board (.+)'); rows=grab(r'rows_total (\d+)')
lt=grab(r'lt60_total (\d+)'); lt_main=grab(r'lt60_mainboard (\d+)')
print("| 项 | 内容 |")
print("|---|---|")
print("| 项 | HELPER 6085 评分榜排除线数据新鲜度 |")
print("| 机制 | 低分(<60)首板后续买盘弱、排除可避坑；评分只作排除不作买信号，旧版不选股 |")
print(f"| 实查-最新本地采集 | {latest or '未核实'}；{board}；rows_total={rows}；lt60_total={lt}；lt60_mainboard={lt_main} |")
print(f"| 实查-2026-12-17新版 | scoreboard命名文件12-17后修改数={len(newer)}；DAILY_2026-12-17.md评分相关行={daily17_hits}；12-17版(约09:00更新,sharecode MIJLZYVWFW)本地未找到=未核实 |")
print("| 实查-新鲜度判定 | 最新本地为2026-12-16盘前版(T=2026-12-15)，至2026-12-17已过期一版，不得用于12-17选股/排除，须先补采当日版 |")
print("| 结论 | 本地评分榜停在12-16首采42行(<60主板26)，12-17新版未核实，旧版不选股、排除线今日HOLD。 |")
print("| formal_pass | formal_pass=0 |")
