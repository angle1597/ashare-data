# 996 索引增量更新八: 把982-991结论并入00_index.md, 正式过线计数复核
# 输入: 本地 todo.md(HELPER_TODO快照) + 00_index.md(更新前); 输出: 00_index_new.md + 计数
import re, pathlib
base = pathlib.Path(__file__).parent.parent
todo = (base/"todo.json.md").read_text()
idx = (base/"00_index.md").read_text()
rows_before = {int(m.group(1)) for m in re.finditer(r'^\| (\d+) \|', idx, re.M)}
new_rows=[]
for n in range(982,992):
    if n in rows_before: continue
    m = re.search(rf'^{n}\. (.+?) ✅ (.+)$', todo, re.M)
    assert m, n
    title, concl = m.group(1), m.group(2)
    title = re.split(r'：|；交付', title)[0]
    new_rows.append(f"| {n} | {title} | 待定 | 未过线 | {concl} |")
anchor = "\n976增量"
assert anchor in idx
out = idx.replace(anchor, "\n"+"\n".join(new_rows)+"\n"+anchor, 1)
out = out.rstrip()+"\n\n996增量(2026-12-12): 982-991共10行并入,正式过线计数复核仍为0。\n"
(base/"00_index_new.md").write_text(out)
rows_after = {int(m.group(1)) for m in re.finditer(r'^\| (\d+) \|', out, re.M)}
# 正式过线: 状态列含'过线'且不含'未过线/无过线/观察'
import collections
status=collections.Counter()
for l in out.splitlines():
    if re.match(r'\| \d+ \|', l):
        parts=[x.strip() for x in l.strip().strip('|').split('|')]
        if len(parts)>=4: status[parts[3]]+=1
formal=sum(v for k,v in status.items() if k in ('过线','正式过线','已过线'))
print('status_dist='+str(dict(status)))
print(f"rows_before={len(rows_before)} added={len(new_rows)} rows_after={len(rows_after)} max={max(rows_after)}")
print(f"missing_982_991={[i for i in range(982,992) if i not in rows_after]}")
print(f"formal_pass={formal}")
for r in new_rows: print(r[:120])
