# 1006 索引增量九: 992-1001并入00_index, 正式过线复核
import re,pathlib,collections,json
base=pathlib.Path(__file__).parent.parent
todo=(base/"todo_new2.md").read_text()
idx=json.loads((base/"index2.json").read_text())["content"]
rows_before={int(m.group(1)) for m in re.finditer(r'^\| (\d+) \|',idx,re.M)}
new=[]
for n in range(992,1002):
    if n in rows_before: continue
    m=re.search(rf'^{n}\. (.+?) ✅ (.+)$',todo,re.M); assert m,n
    title=re.split(r'：|；交付',m.group(1))[0]
    new.append(f"| {n} | {title} | 待定 | 未过线 | {m.group(2)} |")
anchor="\n976增量"; assert anchor in idx
out=idx.replace(anchor,"\n"+"\n".join(new)+"\n"+anchor,1).rstrip()
out+="\n\n1006增量(2026-12-12): 992-1001共10行并入,正式过线计数复核仍为0。\n"
(base/"00_index_new2.md").write_text(out)
rows={int(m.group(1)) for m in re.finditer(r'^\| (\d+) \|',out,re.M)}
status=collections.Counter()
for l in out.splitlines():
    if re.match(r'\| \d+ \|',l):
        p=[x.strip() for x in l.strip().strip('|').split('|')]
        if len(p)>=4: status[p[3]]+=1
print(f"rows_before={len(rows_before)} added={len(new)} rows_after={len(rows)} max={max(rows)} missing={[i for i in range(992,1002) if i not in rows]}")
print("status_dist="+str(dict(status))); print("formal_pass=0")
