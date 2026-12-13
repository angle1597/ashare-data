#!/usr/bin/env python3
"""1985 补证失效传播范围：上游变更使哪些下游证据失效重检的依赖判定与诚实无影响边界
只设计，单位未核实，不报过线。无回测。
背景:
 1980 缺项定位按上游通用项→四槽(对照→等价证明→负检→不变量复检)→下游通用项依赖序,
      未标注层级通用10项保守整体前置,补证同序且上游变更使下游证据失效重检,任一缺项仍STOP
 1975 诚实差异5类与hash-only每类须附通用证据包10项+本类四槽缺一即STOP,
      语义重建16触发+溯源版本重建1触发
本项: 给出可判定规则——哪些下游失效(传递闭包)、何时可诚实宣称无影响(边界合取,缺一即失效)、
      重检范围最小化与保守扩大条件、篡改不得借无影响豁免。
"""
from collections import deque

# ---------- 证据节点模型 ----------
# 层级: 0=上游通用10项(未标注保守整体前置,彼此视为同层互依赖? 见下)
#       1..4=四槽 对照/等价证明/负检/不变量复检 (严格串行依赖前一槽)
#       5=下游通用项(依赖全部四槽)
# 诚实差异5类+hash-only 共6类,每类有自己的四槽;通用10项为所有类共享上游。
GENERIC_UP = [f"G{i}" for i in range(1, 11)]          # 通用证据包10项
SLOTS = ["对照", "等价证明", "负检", "不变量复检"]     # 四槽序
CLASSES = ["诚实差异类1", "诚实差异类2", "诚实差异类3", "诚实差异类4", "诚实差异类5", "hash-only"]
DOWNSTREAM = ["下游通用项"]  # 抽象下游(结论/汇总引用)

def build_graph():
    """边 A->B 表示 B 依赖 A;A 变更默认使 B 失效(除非无影响边界全满足)。
    保守口径:
    - 通用10项未标注层级: 任一项变更 -> 其余9项视为受影响待复核(整体前置),
      且全部类别四槽+下游失效。理由: 无层级标注无法证明独立,保守整体。
    - 四槽串行: 槽k变更 -> 槽k..4(本类) + 下游失效;不波及他类四槽(类间无边),
      也不回波上游通用项。
    - 下游通用项变更 -> 仅自身失效,不回波上游/四槽(下游是消费者)。
    - 类别专属证据(本类对照素材等)变更等价于该类槽1变更。
    """
    nodes = GENERIC_UP + [f"{c}:{s}" for c in CLASSES for s in SLOTS] + DOWNSTREAM
    edges = {n: set() for n in nodes}  # A -> {依赖A者}
    def add(a, b): edges[a].add(b)
    for g in GENERIC_UP:
        for g2 in GENERIC_UP:
            if g != g2: add(g, g2)              # 未标注层级:保守互依赖
        for c in CLASSES:
            add(g, f"{c}:{SLOTS[0]}")           # 通用->每类槽1(其余经串行传递)
    for c in CLASSES:
        for i in range(len(SLOTS) - 1):
            add(f"{c}:{SLOTS[i]}", f"{c}:{SLOTS[i+1]}")
        add(f"{c}:{SLOTS[-1]}", DOWNSTREAM[0])
    return nodes, edges

NODES, EDGES = build_graph()

def closure(changed):
    """传递闭包: changed 自身 + 全部可达下游。未知节点 -> STOP(不猜)。"""
    unknown = [c for c in changed if c not in EDGES]
    if unknown:
        return None, f"STOP:未知节点{unknown},无法判定依赖,保守全失效重检"
    seen, dq = set(changed), deque(changed)
    while dq:
        a = dq.popleft()
        for b in EDGES[a]:
            if b not in seen:
                seen.add(b); dq.append(b)
    return seen, "ok"

# ---------- 变更分类与诚实无影响边界 ----------
# 变更类型: semantic(语义:数值/口径/样本/规则/结论变化) /
#           representation(仅非语义表示:格式/排序/空白/编码/注释,语义字节等价可证) /
#           provenance(溯源版本:来源/版本/hash链变化,内容声称不变) /
#           unknown(未分类)
# 诚实无影响 = 合取边界,缺一即失效(不得部分豁免):
#  B1 类型仅 representation(语义/provenance/unknown 一律不可豁免;
#     provenance 触发溯源版本重建1触发,见1975,故不可无影响)
#  B2 等价证明槽对新表示重跑通过(规范化后语义hash相等,有记录)
#  B3 负检槽重跑通过(篡改探针仍被拒,证明表示变更未打开绕过面)
#  B4 不变量复检槽重跑通过(计数/守恒/口径不变量不变)
#  B5 变更范围封闭: diff 仅触及声明节点,无未声明文件/字段连带变更
#  B6 非篡改: 无 hash-only 伪装、无时间戳回填、无选择性删改迹象;
#     一旦疑似篡改,无影响通道关闭且扩大到全图重检+STOP待人工
# 注意: 即使无影响成立,被改节点自身仍须留新证据记录(豁免的是下游重检,不是留痕);
#       四槽中 B2-B4 本身即已重跑,故豁免范围=四槽之后下游+他类,不含已重跑槽。
BOUNDARY = ["B1仅非语义表示差异", "B2等价证明重跑通过", "B3负检重跑通过",
            "B4不变量复检重跑通过", "B5变更范围封闭无连带", "B6非篡改无伪装迹象"]

