# 6541_task W4计数推进触发清单冻结

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 判别0/50笔 | 判别期2026-12-14~17，冻结日2026-12-18 | W4计数账本，信号日isST须100%齐全（6531：724/731） | 首个可判日16:40后落账 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | 触发清单已冻结（齐全判定/漏斗三段/n推进/收益封存），缺口未补齐首个可判日未触发、n保持0/50 |

可复跑命令: `python research/helper/6541_task/run.py`

## 冻结清单（只列清单，不看收益）

机制：首板低开反包判别防窥视，缺口补齐后计数推进须照冻结流程执行、不临场改口径。现状（6531/6536）：isST齐全724/731，缺口2026-12-09~12-17共7天22,336行，判别期可判0天，n=0/50，漏斗55/1/0，账本2行（首行+2026-12-18补记行）。

1. 信号日isST齐全判定：当日全部行isST非空（=100%、行数>0）才可判；任一行空整日fail-closed不可判，不用99%档。首个可判日=缺口补齐后首个满足此条的信号日；判别期已落账0天不回填，计数只向前推进。落账须checkpoint_date晚于账本末行且在16:40决策时点后。
2. 漏斗三段：cand_priceonly（冻结W4价格条件候选）→band_priceonly（落入冻结低开带）→band_counted（带内且信号日isST齐全且非ST才计入）；isST缺失者停在第二段（如现漏斗55/1/0的带内1笔）。参数不调。
3. n推进：n_new=n_old+本期band_counted，只增不减、不重复计同一笔；每满10笔或自然月末先到者append一行检查点，只报n、日期范围、isST齐全天数、漏斗三段。
4. 守卫：append-only（旧字节为新文件精确前缀）；五拒绝——重放/同日改/空白HOLD回填/未来日/决策时点前，任一命中拒绝落账。
5. 收益封存：检查点行无收益字段，收益封存至50笔一次性判定（6521/92门槛不变），中途不看不报收益/胜率/t/均值、不调参；run.py不读收益字段并断言账本字段无收益列。

自检结果：冻结项8条PASS，待触发项4条（首个可判日/落账时点/检查点/满50判定）未触发——缺口未补齐，计数不推进。
- formal_pass=0。

## output.txt

```
state isST_complete=724/731 gap=2026-12-09..2026-12-17 days=7 rows=22336
state judgeable_days_in_period=0 n=0/50 funnel=55/1/0 last_ledger=2026-12-18
check funnel_monotonic PASS 55>=1>=0
check judgeable0_implies_counted0 PASS
check ledger_fields_no_return PASS fields=checkpoint_date,n_counted,target_n,date_range_start,date_range_end,isST_complete_days,funnel_cand_priceonly,funnel_band_priceonly,funnel_band_counted,note
T1触发 PASS(已冻结) 信号日isST齐全判定: 当日全部行isST非空(=100%,行数>0)才可判; 任一行空=fail-closed整日不可判,不用99%档
T2触发 未触发(待缺口补齐/待满额) 首个可判日定义: 缺口补齐后首个满足T1的信号日; 判别期已落账0天不回填,计数只向前推进
T3触发 未触发(待缺口补齐/待满额) 落账时点: checkpoint_date>账本末行日期且>=16:40决策时点后才append
F1漏斗 PASS(已冻结) 第一段cand_priceonly: 按冻结W4价格条件计候选(参数不调),只计数
F2漏斗 PASS(已冻结) 第二段band_priceonly: 候选中落入冻结低开带内者,只计数
F3漏斗 PASS(已冻结) 第三段band_counted: 带内且信号日isST齐全且非ST者才计入n; isST缺失者停在第二段
N1推进 PASS(已冻结) n_new=n_old+本期band_counted; n只增不减,封顶判定50,不跨期重复计同一笔
N2推进 未触发(待缺口补齐/待满额) 检查点: 每满10笔或自然月末先到者append一行,只报n/日期范围/isST齐全天数/漏斗三段
G1守卫 PASS(已冻结) append-only: 旧字节须为新文件精确前缀,首行与补记行原文不改
G2守卫 PASS(已冻结) 五拒绝: 重放/同日改/空白HOLD回填/未来日/决策时点前,任一命中拒绝落账
S1封存 PASS(已冻结) 收益封存至50笔: 检查点行无收益字段,不看不报收益/胜率/t/均值,不调参
S2封存 未触发(待缺口补齐/待满额) 满50笔一次性判定(6521/92门槛不变),中途计数不触发判定
first_judgeable_day_triggered=False (缺口未补齐,计数不推进,n保持0/50)
return_fields=none (sealed until 50 per 6521); script reads no return data
formal_pass=0
```
