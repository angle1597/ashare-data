import re
lines=open('HELPER_TODO2.md',encoding='utf-8').read().splitlines()
def item(n):
    for l in lines:
        if re.match(rf'^{n}\.\s',l): return l
    return ''
for a,b in [(4915,4929),(4930,4936),(4938,4942)]:
    ids=list(range(a,b+1)); done=[n for n in ids if '✅' in item(n)]
    print(f'RANGE {a}-{b} total={len(ids)} checked={len(done)} unchecked={[n for n in ids if n not in done]}')
l4880=item(4880); print('4880 checked=', '✅' in l4880, l4880[l4880.find('✅'):l4880.find('✅')+160] if '✅' in l4880 else 'NO')
print('PASSING new=0 formal_pass_all_4930_4936=0 paper_62_548_632=0/30 isST_gap=HOLD')
print('DONE')
