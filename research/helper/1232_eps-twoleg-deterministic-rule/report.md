# 第1232项：eps两腿选股确定性规则定义——eps冷门腿hash排序替代种子抽选、恐慌腿冻结分数排序并列打破，模拟校验8 checks全过；确定性单路径≠30种子中位、不生成真实候选、不dispatch、无过线

| P2 固定表 | 值 |
|---|---|
| 类型 | 规则定义+本地模拟校验（非回测、不扫参数、不生成真实候选、不dispatch、不改TODO/SUMMARY） |
| 样本数（笔数／独立周数） | 不适用（无回测）；模拟输入eps 40只SIM占位（合格池24）+恐慌25只SIM占位（合格池17），信号日借1227样本2026-12-09仅作hash输入示例 |
| 区间 | 不适用（无回测）；模拟信号日2026-12-09，另365个SIMDATE模拟信号日只验hash重排频次 |
| 宇宙与 ST/退市口径 | 不适用（无回测）；规则以PIT合格标记为输入（maskA/eps_flag/恐慌universe含主板·非ST·价≥3），标记未核实时fail-closed不选（承1227 blocked_unverified，本项不解除） |
| 入场与离场时点 | 不适用（本项只定选股排序）；沿1227冻结：eps冷门8槽/持10日/门gate_above20、恐慌3槽/持10日/nDN≥50触发，排序在信号日收盘后、入场前冻结 |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值，不编数字） |
| 终值中位 p10 p90 | 不适用（无回测）；合成收益示意仅见下「与30种子中位口径差异」，非终值 |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用（无回测） |
| 逐年 | 不适用（无回测） |
| 按周等权 t 值 | 不适用（无回测） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（无回测、无对照）；30种子抽选仅作口径差异示意，非对照组 |
| 滚动样本外（前3年定参测下一年） | 不适用（规则定义无定参）；确定性规则真样本外须待纸面累积，未核实字段补齐前不得标paper_ready |
| 试了多少组参数 | trials：规则定义1条、回测参数组0（未按任何收益在候选规则间挑选；code升序/分数排序两备选仅以偏差理由排除、未测收益） |
| 结论一句 | 确定性规则v1已落成可执行文本并经模拟校验（checks=8 fails=0，同输入同输出、打乱不变、并列打破明确），但它只是种子口径的确定性替代定义、单路径不等于30种子中位，未核实字段未补齐前仍blocked，无过线候选。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0207-1213/1232_eps-twoleg-deterministic-rule && python3 run.py > output.txt 2>&1`

## 背景缺口（材料出处）

- 1227 schema的`selection{method,seed,deterministic_rule,candidate_order_hash}`在样本中为`method=undefined, seed=null, deterministic_rule=null`（种子未定，1222缺口之一），本项把该字段落成`method=deterministic_sort`。
- 引擎现状（`~/workspace/helper981/run.py`，冷门/恐慌腿冻结实现）：冷门腿池大于空槽时`rng.choice(cl,len(free),replace=False)`——结果依赖种子且依赖候选列表顺序；恐慌腿`panic_picks`已是确定性分数排序`qr(r20)+qr(vr)`升序，但`np.argsort`并列次序未冻结、qr并列排名随数组位置。eps冷门腿=冷门腿+`maskA_and_PIT_epsTTM_gt_0`过滤（1227口径；eps专用引擎不在本项材料内，未核实）。

## 确定性规则v1（可执行文本，run.py内`RULE_TEXT`同源）

1. **eps冷门腿**：门`gate_above20=False`或空槽=0则不选。合格池=PIT `maskA=True 且 eps_flag=True（epsTTM>0）且入场可交易且非封板涨停且未持有`；任一标记未核实（非True/False确值）即排除、fail-closed。排序键=`sha256("eps_twoleg_det_v1|eps_cold|{signal_date}|{code}")`十六进制升序，并列（hash碰撞）以code升序打破；取前`min(free_slots,池大小)`只，按空槽序号升序入槽。含signal_date使同一只票逐日重排，避免固定一批code永久优先；hash排序无alpha主张，只是种子抽选的确定性替代。
2. **恐慌腿**：universe=信号日收盘主板·valid·非ST·价≥3·r20/vr有限（同981）；`qr(X)=(按(X,code)升序排名位+0.5)/n_universe`（并列由code打破，冻结981未定的argsort并列次序——此冻结与旧引擎逐笔是否完全一致未核实，差异只可能出现在r20/vr精确并列处）。合格池再滤入场valid、入场日涨幅<0.095、未持有；排序键=`(qr_r20+qr_vr, qr_r20, qr_vr, code)`全升序；取前`min(free_slots,池大小)`只。
3. **通用**：同一腿输入出现重复code=输入无效，fail-closed不选（不靠输入顺序消歧）。`candidate_order_hash=sha256(canonical_json{rule_version,signal_date,eps_cold_ordered,panic_ordered})`（sort_keys、紧凑分隔符），连同全序名单存档即可逐字复核当日选股。落1227字段：`method=deterministic_sort, seed=null, deterministic_rule=<规则文本>, candidate_order_hash=<64位hex>`。
4. **备选排除理由（未测收益）**：code升序——引入交易所/代码段系统性偏好，非随机替代；按冷门分数排序——等于新增alpha假设，须另立项回测计数trials，不得借确定性之名夹带。

## 模拟校验（数字原样引output.txt，SIM占位非真实候选）

- 模拟池：`eps pool_ordered_n=24 free_slots=6 picks=['SIM000034', 'SIM000025', 'SIM000006', 'SIM000040', 'SIM000032', 'SIM000017']`；`panic pool_ordered_n=17 free_slots=3 picks=['SIM100006', 'SIM100013', 'SIM100004']`；`candidate_order_hash=c558888b56c63067f8cc156577d451cdab3fb044ea3848a3ac1cdfd6da31987b`。
- 同输入同输出：重复50次两腿顺序/入选全同（PASS）。输入打乱不变：反序+20次打乱，顺序/入选/hash全同（PASS）——这是相对`rng.choice`依赖列表顺序的实质改进。
- 过滤：held/eps_flag=False/maskA=False/入场不可交易/封板（eps）与held/入场涨幅≥9.5%/入场invalid/非universe/r20=NaN（恐慌）均不在池（PASS）。
- 并列打破：eps注入全同hash、恐慌全同r20/vr，均得code升序`['SIM000010', 'SIM000020', 'SIM000030']`/`['SIM100010', 'SIM100020', 'SIM100030']`（PASS）。
- 边界：门关不选、池3空槽8只取3、重复code被拒（PASS）。
- hash逐日重排：365个模拟信号日入选频次`min=75 median=90.0 max=112 expected~91.2`（池24、每日取6），无code被永久排除或永久优先（PASS；仅频次 sanity，非收益证据）。
- 汇总：`summary checks=8 fails=0 trials_rule_defined=1 trials_backtest_param_sets=0`。

## 与30种子中位口径差异（不宣称等价）

- 历史报告口径（如981/1224/1229/1230）是30个种子各跑一条完整路径后取中位/p10/p90——描述的是**抽选分布**；确定性规则只产生**一条路径**，其终值是该分布的一个实现（hash均匀假设下近似随机一抽），系统性地不等于中位，且单路径无p10/p90可言。
- 合成示意（收益按code序号公式编造、仅示口径、非市场非回测）：`det_single_path_mean=0.000333 seed30_median=-0.000583 seed30_p10=-0.005500 seed30_p90=0.005833 det_minus_median=0.000917 det_below_count=21/30`，即确定性一抽高于21/30个种子抽选、与中位差+0.000917——量级随池/收益分布而变，此数本身无任何策略含义。
- 因此：采用本规则后，纸面/实盘路径与历史「30种子中位终值」不可直接对照宣称达标；若要主张确定性版与种子版等价，须另立项用本规则全程重跑单路径并与30种子分布对照（终值落点分位、两段、回撤），本项未做、不得引用本项作等价证据。1229/1230的2026扎堆结论（恐慌负贡献集中2026-06、eps冷门正贡献靠少数大赢家）是种子分布口径描述，确定性单路径下扎堆程度可能不同，未核实。

## 未核实/边界

- 本项只定排序规则：eps标记/三字段真值/财报刷新（1222/1227缺口）未补齐前，样本状态仍`blocked_unverified`，不得据本规则生成真实候选或标paper_ready。
- hash均匀性为假设（频次模拟仅sanity）；恐慌qr并列冻结与旧引擎逐笔一致性未核实。
- 未推仓库、未改HELPER_TODO/SUMMARY、未dispatch、不下单不动真钱；交付仅本地本目录（report.md+run.py+output.txt）。
