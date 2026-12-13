| P2固定表项 | 值 |
|---|---|
| 任务 | 1520 W4窄带lt020缺口单扣恒等式边界登记 |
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
| 结论一句 | 双加-单加和=缺口1.9556恒等式对单位/缺口符号翻转不变，差的符号只由缺口符号决定，只描述不设过滤无过线新参数0 |

复跑：`python3 run.py`（在1520_task目录内，重新生成output.txt）

## 输出（原样复制自output.txt）

```
1520 gap-single-count identity boundary (descriptive, no filter)
base u>0,gap>0: s1=3.4777 s2=3.4925 double=8.9258 double-sum_singles=1.9556 gap=1.9556 identity_ok=True
u22<0: s1=-7.3889 s2=3.4925 double=-1.9408 double-sum_singles=1.9556 gap=1.9556 identity_ok=True
gap<0(slack): s1=7.3889 s2=7.4037 double=12.8370 double-sum_singles=-1.9556 gap=-1.9556 identity_ok=True
both u<0,gap<0: s1=-3.4777 s2=-3.4925 double=-8.9258 double-sum_singles=-1.9556 gap=-1.9556 identity_ok=True
inherited: double=8.9258 sum_singles=6.9702 diff=1.9556=gap
sign_reading: diff sign = gap sign only; unit sign flips move singles/double equally, identity unchanged
conclusion: identity is sign-invariant algebra, no filter, new_params=0 formal_pass=False
```

## 解读
- 单位为负时单加与双加同移，恒等式差不变；缺口为正（基底为负slack）时差为正，缺口反号差反号。
- 故该恒等式不能作过滤条件，仅登记边界。
- 新参数0、无正式过线候选、不设过滤/不实施；数字不确定处已标未核实。
