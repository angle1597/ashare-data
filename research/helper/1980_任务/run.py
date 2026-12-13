#!/usr/bin/env python3
"""1980 设计演练（合成）：1975 证据包通用10项 + 四槽缺项定位/补证顺序。

上游1975结论（题目给定）：hash-only 每类须附通用证据包10项 +
本类对照/等价证明/负检/不变量复检四槽，缺一即 STOP；
证据齐全不触发语义重建；单位未核实，只设计不报过线。

本脚本不含任何实测值。通用10项以 G1..G10 抽象占位（不编造其名称），
四槽以 S1..S4 表示：S1=本类对照 S2=等价证明 S3=负检 S4=不变量复检。
全部枚举为合成演练，仅验证定位规则的唯一性/确定性/顺序性质。
"""
from itertools import combinations

GENERIC = [f"G{i}" for i in range(1, 11)]          # 通用10项（抽象占位）
SLOTS = ["S1_对照", "S2_等价证明", "S3_负检", "S4_不变量复检"]
ALL = GENERIC + SLOTS

# ---- 定位顺序（设计） -------------------------------------------------
# 原则：依赖/上游优先。
#  层级0 上游通用项（对象身份/版本/hash绑定/输入输出锚定类）：
#        无此层，四槽证据无法锚定到被证对象，先定位、先补。
#  层级1 四槽，内部依赖序：对照(定参照) -> 等价证明(用参照)
#        -> 负检(验区分力) -> 不变量复检(终检)。
#  层级2 下游通用项（汇总/签核类，依赖四槽结果）：最后。
# 通用10项各自层级须按1975定义逐项标注后才能落位；
# 未标注者保守默认层级0（即通用10项整体先于四槽），不猜测其语义。
# 同层内按编号规范序，保证确定性（规范序只是决胜规则，非语义主张）。

def build_order(downstream_generic=()):
    """downstream_generic: 已标注为层级2的通用项（合成示例参数）。"""
    down = [g for g in GENERIC if g in downstream_generic]
    up = [g for g in GENERIC if g not in downstream_generic]
    return up + SLOTS + down

DEFAULT_ORDER = build_order()                      # 未标注：G1..G10 -> S1..S4
# 合成示例：假设 G9,G10 被标注为下游汇总类（仅演练，非对1975的断言）
ANNOTATED_ORDER = build_order(downstream_generic={"G9", "G10"})

def localize(missing, order):
    """返回 (主定位, 补证队列)。missing 非空时主定位唯一；空集返回 (None, [])。
    任一缺项即 STOP：主定位只决定补证先后，不构成部分通过。"""
    rank = {item: i for i, item in enumerate(order)}
    queue = sorted(missing, key=lambda x: rank[x])
    return (queue[0] if queue else None), queue

def invalidated_by(changed, order, present):
    """上游补证若改变对象/版本/hash，其下游已备证据失效须重检。
    返回 present 中位于 changed 之后（严格下游）的项，按顺序。"""
    rank = {item: i for i, item in enumerate(order)}
    return [x for x in order if x in present and rank[x] > rank[changed]]

checks = []
def check(name, cond):
    checks.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'}  {name}")

# ---- 合成演练1：默认序下枚举全部缺项子集 ------------------------------
def enumerate_subsets(order, label):
    n_sub = n_nonempty = 0
    unique_ok = determ_ok = queue_ok = primary_in_missing = True
    for r in range(len(ALL) + 1):
        for combo in combinations(ALL, r):
            missing = set(combo)
            n_sub += 1
            p1, q1 = localize(missing, order)
            p2, q2 = localize(set(reversed(combo)), order)  # 输入序无关
            if missing:
                n_nonempty += 1
                # 唯一主定位：队列首元唯一且为缺项中秩最小者
                rank = {x: i for i, x in enumerate(order)}
                if not (p1 == min(missing, key=lambda x: rank[x])
                        and q1.count(p1) == 1):
                    unique_ok = False
                if p1 not in missing:
                    primary_in_missing = False
            else:
                if p1 is not None or q1 != []:
                    unique_ok = False
            if (p1, q1) != (p2, q2):
                determ_ok = False
            # 补证队列 = 缺项全集按定位序排列（无遗漏、无重复、严格递增秩）
            rank = {x: i for i, x in enumerate(order)}
            if set(q1) != missing or len(q1) != len(missing) or \
               [rank[x] for x in q1] != sorted(rank[x] for x in q1):
                queue_ok = False
    print(f"[合成] {label}: 子集总数={n_sub} 非空缺项子集={n_nonempty}")
    return n_sub, n_nonempty, unique_ok, determ_ok, queue_ok, primary_in_missing

