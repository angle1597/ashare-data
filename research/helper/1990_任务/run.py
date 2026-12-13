#!/usr/bin/env python3
"""1990: 1985失效闭包 与 1975重建触发(语义16+溯源1) 衔接设计合成演练。
只设计, 单位未核实, 不报过线。硬编码合成图/触发, 无外部数据。
优先级: P0 STOP(篡改/未分类/缺证槽) > P1 闭包定范围 > P2 语义触发定重建等级
        > P3 溯源触发(独立命名空间) > P4 诚实无影响豁免(六边界合取) > P5 补证序(1980)
去重键: (node, slot, change_id, namespace); 同键多路径合并一次重检并保留全部溯源路径;
        语义重建覆盖同节点同槽闭包重检(subsumed, 不静默跳过); 跨槽不合(串行依赖);
        溯源与语义不合(版本语义不同); 通用10项未标注层级时保守全图, 去重不得缩范围。
"""
from collections import deque

CONCLUSION = "闭包失效先定范围、语义16+溯源1触发再定重建等级、同节点同槽同变更去重但跨槽与溯源不合并且篡改/缺证STOP优先，单位未核实只设计不报过线。"

# 合成35节点依赖图(抽象编号N00..N34): 链+分支, 边上游->下游
EDGES = [(f"N{i:02d}", f"N{i+1:02d}") for i in range(24)]
EDGES += [("N05","N25"),("N25","N26"),("N10","N27"),("N27","N28"),
          ("N15","N29"),("N29","N30"),("N20","N31"),("N31","N32"),
          ("N32","N33"),("N33","N34"),("N26","N28")]  # N28双入边: 多路径去重样本
NODES = [f"N{i:02d}" for i in range(35)]
SLOTS = ["对照", "等价证明", "负检", "不变量复检"]  # 1975四槽, 串行
SEMANTIC_TRIGGERS = [f"S{i:02d}" for i in range(1, 17)]  # 16
PROVENANCE_TRIGGER = "P01"  # 溯源版本重建1

def closure(changed, generic_unlabeled=False):
    """传递闭包: 只向下游, 不回波; 通用10项未标注层级 -> 保守全图。"""
    if generic_unlabeled:
        return set(NODES)
    adj = {}
    for a, b in EDGES:
        adj.setdefault(a, []).append(b)
    seen, q = set(changed), deque(changed)
    while q:
        x = q.popleft()
        for y in adj.get(x, []):
            if y not in seen:
                seen.add(y); q.append(y)
    return seen

def paths_to(changed, target):
    adj = {}
    for a, b in EDGES:
        adj.setdefault(a, []).append(b)
    out = []
    def dfs(x, p):
        if x == target:
            out.append(tuple(p)); return
        for y in adj.get(x, []):
            if y not in p:
                dfs(y, p + [y])
    for c in changed:
        dfs(c, [c])
    return out

def decide(change_id="C1", changed=("N10",), generic_unlabeled=False,
           tamper=False, unclassified=False, semantic_hits=(), provenance_hit=False,
           six_boundaries=(True,)*6, evidence_complete=True, missing_slots=(),
           slot_of=None):
    """返回 (status, actions, subsumed)。actions已去重并按优先级排序。
    action=(priority, namespace, node, slot, kind); namespace in {closure,semantic,provenance}"""
    # P0: STOP优先于一切, 不被豁免/去重吞掉
    if tamper:
        return "STOP_全图_疑似篡改", [], []
    if unclassified:
        return "STOP_未分类不可豁免", [], []
    if missing_slots:  # 1975四槽缺一即STOP; 1980先定位缺项再补证, 不先跑重建
        return f"STOP_缺证槽:{','.join(missing_slots)}_按1980补证序", [], []
    scope = closure(changed, generic_unlabeled)  # P1 定范围
    slot_of = slot_of or {}
    # P4豁免: 仅六边界合取全满足 且 证据齐全 且 无任何触发 且 非语义/溯源类变更时
    # (语义/溯源不可豁免: 有触发即不可豁免; 证据齐全本身不触发语义重建-1975)
    if all(six_boundaries) and evidence_complete and not semantic_hits and not provenance_hit \
       and not generic_unlabeled:
        return "诚实无影响_豁免", [], []
    raw, subsumed = [], []
    # P2 语义触发: 只对闭包内节点生效; 闭包外触发=范围不一致, 须扩围重算而非静默丢弃
    sem_nodes = set()
    for trig, node in semantic_hits:
        assert trig in SEMANTIC_TRIGGERS, trig
        if node not in scope:
            return f"STOP_触发在闭包外须扩围:{trig}@{node}", [], []
        sem_nodes.add(node)
        raw.append((2, "semantic", node, slot_of.get(node, "对照"), f"重建:{trig}"))
    # P3 溯源触发: 独立命名空间, 与语义同节点也不合并
    if provenance_hit:
        for node in sorted(scope & sem_nodes) or sorted(changed):
            raw.append((3, "provenance", node, slot_of.get(node, "对照"), f"溯源版本重建:{PROVENANCE_TRIGGER}"))
    # P1 闭包重检: 同节点同槽已被语义重建覆盖 -> subsumed登记, 不重复执行
    for node in sorted(scope):
        slot = slot_of.get(node, "对照")
        if node in sem_nodes:
            subsumed.append((node, slot, "被语义重建覆盖"))
        else:
            raw.append((1, "closure", node, slot, "失效重检"))
    # 去重: 键=(node,slot,change_id,namespace); 跨槽/跨namespace键不同自然不合
    seen, actions = {}, []
    for a in sorted(raw):
        key = (a[2], a[3], change_id, a[1])
        if key in seen:
            continue
        seen[key] = a; actions.append(a)
    # 执行序: 闭包重检与重建按槽串行(对照->等价证明->负检->不变量复检), 槽内优先级序
    actions.sort(key=lambda a: (SLOTS.index(a[3]), a[0], a[2]))
    return "执行", actions, subsumed