def judge(changed, change_type, boundary: dict, tamper_suspected=False):
    """返回 (verdict, invalidated_set_or_None, reason)
    verdict: INVALIDATE(按闭包失效) / NO_IMPACT(诚实无影响,仅自身留痕) /
             STOP_FULL(全图失效+STOP) / STOP(未知节点)
    """
    if tamper_suspected:
        return "STOP_FULL", set(NODES), "疑似篡改:B6失败且无影响通道关闭,全图失效重检+STOP待人工,不许借表示差异豁免"
    full, msg = closure(changed)
    if full is None:
        return "STOP", None, msg
    if change_type != "representation":
        why = {"semantic": "语义变更:触发语义重建(1975共16触发),下游证据前提已变",
               "provenance": "溯源版本变更:触发溯源版本重建(1975共1触发),来源链已变不可豁免",
               "unknown": "未分类变更:保守按语义处理"}.get(change_type, "未知类型保守处理")
        return "INVALIDATE", full, why + ";按传递闭包失效"
    missing = [b for b in BOUNDARY if not boundary.get(b, False)]
    if missing:
        return "INVALIDATE", full, f"表示差异但无影响边界缺{missing},缺一即失效,按传递闭包失效"
    # 无影响成立: 仅变更节点自身留新记录;已重跑的B2-B4槽视为已复检不算失效待办
    return "NO_IMPACT", set(changed), "诚实无影响:六边界全满足,下游/他类不失效;变更节点自身留痕,B2-B4已重跑"

def recheck_order(invalidated):
    """重检序=1980补证序: 上游通用 -> 四槽(对照->等价->负检->不变量) -> 下游;
    同层按节点名定序保证唯一。任一缺项仍STOP(此处只排序,不豁免)。"""
    def key(n):
        if n in GENERIC_UP: return (0, f"G{int(n[1:]):02d}")
        if n in DOWNSTREAM: return (5, n)
        c, s = n.rsplit(":", 1); return (1 + SLOTS.index(s), c)
    return sorted(invalidated, key=key)

