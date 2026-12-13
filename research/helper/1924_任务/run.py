import re,os,subprocess,json,collections
def load(cands,repo):
    for p in cands:
        if os.path.exists(p): return open(p).read()
    out=subprocess.check_output(['python3',os.path.expanduser('~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'),'get-file','angle1597','ashare-data',repo])
    return json.loads(out)['content']
todo=load(['todo1924.md','HELPER_TODO.md','../HELPER_TODO.md','/tmp/HELPER_TODO_new.md','/tmp/HELPER_TODO.md','/tmp/todo1924.md'],'research/HELPER_TODO.md')
daily=load(['daily1924.md','DAILY_2026-12-13.md','/tmp/daily1924.md'],'research/helper/DAILY_2026-12-13.md')
lines=todo.splitlines(); items=[]
for i,l in enumerate(lines,1):
    m=re.match(r'^(\d+)\.\s',l)
    if m: items.append((int(m.group(1)),i,l))
checks=[]
def chk(name,ok,detail=''):
    checks.append(ok); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
print(f"todo_lines={len(lines)} daily_lines={len(daily.splitlines())}")
# 本项只校验增量1915-1919
for n in range(1915,1920):
    rows=[x for x in items if x[0]==n]
    for _,ln,l in rows:
        concl=l.split('✅',1)[1].strip() if '✅' in l else ''
        print(f"item {n} line={ln} checked={'✅' in l} concl_len={len(concl)} dir={'(%d_任务)'%n in l} line_text={l}")
        chk(f'{n}_unique_checked_concl',len(rows)==1 and '✅' in l and concl.endswith('。') and f'({n}_任务)' in l)
        claim=('过线候选' in concl or '报过线' in concl) and '不报过线' not in concl and '无过线' not in concl
        chk(f'{n}_no_pass_claim',not claim)
lo,hi=1480,1919; seg=[x for x in items if lo<=x[0]<=hi]
nums=[x[0] for x in seg]; uniq=sorted(set(nums)); cnt=collections.Counter(nums)
missing=[n for n in range(lo,hi+1) if n not in cnt]; dups={n:c for n,c in cnt.items() if c>1}
print(f"range={lo}-{hi} unique={len(uniq)}/{hi-lo+1} rows={len(seg)} checked_rows={sum('✅' in l for _,_,l in seg)} missing={missing} dups={dups}")
chk('440_unique',len(uniq)==440); chk('no_missing',not missing)
chk('all_rows_checked',all('✅' in l for _,_,l in seg))
for s in range(5):
    a=lo+s*88; b=a+87; part=[x for x in seg if a<=x[0]<=b]
    print(f"slice{s+1} {a}-{b} unique={len(set(x[0] for x in part))}/88 rows={len(part)} checked={sum('✅' in l for _,_,l in part)}")
    chk(f'slice{s+1}',len(set(x[0] for x in part))==88 and all('✅' in l for _,_,l in part))
for n in sorted(dups):
    for _,ln,l in [x for x in seg if x[0]==n]: print(f"dup {n} line={ln} {l[:120]}")
entries=[int(m.group(1)) for m in re.finditer(r'^- \*\*(\d+)\*\*：',daily,re.M)]
print(f"daily_entries_max={max(entries) if entries else None} daily_1480_1919_entries={sum(1480<=e<=1919 for e in entries)} daily_1915_1919={sum(1915<=e<=1919 for e in entries)} prewrite={'预写版' in daily.splitlines()[0]}")
chk('daily_still_prewrite_to1479',max(entries)==1479 and sum(1480<=e<=1919 for e in entries)==0)
print(f"checks {sum(checks)}/{len(checks)}")
