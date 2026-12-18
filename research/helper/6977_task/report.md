# HELPER 6977：92号账本与W4判定行对账演练

- 对账键 signal_date+code：判定行 triggered=1 的键集合必须与 92 号账本键集合逐键相等。
- 未触发行入账、账本单边多出、触发行缺账本，任一出现整批 INVALID 只留痕、不改 92 号计数。
- 合成演练 4/4，不采集、不下单；formal_pass=0。

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
ledger= [('2026-12-21', '000001')] -> OK expected OK
ledger= [('2026-12-21', '000001'), ('2026-12-21', '000009')] -> INVALID_ledger_extra expected INVALID_ledger_extra
ledger= [] -> INVALID_triggered_missing_ledger expected INVALID_triggered_missing_ledger
ledger= [('2026-12-21', '000001'), ('2026-12-21', '000002')] -> INVALID_untriggered_in_ledger expected INVALID_untriggered_in_ledger
synthetic=4/4 key=signal_date+code invalid_no_count_change formal_pass=0
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（门判定/规格冻结） | 2026-12-19/21 | 主板，isST缺失仅门判定 | 纸面/只读，未执行 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，formal_pass=0 |
