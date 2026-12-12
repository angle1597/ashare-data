# 874 870未核实P1/P3/P4/P5仓库路径定位：列目录定位真实路径后逐格裁定

## P2 固定表

| 项 | 值 |
|---|---|
| 样本数 | 4项（P1/P3/P4/P5）；仓库版定位4/4（status200），未核实0项；零参数搜索（试次=0，判定规则与854/870同口径写死） |
| 区间 | 仓库版拉取于2026-12-12本轮；870报告（本地helper-1737/870_item）为前置 |
| 宇宙与ST/退市口径 | 不适用——查报告表头不查股票；真实路径P1=research/helper/P1_frozen_rules/report.md（sha04845a0b34e5）、P3=research/helper/P3_pre2021_oos/report.md（sha9f19b0aae6f0）、P4=research/helper/P4_lookahead_audit/report.md（shac4f383a49209）、P5=research/helper/P5_tenx_check/report.md（shaa73a45f90b9e），目录名取HELPER_TODO头部P1-P5行尾括号注 |
| 入场与离场时点 | 不适用——非回测；判定只看表头区（开头至行首「可复跑」行，缺则前60行）markdown表格13格关键词+值非空，与854/870同口径 |
| 成本0.25%/0.5%/1%三列 | 不适用——非回测无成本；成本格是被查格：P1有、P3/P4/P5缺（见下） |
| 终值中位p10p90 | 不适用——非回测无终值；裁定计数：合规0项、不合规4项（P1缺1格、P3缺9格、P4缺13格、P5缺10格）、未核实0项 |
| 最大回撤 | 不适用——非回测无净值曲线 |
| 两段2021-23/2024-26 | 不适用——非回测；两段格P1有、P3/P4/P5缺 |
| 逐年 | 不适用——非回测；逐年格P1有、P3/P4/P5缺 |
| 按周等权t值 | 不适用——非回测无周收益；按周格P1有、P3/P4/P5缺 |
| 对照组及差值t | 对照=870本地版缺格清单；仓库版缺格与之逐格一致4/4项，且仓库版与870本地副本逐字相同（identical_to_870_local=True×4），无t值（确定性文本审计） |
| 滚动样本外 | 不适用——一次性文本审计无参数拟合；滚动样本外格4项全缺 |
| 结论一句 | P1/P3/P4/P5四项仓库路径全部定位（870试探缩写目录名故404，真名在HELPER_TODO P1-P5行尾），仓库版裁定P1缺1格、P3缺9格、P4缺13格、P5缺10格，合规0项，870未核实解除且其本地模式裁定成立，无过线候选。 |

可复跑命令：`python3 run.py > output.txt 2>&1`（工作目录即本目录；只读同目录inputs/下本轮PAT拉取响应与870本地副本，来源路径与sha写在run.py文件头；输出原样见同目录output.txt）

## 定位与逐格裁定（数字从output.txt复制）

870为何404：试探的是P1_frozen/P3_oos/P4_audit/P5_tenx等缩写猜测名；真目录名写在HELPER_TODO头部P1-P5各行行尾括号（P1_frozen_rules/P3_pre2021_oos/P4_lookahead_audit/P5_tenx_check），按真名get-file四项全status200。

| 项 | 真实仓库路径 | status/sha | 仓库版合规 | 缺格 | 与870本地版 |
|---|---|---|---|---|---|
| P1 | research/helper/P1_frozen_rules/report.md | 200/04845a0b34e5 | 12/13 | 滚动样本外（1格） | 逐字相同，缺格一致 |
| P3 | research/helper/P3_pre2021_oos/report.md | 200/9f19b0aae6f0 | 4/13 | 样本数/宇宙/入离场/成本三列/两段/逐年/按周t/对照组/滚动样本外（9格） | 逐字相同，缺格一致 |
| P4 | research/helper/P4_lookahead_audit/report.md | 200/c4f383a49209 | 0/13 | 13格全缺（表头是字段审计表，无P2固定表） | 逐字相同，缺格一致 |
| P5 | research/helper/P5_tenx_check/report.md | 200/a73a45f90b9e | 3/13 | 样本数/宇宙/入离场/成本三列/终值/两段/逐年/按周t/对照组/滚动样本外（10格） | 逐字相同，缺格一致 |

计数：定位4/4、合规0、不合规4、未核实0。854正文称P3/P5合规错误（仓库版实证缺9/10格）；P1缺滚动样本外、P4全缺与854正文一致。

## 边界

- 关键词判定同854/870：不验数值与值格质量（如P1多格写「见P2/P3/未核实」仍计有格）。
- 本地交付未push、未改HELPER_TODO与他人report；inputs/含本轮拉取原始响应（P*_getfile.json）、提取正文（P*_report.md）与870本地副本（local_P*_report.md）。
