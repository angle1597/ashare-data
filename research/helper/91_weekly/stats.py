import re, json, pathlib
text=pathlib.Path("todo.md").read_text(encoding="utf-8")
lines=text.splitlines()
items=[]
for ln in lines:
    m=re.match(r'^(K[12]|\d+)(?:–(\d+))?[\.\s]', ln)
    if not m: continue
    # exclude? 92-100 range
    start=int(m.group(1)[1:]) if m.group(1).startswith('K') else int(m.group(1))
    is_k=m.group(1).startswith('K')
    end=int(m.group(2)) if m.group(2) else start
    for n in range(start,end+1):
        label=f"K{n}" if is_k else str(n)
        status="done" if "✅" in ln else ("blocked" if ("卡点" in ln or "未打勾" in ln) else "todo")
        items.append({"id":label,"status":status,"line":ln[:200]})
# dedupe keep first? numbers unique except? check
from collections import Counter
print(Counter(i["status"] for i in items), "total", len(items))
print("blocked", [i["id"] for i in items if i["status"]=="blocked"])
print("todo", [i["id"] for i in items if i["status"]=="todo"])
print("done", [i["id"] for i in items if i["status"]=="done"])
# keyword classification among done lines (unique lines)
done_lines=[ln for ln in lines if re.match(r'^(K[12]|\d+)[\.\s]',ln) and "✅" in ln]
for kw in ["证伪","观察","未过线","不升级","不采纳","维持"]:
    print(kw, sum(1 for ln in done_lines if kw in ln))
pathlib.Path("stats.json").write_text(json.dumps(items,ensure_ascii=False,indent=1),encoding="utf-8")
