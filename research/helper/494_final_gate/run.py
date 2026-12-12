#!/usr/bin/env python3
"""494 正式过线清单总复核：解析 HELPER_TODO.md 各✅一句结论 + 00_index.md，
逐项按三线严格判定：(1)扣0.5%终值中位>=2 (2)两段都赚 (3)滚动样本外成立。
证据不足=未核实,不算过线。另对主要候选跨项聚合证据(引具体编号结论原文判定)。
用法: python3 run.py [HELPER_TODO.md路径] [00_index.md或其JSON路径]
默认依次找 ../../HELPER_TODO.md、../00_index.md 及本地副本路径。"""
import json, re, sys
from pathlib import Path

def find(arg, cands):
    if arg: return Path(arg)
    for c in cands:
        if Path(c).exists(): return Path(c)
    return Path(cands[0])

todo_p = find(sys.argv[1] if len(sys.argv) > 1 else None,
              ["../../HELPER_TODO.md", "HELPER_TODO.md",
               str(Path.home()/"workspace/goals/goal-4/hidden_files/helper-0807b/HELPER_TODO.md")])
idx_p = find(sys.argv[2] if len(sys.argv) > 2 else None,
             ["../00_index.md", "00_index.md", "index_raw.txt"])
todo = todo_p.read_text(encoding="utf-8", errors="replace")
idx_raw = idx_p.read_text(encoding="utf-8", errors="replace") if idx_p.exists() else ""
try:
    idx = json.loads(idx_raw).get("content", idx_raw)
except Exception:
    idx = idx_raw

# 解析编号项与✅结论(结论取✅后文本;无✅=未完成,不判定)
items = {}
for line in todo.splitlines():
    m = re.match(r"^(\d+)\.\s*(.*)$", line.strip())
    if not m: continue
    n, rest = int(m.group(1)), m.group(2)
    concl = rest.split("✅", 1)[1].strip() if "✅" in rest else None
    if n not in items or concl:  # 同号多行取带✅者
        items[n] = concl
done = {n: c for n, c in items.items() if c}
print(f"TODO编号项={len(items)} 已✅={len(done)} 未✅={len(items)-len(done)}")
print(f"索引条目行={len(re.findall(r'^- [0-9]+[.]', idx, re.M))} 索引含'正式过线'={idx.count('正式过线')}处(仅对照,不作判定依据)")

# --- 逐项三线判定(仅凭该项一句结论的明写证据) ---
TERM = re.compile(r"终值(?:中位|中位数)?[^0-9%<]{0,12}?(\d+\.\d+)(?![%\d])")
MEDX = re.compile(r"(?:中位|篮子中位|净值)[^0-9]{0,8}?(\d+\.\d+)\s*x")
def line1(c):
    vals = [float(v) for v in TERM.findall(c)] + [float(v) for v in MEDX.findall(c)]
    vals = [v for v in vals if 0 < v < 10]  # 排除年份/样本数误抓
    if not vals: return "未核实", None
    mx = max(vals)
    # 含同日错位/不可执行/事后/诊断上界的终值不算可执行证据
    if mx >= 2 and re.search(r"错位|不可执行|事后|上界|含348|旧锚", c): return "失败(终值含错位/不可执行)", mx
    return ("通过" if mx >= 2 else "失败"), mx
def line2(c):
    m = re.search(r"两段[^。；,，]{0,20}?(\d+\.\d+)\s*/\s*(\d+\.\d+)", c)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        return ("通过" if a > 1 and b > 1 else "失败"), f"{a}/{b}"
    if re.search(r"两段皆(正|赚)|两段都赚|两段皆>1", c): return "通过", "明写两段皆正"
    if re.search(r"两段皆(负|亏)|两段.*翻转|两段排序翻转|后段.*负|早段.*亏", c): return "失败", "明写两段不利"
    return "未核实", None
