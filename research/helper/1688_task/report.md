# 1688 12-14冻结清单汇总：1681修复稿+1663六源+1668执行单三表合并冻结版（2026-12-13）

只记录合并，不新增判定、不宣称就绪、不报过线、不动真钱、不下单。来源：1681修复稿（本地 helper-1507-1213/1681_task/report.md）、1663六源与1668执行单v2（PAT拉仓库 research/helper/1663_task/report.md、1668_task/report.md）。逐项标来源编号；缺口/未核实原样保留；1688不改三源原文件。冲突处按1681同步改法标注（如09:32标签、print_slippage_pct限定），此为转录1681定版、非1688新判定。

## P2固定表（本项无回测，格内未核实/不适用）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（三表合并冻结清单，条目24，新增试次0；纸面样本0） | 合并日2026-12-13；冻结对象为2026-12-14纸面首日（1668） | 主板3446 v2（1663/1668）；isST止于2026-12-08，退市覆盖未核实 | 沿1668五时点+1681修正标签（09:31首分钟/09:32汇总截止）；只记录不入场 | 不适用/未核实（本项未跑） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实（纸面样本0） | 三表24条合并冻结、缺口未核实原样保留，不判定不宣称就绪，校验见output.txt |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1517-1213/1688_task && python3 run.py > output.txt 2>&1`

## 合并冻结清单（24条）

### A. 六源（来源1663，6条）

| 条目 | 源 | 本地覆盖（1663实测） | 缺口/未核实（原样保留） |
|---|---|---|---|
| S1-isST | 1663 | csv末非空2026-12-08；12-09/10/11空白3192/3192、3192/3192、3191/3191；npz含isST末2026-12-08 | 12-09~11及12-14逐日值本地缺；外部可达性未核实（未联网） |
| S2-amount | 1663 | 末非空2026-12-08（12-08仅1/3192空白）；12-09~11全空白 | 12-09~11日amount本地缺；可达性未核实 |
| S3-preclose | 1663 | csv无preclose字段；prev_close末非空2026-12-11系上一交易日close推导 | 无本地官方preclose序列、12-14值缺；除权日差异未核实；可达性未核实 |
| S4-name | 1663 | csv无name字段；本地无meta.csv/daily_bs.parquet | 无本地全宇宙name表；可达性未核实 |
| S5-auction | 1663 | 仅12-11测试产物test_mode=True、snapshot 13:29:15、主板3191行（非09:25） | 12-14 09:25快照本地无；三路线（auction.py/helper-02/HF 09:30 bar）均未验证可达，未核实 |
| S6-first_min | 1663 | 本地无首分钟产物；hf_backfill无09:31/first_min显式抽取 | 09:31首分钟价无本地数据、无显式抽取脚本；可达性未核实 |

1663执行要点原样保留：isST/amount补齐后看末日≥2026-12-11且12-09~11空白归零；fetch_bs.py与helper-02脚本字段可覆盖前五源但可达性未核实；403/429停采记录不绕过；竞价须写明source、缺失记missing不插补；首分钟无脚本则记missing_first_min不用日线价冒充；面板npz三件末日均2026-12-08。

### B. 执行单五时点（来源1668，11行；标签按1681修正处已注）

| 条目 | 时点/字段组 | 来源 | 缺口 | 补齐责任 | 降级动作 |
|---|---|---|---|---|---|
| E1-pre-62 | 盘前62：gate/MA20/above[t-1]、漏斗、candidate_codes、shuffle_order、8槽×0.125 | 1630模板/面板npz（1668） | 面板止2026-12-08、12-09~11未补；gate近似above=True +2.6414%待复核；1630冻结json本地缺失（1668） | 未核实 | gate标近似待复核；不生成不冻结名单，只记missing_reason |
| E2-pre-W4 | 盘前W4：candidate_frozen、preselected_limit/hash、prev_close、limit_price=0.97×前收、strict/rp60/涨停标记、data_status等；1681同步：新增recorder_signal_price与W4 prev_close/limit_price分列 | 1631三表（1668）；1681 R1 | isST/amount止12-08；官方preclose/name无字段；prev_close非官方除权差异未核实 | 未核实（候选fetch_bs/helper-02，可达性未核实） | PROVISIONAL、不冻结预选；isST沿用12-08仅敏感性正式禁用；只记录 |
| E3-pre-isSTamt | 盘前isST/amount/turnover逐日值（12-09~11及12-14） | 候选fetch_bs.py（1668引1663） | 本地缺；fetch_bs本地无产物 | 未核实 | 62 amt20与W4候选不可冻结；403/429停采不绕过 |
| E4-pre-namepre | 盘前name/官方preclose（12-14） | 候选fetch_bs/helper-02（1668） | 无字段无表；昨收官方性未核实 | 未核实 | name记无源；prev_close标非官方不冒充；除权口径未核实 |
| E5-0925 | 09:25竞价：auction_open/open_ratio/open_class、轨A limit_event、轨B print_inband、snapshot_status | 三路线候选（1668） | 仅12-11测试快照非09:25；口径不同均未验证可达；1653 mock此点7字段全缺（1668） | 未核实（路线/采集线未核实） | snapshot记missing不插补不用日线open冒充；记source；只记录 |
| E6-0932 | 09:31首分钟（09:32汇总截止，1681修正1668原「09:32含首分钟」标签）：first_min_price/time/source、print_event/print_fill/print_slippage_pct（print_slippage_pct按1681限定W4轨B专用） | 无已落实源（1668/1681） | 首分钟无数据无抽取脚本；1653 mock此点6字段全缺（1668） | 未核实 | missing_first_min不编价不用日线价冒充；轨B只记缺失；62无动作 |
| E7-intraday | 盘中只记录检查点：data_status/missing_reason/notes、snapshot异常标记 | 1648经1668 | 六源缺口未因盘中自动补齐，可达性未核实 | 未核实 | 不新增判定不改预选不冻结；异常写notes |
| E8-close-daily | 收盘后daily_open、snapshot_dev_pct（>0.1%记anomaly）、daily_summary漏斗计数 | 日线+09:25快照（1668） | 无09:25快照则dev/anomaly/带内计数无源 | 未核实 | 无快照记missing不编计数；校验不过不入判定样本记因 |
| E9-close-62 | 收盘后62：elig[12-14]复核、封死/替补、t收盘买入场价、离场日（+10交易日）、三成本槽位、净值与等权基准；先离场再替补再新抽；1681同步：t收盘入场价只映射62买腿close_price | 1630模板/日线（1668）；1681 R3 | elig入场日才可知；isST/amount未补候选不可冻结；前复权价未核实（1668） | 未核实 | 未冻结不记入场不生成名单；只记PROVISIONAL/missing_reason |
| E10-close-W4 | 收盘后W4：exit_date/exit_close/exit_delay_reason、gross/net_025/05/10、cum_net05_factor；1681同步：exit_close只映射卖腿close_price | 1631三表/日线（1668）；1681 R3 | 竞价/首分钟缺失则两轨成交无源；首日无成交假设（1668） | 未核实 | 无可执行成交只记缺失因；只记单槽可执行成交 |
| E11-close-recheck | 收盘后六源补齐复跑比对（1663口径） | 复跑1663（1668） | 截至12-13六源均有缺口、外部可达性未核实 | 未核实 | 逐源记missing与原因次日续记；不换口径不插补 |

