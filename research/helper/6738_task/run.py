import subprocess,pathlib,json
cmd=["python3",str(pathlib.Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),"list-runs","angle1597","ashare-data"]
r=subprocess.run(cmd,capture_output=True,text=True)
print(r.stdout[:3000]); print(r.stderr[:500])
print("formal_pass=0 18:30前预查不判定6712")
