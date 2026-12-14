# 2838 强证据线入账字段（2026-12-14）

## 结论先行
**2833 强证据线（30笔净均≥0.0150 或胜≥20/30；50笔净均≥0.0116 或胜≥32/50，净均线为 sd=0.05 假设下 p<0.05 级）已并入台账模板为 7 个可选字段（原 2826 的 19 字段顺序/命名零改动、尾部追加至 26 字段），查判报告新增「强证据（只记录）」栏与 verdict 分列；维持/退役判据（2821-v1 / 2743-v1.1）阈值零改动，STRONG 不等于过线、NOT_STRONG 不触发退役，formal_pass=0、纸面 0/30。**

## 新增可选字段（命名沿 2826 蛇形风格；全部可空，旧行/旧脚本读前 19 列不受影响）
| 字段 | 类型 | 填写规则 |
|---|---|---|
| `strong_evidence_n` | int/空 | 仅 MILESTONE 行填，须等于 `settled_n`；强线仅定义于 30/50 |
| `strong_evidence_net_mean` | float/空 | 该里程碑净均快照（与 `net_mean_05` 同值复记，便于独立查判） |
| `strong_evidence_net_mean_line` | float/空 | 2833 线：30笔 0.0150、50笔 0.0116 |
| `strong_evidence_wins` | int/空 | 胜场数（0≤wins≤n）；与 win_rate 互校 |
| `strong_evidence_wins_line` | int/空 | 2833 线：30笔 20、50笔 32（二项精确 p<0.05） |
| `strong_evidence_sd_assumption` | float/空 | 净均线假设 sd=0.05（真实 sd 未核实，2833 原文） |
| `strong_evidence_flag` | STRONG/NOT_STRONG/NA/空 | n∈{30,50} 且净均或胜场任一达线→STRONG，否则 NOT_STRONG；n∉{30,50}→NA 或空；BLOCKED/SETTLED 行留空 |

注：净均线与胜场线同源（同一批交易），任一达线记 STRONG，不叠加计证据强度（2833 原文）。模板文件 `ledger_template_v2.csv`（表头 1 行、0 数据行、不填造记录）。

## 查判报告格式样例（SAMPLE，非纸面记录）
```
[SAMPLE] 查判报告 W4_MID 里程碑 n=30  criteria_version=2743-v1.1
  NAV(0.25/0.5/1%)=1.18/1.15/1.09  net_mean_05=0.0060  win_rate=0.567(17/30)  max_dd=-0.20
  verdict=RETAIN            ← 仅由 2743 冻结阈值判定（NAV≥1.10、净均>0.003、胜率≥0.50、回撤>-0.35、NAV@1%>1.00）
  强证据(只记录)=NOT_STRONG ← 净均0.0060<0.0150 且 胜17<20（2833线, sd=0.05假设）；不改 verdict、不报过线
[SAMPLE] 同上但 net_mean=0.0160、胜19/30 → verdict 仍按 2743 判，强证据=STRONG（净均达线）；
         含义仅为「独立新数据达 p<0.05 级」记录，formal_pass 仍=0，是否升级另行预注册裁决。
```
字段表与样例行校验见 `run.py` 夹具（SAMPLE 标注、非纸面记录）。

## 判据零改动对照（2826 报告原文数值）
- COLD62=2821-v1：早退役 NAV≤0.70@10/0.65@20/0.60@40；维持 @30≥1.30、@50≥1.35。
- W4_MID/W4_ALL=2743-v1.1：早退役 ≥10笔 NAV≤0.80 或 ≥15笔近15笔≤0.85 连续查；维持@30 NAV≥1.10 且净均>0.003 且胜率≥0.50 且回撤>-0.35 且 NAV@1%>1.00；@50 NAV≥1.20 等（2826 原文「等」之后细节未在本项展开，未核实部分不补造）。
- `run.py` 中 verdict 判定函数 `retain30_w4` 不接受 strong flag 入参，翻转 flag 结果不变（自检输出）。

## 自检结果（output.txt）
- `orig19_prefix_unchanged=True`、总字段 26、模板数据行 0；空表校验 `[]`；SAMPLE 夹具（全空/NOT_STRONG/STRONG/胜场线STRONG/NA@10）校验 `[]`；不一致 flag 被拦截；`criteria_unchanged_vs_2826=True`；`ALL_CHECKS_PASS formal_pass=0`。

## 纪律
只记录不改维持/退役判据；纸面 only、不动真钱不下单；真实单笔 sd 未核实。累计试验精确数未核实。
可复跑：`python3 run.py > output.txt 2>&1`（在交付目录内）
