#!/usr/bin/env python3
"""2238 09:00宣告v3终版机检：2228 v2并入2231截止触发与2232未生效明示。
纯本地构造，不联网不下单。真实落点/发送人/时刻/指派均未核实，不编。"""
import hashlib

V3 = ("[首窗fail-closed宣告 v3 09:00唯一宣告] 首窗不可判: 三前置明示位P1逐行分类/P2 main_counted/P3对账PASS"
"均无真实已核实数据源命令(2206, 未核实不编命令), filled_verified=None不填0, 落NO_GO_REFUSE_DENOM; "
"2200的R1-R4修订稿未通过采纳验收(2207: 2186/2183原文未替换, 逐字替换仍漏D04-D06), R1-R4未生效, 以原文为准, "
"120组合冲突96未清零, 不得宣称时序一致; 首日记录模板校验31穿透全放行(2216), 22例可致GO误判、回填五列全列污染, "
"STOP停汇总复核不入S9(2222), 加层稿可采纳但生产未采纳(2220)、C6加层验收未满足(2223/2224), "
"五证据位采集人全待指派、09:00前齐备必缺(2221/2226); 按2208动作表, 前置缺位fail-closed覆盖一切GO, "
"A/B不得落GO_PAPER_MAIN、D不得落GO_RECORD_ONLY; 冻结入账/分母/汇总, 降级前不停/暂缓判定不得沿用; "
"指派截止=宣告日08:30:00 Asia/Shanghai含界(2231): F1-F5逐位五要素(采集人/命令/时刻/落点/落盘时戳)缺一、"
"逾期、时戳不可核或F5采集人=修订稿作者, 即触发提前定版, 本稿09:00原文照发不临场改判, 截止后到达的指派只落记供下一轮重判; "
"五位按时齐备也只许09:00前重判、不自动落GO、不单独解除其余阻断; "
"宣告生效须八证据槽位E1-E8齐备(2232, E7原文基准以本v3稿为准): 落点/发送人与预登记一致、实际时刻落在预登记窗内、"
"实收全文与本稿UTF-8逐字相等(仅容末尾单个换行); 缺一或不一致即明示「宣告未生效: 缺<槽位清单>。"
"不得宣称已宣告/已生效, 维持fail-closed, 只判据不下单, 正式过线0。」当前仅E7原文基准可得, E1-E6/E8未核实, 宣告未生效; "
"只判据不下单, 正式过线0。解除条件(缺一不解除, 解除后须重判不自动落GO): P1/P2/P3逐位真实命令核实+"
"2207的28项采纳验收全过+C6加层验收全过+STOP五列清零与22例全拒重演, 或人工裁决落记且C6满足。")

ELEMENTS = ["v3 09:00唯一宣告", "P1逐行分类", "main_counted", "P3对账PASS", "filled_verified=None不填0",
"NO_GO_REFUSE_DENOM", "R1-R4未生效", "120组合冲突96未清零", "31穿透全放行", "22例可致GO误判",
"STOP停汇总复核不入S9", "C6加层验收未满足", "五证据位采集人全待指派", "fail-closed覆盖一切GO",
"冻结入账/分母/汇总", "08:30:00 Asia/Shanghai含界", "F1-F5逐位五要素", "触发提前定版",
"原文照发不临场改判", "只落记供下一轮重判", "不自动落GO", "八证据槽位E1-E8",
"E7原文基准以本v3稿为准", "逐字相等", "宣告未生效: 缺<槽位清单>", "不得宣称已宣告/已生效",
"E1-E6/E8未核实", "只判据不下单", "正式过线0", "解除条件(缺一不解除"]

def terminal(blockers, cutoff_trigger, slots_complete, verbatim):
    """唯一终态：阻断未清或截止触发 -> NO_GO；槽位缺/不一致 -> 宣告未生效明示（与NO_GO叠加）。"""
    go = (not blockers) and (not cutoff_trigger)
    effective = slots_complete and verbatim
    return ("GO" if go else "NO_GO_REFUSE_DENOM"), ("宣告生效(≠GO)" if effective else "宣告未生效明示")

checks = []
for e in ELEMENTS:
    checks.append((f"要素[{e}]", e in V3))
checks.append(("无GO宣称", "落GO_PAPER_MAIN、" not in V3.replace("不得落GO_PAPER_MAIN、", "")
               and "已宣告/已生效" in V3))  # 仅否定式出现

# 情形重演：2228五情形当前态(A-E干跑GO全被覆盖) + 2231触发两态 + 2232槽位两态
scen = [
    ("A当前态", True, True, False, False, ("NO_GO_REFUSE_DENOM", "宣告未生效明示")),
    ("B当前态", True, True, False, False, ("NO_GO_REFUSE_DENOM", "宣告未生效明示")),
    ("C当前态", True, True, False, False, ("NO_GO_REFUSE_DENOM", "宣告未生效明示")),
    ("D当前态", True, True, False, False, ("NO_GO_REFUSE_DENOM", "宣告未生效明示")),
    ("E当前态", True, True, False, False, ("NO_GO_REFUSE_DENOM", "宣告未生效明示")),
    ("截止触发(一位逾期)照发", True, True, True, True, ("NO_GO_REFUSE_DENOM", "宣告生效(≠GO)")),
    ("五位齐备但阻断未清只重判", True, False, False, False, ("NO_GO_REFUSE_DENOM", "宣告未生效明示")),
    ("槽位齐备逐字一致仍非GO", True, False, True, True, ("NO_GO_REFUSE_DENOM", "宣告生效(≠GO)")),
    ("槽位齐备逐字不一致未生效", True, False, True, False, ("NO_GO_REFUSE_DENOM", "宣告未生效明示")),
]
for name, b, t, s, v, exp in scen:
    got = terminal(b, t, s, v)
    checks.append((f"情形[{name}]终态={got}", got == exp))

h = hashlib.sha256(V3.encode()).hexdigest()
print(f"v3字符数={len(V3)} sha256={h}")
print("V3原文:", V3)
for name, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
n = sum(ok for _, ok in checks)
print(f"checks {n}/{len(checks)} 正式过线0")
assert n == len(checks)