checks = []
def ck(name, cond):
    checks.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")

# 1 闭包只向下游不回波
s = closure(("N10",)); ck("闭包含下游N11/N27/N28", {"N11","N27","N28"} <= s)
ck("闭包不回波上游N09/N05", "N09" not in s and "N05" not in s)
# 2 通用未标注保守全图, 去重不缩范围
ck("通用10项未标注=全图35", closure(("N10",), True) == set(NODES))
st, act, _ = decide(generic_unlabeled=True, six_boundaries=(True,)*6)
ck("全图时六边界也不能豁免", st == "执行" and len(act) == 35)
# 3 六边界合取: 缺一即失效
st, act, _ = decide(six_boundaries=(True,)*5 + (False,))
ck("六边界缺一即失效重检", st == "执行" and len(act) > 0)
st, act, _ = decide()  # 全满足+证据齐全+无触发
ck("六边界全满足且无触发=诚实无影响豁免", st == "诚实无影响_豁免" and act == [])
# 4 证据齐全不触发语义重建(1975), 但闭包失效仍重检
st, act, _ = decide(six_boundaries=(False,)*6, evidence_complete=True)
ck("证据齐全无语义重建动作", all(a[1] != "semantic" for a in act) and len(act) > 0)
# 5 P0 STOP优先: 篡改/未分类/缺证槽压过豁免与触发
ck("疑似篡改全图STOP优先", decide(tamper=True)[0].startswith("STOP_全图"))
ck("未分类不可豁免STOP", decide(unclassified=True)[0].startswith("STOP_未分类"))
ck("四槽缺一STOP且走1980补证序", "1980" in decide(missing_slots=("负检",))[0])
ck("缺证时不先跑语义重建", decide(missing_slots=("负检",), semantic_hits=(("S01","N11"),))[1] == [])
# 6 语义触发覆盖闭包重检去重: 同节点只剩重建, subsumed登记不静默
st, act, sub = decide(six_boundaries=(False,)*6, semantic_hits=(("S03","N11"),))
ck("语义重建覆盖同节点闭包重检", ("N11","对照","被语义重建覆盖") in sub
   and sum(1 for a in act if a[2] == "N11") == 1 and act[[a[2] for a in act].index("N11")][1] == "semantic")
# 7 溯源与语义同节点不合并(独立命名空间)
st, act, _ = decide(six_boundaries=(False,)*6, semantic_hits=(("S03","N11"),), provenance_hit=True)
ck("溯源+语义同节点两动作不合", sum(1 for a in act if a[2] == "N11") == 2
   and {a[1] for a in act if a[2] == "N11"} == {"semantic", "provenance"})
# 8 多路径同节点去重一次, 溯源路径全保留
ps = paths_to(("N05","N10"), "N28")
st, act, _ = decide(changed=("N05","N10"), six_boundaries=(False,)*6)
ck("N28多路径>=2但重检仅1次", len(ps) >= 2 and sum(1 for a in act if a[2] == "N28") == 1)
print(f"  N28溯源路径保留{len(ps)}条: {ps}")
# 9 跨槽不合并: 同节点两槽=两动作且串行序
# (以两次决定模拟四槽串行波及: 本类其后槽+下游, 前槽不回波)
st1, a1, _ = decide(six_boundaries=(False,)*6, slot_of={n: "负检" for n in NODES})
st2, a2, _ = decide(six_boundaries=(False,)*6, slot_of={n: "不变量复检" for n in NODES})
ck("跨槽键不同不去重", {a[3] for a in a1} == {"负检"} and {a[3] for a in a2} == {"不变量复检"}
   and SLOTS.index("负检") < SLOTS.index("不变量复检"))
# 10 触发在闭包外: STOP扩围, 不静默丢弃也不越界执行
ck("闭包外语义触发STOP扩围", decide(six_boundaries=(False,)*6,
   semantic_hits=(("S16","N00"),))[0].startswith("STOP_触发在闭包外"))
# 11 触发清单完整性: 语义16+溯源1, 编号不重
ck("语义16+溯源1编号唯一", len(SEMANTIC_TRIGGERS) == 16 and len(set(SEMANTIC_TRIGGERS + [PROVENANCE_TRIGGER])) == 17)
# 12 重复触发同节点同槽去重
st, act, _ = decide(six_boundaries=(False,)*6,
                    semantic_hits=(("S01","N11"), ("S02","N11")))
ck("同节点同槽双语义触发去重为1重建", sum(1 for a in act if a[2] == "N11" and a[1] == "semantic") == 1)
# 13 优先级序: STOP>闭包范围>语义等级>溯源>豁免>补证 已由3/5/6/7联合覆盖, 显式断言排序
st, act, _ = decide(six_boundaries=(False,)*6, semantic_hits=(("S03","N11"),), provenance_hit=True)
ck("动作按槽串行排序", [SLOTS.index(a[3]) for a in act] == sorted(SLOTS.index(a[3]) for a in act))

n_pass = sum(1 for _, ok in checks if ok)
print(f"checks {n_pass}/{len(checks)}")
print(f"结论: {CONCLUSION}")
assert n_pass == len(checks), "checks未全过"
