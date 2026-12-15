# HELPER_TODO 4856：62台账v2与548/632二十八列对齐核对（续4851/4836，只核对不入账）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周t | 对照组 | 滚动OOS | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 真实腿0（62/548/632纸面均0/30）；字段核对20对28 | 无真实区间（规格核对） | 未核实/HOLD（不测收益；点时isST位仅62v2有、28列缺，见缺口G1） | 无真实入场/离场，未入账 | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 未核实/HOLD | 62v2二十字段与548/632二十八列共享11（覆盖11/20、11/28），缺口共27项（含candidate枚举冲突1），只核对不入账、纸面0/30、formal_pass=0 |

数字全部取 `output.txt`（`python3 run.py` 真实运行，exit=0，`ALL_ASSERTIONS=PASS`）；表头逐字取4851（62v2二十字段，sha256 `4d2594b2…8a`）与4836（548/632二十八列，sha256 `08ed4232…9d`，全值见output）。统一标准（主板/含退市/点时isST fail-closed/T+1/涨跌停/成本/按周t/两段/对照组）本项只作字段口径核对、不测收益，收益相关项全部未核实/HOLD；无策略结论，未做五线/代码末位奇偶分半，`formal_pass=0`。

## 计数总览（脚本输出）

- 并集37字段；同名共享11且全部同位（前11列逐列相同，`shared_diff_position=0`），其中语义完全一致10、`candidate` 枚举冲突1。
- 覆盖率：62v2被28列覆盖 11/20=0.5500；28列被62v2覆盖 11/28=0.3929。
- 62独有9（无对应5＋仅部分等价4）；28列独有17（无对应12＋仅部分等价5）；缺口合计27项（含枚举冲突1）。

## 逐项映射表（20字段 → 28列）

| # | 62v2字段 | 28列去向 | 类别 |
|---|---|---|---|
| 1–10 | date,code,direction,signal_price,p0927,p0932,fill_price,slippage_pct,sealed_deferred,downgrade_mark | 第1–10列同名同位 | EXACT（4825核心，滑点百分点/不利为正/封板NA/>0.15标记口径两边一致） |
| 11 | candidate | 第11列同名同位 | CONFLICT：62枚举只含62，548/632模板枚举548\|632不含62，不得互套（4851已拒套用） |
| 12 | point_in_time_isST | 无 | NONE |
| 13 | p0927_time | 无 | NONE |
| 14 | p0927_source | 仅note自由文本 | PARTIAL |
| 15 | p0932_time | 无 | NONE |
| 16 | p0932_source | 仅note自由文本 | PARTIAL |
| 17 | fill_time | 无（buy/exit_date仅日期粒度） | NONE |
| 18 | fill_source | 仅note注明代理 | PARTIAL |
| 19 | fill_is_proxy | 仅note注明，无显式0/1 | PARTIAL |
| 20 | ledger_header_version | 无 | NONE |

## 逐项映射表（28列 → 62v2）

| # | 28列 | 62v2去向 | 类别 |
|---|---|---|---|
| 1–10 | 4825核心十列 | 第1–10字段同名同位 | EXACT |
| 11 | candidate | 第11字段 | CONFLICT（同上） |
| 12 | signal_pub_date | 无（62信号日语义未核实） | NONE |
| 13 | stat_date | 无（548季报专属） | NONE |
| 14–15 | eps_prev,eps_ttm | 无（548专属审计，62不适用） | NONE |
| 16 | buy_date | 无往返键 | NONE |
| 17–18 | pos60_prev,ret20_prev | 无（548门审计；62门字段未核实） | NONE |
| 19 | prev_close | signal_price仅审计，映射未在62声明 | PARTIAL |
| 20 | open_paper | fill_price＋fill_source声明，无专列 | PARTIAL |
| 21 | shares_paper | 无（62股数/仓位口径未核实） | NONE |
| 22 | exit_date_paper | 无往返配对列 | NONE |
| 23 | exit_close_paper | fill_price＋fill_source声明 | PARTIAL |
| 24–25 | slippage_buy_bps,slippage_sell_bps | 无bps列，只存百分点；旧bps分母/符号未核实，不得/100直入 | NONE |
| 26 | net_ret | 无（62收益口径未核实/HOLD） | NONE |
| 27 | status | sealed_deferred仅覆盖deferred一态 | PARTIAL |
| 28 | note | 结构化source/proxy列替代，无自由文本列 | PARTIAL |

## 缺口清单（按入账风险排序，只列不补）

- **G1 点时isST**：28列无 `point_in_time_isST`，548/632首笔入账无法fail-closed留痕；62v2已补，28列须尾部追加或声明等价位，否则ST口径不可机检。
- **G2 candidate枚举＋表头版本**：三候选共用前11列但枚举互斥、28列无 `ledger_header_version`，行数据脱离文件后无法区分20列/28列版本与候选归属；合并台账前必须先解。
- **G3 fill代理/来源结构化**：28列靠note自由文本记p0932代理与来源，无 `fill_is_proxy/fill_source/fill_time`，事后不可机检区分真实成交与代理（4825旧缺陷在28列仍在）。
- **G4 时点/来源标签**：28列无p0927/p0932的time/source位，09:27/09:32口径仅靠列名约定，源漂移不可审计。
- **G5 往返配对键**：62v2无 `buy_date/exit_date_paper`，一行一腿无candidate+code+buy_date配对键，买卖腿配对与往返收益（亦无 `net_ret/shares_paper`）口径未核实。
- **G6 bps双存**：28列bps列在62v2无对应，且旧bps语义未核实（4836原状）；跨台账搬运滑点只能用 `slippage_pct` 百分点重算，禁止bps/100直入62。
- **G7 548专属审计列**：signal_pub_date/stat_date/eps_*/pos60_prev/ret20_prev共7列62不适用，属候选专属而非缺陷；但62自身信号/门审计字段未核实，不得借用548列名充数。
- **G8 status/note**：62以sealed_deferred＋结构化source替代，open/closed状态与自由备注无位；如需跨候选统一状态机须另行冻结。

## 边界

只核对不入账：未改4851/4836任何规格、未建/未改真实台账、未收到真实首笔，`booked_real=0 paper_62=0/30 paper_548=0/30 paper_632=0/30 check_only=1 formal_pass=0`；不改HELPER_TODO（由父任务处理）。缺口G1–G8仅清单化，补列须尾部追加并另项冻结，不得重排既有列序。

## 结论

一句：62台账v2二十字段与548/632二十八列对齐核对完成（共享11同名同位、覆盖11/20与11/28、62独有9/28列独有17、缺口27项含candidate枚举冲突1，G1点时isST与G2枚举/版本为入账前必解项），只核对未入账、纸面0/30、formal_pass=0。
