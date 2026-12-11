#!/usr/bin/env python3
"""Parse HELPER_TODO.md, count done/blocked/todo, dump per-item conclusions.
Numbers in report.md are copied from this script's stdout (output.txt).
Usage: python research/helper/61_summary/run.py --todo research/HELPER_TODO.md
"""
import argparse, csv, re, pathlib
ap = argparse.ArgumentParser(); ap.add_argument("--todo", default="research/HELPER_TODO.md")
ap.add_argument("--csv", default=str(pathlib.Path(__file__).with_name("stats.csv")))
a = ap.parse_args()
text = pathlib.Path(a.todo).read_text(encoding="utf-8")
rows = []
for line in text.splitlines():
    m = re.match(r"^(K[12])\s+(.*)$", line.strip()) or re.match(r"^(\d+)[.．]\s*(.*)$", line.strip())
    rng = re.match(r"^(\d+)[–-](\d+)[.．]\s*(.*)$", line.strip())
    if rng:
        for n in range(int(rng.group(1)), int(rng.group(2))+1):
            rows.append((str(n), rng.group(3)))
        continue
    if m:
        rows.append((m.group(1), m.group(2)))
# de-dup keep first occurrence (item definitions precede later mentions at line start rarely)
seen, items = set(), []
for k, v in rows:
    if k in seen: continue
    seen.add(k); items.append((k, v))
def status(v):
    if "✅" in v: return "done"
    if any(s in v for s in ["卡点", "未打勾", "试点"]): return "blocked"
    return "todo"
def verdict(v):
    if status(v) != "done": return status(v)
    tags = []
    for kw in ["证伪", "观察", "未过线", "不升级", "维持", "全灭", "无一过线", "不并入"]:
        if kw in v: tags.append(kw)
    return "/".join(tags) if tags else "done_other"
out = []
for k, v in items:
    out.append({"item": k, "status": status(v), "verdict_keywords": verdict(v), "conclusion_line": v[:400]})
from collections import Counter
c = Counter(r["status"] for r in out)
print(f"total_entries={len(out)} done={c['done']} blocked={c['blocked']} todo={c['todo']}")
print(f"numbered_1_120_done={sum(1 for r in out if r['item'].isdigit() and r['status']=='done')}")
print(f"K_done={sum(1 for r in out if r['item'].startswith('K') and r['status']=='done')}")
print("blocked_items=" + ",".join(r["item"] for r in out if r["status"]=="blocked"))
print("todo_items=" + ",".join(r["item"] for r in out if r["status"]=="todo"))
for lo, hi, label in [(53,59,"focus_53_59"),(1,20,"range_1_20"),(22,59,"range_22_59"),(60,63,"range_60_63"),(64,120,"range_64_120")]:
    sub=[r for r in out if r["item"].isdigit() and lo<=int(r["item"])<=hi]
    cc=Counter(r["status"] for r in sub)
    print(f"{label}: n={len(sub)} done={cc['done']} blocked={cc['blocked']} todo={cc['todo']}")
print("\n-- focus lines copied verbatim from HELPER_TODO (53-59,57,62,115,116) --")
for k in ["53","54","55","56","57","58","59","62","115","116","117","118","119"]:
    r = next((x for x in out if x["item"]==k), None)
    if r: print(f"[{k}][{r['status']}][{r['verdict_keywords']}] {r['conclusion_line']}")
print("\n-- all items --")
for r in out: print(f"{r['item']}\t{r['status']}\t{r['verdict_keywords']}")
with open(a.csv, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print(f"\nwrote {a.csv} rows={len(out)}")
