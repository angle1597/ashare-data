#!/usr/bin/env python3
"""1786 证伪清单: 哪些方向扣0.5%后终值<1.2倍 (一页汇总, 解析版).

数据源: 本地 ../HELPER_TODO_new.md 已✅结论句 (不推送/不改TODO/无新回测).
口径承1772/1785:
  1772: 结论句=行内✅日期之后文本; 终值数字只认结论句明示, 多值不取首值冒充单档,
        成本未明示不并入主排名, 无法解析标未核实.
  1785: 已✅解析法(编号+P/K)与证伪措辞定义(证伪/全灭/关闭/淘汰/放弃/不进纸,
        汇总/清单类元项除外); 措辞可能是子臂证伪, 不等于终值<1.2的数值证据.
本项分层:
  A 主清单: 结论句同时明示0.5%且含「终值/终值中位X」且最小值<1.2
     (多值臂全列原文; 若多值全<1.2则档位对应未核实也不影响<1.2判定).
     A1 方向本身: 该数值即方向/组合本身的全期或主格结果.
     A2 不可比: 分段/单年台账/随机对照/子臂/额外滑点, 数值<1.2不证伪主方向.
     A1/A2为人工按标题+结论句语义划分(见下ID集), 脚本校验二者恰好划分A.
  B 补充未核实: 结论句有终值<1.2但未明示0.5%(个别标题明示, 仍按1772口径不并入A).
  C 证伪措辞(1785口径)但无A数值证据: 不能凭措辞断言扣0.5%终值<1.2, 标未核实.
292门槛不变: 本项只列证伪侧, 不新宣称任何过线.
Rerun: cd 1786_task && python3 run.py > output.txt 2>&1
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "HELPER_TODO_new.md"
if len(sys.argv) > 1:
    SRC = Path(sys.argv[1])

# A1 方向本身 (13项/9方向族): 尾盘跟随14+53, 机构净买15, 情绪择时48,
# ML打分55, 获利盘80, 换股来源107, R1 542/1325/1397, R2 1326/1398, 含R2三袖859
A1 = ["14", "15", "48", "53", "55", "80", "107", "542", "859",
      "1325", "1326", "1397", "1398"]
# A2 不可比 (8项): 319持3日子臂, 347熊市段, 518/1319/1340单年台账或冻结,
# 538 2018-20段, 1395额外滑点, 1541随机对照
A2 = ["319", "347", "518", "538", "1319", "1340", "1395", "1541"]

FALSIFIED = re.compile(r"证伪|全灭|已关闭|方向关闭|关闭该|淘汰|放弃|不进纸")
META = re.compile(r"汇总|清单|总结|总览|索引|00_index|DEAD_ENDS|graveyard|SUMMARY")
VAL = re.compile(r"终值(?:中位)?\s*=?\s*(\d+\.\d+)")


def parse(text):
    items = []
    for ln in text.splitlines():
        m = re.match(r"^(\d+)\.\s", ln) or re.match(r"^([PK]\d+)\s", ln)
        if not m or "✅" not in ln:
            continue
        head, _, tail = ln.partition("✅")
        concl = re.sub(r"^\s*\d{4}-\d\d-\d\d \d\d:\d\d\s*", "", tail).strip()
        title = re.split(r"交付\s*research/helper|交付research/helper", head)[0]
        title = (re.sub(r"^\S+\s+", "", title.strip(), count=1)
                 if m.group(1)[0] in "PK"
                 else re.sub(r"^\d+\.\s*", "", title.strip()))
        items.append({"id": m.group(1), "title": title, "concl": concl,
                      "vals": [float(x) for x in VAL.findall(concl)]})
    return items


def main():
    text = SRC.read_text(encoding="utf-8")
    items = parse(text)
    print(f"SOURCE {SRC} lines={len(text.splitlines())} checked_items={len(items)}")
    print("(1772时1765条/1785时1777条, 此后新增✅使条数漂移, 本项以当前文件为准)")

    A = [it for it in items if "0.5%" in it["concl"] and it["vals"]
         and min(it["vals"]) < 1.2]
    B = [it for it in items if "0.5%" not in it["concl"] and it["vals"]
         and min(it["vals"]) < 1.2]
    fals = [it for it in items if FALSIFIED.search(it["concl"])
            and not META.search(it["title"])]
    a_ids = [it["id"] for it in A]
    c_only = [it for it in fals if it["id"] not in a_ids]

    print("\nFUNNEL 解析漏斗:")
    print(f"  已✅条目: {len(items)}")
    print(f"  结论句含终值数字: {sum(1 for it in items if it['vals'])}")
    print(f"  A 主清单(结论明示0.5%且终值最小值<1.2): {len(A)}"
          f"  [A1方向本身{len(A1)} + A2不可比{len(A2)}]")
    print(f"  B 补充(终值<1.2但结论未明示0.5%, 成本未核实): {len(B)}")
    print(f"  C 证伪措辞(1785口径): {len(fals)}, 其中无A数值证据: {len(c_only)}")
    print(f"  其余已✅无可解析终值<1.2证据: {len(items) - len(A) - len(B)} (未核实, 不猜)")

    by_id = {it["id"]: it for it in items}
    for label, ids in [("A1 方向本身扣0.5%终值<1.2", A1),
                       ("A2 不可比(分段/台账/对照/子臂/额外滑点)", A2)]:
        print(f"\n== {label} (n={len(ids)}) ==")
        for i in ids:
            it = by_id[i]
            print(f"#{i} vals={it['vals']} {it['title']}")
            print(f"     {it['concl'][:200]}")

    print(f"\n== B 补充未核实: 终值<1.2但结论未明示0.5% (n={len(B)}) ==")
    for it in B:
        print(f"#{it['id']} vals={it['vals']} {it['title']} || {it['concl'][:150]}")

    print(f"\n== C 证伪措辞无A数值证据 (n={len(c_only)}, 只列编号) ==")
    print("  " + ",".join(it["id"] for it in c_only))
    print(f"  证伪措辞与A重叠: {sorted(set(a_ids) & {it['id'] for it in fals}, key=int)}")

    # 边界: A口径下终值最小值在[1.2,1.3)者, 防阈值误读
    near = [it for it in items if "0.5%" in it["concl"] and it["vals"]
            and 1.2 <= min(it["vals"]) < 1.3]
    print(f"\n== 边界[1.2,1.3)不入清单 (n={len(near)}) ==")
    for it in near:
        print(f"#{it['id']} vals={it['vals']} {it['concl'][:150]}")

    checks = fails = 0
    def chk(name, ok):
        nonlocal checks, fails
        checks += 1; fails += 0 if ok else 1
        print(f"  {name}: {'OK' if ok else 'FAIL'}")
    print("\nVERIFY:")
    chk("A1∪A2恰划分A且无重叠",
        sorted(A1 + A2, key=int) == sorted(a_ids, key=int)
        and len(set(A1) & set(A2)) == 0)
    chk("A每项结论含0.5%且最小终值<1.2",
        all("0.5%" in by_id[i]["concl"] and min(by_id[i]["vals"]) < 1.2
            for i in A1 + A2))
    chk("B每项结论无0.5%且最小终值<1.2",
        all("0.5%" not in it["concl"] and min(it["vals"]) < 1.2 for it in B))
    chk("A/B不重叠", not (set(a_ids) & {it["id"] for it in B}))
    chk("C=证伪措辞-A", len(c_only) == len(fals) - len(
        set(a_ids) & {it["id"] for it in fals}))
    print(f"VERIFY checks={checks} fails={fails}")
    print("OVERLINE 本项新宣称过线=0; 只列证伪侧, 292分半门槛不变")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