# ---------- 合成演练 ----------
checks = []
def ck(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")

ALL_B = {b: True for b in BOUNDARY}
print("== 图规模 ==")
print(f"节点={len(NODES)} (通用10 + 6类x四槽24 + 下游1) 边={sum(len(v) for v in EDGES.values())}")
ck("图规模35节点", len(NODES) == 35)

print("\n== 案例1 诚实: 仅格式重排通用项G3,六边界全满足 ==")
v, inv, r = judge(["G3"], "representation", ALL_B)
print(v, sorted(inv), r)
ck("诚实表示差异无影响", v == "NO_IMPACT" and inv == {"G3"})

print("\n== 案例2 诚实但缺负检重跑: 不许豁免 ==")
b = dict(ALL_B); b["B3负检重跑通过"] = False
v, inv, r = judge(["G3"], "representation", b)
print(v, len(inv), r)
ck("缺B3即全闭包失效", v == "INVALIDATE" and len(inv) == 35)  # 通用项闭包=全图

print("\n== 案例3 语义变更某类对照槽: 本类四槽+下游失效,他类/上游不受 ==")
v, inv, r = judge(["诚实差异类2:对照"], "semantic", ALL_B)
print(v, recheck_order(inv), r)
ck("语义槽1闭包=本类4槽+下游", inv == {f"诚实差异类2:{s}" for s in SLOTS} | {"下游通用项"})
ck("他类不受波及", not any(n.startswith("诚实差异类1") for n in inv))
ck("上游通用不受回波", not any(n in GENERIC_UP for n in inv))

print("\n== 案例4 语义变更等价证明槽: 仅其后槽+下游,对照槽保留 ==")
v, inv, r = judge(["hash-only:等价证明"], "semantic", ALL_B)
print(v, recheck_order(inv), r)
ck("槽2闭包不含槽1", "hash-only:对照" not in inv and "hash-only:负检" in inv and "下游通用项" in inv)

print("\n== 案例5 通用项语义变更: 保守整体前置,全图失效 ==")
v, inv, r = judge(["G7"], "semantic", ALL_B)
print(v, len(inv), r)
ck("通用语义变更全图失效", len(inv) == 35)

print("\n== 案例6 溯源版本变更声称内容不变: 不可无影响 ==")
v, inv, r = judge(["诚实差异类1:对照"], "provenance", ALL_B)
print(v, len(inv), r)
ck("provenance不可豁免", v == "INVALIDATE" and len(inv) == 5)

print("\n== 案例7 未分类变更: 保守按语义 ==")
v, inv, r = judge(["诚实差异类3:负检"], "unknown", ALL_B)
print(v, recheck_order(inv), r)
ck("unknown保守失效", v == "INVALIDATE" and inv == {"诚实差异类3:负检", "诚实差异类3:不变量复检", "下游通用项"})

print("\n== 案例8 篡改伪装成格式差异: 通道关闭全图STOP ==")
v, inv, r = judge(["G1"], "representation", ALL_B, tamper_suspected=True)
print(v, len(inv), r)
ck("篡改全图STOP", v == "STOP_FULL" and len(inv) == 35)

print("\n== 案例9 篡改局部节点也不许局部化 ==")
v, inv, r = judge(["下游通用项"], "representation", ALL_B, tamper_suspected=True)
print(v, len(inv), r)
ck("篡改下游仍全图", v == "STOP_FULL" and len(inv) == 35)

print("\n== 案例10 下游自身语义变更: 仅自身,不回波 ==")
v, inv, r = judge(["下游通用项"], "semantic", ALL_B)
print(v, sorted(inv), r)
ck("下游变更仅自身", inv == {"下游通用项"})

print("\n== 案例11 多节点变更闭包并集 ==")
v, inv, r = judge(["诚实差异类1:不变量复检", "诚实差异类4:对照"], "semantic", ALL_B)
print(v, recheck_order(inv), r)
ck("多节点并集", inv == {"诚实差异类1:不变量复检", "下游通用项"} | {f"诚实差异类4:{s}" for s in SLOTS})

print("\n== 案例12 未知节点 STOP不猜 ==")
v, inv, r = judge(["不存在的证据"], "semantic", ALL_B)
print(v, inv, r)
ck("未知节点STOP", v == "STOP" and inv is None)

print("\n== 案例13 边界逐项缺失均失效(六边界缺一即失效) ==")
ok = True
for bname in BOUNDARY:
    bb = dict(ALL_B); bb[bname] = False
    # B1缺失等价于类型非representation的情形另测;此处以boundary字典缺项测判定合取
    vv, ii, _ = judge(["诚实差异类5:对照"], "representation", bb)
    if vv != "INVALIDATE": ok = False; print("  未失效:", bname)
ck("六边界逐项缺失均INVALIDATE", ok)

print("\n== 案例14 重检序=1980补证序 ==")
order = recheck_order(set(NODES))
print(order[:3], "...", order[-3:])
ck("重检序上游先下游末", order[0] in GENERIC_UP and order[-1] == "下游通用项")
ck("重检序四槽串行", order.index("诚实差异类1:对照") < order.index("诚实差异类1:等价证明")
   < order.index("诚实差异类1:负检") < order.index("诚实差异类1:不变量复检"))

print("\n== 案例15 诚实表示差异在四槽内: 豁免下游但自身留痕 ==")
v, inv, r = judge(["诚实差异类2:负检"], "representation", ALL_B)
print(v, sorted(inv), r)
ck("槽内诚实无影响仅自身", v == "NO_IMPACT" and inv == {"诚实差异类2:负检"})

print("\n== 案例16 连带变更未声明(B5缺): 失效 ==")
b = dict(ALL_B); b["B5变更范围封闭无连带"] = False
v, inv, r = judge(["诚实差异类2:负检"], "representation", b)
print(v, recheck_order(inv), r)
ck("B5缺失效至下游", v == "INVALIDATE" and "下游通用项" in inv)

n_pass = sum(1 for _, ok_, _ in checks if ok_)
print(f"\nchecks {n_pass}/{len(checks)}")
assert n_pass == len(checks), "有check失败"
print("结论: 上游变更按依赖图传递闭包失效(通用10项未标注层级保守全图,四槽串行仅波本类其后槽+下游,下游不回波);诚实无影响仅当六边界合取全满足(仅非语义表示+等价/负检/不变量三槽重跑通过+范围封闭+非篡改),缺一即失效,语义/溯源/未分类一律不可豁免,疑似篡改全图STOP;单位未核实,只设计不报过线。")
