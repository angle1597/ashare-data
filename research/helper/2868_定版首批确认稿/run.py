import pathlib,sys
r=pathlib.Path(__file__).with_name('report.md').read_text()
secs={}
for name in ('C02','C04'):
    i=r.index(f'## {name}'); j=r.find('\n## ',i+1); secs[name]=r[i:j if j>0 else len(r)]
need=['默认建议','确认方','回滚','不确认后果','启用顺序']
ok=True
for n,s in secs.items():
    for k in need:
        hit=k in s; ok&=hit; print(n,k,'OK' if hit else 'MISSING')
for k in ['research/helper/paper_ledger.csv','26 字段','strong_evidence_*','签字栏','未签=未确认','只稿不启用','formal_pass=0','未核实','第 2 批']:
    hit=k in r; ok&=hit; print('doc',k,'OK' if hit else 'MISSING')
print('RESULT','PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
