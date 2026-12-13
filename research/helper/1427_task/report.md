| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本三列 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 预演25行（eps账1＋maskA账4＋W4账20，去重24只），不计数 | 信号日2026-12-11，预演入场日2026-12-14（面板止于2026-12-11，12-14无价格） | 主板3446只（helper942冻结面板）；isST 2026-12-09..11占位False未核实；退市口径本预演未核实 | eps/maskA：入场日收盘（可交易且非封板涨停、gate above[信号日]=1），+10日收盘离场（1415冷门账口径）；W4：开盘比∈[0.960,0.970]入场，次日收盘离场 | 预演不计数：0%／0.5%／1%均未核实（ret_net_0p5pct字段留空待填） | 预演/未核实，不编收益 | 预演/未核实 | 预演/未核实 | 预演/未核实 | 预演/未核实 | 预演/未核实（无对照组收益） | 预演/未核实 | 12-14三账空表已生成且防混记校验实测通过（真实表ok＋12/12变异全抓），只预演不计数，无过线候选结论。 |

可复跑命令：`cd ~/workspace/helper1427 && python3 run.py`（生成三账csv并打印漏斗与校验；已复跑一次，output与三账sha256与首跑完全一致）。

# 1427 eps账首日字段预演

## 口径与来源
- 按1422三账校验：maskA 4只中仅 sz001234 PIT epsTTM=0.4494（pubDate 2026-10-28）>0 入eps账；sh603378（-3.3584）、sz002743（-4.1234）、sz002816（-0.0634）epsTTM≤0 剔除、只留maskA研究池账。本脚本从冻结面板（helper981 Panel＋helper942 ext面板）与 cache_fin_bs.parquet 按1422公式重算三集合并断言等于1422冻结集合（eps 1／maskA 4／W4 20），不是手抄名单。
- 字段按1415空账（leg,sym,prev_close,entry_rule,exit,status；空字段 open,open_ratio,fill,exit_price,pnl 于12-14填）扩展为统一26字段三账同构表：book,signal_date,entry_date,sym,prev_close_signal,epsTTM_PIT,eps_pubDate,in_eps,in_maskA,in_W4,entry_rule,exit_rule,status,count_flag，及12-14待填11字段 open_1214,open_ratio_1214,traded_1214,luS_sealed_1214,isST_1214_verified,fill_status,entry_price,exit_date,exit_price,ret_gross,ret_net_0p5pct，notes。
- W4行 epsTTM_PIT/eps_pubDate 故意留空（未做eps核查，防把W4预候选误记为eps候选）；eps/maskA行填PIT值。全部行 status=REHEARSAL_NOT_COUNTED、count_flag=0，12-14字段全空。

## 漏斗（output.txt 实跑）
- fin_matched=3397/3397，elig_s=2908，maskA_s=4，eps_candidates=1，eps_excluded_epsTTM_le0=3，W4_precandidates=20，gate_above_s=1，gate_above_prev=1，panic_nDN_s=12；rows_total=25，distinct_syms=24（sz001234同在eps与maskA两账，为已登记重叠；eps&W4=空，maskA&W4=空）。

## 防混记校验实测
- 真实三表：validate_tables ok=1 fails=[]；1422集合逻辑 validate_books ok=1。
- 变异12项全抓（12/12）：1422原5项（eps混入maskA名、eps缺sz001234、maskA缺1只、W4混入eps名、W4变19只）＋字段7项（count_flag改1、预填open_1214、entry_date改错、maskA内重复sym、book标签混记、in_W4标志改错、W4行填epsTTM）。校验覆盖：schema精确、行数1/4/20、账内无重复、book标签、信号/入场日期、不计数状态、12-14字段未预填、in_*标志与实际账成员一致、eps⊆maskA、两组跨账重叠须为空。

## 文件
- `run.py`：可复跑，生成三账csv、打印漏斗与校验（含变异测试）。
- `book_eps_20261214.csv`（1行，sha256 e5303000…）、`book_maskA_20261214.csv`（4行，0d81a982…）、`book_W4_20261214.csv`（20行，6e795793…）。
- `output.txt`：实跑输出（复跑一致）。

## 限制
- 预演不计数：12-14价格尚不存在于面板，入场/离场/收益字段全空，未核实，不编数字；isST 2026-12-09..11占位未核实，12-14 isST须当日核实后填 isST_1214_verified。eps离场+10收盘沿1415冷门账口径，eps账专用离场规则未核实。纸面研究，不动真钱、不下单；未推送仓库、未改HELPER_TODO.md（主代理统一处理）。
