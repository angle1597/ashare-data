#!/usr/bin/env python3
"""6567 isST解封首日纸面计数合成演练: 只打印内存合成, 不接真源, 不入账.
机制: 62/632/W4纸面门依赖PIT isST; 6562验收PASS才解封, 自次一信号日起记,
gap期信号不计数, gap hold行永不回填, 解封首日当日信号不计.
已核实依据(给定): 缺口2026-12-09~12-17共7交易日22336行逐日[3192,3192,3191,3191,3191,3189,3190],
isST/amount/turnover整段空, isST齐全724/731日最后齐全日2026-12-08;
62/548/632纸面HOLD 0/30, W4判别0/50; 62账本真账本7行止于12-16, 12-17缺行不回填.
真源仍不存在, 解封日未核实 -> 本演练日期均为合成标签.
"""
GAP_ROWS = [3192, 3192, 3191, 3191, 3191, 3189, 3190]
assert sum(GAP_ROWS) == 22336
# 三线计数器: (当前, 目标, 状态)
LINES = {"62": [0, 30], "632": [0, 30], "W4": [0, 50]}

def drill(verdict, events):
    """events: list of (phase, line, n) phase in gap/unseal_day/next_signal/backfill"""
    cnt = {k: list(v) for k, v in LINES.items()}
    state = "HOLD" if verdict != "PASS" else "ARMED(自次一信号日起记)"
    log = []
    for phase, line, n in events:
        if verdict != "PASS":
            log.append(f"{phase} {line} 信号{n}: REJECT未解封, 维持HOLD, 不计数")
        elif phase == "gap":
            log.append(f"{phase} {line} 信号{n}: gap期, 不计数(不回填)")
        elif phase == "unseal_day":
            log.append(f"{phase} {line} 信号{n}: 解封首日当日, 不计(次日起)")
        elif phase == "backfill":
            log.append(f"{phase} {line} 回填{n}行: 拒绝, gap hold行永不回填")
        elif phase == "next_signal":
            cnt[line][0] += n
            log.append(f"{phase} {line} 信号{n}: 计数 -> {cnt[line][0]}/{cnt[line][1]}")
        else:
            raise ValueError(phase)
    return state, cnt, log

print("6567 isST解封首日纸面计数合成演练 (只打印内存合成, 不接真源, 不入账)")
print(f"缺口: 2026-12-09~12-17 7交易日22336行 逐日{GAP_ROWS} isST/amount/turnover整段空; isST齐全724/731日 最后齐全日2026-12-08")
print("6562验收: G1覆盖漏斗7天行数齐/G2 effective_date/G3 isST_source逐行非空/G4锚12-08冲突0/G5 fail-closed未知不填False; 合成7场景合格PASS五REJECT一STOP, 真源仍不存在")
print("不采: cninfo公告日!=生效日; Tencent探针未核实")
print("触发(6558): 可核实PIT源过验收才重开, 自次一信号日起记, gap hold行永不回填")
print("起点: 62计数0/30, 632计数0/30, W4判别0/50 (548纸面HOLD 0/30不在本三线演练); 62真账本7行止于12-16, 12-17缺行不回填")
print()

scenarios = [
    ("A 验收PASS解封", "PASS", [
        ("gap", "62", 3), ("gap", "632", 2), ("gap", "W4", 5),
        ("backfill", "62", 1),  # 试图回填12-17缺行
        ("unseal_day", "62", 1), ("unseal_day", "632", 1), ("unseal_day", "W4", 1),
        ("next_signal", "62", 1), ("next_signal", "632", 1), ("next_signal", "W4", 1),
        ("next_signal", "62", 1),
    ]),
    ("B 验收REJECT(任一G不过)", "REJECT", [
        ("gap", "62", 1), ("unseal_day", "632", 1), ("next_signal", "62", 1),
        ("next_signal", "632", 1), ("next_signal", "W4", 1), ("backfill", "62", 1),
    ]),
    ("C 验收STOP(403/429)", "STOP", [
        ("next_signal", "62", 1), ("next_signal", "W4", 1),
    ]),
]
for name, verdict, events in scenarios:
    state, cnt, log = drill(verdict, events)
    print(f"[{name}] verdict={verdict} 状态={state}")
    for line in log:
        print("  " + line)
    print(f"  终计数: 62={cnt['62'][0]}/{cnt['62'][1]} 632={cnt['632'][0]}/{cnt['632'][1]} W4={cnt['W4'][0]}/{cnt['W4'][1]}")
    print()

# 断言演练不变量
_, cntA, _ = drill("PASS", scenarios[0][2])
assert cntA == {"62": [2, 30], "632": [1, 30], "W4": [1, 50]}, cntA  # gap/首日/回填均0贡献
for v in ("REJECT", "STOP"):
    _, cntX, _ = drill(v, scenarios[1][2])
    assert cntX == LINES, (v, cntX)  # 未PASS三线维持HOLD 0计数
print("assert OK: PASS时仅次一信号日起计数(62=2/30,632=1/30,W4=1/50); gap/解封首日/回填贡献0; REJECT/STOP三线维持HOLD 0/30,0/30,0/50")
print("现实状态(非合成): 真源不存在, 解封日未核实, 62/548/632纸面HOLD 0/30, W4判别0/50不变")
print("formal_pass=0")
