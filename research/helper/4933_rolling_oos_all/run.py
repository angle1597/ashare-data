#!/usr/bin/env python3
"""4933 审计: 4800-4929 formal_pass=0 且终值较高项的滚动OOS可行性。
只从 TODO 结论抽终值/篮子/中位锚定数字排序, 抽取数字不是 OOS 结果。
滚动OOS(训2年测6月)需逐候选可复跑信号生成器, TODO 文本不足以复跑。
"""
import re, os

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

sub = [x for x in items if 4800 <= x[0] <= 4929]
print(f"range4800_4929 items={len(sub)} checked={sum(x[3] is not None for x in sub)} "
      f"formal_pass0={sum(x[3] and 'formal_pass=0' in x[3] for x in sub)}")

# 锚定抽取: 终值/篮子 后 70 字内、或 中位 后紧跟的倍数型数字(排除 %/分位/亿/万/只/行/百分位)
def extract(c):
    vals = []
    for m in re.finditer(r"(终值|篮子)", c):
        seg = c[m.end():m.end() + 70]
        seg = re.split(r"[。；;]", seg)[0]
        for nm in re.finditer(r"(?<![\d.])(\d+\.\d{3,4})(?![\d%])", seg):
            pre = seg[max(0, nm.start() - 12):nm.start()]
            if re.search(r"(t=|t＝|回撤|占|\+|-)$", pre) or "周t" in pre or "周差t" in pre:
                continue
            v = float(nm.group(1))
            if 0 < v < 20:
                vals.append((m.group(1), v))
    for m in re.finditer(r"中位\s*[:=]?\s*(\d+\.\d{3,4})(?![\d%])", c):
        tail = c[m.end():m.end() + 3]
        if re.match(r"(分位|亿|万|只|行|百分)", tail):
            continue
        v = float(m.group(1))
        if 0 < v < 20:
            vals.append(("中位", v))
    # 去重保序
    seen, out = set(), []
    for a, v in vals:
        if (a, v) not in seen:
            seen.add((a, v)); out.append((a, v))
    return out

rows = []
for num, ln, body, concl in sub:
    if not concl:
        continue
    vals = extract(concl)
    if vals:
        rows.append((num, ln, vals, max(v for _, v in vals), concl))
rows.sort(key=lambda r: -r[3])
print(f"items_with_anchored_终值/篮子/中位_number={len(rows)} / {len(sub)}")
print("\n-- top清单(按结论内锚定数字 max 排序; 含基线/变体/继承数字, 不是OOS) --")
for num, ln, vals, mx, concl in rows[:20]:
    tags = []
    if "W4" in concl or "W4" in lines[ln - 1]:
        tags.append("W4系")
    if re.search(r"548|632", concl):
        tags.append("含548/632继承数字")
    if "基准" in concl or "等权" in concl:
        tags.append("基准/等权")
    if re.search(r"只记录|只描述|只计数", concl):
        tags.append("描述项")
    if "证伪" in concl:
        tags.append("证伪")
    print(f"item{num} L{ln} max={mx:.4f} vals={vals} tags={tags}")
    print(f"    {concl[:220]}")

print("\n-- max>=1 的项数与构成 --")
hi = [r for r in rows if r[3] >= 1]
print(f"max>=1: {len(hi)} nums={[r[0] for r in hi]}")
print(f"max<1: {len(rows)-len(hi)} nums={[r[0] for r in rows if r[3] < 1]}")
print(f"no_anchored_number: {len(sub)-len(rows)} (多为计数/台账/审计/汇总项, 无终值概念)")

print("""
-- HOLD 判定 --
滚动OOS(训练2年/测试6月)需要每项可复跑的信号生成器: 冻结规则参数+逐日信号生成代码+面板版本+成本/槽位口径。
TODO 结论只有一行结果摘要, 不含生成器; 4800-4929 多数是计数/审计/台账/汇总项(见 no_anchored_number),
有终值数字者也多为 W4 变体邻域、基准、或 548/632 继承数字, 不是独立新候选。
逐项缺什么: ①信号生成代码路径 ②参数冻结时点(选参是否看过全样本) ③面板/isST版本 ④槽位与成本口径 ⑤入场台账。
抽取数字仅用于排优先级, 绝不当 OOS 结果; 本轮不跑任何滚动OOS, 不编数字。
formal_pass=0""")