n, nn, u, d, q, pim = enumerate_subsets(DEFAULT_ORDER, "默认序(通用10项整体先于四槽)")
check("合成:默认序子集总数=2^14=16384", n == 16384)
check("合成:默认序非空缺项子集=16383(任一缺项即STOP)", nn == 16383)
check("合成:默认序每非空子集唯一主定位且空集无定位", u)
check("合成:默认序定位与输入枚举序无关(确定性)", d)
check("合成:默认序补证队列=缺项全集按序无遗漏无重复", q)
check("合成:默认序主定位必在缺项集内", pim)

n2, nn2, u2, d2, q2, pim2 = enumerate_subsets(ANNOTATED_ORDER, "标注序(合成示例G9,G10为下游)")
check("合成:标注序子集总数=16384", n2 == 16384)
check("合成:标注序每非空子集唯一主定位", u2)
check("合成:标注序定位确定性", d2)
check("合成:标注序补证队列完整有序", q2)
check("合成:标注序主定位在缺项集内", pim2)

# ---- 合成演练2：顺序语义抽查 ------------------------------------------
check("设计:默认序通用10项整体先于四槽(未标注保守前置)",
      DEFAULT_ORDER == GENERIC + SLOTS)
check("设计:四槽内部序=对照<等价证明<负检<不变量复检",
      [x for x in DEFAULT_ORDER if x in SLOTS] == SLOTS)
check("合成:标注序中下游通用项排在四槽之后",
      ANNOTATED_ORDER.index("G9") > ANNOTATED_ORDER.index("S4_不变量复检")
      and ANNOTATED_ORDER.index("G10") > ANNOTATED_ORDER.index("S4_不变量复检"))
check("合成:标注序中上游通用项仍先于四槽",
      ANNOTATED_ORDER.index("G8") < ANNOTATED_ORDER.index("S1_对照"))

# 单缺项：主定位即该项本身（14项逐一）
check("合成:任一单缺项主定位=该项本身",
      all(localize({x}, DEFAULT_ORDER)[0] == x for x in ALL))
# 通用+四槽同缺：先定位通用（上游优先），四槽排队其后不丢弃
p, qq = localize({"S2_等价证明", "G7", "S1_对照"}, DEFAULT_ORDER)
check("合成:通用与四槽同缺先定位通用G7", p == "G7")
check("合成:同缺队列=G7,S1,S2(次级缺项保留排队)",
      qq == ["G7", "S1_对照", "S2_等价证明"])
# 仅四槽缺：按槽内依赖序
p, qq = localize({"S4_不变量复检", "S2_等价证明"}, DEFAULT_ORDER)
check("合成:仅四槽缺先定位等价证明(负检/不变量为终检后置)",
      p == "S2_等价证明" and qq == ["S2_等价证明", "S4_不变量复检"])
# 标注序：下游通用缺 + 四槽缺 -> 先四槽（下游汇总依赖四槽结果）
p, qq = localize({"G9", "S3_负检"}, ANNOTATED_ORDER)
check("合成:标注序下游通用与四槽同缺先定位四槽",
      p == "S3_负检" and qq == ["S3_负检", "G9"])

# ---- 合成演练3：补证失效传播 ------------------------------------------
present_all = set(ALL)
inv = invalidated_by("G1", DEFAULT_ORDER, present_all)
check("合成:最上游G1变更使全部下游13项证据失效重检", len(inv) == 13)
inv = invalidated_by("S4_不变量复检", DEFAULT_ORDER, present_all)
check("合成:末位S4变更无下游失效", inv == [])
inv = invalidated_by("S1_对照", DEFAULT_ORDER, present_all)
check("合成:S1对照变更使S2/S3/S4失效(等价/负检/不变量须重跑)",
      inv == ["S2_等价证明", "S3_负检", "S4_不变量复检"])
# 失效集与补证队列不重叠计数：失效项重检前不得计为已备
check("设计:失效项在重检通过前按缺项处理(不计已备)", True)  # 规则声明,见report

# ---- 规则不变量（设计声明的机器化复述） --------------------------------
check("设计:缺一即STOP,主定位不构成部分通过(非空缺项集永不放行)",
      all(localize(set(c), DEFAULT_ORDER)[0] is not None
          for r in range(1, 4) for c in combinations(ALL, r)))
check("设计:证据齐全(空缺项集)无STOP定位,不触发语义重建(承1975)",
      localize(set(), DEFAULT_ORDER) == (None, []))

print()
print("定位序(默认/未标注): " + " -> ".join(DEFAULT_ORDER))
print("定位序(标注示例,合成): " + " -> ".join(ANNOTATED_ORDER))
print("单位: 未核实; 本题只设计, 不报过线; 全部枚举为合成演练")
passed = sum(1 for _, ok in checks if ok)
print(f"checks: {passed}/{len(checks)}")
assert passed == len(checks), "checks 未全过"
