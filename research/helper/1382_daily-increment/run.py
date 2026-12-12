import re, pathlib
base=pathlib.Path(__file__).resolve().parent.parent
todo=(base/'HELPER_TODO.md').read_text()
daily=(base/'DAILY_2026-12-13.md').read_text()
items={}
for line in todo.splitlines():
    m=re.match(r'^(13(?:6[3-9]|7[0-7]))\. .*?✅ (.+)$', line)
    if m: items[int(m.group(1))]=m.group(2).strip()
assert sorted(items)==list(range(1363,1378)), sorted(items)
assert '1363–1377 增量' not in daily
sec=['','## 1363–1377 增量（1382 并入，仍预写版）','']
for n in range(1363,1378): sec.append(f'- **{n}**：{items[n]}')
sec+=['','### 22:00 终版待填项（1382 更新）','',
'1. 1378 起当日后续项结论并入，正式过线计数复核（1363–1377 无过线，当前仍为零）。',
'2. 12-14 纸面启动最终状态：执行人填实与否、竞价源就绪与否、两只 ST 嫌疑（sh600818/sh603825）补数结果，未核实逐项销账或保留。',
'3. 当日新数据/爬取状态（403/429 如有须记录，不绕限）。',
'4. 标题由预写版改为终版并注明更新时间；未更新前不得当终版引用。','']
out=daily.rstrip()+'\n'+'\n'.join(sec)
(base/'DAILY_2026-12-13_new.md').write_text(out)
print(f'merged={len(items)} range=1363-1377 all_checked=True')
print('over_line_mentions=', sum('无过线' in v for v in items.values()))
print(f'daily_lines {len(daily.splitlines())} -> {len(out.splitlines())}')
print('PASS')
