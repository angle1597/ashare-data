# 4818 评分板首采后交叉（续4689/4703）

## 机制为何
评分板复制结论（既有记录，未在本项重测）：评分作买信号已证伪、只作排除——首板/候选评分<60剔除。机制上低分对应封板质量/五维弱项，交叉的价值是把当日候选里低质项挡掉，而不是从高分里选买点。因此本项只做「<60排除台账 × 当日候选」交叉：台账缺失/过期/未到窗时若放行，等于用未核实数据选股，故 fail-closed、paper-empty、不替补（不拿昨日榜或其它名单顶替）。09:00–09:25 为首采窗，09:25 后才可交叉；本轮 06:12（Asia/Shanghai，脚本输出）未到窗，预期今日台账 0 行。

## P2 固定表
| 项目 | 内容 |
|---|---|
| 项目 | 4818 评分板首采后交叉（续4689/4703）：09:25后核<60排除台账与当日候选交叉，0行 fail-closed，评分只作排除不作买信号 |
| 数据 | 本地只读扫描 `~/workspace`（max_depth=6，scanned_files=34157）；台账候选文件=6（均为旧 scoreboard 研究文件：424_scoreboard_top1.* 与 topic-scoreboard-*.md，非今日台账）；ledger_lines_checked=170，unreadable=0，today_ledger_rows=0。深度>6或异名台账未核实；榜单本身（09:00更新版）未采集、未核实 |
| 漏斗 | today_ledger_rows=0 → lt60_exclusion_rows=0 → daily_candidates_in=0 → excluded_by_lt60=0 → surviving_candidates=0 → substitute_picks=0（不替补） |
| 成本0.25% | NA（无交易，脚本输出 cost_0.25pct=NA_no_trades） |
| 成本0.5% | NA（无交易） |
| 成本1% | NA（无交易） |
| 两段 | NA（无交易/无样本，不造数） |
| 对照 | NA（无候选进入交叉，无对照组可比） |
| 分半 | NA（无过线候选，不跑代码末位奇偶分半；不换分半、不扫阈值） |
| formal_pass | 0 |

## 判定
- now_shanghai=2026-12-16 06:12:56 CST，pre_0925_window=1。
- verdict=FAIL_CLOSED_PRE_WINDOW；paper_state=paper-empty；score_role=exclusion_only_lt60_not_buy_signal。
- 后续：09:25 后重跑本脚本——若 today_ledger_rows 仍为 0，判定自动转为 FAIL_CLOSED_ZERO_ROWS；若有今日行，verdict=READY_TO_CROSS，再按 <60 排除交叉（仍不作买信号）。统一标准（主板/含退市/点时isST缺失fail-closed/T+1/涨跌停/成本/周t/两段/对照）在有真实候选与交易时才适用，本轮无样本全部 NA。
- 数字均取自 output.txt（run.py 真实运行输出）；未核实项已在表内标注。不推送、不改 TODO、不动真钱。
