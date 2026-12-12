# 第1227项：eps两腿下单表/纸面表最小JSON schema定义——补1222缺口（eps/panic/sleeve三字段+月度再平衡账本），12-09冷门样本模拟填充校验通过、7个负例全被拒；模拟票仅占位符SIM000001、不生成真实候选、不dispatch、状态blocked_unverified（种子未定/三字段未核实）

| P2 固定表 | 值 |
|---|---|
| 类型 | 格式定义（非回测、不扫参数、不生成真实候选、不dispatch、不改TODO） |
| 样本数（笔数／独立周数） | 不适用（格式定义无回测）；模拟样本1份（信号日2026-12-09，来源cold_2026-12-09.json helper-63/paper+1222可核字段） |
| 区间 | 不适用（无回测）；模拟信号日2026-12-09、入场日2026-12-10、离场估2026-12-24（样本原字段） |
| 宇宙与 ST/退市口径 | 不适用（无回测）；schema以data_version.isST_verified/amount_verified/turnover_verified+unverified_flags显式承载口径状态，样本三者皆False（12-09三字段全空，承1222） |
| 入场与离场时点 | schema字段：signal_date/entry_date+每仓位entry_date/sell_date；冻结口径入eps_cold_leg（8槽/持10日/门gate_above20）与panic_leg（3槽/持10日/nDN≥50触发） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值）；schema cost.roundtrip_tier枚举仅许0.0025/0.005/0.01，样本取原文件cost_assumed=0.005 |
| 终值中位 p10 p90 | 不适用（格式定义无回测，不编数字） |
| 最大回撤 | 不适用（格式定义无回测） |
| 两段（2021–23／2024–26） | 不适用（格式定义无回测） |
| 逐年 | 不适用（格式定义无回测） |
| 按周等权 t 值 | 不适用（格式定义无回测） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（格式定义无回测、无对照） |
| 滚动样本外（前3年定参测下一年） | 不适用（格式定义）；纸面表正是为后续累积真样本外，status未核实不得标paper_ready |
| 试了多少组参数 | trials=0（0组新参数，只定义格式） |
| 结论一句 | eps两腿下单表最小schema已定义并经模拟样本+7负例校验（checks=12 fails=0），但种子/三字段/eps标记未核实使样本只能blocked_unverified，无过线候选。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0157-1213/1227_eps-twoleg-order-schema && python3 run.py > output.txt 2>&1`

## Schema要点（schema.json，run.py内嵌同源定义）

- 顶层必填：`schema_version=1.0`、`record_type`、`status∈{record_only,blocked_unverified,paper_ready}`、`signal_date`、`entry_date`（须>信号日）、`eps_cold_leg`、`panic_leg`、`sleeve`、`rebalance_ledger`、`selection`、`cost`、`data_version`。
- eps腿：`sleeve_weight=0.5`（const）、8槽/持10日、`gate_above20`布尔、`eps_filter{rule=maskA_and_PIT_epsTTM_gt_0, eps_ttm_positive_required=true, fin_pubdate_max, verified}`、`funnel{eligible/pool/kept/free_slots}`、`positions[]`（每仓`eps_flag`必填，非模拟票须为true）。
- panic腿：`sleeve_weight=0.5`、3槽/持10日、`nDN`、`trigger_threshold=50`、`triggered`须与`nDN≥50`一致、未触发时positions须空。
- sleeve：`target_weights{eps_cold:0.5,panic:0.5}`、`current_weights`和=1、`rebalance_rule=monthly_first_trading_day_prior_close`；两腿sleeve_weight和=1。
- 月度再平衡账本`rebalance_ledger[]`：`date/leg∈{eps_cold,panic,cash}/weight_before/weight_after/transfer_weight/debit/credit/simulated`；校验借贷和相等、每行before+transfer=after、before/after总和各=1（权重漂移自洽）。
- 选股确定性`selection`：`method∈{seeded_rng,deterministic_sort,undefined}`+`seed`+`deterministic_rule`+`candidate_order_hash`；seeded_rng须整数种子、deterministic_sort须规则文本、undefined时status不得paper_ready（直面1222种子未定缺口）。
- 成本`cost.roundtrip_tier∈{0.0025,0.005,0.01}`；数据版本戳`data_version{panel_latest_date,fin_pubdate_max,isST/amount/turnover_verified,unverified_flags[]}`，有未核实标记时status不得paper_ready。
- 仓位`code`模式`^(SIM[0-9]{6}|[0-9]{6})$`+`simulated`标记+`slot_weight_in_leg`（腿内和≤1、仓数≤槽数）。

## 模拟填充与校验（数字原样引output.txt）

- 来源：本地找到`cold_2026-12-09.json`（helper-63/paper，1222所述paper63仅此一份）；可核字段原样入样本：signal=2026-12-09、entry=2026-12-10、gate=True、funnel={eligible:2814,pool:0,kept:0,free_slots:6}、cost=0.005。panic nDN=12（1222的12-09值，isST占位caveat入unverified_flags）、fin_pubdate_max=2026-11-02（1222 FIN1203行）。
- 模拟部分明说：仓位仅占位符SIM000001（simulated=true、eps_flag=null未核实，非真实候选，原样本next_day_candidates本为空）；当前权重0.56/0.44与账本transfer -0.06/+0.06、debit=credit=0.06为漂移自洽示例（simulated=true）。
- 正例：`simulated_sample_valid errors=[]`、sleeve和=1、账本借贷/漂移自洽、占位符检查全PASS。
- 负例7个全被拒（≥3要求）：缺panic_leg、缺eps_filter、成本档0.003坏枚举、权重和1.2、账本借贷不平（credit改0.05）、nDN=12却triggered=true、带未核实标记标paper_ready。
- 汇总：`summary checks=12 fails=0 negatives=7 trials=0`；verdict行`eps_twoleg_order_schema=DEFINED ... status_blocked_unverified=True no_passing_candidate=True`。

## 未核实/边界

- 本项只定义格式：信号生成器、种子冻结、三字段真值、财报每日刷新仍缺（1222清单未在本项执行）；schema以blocked_unverified+unverified_flags承接，补齐前不得标paper_ready、不得据此生成真实候选。
- 未推仓库、未改HELPER_TODO/SUMMARY、未dispatch、不下单不动真钱；交付仅本地本目录（report.md+run.py+output.txt+schema.json+sample.json）。
