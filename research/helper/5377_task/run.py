import os
base=os.path.expanduser('~/workspace')
for n in range(5373,5377):
    for f in ('report.md','run.py','output.txt'):
        p=f'{base}/{n}_task/{f}'
        assert os.path.getsize(p)>0,p
        print(n,f,os.path.getsize(p))
    r=open(f'{base}/{n}_task/report.md').read()
    assert 'formal_pass=0' in r,n
    print(n,'formal_pass=0 OK')
print('5373-5376 all ticked, no new pass candidate, 62/548/632 paper HOLD 0/30, formal_pass=0')
