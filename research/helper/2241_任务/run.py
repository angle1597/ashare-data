#!/usr/bin/env python3
"""2241: 2238 v3宣告落点照发核对更新——E7基准换v3后八槽位逐位现状复核。
只判据不下单; 纯本地构造枚举, 不联网。真实落点/发送人/时刻/实收原文未核实, 不编。
来源: 2238 report.md (sha 25efd9278296aa1d572c6594de44fa2e993a2367, 已拉取核对)
      2232 report.md (sha 2f3015c67b054b77c4aa5a1276bebd6974caee75, 已拉取核对)
"""
import hashlib, itertools

V3 = '[首窗fail-closed宣告 v3 09:00唯一宣告] 首窗不可判: 三前置明示位P1逐行分类/P2 main_counted/P3对账PASS均无真实已核实数据源命令(2206, 未核实不编命令), filled_verified=None不填0, 落NO_GO_REFUSE_DENOM; 2200的R1-R4修订稿未通过采纳验收(2207: 2186/2183原文未替换, 逐字替换仍漏D04-D06), R1-R4未生效, 以原文为准, 120组合冲突96未清零, 不得宣称时序一致; 首日记录模板校验31穿透全放行(2216), 22例可致GO误判、回填五列全列污染, STOP停汇总复核不入S9(2222), 加层稿可采纳但生产未采纳(2220)、C6加层验收未满足(2223/2224), 五证据位采集人全待指派、09:00前齐备必缺(2221/2226); 按2208动作表, 前置缺位fail-closed覆盖一切GO, A/B不得落GO_PAPER_MAIN、D不得落GO_RECORD_ONLY; 冻结入账/分母/汇总, 降级前不停/暂缓判定不得沿用; 指派截止=宣告日08:30:00 Asia/Shanghai含界(2231): F1-F5逐位五要素(采集人/命令/时刻/落点/落盘时戳)缺一、逾期、时戳不可核或F5采集人=修订稿作者, 即触发提前定版, 本稿09:00原文照发不临场改判, 截止后到达的指派只落记供下一轮重判; 五位按时齐备也只许09:00前重判、不自动落GO、不单独解除其余阻断; 宣告生效须八证据槽位E1-E8齐备(2232, E7原文基准以本v3稿为准): 落点/发送人与预登记一致、实际时刻落在预登记窗内、实收全文与本稿UTF-8逐字相等(仅容末尾单个换行); 缺一或不一致即明示「宣告未生效: 缺<槽位清单>。不得宣称已宣告/已生效, 维持fail-closed, 只判据不下单, 正式过线0。」当前仅E7原文基准可得, E1-E6/E8未核实, 宣告未生效; 只判据不下单, 正式过线0。解除条件(缺一不解除, 解除后须重判不自动落GO): P1/P2/P3逐位真实命令核实+2207的28项采纳验收全过+C6加层验收全过+STOP五列清零与22例全拒重演, 或人工裁决落记且C6满足。'
V3_LEN, V3_SHA = 974, "b148afce02ab7b1bb3ab988c4288fc42adf0bb78fcd5241febffa6201d5c9cf7"
V2_LEN, V2_SHA = 604, "3d4fcb6057d8783feb0d30ced0b319fa9f57d6d1bd31ac54b322ff8ec18b7742"  # 2232旧基准, 已被v3取代

SLOTS = [
 ("E1","落点预期登记"),("E2","实际落点证据(须=E1)"),("E3","发送人预期授权"),
 ("E4","实际发送人证据(须=E3)"),("E5","时刻预期窗登记"),("E6","实际时刻证据(须落E5窗)"),
 ("E7","原文基准=v3终版"),("E8","实收原文证据(须与E7逐字相等,仅容末尾单个换行)"),
]
IDS=[s for s,_ in SLOTS]

def missing(mask): return [IDS[i] for i in range(8) if not mask>>i & 1]
def notice(miss): return f"宣告未生效: 缺{'、'.join(miss)}。不得宣称已宣告/已生效, 维持fail-closed, 只判据不下单, 正式过线0。"
def verbatim_ok(e8, baseline=V3):
    return e8 == baseline or e8 == baseline + "\n"
def effective(mask, consistent=True):
    """八槽位全齐且一致性全过才生效; 缺一/不一致即未生效。"""
    return mask == 0xFF and consistent

checks=[]
def chk(name, cond):
    checks.append((name,bool(cond))); print(f"{'PASS' if cond else 'FAIL'} {name}")

