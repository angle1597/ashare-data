| P2固定表项 | 值 |
|---|---|
| 任务 | 1523 接受恐慌不定区残差余项反号构成登记 |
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
| 结论一句 | 余项-0.17pp对应占比97.66%未跨100%、余项+0.22pp对应102.15%跨100%，跨越与余项反号等价，事后描述不可交易无过线新参数0 |

复跑：`python3 run.py`（在1523_task目录内，重新生成output.txt）

## 输出（原样复制自output.txt）

```
1523 residual remainder sign-crossing registration (post-hoc, not tradable)
double=-6.79% residual=-6.96% remainder=-0.17pp ratio_rounded=97.56% todo_ratio=97.66% cross100=False remainder_sign=-
double=-10.48% residual=-10.26% remainder=+0.22pp ratio_rounded=102.14% todo_ratio=102.15% cross100=True remainder_sign=+
rule: |double|>|residual| iff remainder opposite sign to double (both negative here) iff ratio>100%
unrounded exact inputs 未核实; post-hoc description, not tradable, new_params=0 formal_pass=False
```

## 解读
- 两行双倍计数与残差同为负：余项为负时|双倍|<|残差|占比<100%；余项为正时反之。纯构成恒等，非信号。
- 新参数0、无正式过线候选、不设过滤/不实施；数字不确定处已标未核实。
