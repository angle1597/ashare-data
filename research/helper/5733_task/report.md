# 5733 09:32 留痕写入方与真查联调副本干跑：5728 写入产物对 5723 真查判定全分支联调 mock（只副本不武装不真抓不写源账本）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 联调 mock 干跑项，无新样本。checks=40，passed=40/40（正例 3：武装 mock 写→武装+退出真查符合预期/二次写拒绝字节保留仍符合预期/源账本 SHA 不变；负对照与分支 37）；纸面 62/548/632 各 0/30，滑点计入 0 腿 |
| 区间 | 干跑模板日 2026-12-17 09:32（Asia/Shanghai）；前置 5728 写入方最小设计、5723 真查判定分支（两份 report.md+run.py 已用 PAT helper 拉取核对字段，2026-12-17） |
| 宇宙与 ST/退市口径 | 沿既有：主板、PIT isST、含退市；isST/amount 缺口未关闭（沿 5713/5718/5723/5728），ledger62 预期仍 REJECT 未武装 |
| 入场与离场时点 | 本项不产生入场/离场；锚联调时序：写入方状态门/校验→原子 create-once 或拒绝不创建→文件系统状态（present/lines）→5723 decide(state,present,lines,writer_exited,trading) 全分支 |
| 成本 0.25%/0.5%/1% | n/a（联调干跑，不跑回测） |
| 终值中位 p10 p90 | n/a（无收益序列） |
| 最大回撤 | n/a |
| 两段 2021–23/2024–26 | n/a |
| 逐年 | n/a |
| 按周等权 t | n/a |
| 对照组及差值 t | n/a（对照为写入产物×真查状态分支 vs 负对照，见下） |
| 滚动样本外 | n/a（纸面 0/30，无真 OOS） |
| 结论一句 | 联调副本 mock（本项未武装、未部署、未真抓）：5728 写入方产物仅在「武装 mock 写成功+真查武装+写入方已退出+交易日」一格判「符合预期 fail-closed」（C06/C08 grep 退出码 (0,1)、恰 4 行逐字合 5713 模板、无 tmp 残留），其余全分支与 5723 核对表一致——写入方拒绝≠真查通过（武装+退出后缺席判异常、未武装缺席判未武装 fail-closed 不升级、状态/日历/退出未知两侧均未核实/NO-GO、写后篡改与预存未知文件判异常、link 前崩溃孤儿 tmp 不被误判合规）；副本干跑 40/40，源账本 SHA 前后不变，formal_pass=0 |

可复跑命令：`cd research/helper/5733_task && python3 run.py > output.txt`（本地实跑 exit=0；run.py 只写临时副本目录、源账本仅读 SHA，不联网、不写源文件、不武装、不真抓、不下单；输出确定性，无当前时间戳。mock 中 `armed_declared=True` 仅为模拟参数，不构成武装宣布）。

formal_pass=0（联调干跑项，不涉及过线候选、不跑五线/分半、不过线、不下单、不动真钱、纸面 0/30 不变）。

## 联调接线（run.py FLOW 行）

`write_trace(root, clock_hhmm, writer_id, armed_declared, trading_day, rows) -> (status, detail)`（5728 接口，四路 ledger62/slip/548/632、verdict 冻结 REJECT/REFUSE/HOLD/HOLD、字段 appended/today_row/counted/counted_sum/measured_today=0、paper=0/30、exit=none 逐值钉死，tmp+fsync+`os.link` 原子 create-once）→ 读回文件系统状态 `(present, lines)` → `decide(state, present, lines, writer_exited, trading)`（5723 分支）+ `grep_exits` C06/C08 退出码模拟 + `check_command` 命令卫生。关键联调语义：写入方 `refused` 只说明没写，真查判定由状态×文件状态决定，两侧结论不可互相替代。

## 副本联调结果（output.txt SCENARIO 行，40/40）

- 正例（3）：武装 mock 写完整 4 行→武装+退出真查「符合预期 fail-closed」、grep (0,1)、逐字合模板、目录仅 canonical 文件；二次写拒绝 `preexisting_preserve_evidence`、原字节不变、真查仍符合预期；四源账本（5611/5630/5631）SHA 前后不变。
- 好文件×错状态（7）：同一合规产物在写入方未退出/退出未知/状态未知/日历未知判「未核实/NO-GO」，未武装/READY/非交易日判「异常」——产物合规不能反推状态合规。
- 写后篡改（7）：counted=1、note=armed=True、截断 2 行、多第 5 行、旧日期内容、verdict 翻 PASS、空文件，武装+退出真查全判「异常」。
- 写入拒绝×真查（12）：未武装/非交易日/错写入方/09:31/09:40/verdict 翻转 rows/counted=1 rows/危险 note rows/slip 缺 exit rows/paper=1/30 rows 共 10 例拒绝且不创建任何文件（grep (2,2)），其中武装+退出真查判「异常」8 例（错写入方/时钟×2/rows 缺陷×5）、未武装与非交易日各判「未武装 fail-closed」；另坏 rows 拒绝后未武装真查不升级为符合预期、READY 真查判「READY 待父级武装」。
- 状态未知两侧（2）：武装未知/日历未知，写入方「未核实/NO-GO」不创建文件，真查同判「未核实/NO-GO」。
- 崩溃与预存（4）：link 前崩溃目标缺席仅孤儿 tmp，武装+退出判「异常」、未退出判「未核实/NO-GO」；预存未知写入方文件拒绝保留字节，未武装/武装真查均「异常」；预存逐字合规文件写入方仍拒绝、真查内容判符合预期——但来源（是否唯一写入方所写）真查无法证明，未核实。
- 命令卫生（5）：canonical C06 命令合规；占位 `<TRACE_FILE>` 判「未核实/NO-GO」；`sed -i`/错日期路径/重定向写 trace 判「异常」。

## 未核实与边界

- 父级是否已武装/宣布、实际写入方身份与权限、canonical 目录 `research/helper/trace/` 是否已建及权限、当日是否交易日、写入时间容差、孤儿 tmp 处置、预存合规文件的写入来源、当日 09:32 实际留痕是否存在：未核实。本项为副本联调建议，未部署、未武装；联调通过不等于可武装，武装仍须 5718 十门全绿+父级宣布。
- 本项只交付本地三文件，未推仓库、未改 HELPER_TODO/DAILY、未写任何源账本、未联网抓行情、未下单；output.txt 为 run.py 实际输出。
