import json, re, subprocess, pathlib
H=pathlib.Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
def get(path):
    r=subprocess.run(["python3",str(H),"get-file","angle1597","ashare-data",path],capture_output=True,text=True)
    d=json.loads(r.stdout); return d.get("status"), d.get("content","")
st,todo=get("research/HELPER_TODO.md")
items={}
for line in todo.splitlines():
    m=re.match(r'^(\d+)\.\s',line)
    if m: items[int(m.group(1))]=("✅" in line)
for lo,hi in [(1,145),(1,149),(1,150)]:
    sub={k:v for k,v in items.items() if lo<=k<=hi}
    print(f"range {lo}-{hi} total={len(sub)} checked={sum(sub.values())} unchecked={len(sub)-sum(sub.values())}")
print("unchecked_1_150",sorted(k for k,v in items.items() if k<=150 and not v))
st2,daily=get("research/helper/DAILY_20261211.md")
print("daily_status",st2,"daily_chars",len(daily))
pathlib.Path(__file__).with_name("DAILY_current.md").write_text(daily)
pathlib.Path(__file__).with_name("TODO_current.md").write_text(todo)
