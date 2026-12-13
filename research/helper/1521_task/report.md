| P2固定表项 | 值 |
|---|---|
| 任务 | 1521 冷门Q1老段age等斜率反事实差构成登记 |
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
| 结论一句 | 反事实差-0.0447全由第一段斜率高于等斜率贡献，第二段偏离镜像等量，只登记不升级无过线新参数0 |

复跑：`python3 run.py`（在1521_task目录内，重新生成output.txt）

## 输出（原样复制自output.txt）

```
1521 equal-slope counterfactual gap decomposition (descriptive)
dw1=0.5789 dd1=0.5430 slope1=0.9380; dw2=0.1579 dd2=0.0912 slope2=0.5776; equal=0.8607
pred_mid=0.1859 actual=0.1412 gap=-0.0447
seg1_deviation_contrib=-(slope1-equal)*dw1=-0.0447
seg2_deviation_contrib=(equal-slope2)*dw2=0.0447
check c1-gap=-0.0000 c2+gap=-0.0000 (rounding 4dp)
slope_dev1=+0.0772 slope_dev2=-0.2832 dw_ratio=3.6662
conclusion: gap -0.0447 fully from seg1 slope above equal; seg2 mirror equal magnitude, descriptive only new_params=0 formal_pass=False
```

## 解读
- 第一段斜率偏离×宽度恰等于差；第二段偏离×其宽度等量反向，是等斜率定义（总降/总宽）的必然镜像，非独立证据。
- 新参数0、无正式过线候选、不设过滤/不实施；数字不确定处已标未核实。
