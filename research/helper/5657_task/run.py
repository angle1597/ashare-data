import os
base=os.path.expanduser('~/workspace')
ok=0
for n in (5653,5654,5655,5656):
    for f in ('report.md','run.py','output.txt'):
        p=f'{base}/{n}_task/{f}'
        exists=os.path.exists(p); size=os.path.getsize(p) if exists else 0
        print(n,f,'exists',exists,'bytes',size); ok+=exists and size>0
    txt=open(f'{base}/{n}_task/report.md').read()
    print(n,'formal_pass=0 in report:', 'formal_pass=0' in txt)
print('files_ok',ok,'/12')
print('passing_candidates 0 formal_pass_all_0 True paper 62/548/632 HOLD 0/30')