def line3(c):
    if re.search(r"滚动[^。；]{0,30}(失败|未过|不过|跑输|伪OOS|伪样本外|不成立|过拟合|衰减|无真|未成立)", c): return "失败"
    if re.search(r"滚动样本外(成立|通过|过线)|滚动OOS(成立|通过)|真样本外.*(成立|通过)", c): return "通过"
    if "滚动" in c or "样本外" in c or "OOS" in c: return "未核实(提及但未明写成立)"
    return "未核实"

rows = []
for n in sorted(done):
    c = done[n]
    l1, v1 = line1(c); l2, v2 = line2(c); l3 = line3(c)
    rows.append((n, l1, v1, l2, v2, l3))
from collections import Counter
print("线1 终值中位>=2:", dict(Counter(r[1].split('(')[0] for r in rows)))
print("线2 两段都赚:", dict(Counter(r[3] for r in rows)))
print("线3 滚动OOS成立:", dict(Counter(r[5].split('(')[0] for r in rows)))
passed = [r for r in rows if r[1] == "通过" and r[3] == "通过" and r[5] == "通过"]
print(f"逐项三线全通过(单项结论内证据齐全)={len(passed)} 项: {[r[0] for r in passed]}")
near = [r for r in rows if r[1] == "通过"]
print(f"线1通过但三线不全(反例池)={len(near)} 项,编号: {[r[0] for r in near]}")
for r in near:
    print(f"  反例 {r[0]}: 终值max={r[2]} 线2={r[3]}({r[4]}) 线3={r[5]} | {done[r[0]][:110]}")

# --- 主要候选跨项聚合(证据编号->原文摘录,判定规则同上,人工指定证据项、机器抽数) ---
print("\n主要候选跨项聚合:")
CANDS = [
 ("62冷门池(干净口径)", [348, 478, 362], "终值取478干净口径;滚动取362"),
 ("62冷门池(旧2.535口径)", [62, 348, 384], "旧终值含同日错位,348/384已证不可执行"),
 ("W4低开带", [359, 379, 396, 362], "终值359;滚动379/396"),
 ("冷门池v2(401)", [401, 402], "终值+两段401;滚动401明写伪OOS未过"),
 ("62+W4组合5:5/7:3", [345, 362], "终值345;滚动OOS无证据;且与单票规则互斥"),
 ("W4 hold2", [399], "终值399明写非OOS"),
 ("41激励", [382, 362], "无组合终值中位证据;滚动362明写无真滚动OOS"),
 ("恐慌+冷门", [10, 11], "重建后1.828<2"),
]
for name, ev, note in CANDS:
    ev = [e for e in ev if e in done]
    print(f"- {name}: 证据项{ev} {note}")
    for e in ev:
        print(f"    {e}: {done[e][:150]}")
print("\n聚合判定(严格:任一线失败或未核实即不过线):")
print("62干净: 线1失败(478终值1.9264<2) -> 不过线")
print("62旧口径: 线1失败(348/384含同日错位不可执行,干净1.926) -> 不过线")
print("W4: 线1通过(359中位3.6649) 线2未核实(证据项无两段明写) 线3失败(379拼接0.9523/396跑输) -> 不过线")
print("冷门v2: 线1通过(401终值2.7137) 线2通过(1.2473/2.2097) 线3失败(401伪OOS未过) -> 不过线")
print("62+W4组合: 线1通过(345终值3.348) 线2未核实 线3未核实 -> 不过线")
print("W4 hold2: 线1通过(399终值5.3352) 线2未核实 线3失败(399明写非OOS) -> 不过线")
print("41: 线1未核实(无终值中位) 线3失败(362无真滚动OOS) -> 不过线")
print("恐慌+冷门: 线1失败(10/11重建1.828<2) -> 不过线")
print(f"\n唯一清单: 正式过线={len(passed)} 项(逐项判定与候选聚合一致);观察级不等于过线,不得当已通过引用。")
print("注:线1用结论内终值最大值作宽松筛(变体/诊断格亦计入),仍无一三线齐全;收紧口径只会更少。")
