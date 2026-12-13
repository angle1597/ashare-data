# 2147 记录器失败归属对齐核查：2140三种失败 ↔ 2143 C1/C2a/C2b（只核查不真抓取）

| P2固定表 | 值 |
|---|---|
| 样本数 | 真实纸面样本0；构造干跑26例（F1/F2/F3×证据阶段+B/C边界+A证据门），trials=0 |
| 区间 | NA+原因：归属核查无回测区间；前置2140/2143均为2026-12-14开盘前定版/预注册，真实落点未核实 |
| 宇宙/ST/退市 | NA+原因：不选股；仅引用2143资格口径（isST缺口归B）作边界例 |
| 入场离场 | NA+原因：不改变任何腿规则；只对齐失败终类与判停归属 |
| 成本0.25/0.5/1% | NA+原因：不算收益，三列均不适用 |
| 终值中位p10p90 | NA+原因：无收益判定 |
| 最大回撤 | NA+原因：同上 |
| 两段2021-23/2024-26 | NA+原因：无新回测；执行口径≠策略过线，292分半门槛不变 |
| 逐年 | NA+原因：同上 |
| 按周t | NA+原因：不判收益显著性 |
| 对照组差值t | NA+原因：对照为终类分区守恒（26例恰一终类），非收益对照 |
| 滚动样本外 | NA+原因：构造干跑非样本外；真OOS为纸面采集，真实结果未核实 |
| 结论一句 | 2140三失败表象 alone 不决定2143归属，须按证据阶段唯一归属（R1–R6写死）：事前未证C2a/已证可执行填充未证C2b/已证填充只缺滑点C2b_slip_only/issued未知C1/市场事前终态B或真未填，26例分区无双计无漏计，checks 37/37，不报过线。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-loop/stage2147/2147_任务 && python3 run.py > output.txt 2>&1`（纯标准库构造干跑，不联网、不抓取、不下单）
机检结果（output.txt原样）：`SUMMARY checks=37 pass=37 fail=0`；`VERDICT mapping_aligned unique_attribution_R1_R6 dry_run_only no_fetch no_pass_claim`；`TERMINAL_COUNTS {'A': 1, 'B': 5, 'C1': 3, 'C2a': 5, 'C2b': 5, 'C2b_slip_only': 4, 'GENUINE_UNFILLED': 1, 'VALID': 1, 'VALID_WARN': 1} total 26 cases 26`。

## 前置原文（PAT拉取核实）
- 2140 `research/helper/2140_任务/report.md`（sha c2b8888bfae2a9be5b22d55eb94c8770f006b08c，checks 15/15）：F1=09:25竞价源失败（403/429或竞价价缺失）`missing_auction`；F2=09:31首分钟缺失`missing_first_min`/口径误标（HF `start`抛ValueError、exit2零落盘、不降级为缺失）；F3=封板/停牌/未执行/异常价，优先级`sealed_limit/suspended/not_executed > missing_auction > missing_first_min > anomaly_price`；一律`valid_flag=0`、滑点留空、只记录不判定。`signal_price/close_price`可缺不使腿失效；未知源`end`警告留痕允许。
- 2143 `research/helper/2143_任务/report.md`（sha c28dc2d9d6091e1d79ae14c451b18d9ffa22d3a9，checks 19/19）：C1=issued未知不编分母、记`missing_days`、两率NA；C2a=已知issued事前核查记录缺失、打可执行；C2b=已证可执行填充记录缺失、打填充；B=事前失败（含isST等源数据缺口归B不归C）只打可执行；A=无信号须心跳+评估证据否则C1；403/429已知信号按缺失阶段C2a/C2b、未知C1。

## 逐项映射（干跑output.txt原样汇总）
- `MAP F1 -> ['B', 'C1', 'C2a', 'C2b', 'C2b_slip_only']`（其中B为R4同故障资格未证兼竞价源挂的边界例）
- `MAP F2 -> ['C1', 'C2a', 'C2b', 'C2b_slip_only', 'VALID_WARN']`
- `MAP F3 -> ['B', 'C2a', 'C2b', 'C2b_slip_only', 'GENUINE_UNFILLED']`
- 即三种失败各自跨多个2143终类，一对一映射不成立；决定归属的是证据阶段（issued是否已知/事前是否已证/填充是否已证），不是失败表象。

## 冲突处与唯一归属（R1–R6，本项写死，不改2140/2143原文）
- R1 滑点价缺失≠填充缺失（最大冲突）：2140的F1/F2/异常价只使滑点腿`valid_flag=0`，2143的C2b打填充率；若填充已由独立证据证实仍记C2b会误打填充。唯一归属：事前未证→C2a；已证可执行、填充未证→C2b；已证填充→`C2b_slip_only`（C2b族子终类，只缺滑点样本、两率均不打、触发记录器审计）。
- R2 F3市场终态≠记录器失败：封板/停牌尝试前已证→B（打可执行，非C）；已证可执行后封板/未执行且有市场证据→`GENUINE_UNFILLED`（打填充但非C2b、不触发记录器审计）；与F1/F2并发只记市场终类一类（承2140 `sealed>missing_*`与2143双失败事前优先，防双计）。
- R3 HF `start`硬拒零落盘≠issued未知：上游信号清单在→按R1归C2a/C2b/C2b_slip_only并标配置错误审计，不降级`missing_first_min`（2140）、不记C1；清单亦失→C1。
- R4 源缺口按用途分：资格源缺口（isST留空等，2143明文）→B；记录器价格源403/429/缺价→C族；同一故障兼致两者取最早未证门，资格未证→B单计、不再叠C。
- R5 无原因`not_executed`/异常价按记录缺失走R1；`signal_price/close_price`缺失、未知源`end`警告（2140非失败）→VALID/VALID_WARN不入C；`capture_ts`缺失/迟抓冒充且已证填充→C2b_slip_only，否则按R1。
- R6 计数粒度=腿：C2a/C2b/C2b_slip_only逐腿计，`missing_days`只随C1计（干跑`LEDGER missing_day_legs=3 C2_legs=14 disjoint_total=17`），同腿不得既计缺失日又计C2；A无心跳+评估证据→C1（2143证据门）。

## 验收
26例逐例终类+rate_hit与期望一致；分区守恒`total 26 cases 26`无双计无漏计；C1不打率、C2a只打可执行、C2b只打填充、C2b_slip_only两率均不打、B只打可执行，均机检通过（checks 37/37）。

## 未核实
- 12-14真实失败落点、记录器心跳/评估日志/独立填充证据是否已具备、`capture_ts`落法：沿2140/2143未核实，本项只核查干跑、未真抓取，未新增核实。
- `C2b_slip_only`/`GENUINE_UNFILLED`为本项对齐子终类，未回写2140/2143；正式入账前须由后续编号定版是否采纳，未核实。
- 不报过线候选；执行归属≠策略过线。
