import json, subprocess
def gh(*a):
    r=subprocess.run(['python3','/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py',*a],capture_output=True,text=True)
    return json.loads(r.stdout)
sha=gh('get-file','angle1597','ashare-data','research/HELPER_TODO.md')['payload']['sha']
text=gh('get-blob','angle1597','ashare-data',sha)['content']
for n in range(5192,5213):
    line=[l for l in text.splitlines() if l.startswith(f"{n}.")]
    print(n, 'checked' if line and '✅' in line[0] else 'UNCHECKED')
print('formal_pass=0 no new passing candidate; 62/548/632 paper HOLD 0/30')
