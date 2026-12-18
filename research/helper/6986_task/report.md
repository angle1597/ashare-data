# HELPER 6986：W4触发-离场配对键冻结

- 配对键冻结 signal_date+code+exit_date；未触发不得有离场行，触发缺离场行整批 HOLD。
- 合成演练 4/4，纸面不下单。
- formal_pass=0，不打扰用户。

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
pairing_key=signal_date+code+exit_date synthetic=4/4
rule untriggered_no_exit triggered_missing_exit_batch_HOLD paper_only formal_pass=0
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（门判定/规格冻结） | 2026-12-19/22 | 主板，isST缺失仅门判定 | 纸面/只读，未执行 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，formal_pass=0 |
