# 2839 明日BLOCKED正式行出具检查单（2026-12-14晚预检，目标日2026-12-15周二）

## 结论先行
**今晚实测：面板止日2026-12-14、isST最新有效日2026-12-08（延段12766行isST/amount/turnover全空）、无补数目录、2824验收器实跑0/6退出码1；明日开盘前若状态不变，只出具双轨BLOCKED正式行（COLD62/2821-v1＋W4_MID/2743-v1.1，信号/code/NAV全空），不出信号不填造，formal_pass=0、纸面0/30。本单只列命令未执行入账（executed_append=0）。**

## 检查单逐项（output.txt实测，run.py流式聚合＋2824子进程实跑约37秒）
| 项 | 状态 | 证据 |
|---|---|---|
| C1 面板止日≥12-14且明日无预填行 | PASS | panel_end=2026-12-14、728日、2316429行；2026-12-15不在面板 |
| C2 isST延段覆盖（>2026-12-08） | BLOCKED | isST_latest=2026-12-08（当日3192行、isST1=140）；延段12-09/10/11/14共12766行isST_valid=0、amount/turnover非空=0 |
| C3 补数目录 | BLOCKED | `~/workspace/data-3y/supplement/`不存在，ext_fields.csv/provenance.json皆无 |
| C4 2824六项验收 | BLOCKED | 六项全FAIL、items_pass=0/6、exit=1、fail_closed=1 |
| C5 2826模板 | PASS | 19字段表头吻合、0数据行 |
| C6 2831 SAMPLE双轨行 | PASS | 2行COLD62/W4_MID、全BLOCKED、code空、SAMPLE标注齐（仅格式参照，永不入正式） |
| C7 正式台账文件路径 | BLOCKED | 2826只有模板，正式台账路径未核实；明日先确认，不存在则以模板表头新建，不得把SAMPLE改名冒充 |
| C8 明日信号出具资格 | BLOCKED | 验收未全过→只记BLOCKED正式行 |

## 明日（2026-12-15开盘前）执行顺序
1. 先实跑验收（当日状态为准，今晚结论不预填）：`cd ~/workspace/helper2821_2825/2824_isST验收器 && python3 run.py; echo exit=$?`
2. 若仍0/6（exit=1）：确认正式台账路径（C7）后，用output.txt中`CMD_TOMORROW_2`的python csv追加命令写入双轨BLOCKED正式行各1行；字段19个（row_type,track,date,signal_date,entry_date,exit_date,code,settled_n,nav_025,nav_05,nav_10,net_mean_05,win_rate,max_dd,verdict,blocked_reason,acceptance_items_pass,criteria_version,note），行内容：
   - `BLOCKED,COLD62,2026-12-15,,,,,0,,,,,,,BLOCKED,isST_missing_acceptance_0of6_fail_closed,0/6,2821-v1,formal_blocked_20261215_no_signal`
   - `BLOCKED,W4_MID,2026-12-15,,,,,0,,,,,,,BLOCKED,isST_missing_acceptance_0of6_fail_closed,0/6,2743-v1.1,formal_blocked_20261215_no_signal`
   （与2831 SAMPLE行唯一差别：note去SAMPLE换正式标注；acceptance_items_pass须填当日实测值，若非0/6不得照抄。）
3. 若验收全PASS（exit=0）：停，不得写BLOCKED行，按冻结口径自次一信号日起另议（沿2814/2824）；验收PASS≠策略过线，formal_pass仍0。
4. 写后核对：`tail -n 2 "$LEDGER"`，双轨各1行、date=2026-12-15、code空、verdict=BLOCKED；已BLOCKED行永不转正式。
5. 任一步403/429或数据异常：停手记录，不绕过、不填造。

## 纪律/未核实
只出检查单：signals_emitted=0、未执行入账、未推仓库未改TODO；纸面only不动真钱不下单。明日实际验收/补数状态、正式台账路径未核实，须当日复核；累计试验精确数未核实。
复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-2217-1214/work/out/2839_明日检查单 && python3 run.py > output.txt 2>&1`
