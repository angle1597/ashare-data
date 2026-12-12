# 550 W4判别台账就绪核验（dry-run）

| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场/离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dry-run候选14/入带0；合成自测10组×50笔 | 面板2020-09-28~2026-12-08，dry-run信号日2026-12-07→入场日2026-12-08；判别期2026-12-14起 | 主板3446，PIT isST剔除，价≥3；退市口径同面板（含退市，未单独核实） | 信号日涨停且前日未涨停、rp60≤0.5；次日09:25开盘比∈[0.96,0.97]才记入场，en+1收盘离场（跌停/停牌顺延），错过不追 | 只用0.5%（判据写死）；0.25/1%不适用本项 | —（非回测，不报终值） | — | — | — | 公式自测见output.txt | — | 判别期本身即前瞻样本外，满50笔才判 | A95记录器就绪；EXACT原始涨停价源未核实，接入前只记候选不判别；无过线候选 |

可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-20261212-0927/550_w4_ledger_ready/run.py`（生成 output.txt + ledger_template.csv）

## 判据纠正：92 与 442 是两套线，不得混用

- 第92项（A95/W4中心格）：只记录2026-12-14起新信号，满50笔净均值 **<0.005 退役**、**≥0.01 且周t>2 维持观察**，禁调参禁延迟追价。
- 第442项（EXACT精确涨停版，与A95并行）：满50笔 **净均值≥+0.40% 且周t≥1.00 维持**、**≤0 退役**，不沿用A95历史终值。
- 两套的中间区（A95：0.005~0.01 或 t≤2；EXACT：0~0.004 或 t<1）原判据未规定动作，台账记 `GAP_UNDEFINED`：不升级、不自创动作、等批示。满50笔即用前50笔已平仓计数笔判别，不等更多笔稀释。

## 冻结口径（12-14起只记录不调参）

- 候选（信号日 s）：主板、PIT非ST、收盘价≥3、s日涨停（A95：复权收益≥9.5%；EXACT：未复权收盘=涨停价，须 `limit_price_raw` 原始价源）、s-1日未涨停、rp60=(C−60日最低)/(60日最高−60日最低)≤0.5（含s日）。
- 入场（en=s+1）：09:25竞价开盘比 open/C[s]∈[0.96,0.97]（闭区间）才成交记账；不在带记 `NO_BAND` 不计数；09:31后不追价。
- 离场：en+1收盘；遇跌停封板/停牌顺延至首个可卖日，`exit_deferred=1`。
- 净收益：`net_ret = exit_close/entry_open − 1 − 0.005`（往返打包成本逐笔扣）。
- 周t：按离场日ISO周分组，周值=该周计数笔 net_ret 均值，t=mean(周值)/(sd(周值,ddof=1)/√周数)；周数<2不可判。此为本项在判别期开始前写死的操作化口径（92/442原文未细化周聚合方式），期内禁改。
- 计数：`count_for_judge=1` 仅限入场日≥2026-12-14、入带、已平仓的真信号；示例/历史回填/NO_BAND恒为0。A95与EXACT双账分开计数，同股同日两账各记一行靠 `strategy_variant` 区分，不合并判别。

## 台账模板（34字段，ledger_template.csv 表头）

```csv
signal_id,ledger_version,strategy_variant,is_example,count_for_judge,signal_date,entry_date,symbol,is_st_pit,prev_close_adj,signal_close_adj,signal_ret,limit_rule,limit_threshold,limit_price_raw,limit_hit,prev2_limit_hit,rp60,open_ratio,band_low,band_high,band_hit,entry_open,exit_date_planned,exit_date_actual,exit_close,gross_ret,cost_rate,net_ret,exit_deferred,status,week_id,recorded_at,note
```

status枚举：`CANDIDATE/NO_BAND/OPEN/CLOSED/DEFERRED/EXAMPLE_DRYRUN`。

## dry-run 结果（面板最新日，示例非真信号）

- 面板止2026-12-08（12-10/11及以后日线不在面板，未核实不编）。信号日2026-12-07→入场日2026-12-08：A95候选14只，入带[0.96,0.97] **0只**。
- 示例行（候选首只，必填字段28/28齐全，`is_example=1,count_for_judge=0,status=EXAMPLE_DRYRUN`，永不入判别）：

```csv
EXAMPLE-2026-12-08-sh600059-A95,550-v1,A95_W4,1,0,2026-12-07,2026-12-08,sh600059,0,7.85,8.64,0.100637,A95_R>=0.095,0.095,,1,0,0.214425,1.041667,0.96,0.97,0,9.0,"next_trading_day_close(en+1,defer_if_limitdown_or_suspended)",,,,0.005,,,EXAMPLE_DRYRUN,2026-W50,dry-run,"示例非真信号:面板最新日dry-run,入场日在12-14判别起点前,count_for_judge=0永不入满50判别"
```

- 判别公式合成自测10/10全过（A95维持/退役/中间区/均值达标但周t不达标/未满50，EXACT维持/零退役/负退役/中间区/周t不达标），且示例行混入不改变计数。合成数据仅验公式，非收益证据。

## 就绪判定与缺口

1. **A95账：就绪。** 字段、漏斗、判别公式、退役/维持线全部写死并自测通过，12-14起只记录不调参。
2. **EXACT账：字段就绪、数据源未核实。** 本地面板为复权价，无未复权昨收/涨停价；12-14前须接入原始价源填 `limit_price_raw`，未接入前EXACT只记候选、不判别，禁用复权收益冒充精确涨停。
3. 09:25竞价价实时源未在本项核实（dry-run用日线开盘价代理）；真实记录时 `entry_open` 须填竞价成交价并保留 `recorded_at` 时间戳，缺竞价源当日标未核实、不以收盘后开盘价回填冒充竞价判定。
