#!/usr/bin/env python3
import subprocess,json
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
out=subprocess.check_output(["python3","/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py","list-runs","angle1597","ashare-data"],text=True)
d=json.loads(out); p(f"HELPER 6960 fetch-daily周末收口复查 status={d['status']}")
runs=d["payload"]["workflow_runs"]
for r in runs: p(f"{r['name']} created_at={r['created_at']} status={r['status']} conclusion={r['conclusion']} id={r['id']}")
fd=[r for r in runs if r["name"]=="fetch-daily"]
p(f"fetch-daily in latest5={len(fd)}")
p("2026-12-18的fetch-daily仍未出现于最新5条,记延迟不判失败不手动触发,6712/6725不打勾,daily_bs资产未核(前置未满足),formal_pass=0" if not fd else "fetch-daily已出现,须核daily_bs资产变厚后才打勾6712/6725,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
