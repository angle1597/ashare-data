# 6592 W4检查点行字段白名单冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成校验（非交易样本） | 2026-12-18 | 见各线；PIT isST缺口22336行fail-closed（引用） | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | W4检查点字段白名单冻结10字段合成7/7未知字段拒绝 |

机制=6587守卫须配字段白名单防收益字段变体混入。白名单冻结=6526检查点账本表头10字段（checkpoint_date,n_counted,target_n,date_range_start,date_range_end,isST_complete_days,funnel_cand_priceonly,funnel_band_priceonly,funnel_band_counted,note），顺序与集合须精确相等；未知字段、改名字段、缺字段、乱序一律REJECT fail-closed；收益类子串（return/pnl/win/t_stat/mean/profit/yield/收益/胜率）作纵深防御名单、出现即拒。新增字段须另立项升版并另起账本段，旧行不改写。合成7/7。未核实：W4判别0/50、可判0天；只打印不改真账。

可复跑：`python3 run.py`，output.txt为其实跑输出。formal_pass=0，无过线候选，不动真钱。
