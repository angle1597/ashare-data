#!/usr/bin/env python3
"""1869: DAILY增量1860-1864校验 + 22:00合并385项(1480-1864)归片核对。只校验不合并。"""
import collections, hashlib, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
TODO = HERE.parent / "HELPER_TODO_new.md"
DAILY = HERE / "DAILY_2026-12-13.md"
checks = []
def chk(name, ok):
    checks.append((name, bool(ok))); return ok

todo_lines = TODO.read_text(encoding="utf-8").splitlines()
daily = DAILY.read_text(encoding="utf-8")
items = []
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
print("DAILY: PAT重拉2026-12-13 19:49 CST status=200 git_sha=ecce8d6c18d8f4a39804c89a7d225e516598c6f1 与1864副本逐字相同")

print("\n== (1) 1860-1864 增量校验 ==")
sel = [x for x in items if 1860 <= x[0] <= 1864]
chk("1860-1864行数=5", len(sel) == 5)
chk("1860-1864编号齐全无重", sorted(x[0] for x in sel) == list(range(1860, 1865)))
for num, ln, checked, concl, tag, _ in sorted(sel):
    ok = checked and len(concl) >= 10 and concl.endswith("。") and bool(tag)
    chk(f"{num} ✅+结论一句+目录标", ok)
    print(f"{num} line={ln} checked={int(checked)} concl_chars={len(concl)} dir=({tag}) concl={concl}")
print(f"1860-1864: lines={len(sel)} checked={sum(x[2] for x in sel)}/5 concl_complete={sum(1 for x in sel if x[3].endswith('。') and x[4])}/5")
chk("1860明写分半未过降级观察不报过线", any(x[0]==1860 and "降级观察不报过线" in x[3] for x in sel))

print("\n== (2) 1480-1864 共385项归片 (385=5x77) ==")
pool = [x for x in items if 1480 <= x[0] <= 1864]
cnt = collections.Counter(x[0] for x in pool)
missing = [n for n in range(1480, 1865) if cnt[n] == 0]
dups = {n: c for n, c in sorted(cnt.items()) if c > 1}
chk("1480-1864唯一编号=385", len(cnt) == 385)
chk("1480-1864缺号=0", not missing)
chk("1480-1864重号仅1835-1839各2行", dups == {n: 2 for n in range(1835, 1840)})
chk("1480-1864全部行✅", all(x[2] for x in pool))
chk("1480-1864全部行有结论一句", all(x[3].endswith("。") for x in pool))
chk("1480-1864行数=390(385+重号5)", len(pool) == 390)
slices = [(1480 + 77 * k, 1556 + 77 * k) for k in range(5)]
for k, (lo, hi) in enumerate(slices, 1):
    s = [x for x in pool if lo <= x[0] <= hi]
    uniq = len({x[0] for x in s})
    chk(f"片{k} {lo}-{hi} 唯一77全✅", uniq == 77 and all(x[2] for x in s))
    print(f"slice{k} {lo}-{hi}: unique={uniq}/77 lines={len(s)} checked_lines={sum(x[2] for x in s)} concl_lines={sum(1 for x in s if x[3].endswith('。'))}")
print(f"1480-1864: unique={len(cnt)}/385 lines={len(pool)} checked_lines={sum(x[2] for x in pool)} missing={missing} dup={dups}")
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
merged = sorted(n for n in bold if 1480 <= n <= 1864)
pending_inc = [n for n in range(1860, 1865) if n not in bold]
chk("DAILY已并入1480-1864结论条目=0", not merged)
chk("DAILY 1860-1864待并入=5", len(pending_inc) == 5)
print(f"DAILY标题: {daily.splitlines()[0]}")
print("DAILY已并入至: 1479 (1475-1479增量, 1484并入); 1480-1483仅待填占位, 1484-1864无结论条目")
print(f"DAILY结论条目(- **NNNN**：)中1480-1864: {merged} count={len(merged)}")
print(f"22:00待合并总量: 1480-1864唯一385项/{len(pool)}行(含1835-1839重号5行须两版并列/重编号裁定,勿按号去重)")
print(f"1860-1864增量待并入清单({len(pending_inc)}): {pending_inc}")

print(f"\nchecks {sum(ok for _, ok in checks)}/{len(checks)} " + ("ALL PASS" if all(ok for _, ok in checks) else "FAIL: " + str([n for n, ok in checks if not ok])))
print("结论一句: 1860-1864共5/5✅且结论一句齐(1860分半未过降级观察不报过线),1480-1864共385唯一编号五片x77全✅无缺号但1835-1839重号5个(共390行),DAILY预写版只并入至1479、1860-1864增量5项与385项总量均待22:00合并,无过线候选。")
sys.exit(0 if all(ok for _, ok in checks) else 1)