1668其余原样保留：59字段可填20（含近似9）、缺39（1653 mock，经1668）；判定线沿1648预写死首日不触发（62第120交易日/40笔、W4 60日/30笔，经1668）；全程纸面不下单不动真钱不生成真实名单作推荐；改规则=新编号。

### C. 字段修复与冻结动作（来源1681，7条）

| 条目 | 定版（1681） | 1668同步改法（1681） | 残余/未核实（原样保留） |
|---|---|---|---|
| R1-signal_price | leg_date前一交易日收盘原始价；62买腿=t-1收盘、卖腿=离场日前收、W4=执行日前收；price_source必填prev_close_raw/official_preclose二选一；盘前填 | 盘前新增recorder_signal_price与W4 prev_close/limit_price分列；62不得用t收盘冒充 | 残余：官方preclose本地无字段，除权差异未核实；到源前不中途换口径 |
| R2-first_min_price | 09:31首根1分钟bar收盘或09:31:00前最后一笔，不混用不标注（1665不改）；first_min_source含来源+时间戳+bar_close/last_trade | 标签改「09:31首分钟（09:32汇总截止）」；09:32仅汇总/选股时点 | 残余：无数据无抽取脚本，12-14可得性未核实；无源记missing_first_min |
| R3-close_price | leg_date日线收盘原始价逐腿一行，角色由side+strategy_id定，notes必填entry_close/exit_close；收盘后填 | t收盘入场价只映射62买腿、exit_close只映射卖腿，禁同行兼填；轨A/B成交价不写入 | 无映射残余；前复权与原始价差异未核实不混填 |
| R4-slippage_pct | 1665公式不改：买=(first_min-auction)/auction*100、卖反号、有利记负；定性晨间代理，62腿notes必填morning_proxy；09:31后可算 | print_slippage_pct限定W4轨B专用，禁填62腿；dev_close_first_pct只记录不判死 | 残余不可消除：62收盘真实滑点/冲击未实测未核实；中位≤0.15%不证明真实滑点≤0.15% |
| F1-freeze-v3 | 1668按四条同步改法出v3或附注页，旧v2不静默改写、改动留痕 | — | 由谁出未核实（1681） |
| F2-freeze-recorder | 1672记录器20字段名不变；填表纪律新增price_source二选一、first_min_source含时间戳、notes必填entry/exit_close与morning_proxy | — | 真实记录路径与填写人未核实（1681） |
| F3-freeze-change | 冻结后改任一定义=新编号新试验；数据源未就绪腿记missing、不判定 | — | 映射错位4→0（1681 checks 23/23）≠数据源就绪，残余3项明标 |

## 未核实（合并保留，不新增证据）

六源外部可达性、baostock/通达信7709/新浪spot在12-14可用性与限速、昨收与官方preclose除权差异、helper-02测试parquet列内容、HF 1min末日、isST在12-09~11变化（1663/1668）；六源补齐责任线/cron分工、09:25竞价路线、首分钟脚本补齐时点（1668）；官方preclose到源时间、首分钟/竞价12-14可达性、记录路径与填写人、1668 v3执行人（1681）——均未核实。

## 结论

冻结清单合并完成：1663六源6条+1668五时点11行+1681修复/冻结7条共24条逐项标源，缺口与未核实原样保留、1681标签修正已标注，只记录不判定、不宣称就绪。
