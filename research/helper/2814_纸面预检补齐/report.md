# 2814 纸面双轨明日预检与台账补齐（2026-12-14 晚，只写本地）

## 结论先行

**2026-12-15 双轨均不出信号：面板/isST 止 2026-12-08、gap_20261214 无 isST/amount/Cf/valid、2802 冷门纸面 12-10/11/14 缺失、2743 预注册已结算 0/30、002305 双挡 delta=0；出具条件 1/9 过（仅观察/正式分离标注），formal_list=[]、formal_pass=0，明日只记 BLOCKED 行不补填。**

## 核查实测（output.txt）

| 项 | 实测 |
|---|---|
| 主面板 | cache_full5_v2 2020-09-28..**2026-12-08**、1500×3446，字段仅 O/H/L/C/V；bs_aligned_v2 isST 同止日、末日 isST_true=140 |
| 合并 csv 延段 | 12-08 isST_nonnull=3192/3192（isST1=140）；12-09/10/11/14 rows=3192/3192/3191/3191、isST/amount nonnull **全 0** |
| gap_20261214 | 3191 行、8 字段 date/symbol/open/high/low/close/volume_shares/prev_close；无 isST/amount/Cf/valid；002305 无行（原因未核实） |
| 2802 纸面缺失 | 冷门仅信号 12-08 批次（旧轨 2 只 open、卖 12-23、closed=0）+12-09 零候选一日；12-10/11/14 无冷门记录；2738 台账仅 W4_MID/W4_ALL 无冷门轨；506 仅 1 示例行 |
| 2743 预注册 | 队列 s≥2026-12-14、en≥2026-12-15，主判 30 笔已结算，当前 **0/30** 未到期，维持≠过线 |
| 002305 | 面板内 isST 末 10 日全 1、12-08 C=1.87<3；12-15 撤销退市警示继续其他警示 isST 仍 1（2693/2700 记录、本项未独立核实）；12-08 合格池 2831 只，误读为非 ST 仍 2831、**delta=0**，不构成放行理由 |

## 2026-12-15 出具条件逐项 fail-closed（1/9）

| # | 条件 | 判定 | 依据 |
|---|---|---|---|
| W4-1 | s=12-14 isST/isST_source 齐全 | FAIL | 覆盖 0/3191 → `BLOCKED_ISST_UNKNOWN` |
| W4-2 | Cf/valid 可判（R/rp60/CAP 冻结口径） | FAIL | gap 仅不复权 OHLCV+prev_close |
| W4-3 | en=12-15 开盘带 [0.96,0.97] 记录窗可执行 | FAIL | 未开盘且上游缺字段，落带永不转正式、无补填 |
| W4-4 | CAP 三分位合格宇宙可构建 | FAIL | valid&非 ST&Cf≥3 不可构建 |
| COLD-1 | 冷门 mask 日 12-14 isST/amt/Cf 齐全 | FAIL | 延段覆盖 0 → `BLOCKED_ISST_AMT_CF_MISSING` |
| COLD-2 | 冷门台账实记行在位 | FAIL | 506 仅模板示例行 |
| COLD-3 | 旧纸面 2 只记冻结轨成绩 | FAIL | 旧轨 8 槽/gate lookahead 漂移（2802），closed=0 |
| BOTH-1 | 002305 单例放行 | FAIL | isST 仍 1 + 价<3 双挡，delta=0 |
| BOTH-2 | 观察/正式分离标注 | PASS | OBSERVATION_ONLY 沿 2682/2700 |

任一 FAIL 即不出正式信号：formal_signal_issued=0、formal_pass=0、纸面计数 0/30 不变。

## 台账补齐清单（明日执行，只记 BLOCKED、不回填历史）

1. W4_MID / W4_ALL 各记 1 行：s=2026-12-14、en=2026-12-15、status=`BLOCKED_ISST_UNKNOWN`（09:25–09:35 窗内记，迟记 `BLOCKED_LATE`，原始行不可变）。
2. 冷门 506 台账首实记行：mask=2026-12-14、status=`BLOCKED_ISST_AMT_CF_MISSING`，候选数不填造。
3. 12-10/11/14 冷门历史缺失标注 MISSING_NO_COLD_PAPER_RECORD，不回填为纸面成绩；旧轨 2 只 open 单列观察，12-23 卖出后结算不并入冻结轨。
4. 解除路径：补 isST+isST_source/Cf/valid/amt 并过验收后，次一信号日起按冻结口径记候选行；已 BLOCKED 行永不转正式。

## P2 固定表（预检，无新回测）

| 项目 | 数值 |
|---|---|
| 样本数 | 预检 1 交易日（en/mask 2026-12-15/14）；trials=0 新回测 |
| 区间 | 面板止 2026-12-08；OHLCV 延段止 2026-12-14 |
| 宇宙与 ST 口径 | 主板 3446、PIT isST 止 12-08，未知不填 False；退市覆盖未核实 |
| 入场/离场 | 不出信号无交易 |
| 成本三列/终值/回撤/两段/逐年/t/对照/滚动 OOS | 不适用（预检）；纸面真 OOS 0/30 未到期 |
| 结论一句 | 双轨 HALT、只记 BLOCKED、formal_pass=0 |

可复跑：`cd ~/workspace/helper2811_2815/2814_纸面预检补齐 && python3 run.py > output.txt 2>&1`（约 65 秒，csv.gz 全扫）。

未核实：002305 12-15 isST 真值与 12-14 无行原因、gap 缺行 255 只逐只原因、退市覆盖。只写本地，未推仓库、未改 HELPER_TODO；纸面 only，不动真钱、不下单。
