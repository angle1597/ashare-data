# 568 EXACT影子记账模板：preclose229影子台账字段模板（与442并行、独立满50、互不混用，只建模板不启动判定）

| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场/离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 模板自检：42字段、RHU公式5组、负例6组、判别公式合成3组×50笔；历史参照preclose剔首行229信号/174日（557/562，非本项重跑） | 不适用（只建模板，无信号区间）；影子启动日未定（须另立预注册后填`shadow_start_date`），442判别期2026-12-14起不受本模板影响 | 主板3,446、PIT isST（信号日rate：ST 5%/非ST 10%）、前收≥3、退市股保留面板（同438/557/562）；影子候选过滤层与557漏斗其余环节不变、只换涨停判定参考价为preclose | 不适用（不启动、无入场）；模板写死：信号日精确涨停（preclose口径，见§1）、前日未涨停、rp60≤0.5、次日开盘比∈[0.96,0.97]（参考价`entry_ref_type=TBD_PREREG`未定，预注册必须明示）、en+1收盘离场（跌停/停牌顺延） | 只用0.5%（`cost_rate=0.005`写死，沿442判据口径待预注册确认）；0.25/1%不适用 | —（非回测，不报终值；未核实） | —（不适用） | —（不适用） | —（不适用） | 公式自测见output.txt（合成，非收益证据）；真实周t未核实 | 对照=550的34字段+559的36字段原序保留、442判别线与92判别线原文；差值t不适用 | 不适用；影子独立满50本身为前瞻样本外，启动前无样本 | **模板就绪、状态NOT_STARTED**：42字段+校验器+独立满50公式自检全过；未另立预注册不启动判定、不计数；与442（adj220）/92（A95）互不混用；无过线候选 |

可复跑命令：`python3 run.py > output.txt 2>&1`（同目录；模板自检，数字均实跑，见output.txt）。交付文件：`report.md`＋`run.py`＋`output.txt`＋`shadow_ledger_template.csv`（42字段表头＋1行示例，`count_for_judge=0`永不入判别）。

## 1. 写死口径（preclose229，源562建议＋557证据）

- **涨停判定**：信号日 s 未复权收盘 `close_raw ≥ RHU_decimal(preclose_raw×(1+rate),2)`，`preclose_raw=daily_bs.parquet`的`preclose`（除权参考价，557数据内证据：覆盖6,648,798行空值2行、pctChg以preclose为参考；baostock官方定义未核实），`rate=0.05 if is_st_pit(s) else 0.10`（PIT时点=信号日）。前日未涨停同法判定（前日preclose推算）。
- **剔上市首行**：`is_first_row=1`（该股在baostock的首行）强制`limit_hit=0`、不得为候选、不得计数——557原234多出的5个全为上市首日误报，剔除后229与raw229逐个相同、adj220为真子集。
- **十进制分位取整**：`Decimal`的`ROUND_HALF_UP`（如4.35×1.1=4.785→4.79），消除557的66格float32/64半分边界差；官方半分取整方向未核实，模板明示所选为十进制half-up。
- **其余漏斗不变**：主板、PIT非ST候选、前收≥3、rp60≤0.5（含s日，复权面板口径同438/550）；停牌填充行处理、preclose缺失（`limit_hit=None`、不填价、note标未核实、不得计数）须在预注册中明示，模板校验器对缺失不编价。
- **derived标注**：`limit_price_raw=RHU_decimal(preclose_raw×(1+rate),2)`，`limit_price_source="derived_preclose"`（与559的`"derived"`区分来源，防两账串读）；**`limit_price_official_raw`恒空**，校验器拒绝任何填值——官方涨停价本地不可得（552），到手属更新口径须再另立预注册，禁并入影子账、禁替换。
- **入场带参考价未定**：[0.96,0.97]的参考价是否同步换preclose，562明示未核实/未定；模板`entry_ref_type="TBD_PREREG"`占位，校验器在未填实前拒绝一切`count_for_judge=1`，口径含糊不得开记。

## 2. 台账schema（42字段）

550的34字段原序＋559插入的`limit_price_source,limit_price_official_raw`（36）＋影子专属6字段追加尾部：`preclose_raw,preclose_source,is_first_row,entry_ref_type,shadow_prereg_id,shadow_start_date`。`ledger_version="568-v1-shadow-template"`，`strategy_variant="EXACT_SHADOW_PRECLOSE229"`，`signal_id`强制`SHADOW568-`前缀，status枚举同550（`CANDIDATE/NO_BAND/OPEN/CLOSED/DEFERRED/EXAMPLE_DRYRUN`）。完整表头见`shadow_ledger_template.csv`与output.txt的HEADER行。

## 3. 独立满50判定线（写死但不启动）

- 只数本账`strategy_variant=EXACT_SHADOW_PRECLOSE229`、`count_for_judge=1`、`status=CLOSED`、入场日≥`shadow_start_date`的真信号前50笔；示例/历史回填/NO_BAND恒0。净收益`net_ret=exit_close/entry_open−1−0.005`；周t按离场日ISO周分组、周值=该周计数笔net_ret均值、t=mean/(sd(ddof=1)/√周数)，周数<2不可判（同550操作化口径）。
- 判定线（模板预置、**须预注册确认是否沿用，不得事后挑**）：满50净均值≥+0.40%且周t≥1.00维持、≤0退役、中间区`GAP_UNDEFINED`不升级不自创动作（同442线形，562§3.3⑤）。
- **未启动恒不判定**：`shadow_prereg_id`/`shadow_start_date`/`entry_ref_type`任一未填实，`judge()`恒返回`PENDING_NOT_STARTED`（自测：塞50笔合成CLOSED也不判定）；满50前不产生任何可升级结论、不替代442、不提前并账。

## 4. 与442/92互不混用

三账物理分离（独立文件、独立计数）：442=adj220冻结口径（`EXACT`，559台账），92=A95/W4（`A95_W4`，判别线<0.005退役/≥0.01且周t>2维持），本影子=`EXACT_SHADOW_PRECLOSE229`。校验器拒绝`EXACT`/`A95_W4`行混入本账（负例自测6/6全拒：两类混入、official填值、source冒充official、未启动计数、首行触发）；同股同日三账各记一行靠variant区分，永不合并判别、永不混计满50。

## 5. 启动条件（另立预注册后才可开记，缺一不启动）

按562§3.3，预注册须在开记前冻结写死：①preclose数据源与版本、上市首行剔除、停牌填充行处理；②十进制分位round_half_up（官方半分方向未核实须明示）；③rate的PIT isST时点（模板=信号日）；④入场带[0.96,0.97]参考价是否同步换preclose（填实`entry_ref_type`）；⑤独立台账/独立满50/与442账物理分离，判定线是否沿用+0.40%/周t≥1.00预先声明；⑥官方涨停价到手再另立、不并入。六项齐备后填`shadow_prereg_id`＋`shadow_start_date`（启动日之后入场才计数），模板状态才由NOT_STARTED转入记录；本项不做预注册、不启动。

## 6. 未核实清单

9笔adj假阴性增量信号的收益与周t影响、preclose/raw前瞻分叉频率、baostock preclose官方定义、官方涨停价逐格对照、官方半分取整方向、入场带参考价同步更换的影响、09:25竞价价实时源（550遗留）——均未核实，不编。本项无新回测、无新参数扫描，不改442/92、不改HELPER_TODO.md。
