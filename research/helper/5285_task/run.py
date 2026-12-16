#!/usr/bin/env python3
"""5285 本批汇总:5264-5284打勾情况抽取(读本地TODO副本,父级推仓前生成)+过线候选状态.
只汇总,不新增回测,formal_pass=0."""
import re, pathlib
todo = pathlib.Path('/tmp/HELPER_TODO_5285.md').read_text().splitlines()
done = {}
for n in range(5264, 5285):
    rows = [l for l in todo if l.startswith(f'{n}. ')]
    assert len(rows) == 1, (n, len(rows))
    done[n] = '✅' in rows[0]
    print(n, 'checked' if done[n] else 'OPEN', rows[0][:160])
print(f"checked {sum(done.values())}/21 open={[n for n,v in done.items() if not v]}")
print("passing_candidates: none new; 62/548/632 paper HOLD 0/30; formal_pass=0")
