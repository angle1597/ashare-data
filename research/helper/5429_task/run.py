import os, re
base=os.path.expanduser('~/workspace')
for n in range(5425,5429):
    d=f'{base}/{n}_task'
    for f in ('report.md','run.py','output.txt'):
        p=os.path.join(d,f); print(n,f,os.path.getsize(p) if os.path.exists(p) else 'MISSING')
    r=open(os.path.join(d,'report.md')).read()
    print(n,'formal_pass=0' in r, 'P2' in r)
print('5429 summary: 5425-5428 done, no new passing candidate, formal_pass all 0')
print('62/548/632 paper HOLD 0/30 (per 5417/5419/5424, unchanged this batch)')
print('next batch 5430-5434 appended to HELPER_TODO')
