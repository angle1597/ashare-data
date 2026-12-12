#!/usr/bin/env python3
"""1026 DAILY_20261212终版二: 从本地PAT拉取文件复核计数.
输入(同目录): HELPER_TODO.md/TODO_raw.txt (PAT拉取, 本轮1022-1026打勾前版),
DAILY_20261212_current.md/DAILY_raw.txt (PAT拉取现版), DAILY_20261212.md (更新版).
只计数/整理, 不跑回测, 不改规则. 打勾后计数=拉取版+1022-1026五项.
"""
import collections, json, pathlib, re
HERE=pathlib.Path(__file__).resolve().parent
todo=(HERE/"HELPER_TODO.md").read_text(encoding="utf-8")
daily_cur=(HERE/"DAILY_20261212_current.md").read_text(encoding="utf-8")
daily_new=(HERE/"DAILY_20261212.md").read_text(encoding="utf-8")
print("todo_sha="+json.loads((HERE/"TODO_raw.txt").read_text())["sha"])
print("daily_current_sha="+json.loads((HERE/"DAILY_raw.txt").read_text())["sha"])
items=[(int(m.group(1)),l) for l in todo.splitlines() if (m:=re.match(r"^-?\s*(\d+)\.\s",l))]
checked=[n for n,l in items if "\u2705" in l]; unchecked=[n for n,l in items if "\u2705" not in l]
today=[n for n,l in items if "\u2705 2026-12-12" in l]; yesterday=[n for n,l in items if "\u2705 2026-12-11" in l]
counter=collections.Counter(n for n,_ in items)
dups=sorted(n for n,c in counter.items() if c>1)
missing=[i for i in range(1,max(counter)+1) if i not in counter]
seg=[(n,l) for n,l in items if 1012<=n<=1021]
seg_checked=[n for n,l in seg if "\u2705" in l]
seg_nonpass=[n for n,l in seg if "\u2705" in l and ("无过线" in l.split("\u2705",1)[1] or "正式过线0" in l.split("\u2705",1)[1] or "正式过线复核仍0" in l.split("\u2705",1)[1])]
assert len(items)==1026 and len(checked)==1008 and len(today)==865 and len(yesterday)==143
assert unchecked==[3,5,17,39,41,51,92,94,96,99,100,124,549,1022,1023,1024,1025,1026], unchecked
assert len(seg)==10 and len(seg_checked)==10 and len(seg_nonpass)==10
# 本轮打勾1022-1026后
checked_after=len(checked)+5; today_after=len(today)+5; unchecked_after=unchecked[:13]
assert checked_after==1013 and today_after==870 and len(unchecked_after)==13
assert daily_new.startswith(daily_cur) and "1026_daily-final2" in daily_new[len(daily_cur):]
print(f"numbered_lines={len(items)} checked_before={len(checked)} unchecked_before={len(unchecked)}")
print(f"today_checked_before={len(today)} yesterday_checked={len(yesterday)}")
print(f"checked_after_1022_1026={checked_after} today_after={today_after} unchecked_after={len(unchecked_after)}")
print(f"dup_numbers={dups} missing_numbers={missing}")
print(f"seg_1012_1021={len(seg_checked)}/10 checked, nonpass_notes={len(seg_nonpass)}")
print("formal_pass=0")
print(f"unchecked_after_list={unchecked_after}")
print("unchecked_partition=data[3, 5, 17, 39, 41, 51]+conditional[549]+pending[92, 94, 96, 99, 100, 124] (blockers/pending=13)")
print("daily_prefix_unchanged=OK daily_added_section=1026_daily-final2")
print("assertions=ALL_PASS")
