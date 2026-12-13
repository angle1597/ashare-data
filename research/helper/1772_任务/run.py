#!/usr/bin/env python3
"""1772: 全部已完成项汇总——按扣0.5%终值中位排名（解析HELPER_TODO已✅结论）。

数据源: 本地 ../HELPER_TODO_new.md（父任务给定；不推送、不改TODO、无新回测）。
解析口径（结论句 = 行内「✅ 2026-...」之后文本；标题含✅不误判）:
  T1 严格: 结论含「终值中位X」单值(后不跟/数字或..) 且含0.5% —— 主排名
  T2: 「终值中位X」单值但结论未明示0.5% —— 成本未核实,单列不并入主排名
  T3: 「0.5%…终值X」单值但未明示中位 —— 补充列
  T4: 「中位X(p10…」终值未明示 —— 补充列
  多值斜杠/区间(如终值中位3.119/2.535/1.676)判歧义,不取首值冒充0.5%档。
  明示0.25%/1%成本的终值中位剔出T1/T2单列。无法解析者标未核实,不猜。
两段都赚: 「两段a/b」a>1且b>1(数值解析);滚动OOS成立(同项): 含滚动/OOS/样本外
  且无负面标记(未过/不过/未核实/伪/失败/不成立/无真/非真/观察)。
正式过线沿292门槛: 分半两半五线全过才算;本项不新宣称过线。
Rerun: cd 1772_task && python3 run.py > output.txt 2>&1
"""
import pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "HELPER_TODO_new.md"
if len(sys.argv) > 1:
    SRC = pathlib.Path(sys.argv[1])

FLAG_KW = ["随机", "剔", "顺延", "组合", "两腿", "三腿", "单票", "滑点", "真实费",
           "不可执行", "假想", "事后", "未核实", "无过线", "不过线", "观察", "证伪",
           "伪OOS", "伪样本外", "真OOS未", "非单票", "8槽", "周t"]
NEG_OOS = ["未过", "不过", "未核实", "伪", "失败", "不成立", "无真", "非真", "观察", "不升级", "否"]

def parse_items(text):
    items = []
    for line in text.splitlines():
        m = re.match(r"^(P\d+|K\d+|\d+)[\.\s]", line)
        cm = re.search(r"✅\s*2026-", line)
        if not m or not cm:
            continue
        conc = re.sub(r"^✅\s*2026-\d\d-\d\d \d\d:\d\d\s*", "", line[cm.start():]).strip()
        title = line[:cm.start()].strip()
        items.append({"id": m.group(1), "title": title, "conc": conc})
    return items

def single_after(pat, conc):
    """Return (value, ambiguous) for first match; ambiguous if followed by /num or .."""
    m = re.search(pat, conc)
    if not m:
        return None, False
    tail = conc[m.end():m.end() + 3]
    if re.match(r"/\d", tail) or tail.startswith(".."):
        return float(m.group(1)), True
    return float(m.group(1)), False

def classify(it):
    c = it["conc"]
    # explicit other-cost terminal median, e.g. 0.25%档…终值中位 / 1%成本终值中位
    other_cost = bool(re.search(r"(0\.25%|1%成本|1%档)[^，。；]{0,14}终值中位", c))
    v, amb = single_after(r"终值中位\s*=?\s*(\d+\.\d+)", c)
    if v is not None and amb:
        return ("AMBIG多值", v)
    if v is not None and other_cost:
        return ("OTHER_COST非0.5档", v)
    if v is not None and "0.5%" in c:
        return ("T1严格0.5%终值中位", v)
    if v is not None:
        return ("T2终值中位成本未核实", v)
    v, amb = single_after(r"(?:0\.5%|@0\.5%)[^，。；]{0,12}终值\s*=?\s*(\d+\.\d+)", c)
    if v is not None and not amb:
        return ("T3_0.5%终值中位未明示", v)
    if v is not None and amb:
        return ("AMBIG多值", v)
    v, amb = single_after(r"中位\s*=?\s*(\d+\.\d+)\s*\(p10", c)
    if v is not None and not amb:
        return ("T4中位(p10终值未明示", v)
    return ("UNPARSED未核实", None)

