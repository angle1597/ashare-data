#!/usr/bin/env python3
import subprocess,json
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
out=subprocess.check_output(["python3","/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py","run-jobs","angle1597","ashare-data","50324228091"],text=True)
d=json.loads(out); p(f"HELPER 6961 crawl-auction 12-18失败运行只读诊断 run_id=50324228091 status={d['status']}")
jobs=d["payload"].get("jobs",[])
for j in jobs:
    p(f"job={j.get('name')} status={j.get('status')} conclusion={j.get('conclusion')} started_at={j.get('started_at')} completed_at={j.get('completed_at')}")
    for s in j.get("steps",[]):
        p(f"  step {s.get('number')} {s.get('name')} status={s.get('status')} conclusion={s.get('conclusion')}")
failed=[s.get("name") for j in jobs for s in j.get("steps",[]) if s.get("conclusion")=="failure"]
p(f"failed_steps={failed}")
p("只读诊断不改工作流不重跑;失败步决定12-18竞价日计入或作废见report,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
