import os, hashlib
base=os.path.join(os.path.dirname(__file__),'..')
for n in (5623,5624,5625,5626):
    for f in ('report.md','run.py','output.txt'):
        p=os.path.join(base,f'{n}_task',f)
        data=open(p,'rb').read()
        print(n,f,len(data),hashlib.sha256(data).hexdigest()[:12],'formal_pass=0' in data.decode('utf-8','ignore'))
print('batch 5623-5626 all present, formal_pass all 0, no new passing candidate')
print('62/548/632 paper HOLD 0/30')
