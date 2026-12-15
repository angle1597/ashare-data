import subprocess, json, os, glob
# PAT read-only listing of repo research/data (no external scraping, no bypass)
r=subprocess.run(["python3",os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),"get-file","angle1597","ashare-data","research/data"],capture_output=True,text=True)
print(f"[pat] exit={r.returncode}")
names=[]
try:
    j=json.loads(r.stdout); print(f"[pat] status={j.get('status')}")
    names=[x["name"] for x in j.get("payload",[])] if isinstance(j.get("payload"),list) else []
except Exception as e: print("[pat] parse_error",e, r.stdout[:300], r.stderr[:300])
print(f"[repo research/data] entries={len(names)} {names}")
print(f"[repo isST-named] {[n for n in names if 'st' in n.lower()]}")
# local candidates
hits=[]
for pat in ["/home/hatch/workspace/data-3y/*","/home/hatch/workspace/goals/goal-4/hidden_files/helper-0157-1216/4694_item/*"]:
    for f in glob.glob(pat): hits.append(f)
print(f"[local] files_scanned={len(hits)}")
for f in sorted(hits): print(" ",os.path.basename(f),os.path.getsize(f))
gap="/home/hatch/workspace/data-3y/gap_20261215.csv"
print("[gap header]",open(gap).readline().strip())
print("[verdict] no verified point-in-time isST source for 12-09..12-15 found in repo listing/local files; external sources not probed (403/429-prone, no bypass); HOLD paper 0/30, no forward fill. formal_pass=0")
