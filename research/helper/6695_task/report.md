# 6695_task 16:40后62账本核对实查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 账本7行（非交易样本） | 核对2026-12-18 16:46北京 | 62纸面账本，isST/amount缺口未解HOLD counted=0，纸面0/30 | 16:40后按6537 C1-C8只读核对 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | C2/C3/C5/C8 FAIL：12-18行缺失，账本仍7行末行12-16，只留痕不回填 |

可复跑命令: `python3 run.py`（只读真账本 `~/workspace/5611_task/paper_ledger.csv`，可用 PAPER_LEDGER 覆盖；从不写账本）

- 16:46实查：账本7行、末行2026-12-16、counted合计0、sha256前16位119bcbc0d4b71a36，与6537基线逐字相同（哈希未变）；2026-12-17不在账（C7 PASS，不回填），2026-12-18行0行。
- C1 PASS（过16:40）、C2 FAIL（无12-18行）、C3 FAIL（无行可对6532预检行）、C4 PASS（counted仍0，纸面HOLD 0/30）、C5 FAIL（行数未+1、哈希未变，即无append发生；旧字节前缀无从谈起）、C6 PASS（副本守卫重放/回填均REJECT）、C7 PASS、C8 FAIL。
- 判定：FAIL只留痕入修正队列，不手工改账、不回填12-17/12-18；单写者接线未授权是缺行相容原因（未核实为唯一原因）。formal_pass=0，无过线候选，不动真钱。

## output.txt

```
now_shanghai=2026-12-18 16:46:59 gate=2026-12-18 16:40 gate_reached=True
ledger_found=True rows=7 last_date=2026-12-16 counted_sum=0 sha256_16=119bcbc0d4b71a36 baseline_rows=7 baseline_sha256_16=119bcbc0d4b71a36 hash_unchanged=True
date_2026-12-17_in_ledger=False date_2026-12-18_rows=0
C1=PASS
C2=FAIL
C3=FAIL
C4=PASS
C5=FAIL
C6=PASS
C7=PASS
C8=FAIL
ledger62-check-v1=2026-12-18,PASS,FAIL,FAIL,PASS,FAIL,PASS,PASS,FAIL,7,119bcbc0d4b7,FAIL,ledger62-check-v1
verdict=FAIL_missing_or_invalid_1218_row_trace_only_no_backfill paper_hold=0/30
note=read_only_no_append_no_backfill_no_manual_edit; C5_prefix_unverifiable_post_hoc_without_pre_bytes_marked_by_rowcount_and_hash_change_only
formal_pass=0
```
