# 6542_task 62账本16:40核对执行判定

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 账本7行/清单8条（非交易样本） | 账本2026-12-08~16，核对2026-12-18 16:40 | 62纸面账本，isST/amount缺口未解HOLD counted=0，纸面0/30 | 16:40当日append-if-absent；执行约10:19未到 | 未跑（不构造交易） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未到2026-12-18 16:40只报未到不预判，真账本现状7行/sha256前16位119bcbc0d4b71a36/无12-17与12-18行，C1-C8均未到时点不判定 |

可复跑命令: `python3 run.py`（真账本默认 `~/workspace/5611_task/paper_ledger.csv`，可用环境变量 PAPER_LEDGER 覆盖；脚本只读、从不写真账本）

依据6537冻结清单C1-C8实查：执行时刻2026-12-18 10:19 Asia/Shanghai < 16:40，C1未到；C2现状12-18行数0、C3无行可比对、C4现状counted合计0、C5现状与6537基线（7行/119bcbc0d4b71a36）一致、C6未执行重放、C7现状12-17不在账、C8不报PASS/FAIL——以上均为现状记录，16:40后才逐条判定；绝不提前落行、不回填、不改账本。

结论：未到16:40只报未到不预判，formal_pass=0。

## output.txt

```
now_shanghai=2026-12-18 10:19:00 decision_time=2026-12-18 16:40
decision_reached=False
ledger_path=/home/hatch/workspace/5611_task/paper_ledger.csv
expected_row=2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"
ledger_found=True
sha256_16=119bcbc0d4b71a36 baseline_sha256_16=119bcbc0d4b71a36 sha_matches_baseline=True
data_rows=7 baseline_rows=7 last=2026-12-16
dates=2026-12-08,2026-12-09,2026-12-10,2026-12-11,2026-12-14,2026-12-15,2026-12-16
counted_sum=0
date_2026-12-17_in_ledger=False date_2026-12-18_in_ledger=False count_2026-12-18=0
C1 时点: 未到时点 (now<2026-12-18 16:40 Asia/Shanghai, 只报未到不预判)
C2 行存在: 未到时点不判定 (现状 2026-12-18行数=0, 16:40后才核)
C3 行内容: 未到时点不判定 (现状无12-18行可比对, 不预判)
C4 counted=0: 未到时点不判定 (现状全账counted_sum=0, 纸面HOLD 0/30现状)
C5 旧字节前缀: 未到时点不判定 (现状sha256_16=119bcbc0d4b71a36 rows=7, 与6537基线一致=True, 16:40后核前缀)
C6 重放拒绝: 未到时点不判定 (未执行重放, 16:40后对副本核)
C7 缺行不回填: 未到时点不判定 (现状2026-12-17在账=False, 16:40后复核)
C8 判定: 未到时点不判定 (不报PASS/FAIL, 不提前落行不改账)
action=report_not_yet_no_append_no_backfill_no_ledger_write
formal_pass=0
```
