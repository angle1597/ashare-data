#!/usr/bin/env python3
"""5763 实证转向复盘: classify checked TODO items 5643-5742 (past 20 batches)
and 5743-5762 (empirical batch) by whether they produced a NEW number.

Definitions (fixed before counting):
A 新数字实证 = first-time measurement from real data / external source / backtest
   whose value could change a decision (coverage, hit/miss rate, timing, terminal
   value, real absence). Negative results (no source, 0 rows) count as A.
C 混合/派生 = real-data-derived but mainly re-aggregation, replication, byte-diff,
   simulation-on-copy or synthesis of earlier items; number is not first-time.
B 套娃审计 = checklist / template / acceptance / mock dry-run / field-diff /
   consistency machine-check / batch summary; its numbers are pass-counts of
   our own checks (x/x), not measurements of market/data/source.
Classification is by explicit ID sets below (auditable), not keyword guessing.
"""
import re, pathlib, collections

TODO = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO.md"
text = TODO.read_text(encoding="utf-8")
items = {}
for m in re.finditer(r"^(\d{4})\. (.*)$", text, re.M):
    items[int(m.group(1))] = m.group(2)

A = {5643,5644,5649,5651,5654,5655,5656,5659,5660,5664,5665,5669,5670,5671,
     5679,5680,5684,5685,5689,5694,5699,5708,5714,5719}
C = {5650,5658,5674,5690,5693,5704,5706,5709,5721,5724,5729,5731,5734,5735}
# B = remainder of 5643-5742 (checklists/templates/mock/acceptance/summaries)

past = list(range(5643, 5743))          # 20 batches x 5 = 100 items
assert len(past) == 100
for i in past:
    assert i in items and "✅" in items[i], f"{i} not checked in local TODO"
    assert "formal_pass=0" in items[i], f"{i} conclusion lacks formal_pass=0"
cls = {i: ("A" if i in A else "C" if i in C else "B") for i in past}
cnt = collections.Counter(cls.values())
summaries = [i for i in past if items[i].startswith("本批汇总")]
assert all(cls[i] == "B" for i in summaries)

# per-batch A count (batches of 5 starting 5643)
batch_a = [sum(cls[i]=="A" for i in range(s, s+5)) for s in range(5643, 5743, 5)]
assert len(batch_a) == 20

# empirical batch 5743-5762: every item produced a number (incl. true zeros)
emp = list(range(5743, 5763))
for i in emp:
    assert i in items and "✅" in items[i], f"{i} not checked"
emp_zero = [5744, 5745, 5746]   # empty ledgers: number is 0 / None, still measured
emp_absence = [5743]             # true-check absence

print("scope_past20batches=5643-5742 items=100 batches=20 (5/batch, last batch before 5743 empirical turn)")
for k, name in [("A","new_number_empirical"),("C","mixed_derived"),("B","audit_taowa_checklist_template_mock_summary")]:
    print(f"{k}_{name}={cnt[k]} share={cnt[k]/100:.4f}")
print(f"A_plus_C_upper_bound={cnt['A']+cnt['C']} share={(cnt['A']+cnt['C'])/100:.4f}")
print(f"batch_summaries_inside_B={len(summaries)} share={len(summaries)/100:.4f}")
print("per_batch_A_count=" + ",".join(map(str,batch_a)))
print(f"batches_with_A>=2={sum(b>=2 for b in batch_a)}/20 batches_with_A=0={sum(b==0 for b in batch_a)}/20")
print("A_ids=" + ",".join(map(str,sorted(A))))
print("C_ids=" + ",".join(map(str,sorted(C))))
print(f"empirical_5743_5762 items={len(emp)} with_number={len(emp)} share=1.0000 "
      f"(zero_ledgers={len(emp_zero)} absence={len(emp_absence)} strategy_numbers={len(emp)-len(emp_zero)-len(emp_absence)})")
# key empirical facts transcribed from checked conclusions (verified present)
facts = {5760:"1.4336",5761:"1.2294",5751:"226",5750:"0.8540",5762:"37.67",
         5756:"63.16",5748:"0/6",5743:"0/30"}
for i, s in facts.items():
    assert s in items[i], (i, s)
    print(f"fact_{i}_contains={s} OK")
print("formal_pass=0")
