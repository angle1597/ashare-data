# 559 EXACT台账 limit_price_raw 推算值填充 dry-run（552口径填550台账）

| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场/离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 历史EXACT信号220/169日逐行填充校验；最新日EXACT候选14；负例6；判别自测10组×50笔 | 面板2020-09-28~2026-12-08，信号窗入场2021-01-04~2026-11-27（438同窗）；最新日信号2026-12-07→入场2026-12-08；判别期2026-12-14起 | 主板3446，PIT isST（信号日rate：ST 5%/非ST 10%），前收≥3；退市股保留面板（同438，未单独核实） | 不适用（填充dry-run，无新回测）；442口径不变：信号日精确涨停、前日未涨停、rp60≤0.5、次日开盘比∈[0.96,0.97]入场、en+1收盘离场 | 只用0.5%（判据写死）；0.25/1%不适用本项 | —（非回测，不报终值） | — | — | — | 判别公式自测见output.txt，带derived字段与不带逐组一致 | 对照=550判别公式/34字段原样，差值0；无t（不适用） | 442满50笔判别本身为前瞻样本外 | **填充规则就绪**：220/220校验全过、source=derived、official恒空、负例6/6全拒、判别公式不变；官方涨停价仍不可得=未核实；无过线候选 |

可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-20261212-0947/559_exact_ledger_fill/run.py`（生成同目录 output.txt；数字均实跑）

## 填充规则（12-14起记录器直接用，442判别期内禁改）

- 仅 `strategy_variant=EXACT` 行填：`rate = 0.05 if is_st_pit(信号日) else 0.10`；
  `limit_price_raw = round_half_up(prev_close_filled × (1+rate), 2)`，实现为
  `floor(prev_close_filled*(1+rate)*100+0.5)/100`（552/438/442冻结口径）。
  `prev_close_filled` = 面板复权收盘前向填充值 Cf[信号日−1]，用**未舍入原值**计算；
  台账 `prev_close_adj` 存4位小数，220信号验算用4位小数重算与原值差0格，校验器可由台账字段复算。
- `limit_price_source = "derived"`（面板推算，非官方涨停价）；`limit_price_official_raw = ""` 恒留空——
  官方价本地不可得（552），到手属新口径须另立预注册（442），判别期内禁混入、禁替换。
- `limit_rule = "EXACT_CLOSE>=RHU(prev_close_filled*(1+rate),2)"`，`limit_threshold = rate`，
  `limit_hit = 1 if signal_close_adj >= limit_price_raw - 1e-9 else 0`；note 追加
  「limit_price_raw=面板推算derived非官方涨停价,official留空」。
- A95_W4 行：`limit_price_raw / limit_price_source / limit_price_official_raw` 三者恒空，防两账混用（550两套判据不得混用）。
- 前收缺失/非有限/≤0：不填、source留空、note标未核实，该行校验不过、不得 `count_for_judge=1`（不编价）。
- 前收为停牌前向填充（C[信号日−1]无价）：照442原口径仍推算，note标 `prev_filled_suspension_unverified`
  （填充前收≠复牌参考价，官方口径未核实；220信号中此类0笔）。
- 入口函数：run.py 的 `fill_exact(row, prev_close_filled_unrounded, prev_was_filled)` + `validate_row(row)`，记录器直接 import。

## 台账 schema（550的34字段 → 36字段）

550的34字段原序保留，`limit_price_raw` 后插入 `limit_price_source, limit_price_official_raw`，
`ledger_version="559-v2-derived"`。判别公式只读 `count_for_judge/status/net_ret/week_id`，
与新增字段无关（下方对照验算）。示例行（最新日首候选，示例非真信号，`count_for_judge=0` 永不入判别）：

```csv
EXAMPLE-2026-12-08-sh600059-EXACT,559-v2-derived,EXACT,1,0,2026-12-07,2026-12-08,sh600059,0,7.85,8.64,0.100637,"EXACT_CLOSE>=RHU(prev_close_filled*(1+rate),2)",0.1,8.64,derived,,1,0,0.214425,1.041667,0.96,0.97,0,9.0,"next_trading_day_close(en+1,defer_if_limitdown_or_suspended)",,,,0.005,,,EXAMPLE_DRYRUN,2026-W50,dry-run,"dry-run示例非真信号,count_for_judge=0永不入满50判别;limit_price_raw=面板推算derived非官方涨停价,official留空"
```

## dry-run 结果（实跑，见 output.txt）

- 历史220信号（438窗，169日）逐行填充：校验 **220/220** 通过，`source=derived` 220、official留空220、
  推算价与矩阵逐格一致220、信号收盘恰=推算涨停价211（其余9收盘高于推算价，复权价非分位对齐，552已述）、前收填充标记0。
- 最新日（信号2026-12-07→入场2026-12-08）：EXACT候选14只、入带[0.96,0.97] **0只**，校验14/14；
  A95对照行三字段恒空、校验通过。12-10/11及以后日线不在面板，未核实不编。
- 取整自测5/5：7.85→8.64（半分进位）、ST 10.10→10.61、3.00→3.30/3.15、6.1932→6.81；prev缺失/NaN/0→不填。
- 负例6/6全部被校验拒绝：官方价混入、source冒充official、source缺标注、推算价篡改+0.01、A95行填derived混账、EXACT未填。
- 判别公式不变：550十组自测（A95维持/退役/中间区/周t不达标/未满50，EXACT维持/零退役/负退役/中间区/周t不达标）
  带derived字段与不带 verdict/mean 逐组一致；220+14 dry-run行混入计数 n=0、PENDING。
  442满50线不变：净均值≥+0.40%且周t≥1.00维持、≤0退役，中间区 GAP_UNDEFINED 不升级。

## 缺口（未核实，不编）

1. 官方涨停价仍本地不可得（552证据）；本项填的是442原判据本就使用的面板推算值，不冒充官方价。
2. 除权除息日参考价、停牌复牌参考价、ST切换日rate与官方口径的逐格差未核实（552§3）；推算触发与官方触发可能差格，判别期内按冻结口径记录、不中途换口径。
3. 09:25竞价价实时源未在本项核实（550遗留）；`entry_open` 真实记录须填竞价成交价，缺源当日标未核实。
