# 1492 12-14三账审计边界探针语义裁定干跑

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成场景23（基线1+合法14+边界探针4+漏报孪生4），裁定4语义 | 不适用（离线合成干跑，无行情区间） | 不适用（pick/paper/audit三账合成日志，非股票宇宙，ST/退市不适用） | 不适用（无入场离场，pick_n=0） | 不适用（无交易，orders=0） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 现规则为对照：合法14组误报0、探针4/4全标记；放宽变体漏报孪生4/4放行（差值t不适用） | 不适用（无样本外，12-14实日志未核实） | 四语义现规则全标记、合法14组0误报，裁定仅建议待批、规则未改、无过线 |

可复跑命令：`python3 ~/workspace/helper1490_1494/out/1492_task/run.py`（自包含离线合成，输出即 output.txt；real_fetch=0）

## 来源与口径

- 输入：`/tmp/helper1490/1487_output.txt` 与 `1487_run.py`；审计规则 `audit()`、基线、合法14组、B01–B04四探针原样继承（1487 又原样复用 1482 规则，run.py 头注已注明）。
- 只干跑不实抓：未抓 12-14 实日志，真实写入端是否采用任一语义全部**未核实**；裁定只是建议待批，`rules_adopted=0`，现规则一行未改。放宽变体 `audit_relaxed()` 仅用于量漏报风险，不作为已采纳规则。
- 试验计数：场景运行23（基线1+合法14+探针4+漏报孪生4），语义裁定4，放宽变体4；无参数搜索、无选股、无下单。

## 四语义判定表

| 语义（探针） | 当前规则违规码 | 若采纳需改哪条规则 | 改后误报风险 | 改后漏报风险 | 裁定建议 |
|---|---|---|---|---|---|
| 预留seq迟写（B01，物理序1,3,2） | `seq_out_of_order` | seq集合连续时豁免物理序检查 | 仅当写入端真预留seq时才降误报，未核实 | 重排/事后补插与预留迟写不可区分，物理序是审计核心证据；且已有合法替代L01（迟到用新seq） | **不采纳**，除非实日志证明预留协议（如预留时刻凭证） |
| 轮转段seq101起（B02） | `seq_gap,seq_start_not_1` | 起始锚点由1改为段首seq，连续性按段内计 | 仅当写入端真轮转时才降误报，未核实 | 无段清单锚点（上段尾hash/段首声明）时，删头1–100与轮转不可区分 | **待12-14实日志证据**，且须附段清单锚点才可条件采纳 |
| 重试落账同idem（B03） | `duplicate_append_idem` | 对attempt标记条目豁免idem唯一 | 仅当写入端真以同idem落账重试时才降误报，未核实 | 重复执行可伪装成attempt标记，幂等防重失效；合法替代是新attempt idem引用原条目（类L11） | **不采纳**，重试落账应新idem+ref原条目 |
| 哨兵seq0（B04，GENESIS） | `seq_gap,seq_start_not_1` | 允许seq1前单个seq0 GENESIS哨兵 | 仅当写入端真发哨兵时才降误报，未核实 | 伪造genesis可重锚哈希链；四者中风险最低（严格限定单个、payload=GENESIS、ref=None时），但空账L02/L03已合法、哨兵无增量信息 | **待12-14实日志证据**（条件采纳候选，严格限定形态） |

## 干跑验证（数字原样复制 output.txt）

- 基线：`BASELINE1492 entries=7 violations=[] ok=1`
- 合法14组：`legal_scenarios=14 legal_false_positive_scenarios=0 legal_false_positive_codes=0`（逐组 false_positive=0，见 output.txt LEGAL1492 行）
- 边界探针：`boundary_probes=4 boundary_flagged=4`；B01=`seq_out_of_order`，B02=`seq_gap,seq_start_not_1`，B03=`duplicate_append_idem`，B04=`seq_gap,seq_start_not_1`，与1487原样一致。
- 漏报孪生：`leak_twins=4 leak_current_flagged=4 leak_relaxed_pass=4`——每个放宽变体都放行其恶意孪生（重排补插/删头截断/重复执行伪装/伪造genesis）。注：B01–B03孪生与探针同构、由构造不可区分，这正是漏报风险的论证方式，不是独立实证；B04孪生为伪造genesis+改写seq1。
- 汇总：`SUMMARY1492 baseline_ok=1 legal_scenarios=14 legal_false_positive_scenarios=0 legal_false_positive_codes=0 boundary_probes=4 boundary_flagged=4 adjudicated=4 leak_twins=4 leak_current_flagged=4 leak_relaxed_pass=4 rules_adopted=0 real_fetch=0 pick_n=0 orders=0`

## 结论

现规则保持不动：四探针全标记、合法14组0误报；B01/B03建议不采纳（均有合法替代写法），B02/B04待12-14实日志证据（未核实）再议，任何采纳须先批。无过线候选，只写本地文件，未推仓库、未改 HELPER_TODO。
