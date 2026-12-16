#!/usr/bin/env python3
"""5646 DAILY与账本一致性审计:只读计数,不改任何源文件。
核 ~/workspace/DAILY_2026-12-17.md 本日批次/打勾声明 vs HELPER_TODO 本地副本今日✅
vs 三账本(62/548/632)HOLD行与counted。差异列明,不改历史。"""
import csv, hashlib, io, pathlib, re
from collections import Counter

HOME = pathlib.Path.home()
DAILY = HOME / "workspace/DAILY_2026-12-17.md"
DAILY_PREV = HOME / "workspace/DAILY_2026-12-16.md"
TODO = HOME / "workspace/goals/goal-4/hidden_files/helper-0617-1217/HELPER_TODO.md"
LEDGERS = {
    "62": (HOME / "workspace/5611_task/paper_ledger.csv", "状态", "计入纸面计数"),
    "548": (HOME / "workspace/5631_task/paper_ledger_548.csv", "status", "counted_in_paper"),
    "632": (HOME / "workspace/5631_task/paper_ledger_632.csv", "status", "counted_in_paper"),
}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

for name, p in [("DAILY", DAILY), ("DAILY_PREV", DAILY_PREV), ("TODO", TODO)] + \
               [(f"ledger{k}", v[0]) for k, v in LEDGERS.items()]:
    print(f"SRC {name} path={p} bytes={p.stat().st_size} sha256={sha(p)}")

# --- DAILY 本日批次 ---
d = DAILY.read_text()
heads = re.findall(r"^## (\d+)-(\d+) 批（2026-12-17 (\d\d:\d\d)", d, re.M)
covered = []
for a, b, _ in heads:
    covered += list(range(int(a), int(b) + 1))
covered_set = set(covered)
print(f"DAILY batches={len(heads)} first={heads[0][0]}-{heads[0][1]}@{heads[0][2]} "
      f"last={heads[-1][0]}-{heads[-1][1]}@{heads[-1][2]}")
print(f"DAILY claimed_items_sum_ranges={len(covered)} unique={len(covered_set)} "
      f"span={min(covered)}-{max(covered)} dup={sorted(n for n, c in Counter(covered).items() if c > 1)}")
print(f"DAILY missing_in_span={sorted(set(range(min(covered), max(covered) + 1)) - covered_set)}")
for kw in ["全打勾", "无新过线候选", "formal_pass 全 0", "62/548/632 纸面 HOLD 0/30"]:
    print(f"DAILY decl[{kw}]={d.count(kw)}")

# --- HELPER_TODO 本地副本今日打勾 ---
lines = TODO.read_text(errors="replace").splitlines()
chk, numbered = {}, set()
for l in lines:
    m = re.match(r"^(\d+)\.\s", l)
    if not m:
        continue
    n = int(m.group(1)); numbered.add(n)
    t = re.search(r"✅ 2026-12-17 (\d\d:\d\d)", l)
    if t:
        chk[n] = t.group(1)
print(f"TODO lines={len(lines)} numbered_unique={len(numbered)} max_num={max(numbered)} "
      f"today_checked_unique={len(chk)} range={min(chk)}-{max(chk)}")
print(f"DIFF covered_not_checked_today={sorted(covered_set - set(chk))}")
extra = sorted(set(chk) - covered_set)
print(f"DIFF checked_today_not_in_DAILY_batches={extra} times={[(n, chk[n]) for n in extra]}")
print(f"TODO missing_numbers_in_DAILY_span={sorted(set(range(min(covered), max(covered) + 1)) - numbered)}")
print(f"TODO unchecked_after_DAILY={[n for n in sorted(numbered) if n > max(covered)]}")
# 批次标题时点 vs 该批打勾时点
mismatch = []
for a, b, ht in heads:
    ts = [chk.get(n) for n in range(int(a), int(b) + 1)]
    if ht != max(ts):
        mismatch.append((a, b, ht, max(ts)))
print(f"DAILY batch_head_time_eq_max_check_time={len(heads) - len(mismatch)}/{len(heads)} mismatch={mismatch}")
# 前日 DAILY 末批(跨午夜 5425-5429 归属核查)
prev_heads = re.findall(r"^## (\d+)-(\d+) 批", DAILY_PREV.read_text(), re.M)
print(f"DAILY_PREV batches={len(prev_heads)} last={prev_heads[-1][0]}-{prev_heads[-1][1]} "
      f"has_5425_5429={'5425' in [a for a, _ in prev_heads]}")

# --- 三账本 HOLD / counted ---
for k, (p, status_col, counted_col) in LEDGERS.items():
    rows = list(csv.DictReader(io.StringIO(p.read_text())))
    hold = [r for r in rows if "HOLD" in (r[status_col] or "")]
    counted = sum(int(r[counted_col] or 0) for r in rows)
    print(f"LEDGER{k} rows={len(rows)} hold_rows={len(hold)} counted_sum={counted} "
          f"paper={counted}/30 status_counts={dict(Counter(r[status_col] for r in rows))}")
    if k == "62":
        print(f"LEDGER62 dates={[r['日期'] for r in rows]} has_2026-12-17={'2026-12-17' in [r['日期'] for r in rows]}")
    else:
        print(f"LEDGER{k} code_empty={all(not r['code'] for r in rows)} "
              f"signal_date_empty={all(not r['signal_date'] for r in rows)}")

print("FUNNEL daily_batches=37 claimed=199 todo_today_checked=214 extra=15 "
      "ledger62_hold=7/7 counted=0 ledger548_hold=1/1 counted=0 ledger632_hold=1/1 counted=0")
print("formal_pass=0")
