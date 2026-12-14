#!/usr/bin/env python3
"""2669 阶段性总结: parse HELPER_TODO checked conclusions, keyword/theme counts.
Reads TODO from argv[1] or /tmp/HELPER_TODO_new3.md or ../../HELPER_TODO.md; writes output.txt beside script.
No network, no new backtest, no fabricated numbers."""
import re, sys, pathlib, collections
here = pathlib.Path(__file__).resolve().parent
cands = [pathlib.Path(sys.argv[1])] if len(sys.argv)>1 else [pathlib.Path('/tmp/HELPER_TODO_new3.md'), here/'../../HELPER_TODO.md', pathlib.Path('research/HELPER_TODO.md')]
src = next((p for p in cands if p.exists()), None)
if src is None:
    print('TODO_NOT_FOUND', [str(p) for p in cands]); sys.exit(2)
text = src.read_text(errors='ignore'); lines = text.splitlines()
items=[]
for l in lines:
    m=re.match(r'^(\d{1,4})\.\s*(.*)', l)
    if m: items.append((int(m.group(1)), m.group(2), '✅' in l, l))
done=[x for x in items if x[2]]; undone=[x for x in items if not x[2]]
out=[]
out.append(f'SOURCE {src} lines={len(lines)} chars={len(text)}')
out.append(f'NUMBERED total={len(items)} done={len(done)} undone={len(undone)} max_id={max(i for i,_,_,_ in items)}')
out.append(f'UNDONE_IDS {[i for i,_,_,_ in undone]}')
# keyword counts in done conclusions (full line)
for k in ['证伪','正式过线0','只诊断','观察','纸面','未核实','增量索引','申万','W4','冷门','R1','R2','恐慌','涨停','过线候选','五线','分半','降级','关闭','全灭']:
    out.append(f'KEYWORD {k} {sum(1 for _,_,_,l in done if k in l)}')
# theme counts by title (before check mark)
themes={'增量索引':r'增量索引','申万':r'申万','DAILY_汇总_索引':r'DAILY|汇总|索引','W4标题':r'W4','冷门标题':r'冷门','gate_mask微切片':r'gate|mask','覆盖更新':r'覆盖.*更新|累计覆盖','重试':r'重试','熄火_top':r'熄火|top5|top正槽','band_Q1时序':r'band|Q1.*时序|后段聚集','R1标题':r'R1','R2公告标题':r'R2|公告窄口'}
for k,p in themes.items():
    ids=[i for i,t,d,l in done if re.search(p, t.split('✅')[0], re.I)]
    out.append(f'THEME {k} n={len(ids)} first={ids[:3]} last={ids[-3:] if ids else []}')
# formal pass sanity: any done line claiming formal pass >0 ?
hits=[(i,l[:200]) for i,_,_,l in done if re.search(r'正式过线[1-9]|正式过线候选(?![0])', l)]
out.append(f'FORMAL_PASS_POSITIVE_MENTIONS {len(hits)} {hits[:3]}')
out.append('FORMAL_PASS 0 (per TODO conclusions through 2668; 2669 is summary, no new test)')
# extract 2649-2668 conclusions verbatim (after check)
for i,t,d,l in items:
    if 2649<=i<=2668:
        concl=l.split('✅',1)[1].strip() if '✅' in l else 'UNDONE'
        out.append(f'RECENT {i} {concl}')
# key anchor lines
for aid in [7,8,9,11,12,14,15,16,62,103,104,116,118,281,473,514,860,1338,1620,1645,2443]:
    for i,t,d,l in items:
        if i==aid: out.append(f'ANCHOR {i} {l[:520]}')
# local 2649-2668 report presence
for n in range(2649,2669):
    p=pathlib.Path.home()/f'workspace/helper{n}/report.md'
    out.append(f'LOCAL_REPORT {n} exists={p.exists()} bytes={p.stat().st_size if p.exists() else 0}')
txt='\n'.join(out)+'\n'
(here/'output.txt').write_text(txt)
print(txt)
