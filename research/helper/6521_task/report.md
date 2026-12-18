# 6521_task

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 判别0/50笔 | 自isST解封起约129交易日 | W4带内计入笔 | 入场日计数 | 未跑收益/不适用 | 未核实 | 未核实 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 每10笔或月末只报计数,收益封存至50笔一次性判定 |
可复跑命令: python research/helper/6521_task/run.py

## 判定
- 按 6512 速率 0.387 笔/日，凑满 50 笔约 129 个交易日；每 10 笔约 26 个交易日，月均约 8.1 笔。
- 中途检查点：每满 10 笔计入或自然月末，先到者触发；只报计入笔数、日期范围、isST 齐全天数与漏斗计数，不看、不报任何收益/胜率/t 值。
- 收益字段封存至满 50 笔一次性判定（92 项门槛不变：净均值<0.005 退役、≥0.01 且周 t>2 维持观察、中间带判未决且不调参）。
- 理由：129 日周期内若中途看收益，等于多次窥视+调参机会，判别失效；计数检查点只防链路断裂（isST 缺口、计数器停摆），不提供可调参信息。


## output.txt
```
rate_per_day=0.3867 (6512: 87 trades / 225 entry days, isST-complete 2026)
checkpoint_n=10 expected_trading_days=25.9
checkpoint_n=20 expected_trading_days=51.7
checkpoint_n=30 expected_trading_days=77.6
checkpoint_n=40 expected_trading_days=103.4
checkpoint_n=50 expected_trading_days=129.3
monthly_expected_trades_21d=8.12
rule=count-only checkpoint at every 10 counted trades OR calendar month-end, whichever first
checkpoint_fields=n_counted,date_range,isST_complete_days,funnel_counts_only
sealed_until_50=per-trade returns,mean,win_rate,weekly_t,any parameter change
at_50=single judgement per 92: net_mean<0.005 retire, >=0.01 and weekly_t>2 keep observing, else inconclusive_no_retune
formal_pass=0
```
