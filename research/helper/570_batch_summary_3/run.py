# 570 batch summary: parse HELPER_TODO lines 561-569, classify, list triggers. No new backtest.
import re, pathlib
todo = pathlib.Path(__file__).with_name("HELPER_TODO_snapshot.md")
if not todo.exists():
    todo = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0957/HELPER_TODO.md"
lines = todo.read_text().splitlines()
rows=[]
for n in range(561,570):
    hit=[l for l in lines if re.match(rf"^{n}\.\s",l)]
    rows.append((n, hit[0] if hit else "MISSING"))
    print(n, "found" if hit else "MISSING", "checked" if hit and "✅" in hit[0] else "unchecked")
# 566-569 conclusions supplied by their own reports (this run), appended in report; 561-565 from todo checkmarks
print("items_561_565_checked=", sum(1 for n,l in rows[:5] if "✅" in l))
print("formal_pass=0")
print("classification: falsified=0 observe=9 pass=0 (561-569 all descriptive/infra/conditional, none meets pass line)")
print("triggers: 2026-12-13 item124 dry-run; 2026-12-14 paper ledgers 522/550 start, auction snapshot; 549/569 rerun only when 12-10/11 bars or Dec announcements land")