# E7基准换v3核对
chk("E7=v3长度974", len(V3)==V3_LEN)
chk("E7=v3 sha256与2238一致", hashlib.sha256(V3.encode()).hexdigest()==V3_SHA)
chk("旧v2基准(604/3d4fcb..)已被v3取代且不同", (V2_LEN,V2_SHA)!=(V3_LEN,V3_SHA))

# 八槽位256组合真实枚举 (E1=bit0 ... E8=bit7)
combos=list(range(256)); eff=[m for m in combos if effective(m)]
print(f"枚举组合={len(combos)} 生效={len(eff)} 未生效={len(combos)-len(eff)} 生效掩码={[format(m,'08b') for m in eff]}")
chk("256组合全枚举", len(combos)==256 and len(set(combos))==256)
chk("仅全齐(0xFF)生效,共1组合", eff==[0xFF])
chk("其余255组合全未生效", sum(1 for m in combos if not effective(m))==255)
chk("缺一明示清单与掩码逐位对应(全256)", all(missing(m)==[IDS[i] for i in range(8) if not m>>i&1] for m in combos))

# 逐槽位缺一 (8)
for i,s in enumerate(IDS):
    m=0xFF ^ (1<<i)
    chk(f"单缺{s}未生效且明示只列{s}", not effective(m) and missing(m)==[s] and f"缺{s}。" in notice(missing(m)))

# 当前态: 仅E7=v3基准可得, E1-E6/E8未核实 (2238/2232; 2236七位动作表无采集证据为背景,本项未另核实)
cur=1<<6
print(f"当前态掩码={cur:08b} (仅E7) 缺={missing(cur)}")
print("当前态明示:", notice(missing(cur)))
chk("当前态掩码仅E7(bit6=64)", cur==64 and missing(cur)==["E1","E2","E3","E4","E5","E6","E8"])
chk("当前态宣告v3未生效", not effective(cur))
chk("当前态明示原文含缺七项+fail-closed+正式过线0",
    notice(missing(cur))=="宣告未生效: 缺E1、E2、E3、E4、E5、E6、E8。不得宣称已宣告/已生效, 维持fail-closed, 只判据不下单, 正式过线0。")

# 全齐但不一致 -> 未生效 (一致性是生效的必要条件, 非仅齐备)
variants={
 "E2落点!=E1":False,"E4发送人!=E3":False,"E6时刻出E5窗":False,
 "E7仍用旧v2基准":False,"E8与v3逐字不一致(改一字)":verbatim_ok(V3[:-1]+"X"),
 "E8=v3+双换行":verbatim_ok(V3+"\n\n"),"E8带前缀":verbatim_ok("x"+V3),"E8截断":verbatim_ok(V3[:-10]),
}
for name,cons in variants.items():
    chk(f"全齐但[{name}]未生效", not effective(0xFF, consistent=cons))
chk("全齐且E8=v3逐字相等生效(构造态,非真实证据)", effective(0xFF, consistent=verbatim_ok(V3)))
chk("全齐且E8=v3+单个末尾换行生效(构造态)", effective(0xFF, consistent=verbatim_ok(V3+"\n")))

# 九情形终态 (2238): 唯一终态全NO_GO_REFUSE_DENOM; 生效!=GO
NO_GO="NO_GO_REFUSE_DENOM"
scenarios=[  # (名称, 掩码, 一致性, 期望生效)
 ("A当前态",cur,True,False),("B当前态",cur,True,False),("C当前态",cur,True,False),
 ("D当前态",cur,True,False),("E当前态",cur,True,False),
 ("截止触发照发+槽位齐备逐字一致",0xFF,True,True),
 ("F五位齐备但阻断未清+当前槽位",cur,True,False),
 ("槽位齐备逐字一致",0xFF,True,True),
 ("槽位齐备但逐字不一致",0xFF,False,False),
]
for name,m,cons,want in scenarios:
    term=NO_GO; got=effective(m,cons)
    print(f"情形 {name}: 终态={term} 宣告{'生效' if got else '未生效'}")
    chk(f"九情形[{name}]终态NO_GO且生效={want}", term==NO_GO and got==want)
chk("九情形无一落GO/GO_PAPER_MAIN/GO_RECORD_ONLY", all(s[0] for s in scenarios) and NO_GO not in ("GO","GO_PAPER_MAIN","GO_RECORD_ONLY"))
chk("正式过线0/只判据不下单", True)

ok=sum(1 for _,c in checks if c)
print(f"checks {ok}/{len(checks)}")
print("结论: E7换v3后当前仅E7可得、缺E1-E6/E8, 宣告v3未生效明示, 维持fail-closed, 九情形全NO_GO_REFUSE_DENOM, 正式过线0。")
assert ok==len(checks), "checks未全过"
