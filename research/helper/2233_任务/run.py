#!/usr/bin/env python3
"""2233 C1-C6 + STOP解除串联总判据 (只判据不下单)

门一 09:00宣告解除 (2223): (C1&C2&C3&C4&C6) 或 (C5&C6)
  C1逐行分类 C2 main_counted C3对账PASS C4的28项执行层
  C5人工裁决落记(未明示豁免C6时不豁免) C6加层校验验收
门二 STOP解除 (2225): 七证据位全齐
  五列清零(时刻/宣告/终态/分母/与干跑一致)+DIRECT22全拒重演+POTENTIAL4处置
串联总判据: 两门都齐 -> 仅可重判(REJUDGE_ONLY), 不自动GO、不自动入S9;
            任一门未齐 -> NO_GO_REFUSE_DENOM + STOP维持。
纯本地构造枚举, 不联网、不取行情、不下单。trials=0, 正式过线0。
"""
from itertools import product

# 门一
def gate1(c):
    c1, c2, c3, c4, c5, c6 = c
    return bool((c1 and c2 and c3 and c4 and c6) or (c5 and c6))

# 门二: 七位全齐
def gate2(s):
    return all(s)

def total(c, s):
    if gate1(c) and gate2(s):
        return "REJUDGE_ONLY"          # 只重判, 不自动GO, 不自动入S9
    return "NO_GO+STOP"                # NO_GO_REFUSE_DENOM + STOP维持

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"check {name}: {'PASS' if cond else 'FAIL'}")

# 全枚举: 门一 2^6=64 x 门二 2^7=128 = 8192
g1_pass = [c for c in product([0, 1], repeat=6) if gate1(c)]
g2_pass = [s for s in product([0, 1], repeat=7) if gate2(s)]
counts = {"REJUDGE_ONLY": 0, "NO_GO+STOP": 0}
for c in product([0, 1], repeat=6):
    for s in product([0, 1], repeat=7):
        counts[total(c, s)] += 1
print(f"枚举总数={64*128} 门一齐备组合={len(g1_pass)}/64 门二齐备组合={len(g2_pass)}/128")
print(f"门一齐备组合(C1..C6)={[''.join(map(str,c)) for c in g1_pass]}")
print(f"串联结果计数={counts}")

# 当前态: C1-C6全缺失(2223/2228) + STOP七位全缺失(2225)
cur_c, cur_s = (0,)*6, (0,)*7
print(f"当前态 C={cur_c} STOP={cur_s} -> {total(cur_c, cur_s)}")

# 假设齐备态
full_c, full_s = (1,)*6, (1,)*7
print(f"假设全齐 C={full_c} STOP={full_s} -> {total(full_c, full_s)} (只重判,不自动GO,不自动入S9)")

# 单门齐备、另一门未齐
print(f"仅门一齐(C全1,STOP全0) -> {total(full_c, cur_s)}")
print(f"仅门二齐(C全0,STOP全1) -> {total(cur_c, full_s)}")

# C5人工裁决路径: C5+C6齐、STOP齐 -> 重判; C5齐但C6缺 -> 不解除
print(f"C5路径(C5=C6=1其余0,STOP全1) -> {total((0,0,0,0,1,1), full_s)}")
print(f"C5无C6(C5=1,C6=0,STOP全1) -> {total((0,0,0,0,1,0), full_s)}")
print(f"旧条件齐无C6(C1-C4=1,C6=0,STOP全1) -> {total((1,1,1,1,0,0), full_s)}")

# 缺一敏感性: 全齐态逐位抽掉一位 (C6位/C1-C4/C5/STOP七位)
drop = []
for i in range(6):
    c = list(full_c); c[i] = 0
    drop.append((f"C{i+1}", total(tuple(c), full_s)))
for i in range(7):
    s = list(full_s); s[i] = 0
    drop.append((f"STOP位{i+1}", total(full_c, tuple(s))))
print(f"全齐缺一重演={drop}")

chk("枚举总数8192", 64*128 == 8192 and sum(counts.values()) == 8192)
chk("门一齐备组合数=17(C5&C6路径16组C1-C4任意+主路径无C5的111101一组)", len(g1_pass) == 17)
chk("门二齐备组合数=1(七位全齐唯一)", len(g2_pass) == 1)
chk("串联REJUDGE_ONLY=17组,余8175组NO_GO+STOP",
    counts["REJUDGE_ONLY"] == 17 and counts["NO_GO+STOP"] == 8175)
chk("当前态全缺失->NO_GO+STOP", total(cur_c, cur_s) == "NO_GO+STOP")
chk("假设全齐->REJUDGE_ONLY(不自动GO不自动入S9)", total(full_c, full_s) == "REJUDGE_ONLY")
chk("任一单门齐备另一门未齐->NO_GO+STOP",
    total(full_c, cur_s) == "NO_GO+STOP" and total(cur_c, full_s) == "NO_GO+STOP")
chk("C5+C6+STOP齐->REJUDGE_ONLY", total((0,0,0,0,1,1), full_s) == "REJUDGE_ONLY")
chk("C5无C6不豁免->NO_GO+STOP", total((0,0,0,0,1,0), full_s) == "NO_GO+STOP")
chk("旧条件齐无C6->NO_GO+STOP", total((1,1,1,1,0,0), full_s) == "NO_GO+STOP")
# 缺一(自全齐态): 仅C6与STOP七位是全路径必需位; C1-C4缺一仍有C5路径, C5缺一仍有主路径
chk("缺一:C6或STOP七位任一缺->NO_GO+STOP(全路径必需位)",
    all(v == "NO_GO+STOP" for k, v in drop if k == "C6" or k.startswith("STOP")))
chk("缺一:C1-C5任一缺(另一路径仍齐)->仍REJUDGE_ONLY",
    all(dict(drop)[f"C{i}"] == "REJUDGE_ONLY" for i in range(1, 6)))
chk("无任何组合自动落GO或自动入S9(结果域仅两值)",
    set(counts) == {"REJUDGE_ONLY", "NO_GO+STOP"})

passed = sum(1 for _, ok in checks if ok)
print(f"checks {passed}/{len(checks)} PASS")
print("正式过线0; 只判据不下单; trials=0")
assert passed == len(checks), "checks未全过"
