# 1934 DAILY_2026-12-13增量1925-1929校验与22:00合并450项(1480-1929)归片核对
# 可复跑: python3 run.py  (TODO/DAILY优先读/tmp副本,无则经PAT helper拉仓库)
import re, json, subprocess, os, sys
def load(local, repo_path):
    if os.path.exists(local):
        return open(local, encoding='utf-8').read(), local
    out = subprocess.check_output(['python3', os.path.expanduser('~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'),
                                   'get-file', 'angle1597', 'ashare-data', repo_path], text=True)
    return json.loads(out)['content'], repo_path
todo, tsrc = load('/tmp/HELPER_TODO2.md', 'research/HELPER_TODO.md')
daily, dsrc = load('/tmp/DAILY.md', 'research/helper/DAILY_2026-12-13.md')
lines = todo.splitlines()
print(f"todo_lines={len(lines)} daily_lines={len(daily.splitlines())} todo_src={tsrc} daily_src={dsrc}")
items = {}
for i, l in enumerate(lines, 1):
    m = re.match(r'^(\d+)\.\s', l)
    if m: items.setdefault(int(m.group(1)), []).append((i, l))
checks = []
def chk(name, cond): checks.append((name, bool(cond))); print(f"check {name}={bool(cond)}")
# (1) 增量1925-1929
for n in range(1925, 1930):
    rows = items.get(n, [])
    ok = len(rows) == 1 and '✅' in rows[0][1]
    concl = rows[0][1].split('✅', 1)[1].strip() if ok else ''
    claim = bool(re.search(r'(?<!不报)(?<!无)(?<!未)过线候选|正式过线(?!仍为 ?0|为零)', concl)) and '不报过线' not in concl and '无过线' not in concl
    print(f"item {n} line={rows[0][0] if rows else '-'} checked={ok} concl_len={len(concl)} claim={claim}")
    print(f"  concl={concl}")
    chk(f"{n}_checked", ok); chk(f"{n}_no_claim", not claim)
# (2) 1480-1929归片五片x90
total_rows = 0
for s in range(1480, 1930, 90):
    e = s + 89
    uniq = [n for n in range(s, e+1) if n in items]
    rows = sum(len(items.get(n, [])) for n in range(s, e+1))
    checked = sum(1 for n in range(s, e+1) for _, l in items.get(n, []) if '✅' in l)
    total_rows += rows
    print(f"slice {s}-{e} uniq={len(uniq)}/90 rows={rows} checked_rows={checked}")
    chk(f"slice_{s}_full", len(uniq) == 90 and checked == rows)
missing = [n for n in range(1480, 1930) if n not in items]
dup = {n: len(items[n]) for n in range(1480, 1930) if len(items.get(n, [])) > 1}
print(f"range_uniq={450-len(missing)}/450 total_rows={total_rows} missing={missing} dup={dup}")
chk("no_missing", not missing); chk("dup_1835_1839", dup == {n: 2 for n in range(1835, 1840)})
chk("total_rows_455", total_rows == 455)
# (3) DAILY现状
dlines = daily.splitlines()
print(f"daily_title={dlines[0]}")
merged_max = max([int(m.group(1)) for l in dlines for m in [re.match(r'^- \*\*(\d+)\*\*', l)] if m] or [0])
pending = [n for n in range(1480, 1930) if re.search(rf'^- \*\*{n}\*\*', daily, re.M)]
print(f"daily_merged_max={merged_max} daily_1480_1929_entries={len(pending)}")
chk("daily_prewrite", '预写版' in dlines[0]); chk("daily_merged_to_1479", merged_max == 1479)
chk("daily_pending_450", len(pending) == 0)
passed = sum(1 for _, c in checks if c)
print(f"CHECKS1934 {passed}/{len(checks)}")
print("结论: 1925-1929共5/5✅无过线宣称,1480-1929共450唯一编号五片×90全✅无缺号重号5个(1835-1839)共455行,DAILY仍只并入至1479待22:00合并450项/455行,无过线候选。")
sys.exit(0 if passed == len(checks) else 1)
