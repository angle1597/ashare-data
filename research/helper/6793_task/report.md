# 6793_task 12-18连续涨跌天数分布实查

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3017只可算连涨跌 | 2026-12-14~12-18 | 主板gap日线;isST缺失fail-closed | 无入场离场,描述性实查 | 未跑 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 连跌≥3日685只、连涨≥3日66只,五日窗口截断,短线偏弱仅描述不立信号 |

可复跑命令: `python3 run.py`

## 脚本输出（原样）
```
n_streaked 3017 flat_or_missing 175
streak=-5 count=98
streak=-4 count=331
streak=-3 count=256
streak=-2 count=253
streak=-1 count=931
streak=+1 count=762
streak=+2 count=320
streak=+3 count=42
streak=+4 count=6
streak=+5 count=18
note window_truncated_at_5d descriptive_only formal_pass=0
```

## 判定
- 连跌≥3日685只、连涨≥3日66只,五日窗口截断,短线偏弱仅描述不立信号。
- 描述性实查,未验收益、未立过滤/信号;formal_pass=0,无过线候选,不打扰用户选股。
