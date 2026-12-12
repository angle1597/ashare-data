# 1422 冷门maskA与eps候选差异登记（信号日2026-12-11；纸面only，不下单）

## P2 固定表（登记项，数字原样复制 output.txt；0新参数、0搜索、0新回测）

| 项 | 值 |
|---|---|
| 样本数（笔数/独立周数） | 登记1个信号日：maskA 4只、eps候选1只、W4预候选20只；成交0笔，不适用周数（登记非回测） |
| 区间 | 信号日2026-12-11（idx1502，面板2020-09-28..2026-12-11 T=1503 N=3446） |
| 宇宙与ST/退市口径 | 主板3446只含退市、PIT非ST、价≥3（helper981引擎）；2026-12-09..11 isST占位False未核实，4只isST_s=0均带占位风险 |
| 对照组及差值t | 不适用（字段对账登记，无收益序列），未核实 |
| 滚动样本外 | 不适用（无拟合）；真OOS自2026-12-14纸面起算，未开始 |
| 入场与离场时点 | eps：gate above[12-11]=1（above_prev亦=1）、12-14收盘买（须traded且非封涨停，待当日）、持10日收盘卖；maskA本身只是研究池、无入场 |
| 成本0.25%/0.5%/1%终值中位 | 不适用（登记项无终值），未核实 |
| 终值中位p10p90（0.5%） | 不适用，未核实 |
| 最大回撤中位 | 不适用，未核实 |
| 两段2021–23/2024–26 | 不适用，未核实 |
| 逐年2021–2026 | 不适用，未核实 |
| 按周t | 不适用，未核实 |
| 结论一句 | 4只maskA中仅sz001234入eps，另3只全因PIT epsTTM≤0被eps层剔除（非maskA字段差异）；三账校验实测通过、5/5变异被抓，无过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0747-1213/1422_task && python3 run.py > output.txt 2>&1`（复用helper981引擎+helper942面板+cache_fin_bs.parquet；需pyarrow读parquet，run.py自动加/tmp/pylibs到sys.path）

## 1. 定义差异（来源已核实）

- maskA（helper981 `Panel.build`）：`elig & (pr>0.6) & (po<=0.2) & (pa<=0.2)`，其中 elig=主板&traded&nhist≥120&Cf≥3&非ST&bad60=0&r20/off60有限&amt20>0；pr/pa/po 分别为 r20/amt20/off60 在 elig 内的分位。Panel 不存 pr/po/pa/amt20/off60，本项按引擎原公式重算并断言与 `p.maskA[12-11]`、`p.elig[12-11]` 逐只一致（output RECOMPUTE1422 elig_s=2908 maskA_s=4 elig_match=1 maskA_match=1）。
- eps（1350 谱系）：`maskA & PIT epsTTM>0`，epsTTM 取 cache_fin_bs.parquet 中 pubDate≤2026-12-11 的最新一条；gate=above[信号日]（市场层，非个股字段），1415 的 gate_above_prev=above[12-10]。本日 gate_above_s=1、gate_above_prev=1，两口径同为开，不构成差异来源。
- 漏斗：elig 2908 → maskA 4 → eps 1（FUNNEL1422，fin_matched=3397/3397）。

## 2. 逐只对账（2026-12-11，数字原样复制 output.txt STOCK1422 行）

| 代码 | 价Cf | pr(>0.6) | po(≤0.2) | pa(≤0.2) | rp60 | PIT epsTTM | eps pubDate | 入eps | 原因 |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| sz001234 | 20.5400 | 0.6656 | 0.0552 | 0.1811 | 0.1924 | 0.4494 | 2026-10-28 | 是 | epsTTM>0 |
| sh603378 | 3.5800 | 0.6676 | 0.0108 | 0.0600 | 0.1674 | -3.3584 | 2026-10-31 | 否 | epsTTM≤0 |
| sz002743 | 3.6400 | 0.6494 | 0.1405 | 0.0232 | 0.1403 | -4.1234 | 2026-10-30 | 否 | epsTTM≤0 |
| sz002816 | 14.8200 | 0.9366 | 0.1281 | 0.1559 | 0.3610 | -0.0634 | 2026-10-30 | 否 | epsTTM≤0 |

- 4只 elig 子字段全过：traded_s=1、valid_s=1、bad60=0、nhist 分别1192/1502/1492/1485（≥120）、价均≥3、LU_s=0、luS_s=0；isST_s=0 为占位未核实。maskA 三分位条件4只全过——差异不在 maskA 层。
- 3只未入 eps 的唯一原因均为 PIT epsTTM≤0（eps_finite=1，非缺记录）；4只 next_fin_record=none，即 fin 表中无 pubDate>2026-12-11 的后续记录，不存在「新财报未到 PIT 窗口」的口径争议（以本地 fin 表为准，财报重述未核实）。
- sz002816 epsTTM=-0.0634 接近零但仍为负，按冻结规则 epsTTM>0 剔除，不做临界放宽（0新参数）。

## 3. 首日双账（三账）防混记校验

校验逻辑 `validate_books(eps, maskA, W4)`（run.py）：①eps账必须恰等于冻结集 {sz001234}（maskA研究池名字漏入即失败）；②eps⊆maskA；③|maskA|=4、|W4|=20；④三对重叠全部登记打印，eps&W4、maskA&W4 非空即失败（同名进两账=混记）。注：eps⊂maskA 是定义使然、非互斥，登记为 overlaps eps&maskA=['sz001234']。

实测（output.txt VALIDATE1422/SUMMARY1422）：

- 真实12-11三账：eps 1只、maskA 4只、W4 20只，eps&W4=[]、maskA&W4=[]，ok=1 fails=[]。
- 变异测试5/5被抓：eps漏入sh603378、eps缺sz001234、maskA缺1只、W4含sz001234（双重叠同时报）、W4变19只，均 ok=0 且 fails 写明原因。
- 首日落账口径：eps账只记 sz001234 一笔候选；maskA 4只是研究池登记、不得记为4笔纸面单；W4 20只是预候选、落带才成事件。三账代码集以本校验为准，任一账增删名字先过 validate_books。

## 未核实清单

2026-12-09..11真实isST（占位False）、name无数据源、12-09..11 amt/turnover为NaN、财报pubDate盘前/盘后与重述、12-14入场日traded/封涨停过滤、竞价落带——均未核实，已标注，未编。试次0新参数。纸面only，无过线候选，未推GitHub、未改HELPER_TODO。