def flags(conc):
    return ",".join(k for k in FLAG_KW if k in conc) or "-"

def main():
    text = SRC.read_text(encoding="utf-8")
    items = parse_items(text)
    print(f"SOURCE {SRC} chars={len(text)} checked_items_parsed={len(items)}")
    print(f"checked_marks_total={text.count('✅')} (含标题/规则行内✅,故>条目数)")
    tiers = {}
    for it in items:
        tier, v = classify(it)
        it["tier"], it["value"] = tier, v
        tiers.setdefault(tier, []).append(it)
    print("\nFUNNEL 解析漏斗:")
    for tier in sorted(tiers):
        print(f"  {tier}: {len(tiers[tier])}")
    print(f"  TOTAL {sum(len(x) for x in tiers.values())} == {len(items)}")

    for tier in ["T1严格0.5%终值中位", "T2终值中位成本未核实",
                 "T3_0.5%终值中位未明示", "T4中位(p10终值未明示",
                 "OTHER_COST非0.5档", "AMBIG多值"]:
        rows = sorted(tiers.get(tier, []), key=lambda x: -x["value"])
        print(f"\n== {tier} 排名 (n={len(rows)}) ==")
        for i, r in enumerate(rows[:20], 1):
            print(f"{i:2d}. #{r['id']} {r['value']:.4f} flags[{flags(r['conc'])}] {r['conc'][:180]}")

    # 两段都赚 (数值解析)
    two = []
    for it in items:
        m = re.search(r"两段\s*=?\s*(\d+\.\d+)\s*/\s*(\d+\.\d+)", it["conc"])
        if m and float(m.group(1)) > 1 and float(m.group(2)) > 1:
            two.append((it, float(m.group(1)), float(m.group(2))))
    print(f"\n== 两段a/b且都>1 (n={len(two)}) ==")
    for it, a, b in two:
        print(f"#{it['id']} 两段{a}/{b} tier={it['tier']} value={it['value']} {it['conc'][:200]}")

    # 同项滚动OOS成立
    both = []
    for it, a, b in two:
        c = it["conc"]
        has_oos = any(k in c for k in ["滚动", "OOS", "样本外"])
        neg = [k for k in NEG_OOS if k in c]
        if has_oos and not neg:
            both.append(it["id"])
        print(f"OOS_CHECK #{it['id']} has_oos_kw={has_oos} neg_markers={neg}")
    print(f"两段都赚且同项滚动OOS成立: {both if both else '无(0项)'}")

    # 跨项族级核对(只核对原文存在,不新判定)
    print("\n== 跨项族级证据核对(原文检索) ==")
    checks = fails = 0
    probes = {
        "514 W4滚动OOS否": "滚动OOS2026折0.9913<1",
        "401 冷门滚动伪OOS未过": "滚动伪OOS未过线",
        "1625 62全修正两段": "两段1.2014/1.7967",
        "1635 62滚动fresh全>1非真OOS": "非真OOS",
        "1636 分半两半5/5": "两半五线全过",
        "1645 单票分半两半5/5": "单票1槽奇偶分半两半五线5/5",
        "62旧2.535已被1620下修": "定稿数字必须下修至1.9272",
        "1134 真OOS未核实": "伪样本外真OOS未核实",
    }
    for name, needle in probes.items():
        ok = needle in text
        checks += 1; fails += 0 if ok else 1
        print(f"  {name}: {'OK' if ok else 'MISSING'} needle={needle!r}")
    # funnel integrity
    ok = sum(len(x) for x in tiers.values()) == len(items)
    checks += 1; fails += 0 if ok else 1
    print(f"  funnel_sum==items: {'OK' if ok else 'FAIL'}")
    print(f"\nVERIFY checks={checks} fails={fails}")
    print("OVERLINE 本项新宣称过线=0;正式判定沿292门槛(分半两半五线全过),既有1636/1645/1646/1656/1660候选标注不增不减")
    return 0 if fails == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
