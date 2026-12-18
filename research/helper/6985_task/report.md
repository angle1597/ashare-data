# HELPER 6985：fetch-daily完成收口复查

- get-run 50338218005：status=queued、conclusion=null（2026-12-19 01:07 CST 实查），未完成。
- 6712/6725 不收口，daily_bs 变厚未核实，不手动触发，403/429 未出现。
- formal_pass=0，不打扰用户。

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
run_id=50338218005 status=queued conclusion=None created_at=2026-12-18T16:27:52Z
pending_6712_6725=not_closed daily_bs=unverified manual_trigger=no formal_pass=0
```

## P2 固定表

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未跑（门判定/规格冻结） | 2026-12-19/22 | 主板，isST缺失仅门判定 | 纸面/只读，未执行 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 无新过线，formal_pass=0 |
