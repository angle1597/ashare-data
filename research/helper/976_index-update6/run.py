#!/usr/bin/env python3
"""976 索引增量更新六: 967-975结论并入00_index.md, 正式过线计数复核.
用法: python3 run.py <HELPER_TODO.md> <00_index.md> <updated_index.md>
942-966此前未并入索引(索引止于941), 本次一并补齐; 972-975结论为本轮四项报告一句结论.
正式过线=打勾注记正面宣称过达标线且无否定表述; 机械关键词复核, 不重判回测."""
import re, sys
todo_path, idx_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
todo = open(todo_path).read().splitlines()
idx = open(idx_path).read()
new = {
972: ("W4的2026-08左尾月构成", "2026-08左尾宽而浅:15笔gross≤-0.05共7笔(0.4667,2026各月最高)、中位-0.0455各月最低,但尾部≤-0.10仅1笔、均值-0.0002被两笔大涨拉回,与2026-07深尾形态不同,只描述无过线（972_w4-2026aug-lefttail）。"),
973: ("冷门whipsaw段末门状态与段后供给", "段末开14段vs关18段段后1-5日pool差+5.4000中机械零化占0.7237、供给差占0.2763,关组mask日均4.8444不枯竭但门开占比仅0.2000,只描述无过线（973_cold-whipsaw-endstate-postsupply）。"),
974: ("恐慌腿锁槽错过事件全历史", "79事件接到42、锁槽错过37(46.84%,逐年6/5/0/9/3/14),错过篮子持10日净05均值0.0331高于接到0.0103但差t=1.612不显著且逐年符号翻转,只描述无过线（974_panic-lockslot-missed-events）。"),
975: ("恐慌篮子大小时间下移", "2026 nb 1月2928.5→11月2818.4差-110.1,价≥3步剔除增加114.5家超过总下移、ST步+15.4家,下移原因未核实,只描述无过线（975_panic-basket-size-drift）。"),
}
rows = {}
for l in todo:
    m = re.match(r'^(\d+)\.\s+(.*)', l)
    if not m: continue
    n = int(m.group(1))
    if 942 <= n <= 971 and '✅' in l:
        title, rest = l.split('✅', 1)
        title = re.sub(r'^\d+\.\s+', '', title).strip()
        concl = re.sub(r'^\s*2026-12-12\s+[\d:]+\s*', '', rest).strip()
        rows[n] = (title, concl)
rows.update(new)
print('rows_942_975', len(rows), 'missing', [n for n in range(942, 976) if n not in rows])
assert len(rows) == 34
existing = set(int(x) for x in re.findall(r'^\| (\d+) \|', idx, re.M))
print('index_existing_max', max(existing), 'overlap_942_975', sorted(existing & set(rows)))
assert not (existing & set(rows))
neg = ['无过线','未过线','不过线','正式过线无','正式过线=0','正式过线0','正式过线仍','过线0','过线候选无','无新增过线','未正式过','不升级','观察','仍为0','无一过线','不能替代','不构成新过线','复核仍0','非单策略过线']
pos = []
for l in todo:
    if '✅' in l and '过线' in l:
        note = l.split('✅', 1)[1]
        if not any(x in note for x in neg):
            pos.append(l[:120])
print('formal_pass_positive_notes', len(pos))
for p in pos: print('POS', p)
lines = []
for n in range(942, 976):
    t, c = rows[n]
    lines.append(f"| {n} | {t.replace('|','/')[:120]} | 待定 | 未过线 | {c.replace('|','/')} |")
note = ("\n976增量(2026-12-12): 942-975共34行并入(967-975为本项指定,942-966为此前索引缺口一并补齐),"
        f"正式过线计数复核仍为{len(pos)}。\n")
open(out_path, 'w').write(idx.rstrip('\n') + '\n' + '\n'.join(lines) + '\n' + note)
print('appended', len(lines), 'formal_pass', len(pos))
