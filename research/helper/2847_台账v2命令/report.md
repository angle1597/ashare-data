# 2847 台账 v2 生成命令升级（2026-12-14）

## 结论先行
**2841 的 G1/G2 已修复并在临时副本干跑验证：2839 CMD2 升为 26 字段 writer 后双轨 BLOCKED DRYRUN 行各 26 列（新 7 字段全空、校验 0 错）、旧 19 字段行补 7 空兼容过校验，flag-only STRONG（只有 flag、无净均/胜场数值）被收紧校验拒绝而完整 STRONG 行通过，DRYRUN 行不入正式台账，formal_pass=0、纸面 0/30。**

## 背景口径（输入原件）
- 19 字段 = 2826 模板（`row_type,track,date,signal_date,entry_date,exit_date,code,settled_n,nav_025,nav_05,nav_10,net_mean_05,win_rate,max_dd,verdict,blocked_reason,acceptance_items_pass,criteria_version,note`）；26 字段 = 2838 v2，前 19 同序零改动、尾追加 7 个 `strong_evidence_n/net_mean/net_mean_line/wins/wins_line/sd_assumption/flag`（强线 2833：30 笔净均 ≥0.0150 或胜 ≥20、50 笔 ≥0.0116 或胜 ≥32，sd=0.05 假设，只记录不改判据）。
- G1（2841）：2839 `CMD_TOMORROW_2` 仍 19 字段 writer，追加到 v2 表头下成短行、新 7 读出 None。
- G2（2841）：MILESTONE@30 只填 `strong_evidence_flag=STRONG`、其余 6 空，2838 校验 `[]` 放行，无 n/净均/胜场可核对。
- 本项只修 G1/G2；G3（正式台账路径与表头版本）仍未核实，干跑按 v2 表头临时副本预演，不建、不写正式台账。

## 升级后命令原文（DRYRUN 干跑版，run.py 原样执行验证，exit=0）
```bash
LEDGER=<临时副本csv路径>  # DRYRUN干跑: 只写临时副本, 不入正式台账; 表头须先为26字段v2
python3 - "$LEDGER" <<'PY'
import csv,sys; F=['row_type', 'track', 'date', 'signal_date', 'entry_date', 'exit_date', 'code', 'settled_n', 'nav_025', 'nav_05', 'nav_10', 'net_mean_05', 'win_rate', 'max_dd', 'verdict', 'blocked_reason', 'acceptance_items_pass', 'criteria_version', 'note', 'strong_evidence_n', 'strong_evidence_net_mean', 'strong_evidence_net_mean_line', 'strong_evidence_wins', 'strong_evidence_wins_line', 'strong_evidence_sd_assumption', 'strong_evidence_flag']
rows=[dict(zip(F,r.split(','))) for r in ['BLOCKED,COLD62,2026-12-15,,,,,0,,,,,,,BLOCKED,isST_missing_acceptance_0of6_fail_closed,0/6,2821-v1,DRYRUN_2847_not_in_formal_ledger_no_signal,,,,,,,', 'BLOCKED,W4_MID,2026-12-15,,,,,0,,,,,,,BLOCKED,isST_missing_acceptance_0of6_fail_closed,0/6,2743-v1.1,DRYRUN_2847_not_in_formal_ledger_no_signal,,,,,,,']]
assert all(len(r)==26 and r['code']=='' and r['verdict']=='BLOCKED' and 'DRYRUN' in r['note'] for r in rows)
with open(sys.argv[1],'a',newline='',encoding='utf-8') as f: csv.DictWriter(f,fieldnames=F).writerows(rows)
PY
```
与 2839 CMD2 的差别：`F` 由 19 升 26 字段、每行尾补 7 个逗号（新 7 全空）、断言加 `len(r)==26` 且 note 须含 DRYRUN。正式使用时（沿 2839 纪律）：先当日实跑 2824 验收、确认正式台账路径与 v2 表头（G3 未核实），仅验收 0/6 时把 `LEDGER` 换正式路径、note 的 `DRYRUN_2847_not_in_formal_ledger_no_signal` 换 `formal_blocked_20261215_no_signal`、`acceptance_items_pass` 填当日实测值；验收全 PASS 则停、不得写 BLOCKED 行。

## G2 收紧规则（run.py `validate(tightened=True)`，2838 其余校验保留）
- `flag=STRONG`：须 `strong_evidence_n∈{30,50}` 且等于 `settled_n`，且净均或胜场至少一个数值实证达 2833 线；无达线数值即拒绝。
- `flag=NOT_STRONG`：须 n∈{30,50} 且净均+胜场双数值齐备、均未达线（单数值无法证明未达线）。
- 新 7 全空仍合法（BLOCKED/SETTLED/未查强证据的里程碑行）；BLOCKED 行填强证据仍拦截；线值/sd 不符 2833 仍拦截。STRONG 只记录、不等于过线，formal_pass 仍 0。

## 干跑结果（output.txt 实测，临时目录、跑完即删）
| 项 | 结果 |
|---|---|
| 字段 | fields19=19、fields26=26、prefix19_ok=True |
| G1 干跑命令 | dryrun_cmd_exit=0；表头 26 列 == F26；双轨行 2 行（COLD62/2821-v1、W4_MID/2743-v1.1）cols_per_row=[26, 26]、新 7 全空、DRYRUN 标注齐、validate_v2_dryrun=[] |
| 旧 19 行兼容 | 旧行物理 19 列追加到 v2 表头下新 7=[None×7]；补 7 空后 cols=26、前 19 不变、新 7 全空、validate_v2=[]；旧 dict 新键全缺失 validate=[] |
| G2 flag-only STRONG | 拒绝：`flag=STRONG requires strong_evidence_n in 30/50 (G2)`；旧 2838 校验同行 errors=[]（漏洞对照） |
| G2 flag+n=30 无数值 | 拒绝：`flag=STRONG without hitting net_mean/wins value (G2)` |
| 完整 STRONG（n=30、净均 0.0160≥0.0150、胜 19/20、sd=0.05） | errors_v2=[] 通过 |
| 完整 NOT_STRONG（净均 0.0060、胜 17） | errors_v2=[] 通过 |
| 不一致 STRONG（净均 0.0060、胜 17 却标 STRONG） | 拒绝（同 G2 无达线数值） |
| BLOCKED 行填强证据 / 里程碑新 7 全空 | 前者拒绝（strong fields only on MILESTONE）、后者 [] |
| 汇总 | ALL_CHECKS_PASS formal_pass=0 paper=0/30 signals_emitted=0 executed_formal_append=0 |

## 纪律/未核实
只写本地交付目录、未推仓库、未改 HELPER_TODO、未建/未写正式台账；DRYRUN/SAMPLE 行仅验格式、永不入正式台账；纸面 only、不动真钱不下单；2026-12-15 当日验收/补数状态与正式台账路径（G3）未核实，须当日复核；真实单笔 sd、累计试验精确数未核实。
可复跑：`cd ~/workspace/helper2846_2850/2847_台账v2命令 && python3 run.py > output.txt 2>&1`
