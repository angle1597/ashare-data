#!/usr/bin/env python3
"""4934 审计: 所有候选盈亏平衡成本(单边)估算。
只解析 TODO 结论中已有平衡成本/滑点证据 + 终值&笔数公式近似(标注假设与配对可信度)。
不同条目平衡成本定义不同(终值=1 / 终值=2 / 终值=等权 / 单边 / 往返 / 总成本), 不可直接横比。
"""
import re, os, math

TODO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "HELPER_TODO.md")
lines = open(TODO, encoding="utf-8").read().splitlines()
print(f"TODO lines={len(lines)}")

items = []
for i, l in enumerate(lines, 1):
    m = re.match(r"^(\d+)\.\s", l)
    if not m:
        continue
    concl = None
    if "✅" in l:
        concl = re.sub(r"^\s*\d{4}-\d\d-\d\d \d\d:\d\d\s*", "", l.split("✅", 1)[1]).strip()
    items.append((int(m.group(1)), i, l, concl))
checked = [x for x in items if x[3] is not None]
print(f"numbered={len(items)} checked={len(checked)}")

for kw in ["平衡成本", "盈亏平衡", "临界滑点", "滑点", "kill"]:
    hits = [x for x in checked if kw in x[3]]
    print(f"concl_contains[{kw}]={len(hits)} nums_sample={[x[0] for x in hits[:20]]}")

# 显式平衡成本百分比: 含 平衡/临界滑点 的子句内 % 数字
print("\n-- 显式平衡/临界成本证据(按子句内最小%升序, 定义不一慎横比) --")
explicit = []
ANCH = re.compile(r"(?<!再)平衡成本|盈亏平衡|临界滑点")
for num, ln, body, concl in checked:
    anchors = list(ANCH.finditer(concl))
    if not anchors:
        continue
    pcts2 = []
    for a in anchors:
        lo = a.start() - 40 if a.start() > 0 and concl[a.start() - 1] in "）)%" else a.start()
        seg = concl[lo:a.end() + 55]
        seg = re.split(r"。", seg)[0]
        for nm in re.finditer(r"(-?\d+\.\d+)\s*%", seg):
            v = float(nm.group(1))
            if abs(v) <= 5 and v not in pcts2:
                pcts2.append(v)
    defs = []
    if "终值=2" in concl or "终值＝2" in concl: defs.append("终值=2")
    if "终值=等权" in concl: defs.append("终值=等权")
    if "单边" in concl: defs.append("单边")
    if "往返" in concl: defs.append("往返")
    if "总成本" in concl: defs.append("总成本")
    if "插值" in concl: defs.append("插值非实测")
    explicit.append((num, ln, pcts2, defs, concl))
explicit.sort(key=lambda r: min(r[2]) if r[2] else 999)
print(f"explicit_items={len(explicit)} with_pct={sum(bool(r[2]) for r in explicit)}")
for num, ln, pcts, defs, concl in explicit:
    print(f"item{num} L{ln} pcts={pcts} defs={defs}")
    print(f"    {concl[:240]}")

# 公式近似: 结论同时含终值数字与笔数
print("\n-- 公式近似 单边平衡≈ln(终值)/(2*笔数) (假设: 全仓逐笔顺序复利/每笔往返2边/终值为单路径) --")
TV = re.compile(r"终值(中位)?\s*(?:@[\d.]+%)?\s*[:=]?\s*(\d+\.\d+)")
rows = []
for num, ln, body, concl in checked:
    tvm = TV.search(concl)
    nm = re.search(r"(\d{2,6})\s*笔", concl)
    if not tvm or not nm:
        continue
    v, n = float(tvm.group(2)), int(nm.group(1))
    if v <= 0:
        continue
    approx = math.log(v) / (2 * n) * 100
    flags = []
    if tvm.group(1): flags.append("终值中位(跨种子/篮子中位,非单路径)")
    if n > 5000: flags.append("笔数>5000疑事件计数非往返数")
    pre = concl[max(0, nm.start() - 8):nm.start()]
    if re.search(r"去|剔|挤出|保留|覆盖|最好|未覆盖|映射|入选", pre + concl[nm.end():nm.end() + 4]):
        flags.append("笔数疑子集计数")
    if v < 1: flags.append("终值<1已亏,平衡成本为负无意义")
    rows.append((num, ln, v, n, approx, flags, concl))
print(f"paired_终值+笔数_items={len(rows)}")
for num, ln, v, n, approx, flags, concl in sorted(rows, key=lambda r: r[4]):
    print(f"item{num} L{ln} 终值={v} 笔数={n} approx单边={approx:.4f}% flags={flags}")
    print(f"    {concl[:200]}")
clean = [r for r in rows if not r[5]]
print(f"no_flag_pairings={len(clean)} nums={[r[0] for r in clean]} "
      "(无flag也仅形式可算: 槽位/重叠持仓/篮子口径未核实, 不作定级依据)")

print("""
-- 判定 --
显式证据已足够排敏感度(见上表), 但定义混杂(终值=1/2/等权、单边/往返/总成本、插值/实测), 横比须先统一定义。
公式近似配对多数带 flag(篮子中位/事件计数/子集笔数), 抽不到可信往返笔数者一律未核实, 不用近似值定级。
剔除口径: 只降级观察不删除(见 report)。
formal_pass=0""")
