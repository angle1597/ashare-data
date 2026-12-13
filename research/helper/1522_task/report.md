| P2固定表项 | 值 |
|---|---|
| 任务 | 1522 12-14三账pending计数器误报注入干跑 |
| 样本数 | 不适用：无新样本/新交易，仅继承聚合量算术登记（1522为干跑注入） |
| 区间 | 继承1515–1519（2021–2026聚合，4dp） |
| 宇宙/ST口径 | 不适用：不选股、不重算宇宙，原口径未核实 |
| 入场/离场 | 不适用：无入场离场；T+1不适用 |
| 成本三列 | 不适用：无交易终值，0.25%/0.5%/1%均无可填数值 |
| 终值中位/p10/p90 | 不适用：无终值分布 |
| 最大回撤 | 不适用：无净值曲线 |
| 两段 | 不适用：无分段回测 |
| 逐年 | 见output.txt继承值 |
| 按周t | 不适用：无周度序列 |
| 对照组及差值t | 对照为继承恒等式/基线，差值见output.txt，t不适用 |
| 滚动样本外 | 不适用：无模型拟合 |
| 结论一句 | 40计数器单字段误报/漏检注入各10次均只影响1个计数器、其余39不变，联动隔离10/10，只干跑未实施无过线新参数0 |

复跑：`python3 run.py`（在1522_task目录内，重新生成output.txt）

## 输出（原样复制自output.txt）

```
1522 counter false-alarm/miss injection dry-run (no real fetch, not implemented)
inject falsepos: 10 single-field trials, each affects exactly 1 counter, other 39 unchanged, isolation=10/10
inject miss: 10 single-field trials, each affects exactly 1 counter, other 39 unchanged, isolation=10/10
double_inject_same_field: falsepos+miss on f0 affects 2 counters, other 38 unchanged
check changed=2 unchanged=38
real_fetch=0 implemented=False new_params=0 formal_pass=False
```

## 解读
- 隔离成立的前提是计数器按字段×类型独立记账（干跑模型）；真实12-14三账是否如此未核实，不实施。
- 新参数0、无正式过线候选、不设过滤/不实施；数字不确定处已标未核实。
