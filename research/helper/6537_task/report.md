# 6537_task 62账本16:40真落行核对标准冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 账本7行/清单8条（非交易样本） | 账本2026-12-08~16，核对2026-12-18 16:40后 | 62纸面账本，isST/amount缺口未解HOLD counted=0，纸面0/30 | 16:40当日append-if-absent；冻结时点约10:12未到 | 未跑（不构造交易） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 核对标准C1-C8已冻结，未到16:40只报标准不提前落行 |

可复跑命令: `python research/helper/6537_task/run.py`（真账本默认 `~/workspace/5611_task/paper_ledger.csv`，可用环境变量 PAPER_LEDGER 覆盖；脚本从不写真账本）

## 冻结清单（16:40后逐条核对，任一不过=FAIL不手工改账）

机制：纸面逐日留痕，落行真伪须有事前标准防事后解释。冻结时实查：约10:12、决策时点未到；真账本7行、末行2026-12-16、counted合计0、sha256前16位119bcbc0d4b71a36（与6527/6532一致）；2026-12-17不在账、2026-12-18尚未落行。

- C1 时点：核对执行时刻≥2026-12-18 16:40 Asia/Shanghai，未到只报未到。
- C2 行存在：含且仅含一行日期=2026-12-18。
- C3 行内容：与6532预检行逐字一致（信号日/代码/名称/入场价空白、是否涨停买不进=未核实、状态=HOLD_isST_amount缺口）。
- C4 counted=0：该行计入纸面计数=0，全账合计仍0，纸面HOLD 0/30不变。
- C5 旧字节前缀：落行前字节为落行后精确前缀，行数=落行前+1（基线7行/sha见上）。
- C6 重放拒绝：副本重放12-18行REJECT duplicate_date，回填12-17 REJECT backfill。
- C7 缺行不回填：2026-12-17仍不在账。
- C8 判定：C1-C7全过=PASS；任一不过写明哪条、失败入修正队列，不手工改账救活。

本项只冻结标准不提前落行、不预判16:40后结果；formal_pass=0。

## output.txt

```
now_shanghai=2026-12-18 10:12:54 decision_time=2026-12-18 16:40
decision_reached=False
expected_row=2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"
ledger_found=True sha256_16=119bcbc0d4b71a36 rows=7 last=2026-12-16
counted_sum=0
date_2026-12-17_in_ledger=False date_2026-12-18_in_ledger=False
baseline_for_C5=record sha256_16+rows above before 16:40 append; after append old bytes must be exact prefix
checklist C1 时点: 核对执行时刻>=2026-12-18 16:40 Asia/Shanghai, 未到只报未到不落行不预判
checklist C2 行存在: 账本含且仅含一行日期=2026-12-18 (append-if-absent, 重复即FAIL)
checklist C3 行内容: 与6532预检行逐字一致(信号日/代码/名称/入场价空白, 是否涨停买不进=未核实, 状态=HOLD_isST_amount缺口)
checklist C4 counted=0: 该行计入纸面计数=0, 全账counted合计仍0, 纸面HOLD 0/30不变
checklist C5 旧字节前缀: 落行前账本字节为落行后精确前缀(旧行零改动), 行数=落行前+1
checklist C6 重放拒绝: 对副本重放2026-12-18行守卫REJECT duplicate_date; 回填2026-12-17 REJECT backfill
checklist C7 缺行不回填: 2026-12-17仍不在账(若在账须单独销账说明来源, 不得默认接受)
checklist C8 判定: C1-C7全过=PASS真落行成立; 任一不过=FAIL写明哪条, 不手工改账救活, 失败入修正队列
action=freeze_only_no_append_no_backfill; verify after 16:40 against C1-C8
formal_pass=0
```
