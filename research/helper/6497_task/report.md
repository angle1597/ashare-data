# HELPER 6497 top20容量首板线收口判定

| P2 固定表 | 内容 |
|---|---|
| 样本数/区间/宇宙 | 实查本地 ~/workspace/6*_task/report.md 共411份（排除本项6497）；标题含top20/容量首板相关67项，其中500日（2024-11-18~2026-12-08）分母系列49项（6192…6492）；本项不新跑收益回测 |
| 入场离场/成本三列/终值中位p10p90/回撤/两段/逐年/周t/对照/滚动OOS | 未核实（相关67项中含前瞻收益验证0项：64项明示未验收益，另3项6087/6092/6102为描述/分母/预注册，均无可执行终值/中位收益/hit/对照收益数字） |
| 结论一句 | top20容量首板线67项全为分母构成/描述、前瞻收益证据0项，降级观察并停止分母比例续写,formal_pass=0（6497_task） |

机制复述：容量首板梯队买盘延续才可能捕捉十日大涨——该机制至今只有分母构成（容量首板占首板/涨停样/主板池等比例）证据，无一分钱前瞻收益证据，分母比例再细也不能证明能买、能赚。判定：降级观察，停止分母比例续写（不再新增同类构成项）。

重开条件（唯一前瞻判别，须先预注册冻结再测，未跑、未核实）：入场=T日容量首板（沿用既有≥10亿口径）信号、T+1开盘入场（封板不可买跳过，T+1可执行口径）；离场=T+10收盘（十日目标）唯一冻结、不扫持有期；成本0.5%（另报0/1%敏感性仅作附带）；对照=同日非容量首板与主板等权；分半=代码末位奇偶、每半单独五线判定，两半全过才报过线候选，任一半不过降级观察、不换分半、不扫阈值救活。预注册未冻结前不得以任何新分母项代替收益验证。

计数口径：前瞻收益证据=含数字的终值/hit/对照收益/中位收益/中位终值行且非「未核实/未验」、非P2表头模板行；描述性中位（只/日、成交额、事后赢家涨幅）不计。样例编号见 output.txt。

可复跑：`python3 ~/workspace/6497_task/run.py`（exit=0），输出存同目录 output.txt。

```text
scanned_report_md 411 related_top20_or_capacity_firstboard 67
related_500d 49 sample_500d 6192,6197,6202,6207,6212...6472,6477,6482,6487,6492
forward_return_evidence 0 samples none
denominator_only_explicit_unverified_return 64 sample 6107,6112,6117,6122,6127...6472,6477,6482,6487,6492
other_descriptive_or_prereg_no_forward 3 samples 6087,6092,6102
denominator_or_descriptive_total 67
criteria: numeric terminal/hit/control/median-return line, not negated, not P2 header; descriptive medians excluded
decision: no forward-return evidence -> downgrade to observation, stop denominator-ratio continuation
reopen_only_if: preregistered single forward test (entry/exit/cost0.5%/control/code-last-digit odd-even split-half, five-line + both halves) before any new denominator item
formal_pass=0
```
formal_pass=0。
