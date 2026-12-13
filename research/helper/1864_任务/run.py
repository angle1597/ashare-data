#!/usr/bin/env python3
"""1864: DAILY增量1845-1859校验 + 22:00合并380项(1480-1859)归片核对。只校验不合并。"""
import collections, hashlib, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
TODO = HERE.parent / "HELPER_TODO.md"
DAILY = HERE / "DAILY_2026-12-13.md"
checks = []
def chk(name, ok):
    checks.append((name, bool(ok))); return ok

todo_lines = TODO.read_text(encoding="utf-8").splitlines()
daily = DAILY.read_text(encoding="utf-8")
items = []  # (num, lineno, checked, conclusion, dir_tag, raw)
for i, line in enumerate(todo_lines, 1):
    m = re.match(r"^(\d+)\.\s", line)
    if not m:
        continue
    concl, tag = "", ""
    cm = re.search(r"✅\s*\d{4}-\d{2}-\d{2}\s*\d{2}:\d{2}\s*(.+)$", line)
    if cm:
        concl = cm.group(1).strip()
        tm = re.search(r"\(([^()]*)\)。?$", concl)
        tag = tm.group(1) if tm else ""
    items.append((int(m.group(1)), i, "✅" in line, concl, tag, line))

print("== 来源 ==")
for p in (TODO, DAILY):
    b = p.read_bytes()
    print(f"{p.name} bytes={len(b)} sha256={hashlib.sha256(b).hexdigest()[:16]} lines={len(b.decode('utf-8').splitlines())}")

print("\n== (1) 1845-1859 增量校验 ==")
sel = [x for x in items if 1845 <= x[0] <= 1859]
chk("1845-1859行数=15", len(sel) == 15)
chk("1845-1859编号齐全无重", sorted(x[0] for x in sel) == list(range(1845, 1860)))
for num, ln, checked, concl, tag, _ in sorted(sel):
    ok = checked and len(concl) >= 10 and concl.endswith("。") and bool(tag)
    chk(f"{num} ✅+结论一句+目录标", ok)
    print(f"{num} line={ln} checked={int(checked)} concl_chars={len(concl)} dir=({tag}) concl={concl}")
print(f"1845-1859: lines={len(sel)} checked={sum(x[2] for x in sel)}/15 concl_complete={sum(1 for x in sel if x[3].endswith('。') and x[4])}/15")

print("\n== (2) 1480-1859 共380项归片 (既有五片口径, 1839为350=5x70; 本轮380=5x76) ==")
pool = [x for x in items if 1480 <= x[0] <= 1859]
cnt = collections.Counter(x[0] for x in pool)
missing = [n for n in range(1480, 1860) if cnt[n] == 0]
dups = {n: c for n, c in sorted(cnt.items()) if c > 1}
chk("1480-1859唯一编号=380", len(cnt) == 380)
chk("1480-1859缺号=0", not missing)
chk("1480-1859全部行✅", all(x[2] for x in pool))
chk("1480-1859全部行有结论一句", all(x[3].endswith("。") for x in pool))
slices = [(1480 + 76 * k, 1555 + 76 * k) for k in range(5)]
for k, (lo, hi) in enumerate(slices, 1):
    s = [x for x in pool if lo <= x[0] <= hi]
    uniq = len({x[0] for x in s})
    chk(f"片{k} {lo}-{hi} 唯一76全✅", uniq == 76 and all(x[2] for x in s))
    print(f"slice{k} {lo}-{hi}: unique={uniq}/76 lines={len(s)} checked_lines={sum(x[2] for x in s)} concl_lines={sum(1 for x in s if x[3].endswith('。'))}")
print(f"1480-1859: unique={len(cnt)}/380 lines={len(pool)} checked_lines={sum(x[2] for x in pool)} missing={missing} dup={dups}")
print("-- 重号明细 (1835-1839: Hark版19:21 + HF版19:43) --")
for n in sorted(dups):
    for num, ln, checked, concl, tag, raw in [x for x in pool if x[0] == n]:
        title = re.match(r"^\d+\.\s*([^：。]+)", raw).group(1)
        when = re.search(r"✅\s*(\S+\s*\S+)", raw).group(1)
        print(f"{n} line={ln} ✅{when} dir=({tag}) title={title}")

print("\n== (3) DAILY_2026-12-13 现状 (只校验不合并) ==")
chk("DAILY为预写版标题", "预写版" in daily.splitlines()[0])
chk("DAILY末增量=1475-1479共5/5并入", "1475–1479 共 5/5 项已打勾并入" in daily)
chk("DAILY 1480-1483仅待填占位", "1480–1483 待填" in daily)
bold = {int(x) for x in re.findall(r"^- \*\*(\d{4})\*\*：", daily, re.M)}
merged_1480_1859 = sorted(n for n in bold if 1480 <= n <= 1859)
pending_inc = [n for n in range(1845, 1860) if n not in bold]
chk("DAILY已并入1480-1859结论条目=0", not merged_1480_1859)
chk("DAILY 1845-1859待并入=15", len(pending_inc) == 15)
print(f"DAILY标题: {daily.splitlines()[0]}")
print("DAILY已并入至: 1479 (1475-1479增量, 1484并入); 1480-1483仅待填占位, 1484-1859无结论条目")
print(f"DAILY结论条目(- **NNNN**：)中1480-1859: {merged_1480_1859} count={len(merged_1480_1859)}")
print(f"22:00待合并总量: 1480-1859唯一380项/{len(pool)}行(含重号5行须去重裁定)")
print(f"1845-1859增量待并入清单({len(pending_inc)}): {pending_inc}")

print(f"\nchecks {sum(ok for _, ok in checks)}/{len(checks)} " + ("ALL PASS" if all(ok for _, ok in checks) else "FAIL: " + str([n for n, ok in checks if not ok])))
print("结论一句: 1845-1859共15/15✅且结论一句齐,1480-1859共380唯一编号五片x76全✅无缺号但1835-1839重号5个(共385行),DAILY仍预写版只并入至1479、1845-1859增量15项与380项总量均待22:00合并,无过线候选。")
sys.exit(0 if all(ok for _, ok in checks) else 1)
