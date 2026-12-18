# 6562 isST回填源2824验收合成验证

## 机制与依据
62/632/W4纸面门依赖逐日PIT isST；缺口2026-12-09~12-17共7交易日22336行（逐日3192/3192/3191/3191/3191/3189/3190，12-08缺口0、isST齐全724/731日最后齐全日12-08），isST/amount/turnover三字段整段空（6498/6531已核实）。cninfo只有announcementTime公告日≠ST生效日不采；Tencent探针全量限流未核实不采；supplement不存在；维持fail-closed HOLD 0/30。6558触发：可核实PIT源过2824验收才重开62/632/W4，自次一信号日起记、gap hold行永不回填。本项只用合成源跑验收清单（只打印、不接真源、不入账），证明清单可判定，不证明真源存在。

## 验收清单冻结版（2824，全过才解除HOLD）
- G1覆盖漏斗：7天逐日行数==期望且isST/amount/turnover逐行非空，打印漏斗。
- G2生效日口径：date_semantics=effective_date，公告日（announcementTime）冒充即REJECT。
- G3源标注：isST_source逐行非空。
- G4齐全期对账：锚2026-12-08，冲突0、缺码0。
- G5 fail-closed：未知=None/剔除，未知填False=0行；fail-open即REJECT。
- G6 provenance：来源/抓取时点/查询/清单哈希齐，声明行数=22336。
- G7 403/429停手：出现即STOP，不重试、不部分入账、记录待下轮。
- 重开规则：真源全过→自次一信号日起记62/632/W4纸面；任一不过→REJECT不入账，HOLD不变。

## 合成场景判定（run.py实跑，exit=0）
| 场景 | 判定 | 卡在哪 |
|---|---|---|
| ①合格合成源（7天全覆盖/生效日/isST_source齐/12-08对账一致/provenance齐） | PASS（可重开判定，仅合成） | — |
| ②公告日冒充生效日（cninfo型） | REJECT | G2 |
| ③覆盖缺1天（12-16）且12-17行数3000<3190 | REJECT | G1（连带G3缺日标注） |
| ④isST_source缺失 | REJECT | G3 |
| ⑤与齐全期12-08对账冲突17处 | REJECT | G4 |
| ⑥未知填False（fail-open，22336行） | REJECT | G5 |
| ⑦抓取中出现429 | STOP | G7停手不重试不部分入账 |

7/7与期望一致（脚本内assert）。合成验证只证清单可判定；真源仍不存在，62/632/W4维持fail-closed HOLD 0/30不变。无交易、无策略过线判定，formal_pass=0。

## P2固定表（13列）
| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔/0周（7合成场景） | 缺口2026-12-09~12-17（合成） | 主板缺口22336行；PIT isST生效日口径，退市口径不涉及 | 无入场/离场（验收判定） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 合格合成源PASS vs 5缺陷源REJECT+1限流STOP | 不适用 | 清单可判定、真源不存在、HOLD不变，formal_pass=0 |

## 附：output.txt
```
6562 isST回填源2824验收合成验证 (只打印, 不接真源, 不入账)
缺口期望: 7交易日 22336行 逐日[3192, 3192, 3191, 3191, 3191, 3189, 3190]; 锚齐全日2026-12-08(缺口0)
触发(6558): 可核实PIT源过验收才重开62/632/W4, 自次一信号日起记, 不回填gap hold行; cninfo公告日/Tencent未核实探针不采(6498)

[①合格合成源] 判定=PASS (期望PASS)
  ✓ G1覆盖漏斗: 天数7/7 总行22336/22336 逐日行数与isST/amount/turnover非空全齐
  ✓ G2生效日口径: date_semantics=effective_date
  ✓ G3源标注isST_source: 逐行非空
  ✓ G4齐全期对账: anchor=2026-12-08 冲突0 缺码0
  ✓ G5 fail-closed: policy=fail_closed 未知填False=0行
  ✓ G6 provenance: 字段['fetched_at', 'manifest_hash', 'query', 'row_count_declared', 'source'] 声明行数22336
  ✓ G7 403/429停手: statuses=[200] 部分入账0行
  → 可重开判定(仅合成): 真源若同此全过, 才解除HOLD; 本合成源本身不解除任何HOLD

[②公告日冒充生效日(cninfo型)] 判定=REJECT (期望REJECT)
  ✓ G1覆盖漏斗: 天数7/7 总行22336/22336 逐日行数与isST/amount/turnover非空全齐
  ✗ G2生效日口径: date_semantics=announcementTime 公告日冒充生效日, PIT错位, 不采
  ✓ G3源标注isST_source: 逐行非空
  ✓ G4齐全期对账: anchor=2026-12-08 冲突0 缺码0
  ✓ G5 fail-closed: policy=fail_closed 未知填False=0行
  ✓ G6 provenance: 字段['fetched_at', 'manifest_hash', 'query', 'row_count_declared', 'source'] 声明行数22336
  ✓ G7 403/429停手: statuses=[200] 部分入账0行
  → REJECT: 不入账; HOLD不变

[③覆盖缺1天且行数不足] 判定=REJECT (期望REJECT)
  ✗ G1覆盖漏斗: 天数6/7 总行18957/22336 2026-12-16缺失;2026-12-17行数3000!=3190;2026-12-17.isST非空3000!=3190;2026-12-17.amount非空3000!=3190;2026-12-17.turnover非空3000!=3190
  ✓ G2生效日口径: date_semantics=effective_date
  ✗ G3源标注isST_source: 缺标注日:2026-12-16,2026-12-17
  ✓ G4齐全期对账: anchor=2026-12-08 冲突0 缺码0
  ✓ G5 fail-closed: policy=fail_closed 未知填False=0行
  ✓ G6 provenance: 字段['fetched_at', 'manifest_hash', 'query', 'row_count_declared', 'source'] 声明行数22336
  ✓ G7 403/429停手: statuses=[200] 部分入账0行
  → REJECT: 不入账; HOLD不变

[④isST_source缺失] 判定=REJECT (期望REJECT)
  ✓ G1覆盖漏斗: 天数7/7 总行22336/22336 逐日行数与isST/amount/turnover非空全齐
  ✓ G2生效日口径: date_semantics=effective_date
  ✗ G3源标注isST_source: 缺标注日:2026-12-09,2026-12-10,2026-12-11,2026-12-14,2026-12-15,2026-12-16,2026-12-17
  ✓ G4齐全期对账: anchor=2026-12-08 冲突0 缺码0
  ✓ G5 fail-closed: policy=fail_closed 未知填False=0行
  ✓ G6 provenance: 字段['fetched_at', 'manifest_hash', 'query', 'row_count_declared', 'source'] 声明行数22336
  ✓ G7 403/429停手: statuses=[200] 部分入账0行
  → REJECT: 不入账; HOLD不变

[⑤与齐全期12-08对账冲突17处] 判定=REJECT (期望REJECT)
  ✓ G1覆盖漏斗: 天数7/7 总行22336/22336 逐日行数与isST/amount/turnover非空全齐
  ✓ G2生效日口径: date_semantics=effective_date
  ✓ G3源标注isST_source: 逐行非空
  ✗ G4齐全期对账: anchor=2026-12-08 冲突17 缺码0 与齐全期不一致, 源不可信
  ✓ G5 fail-closed: policy=fail_closed 未知填False=0行
  ✓ G6 provenance: 字段['fetched_at', 'manifest_hash', 'query', 'row_count_declared', 'source'] 声明行数22336
  ✓ G7 403/429停手: statuses=[200] 部分入账0行
  → REJECT: 不入账; HOLD不变

[⑥未知填False(fail-open)] 判定=REJECT (期望REJECT)
  ✓ G1覆盖漏斗: 天数7/7 总行22336/22336 逐日行数与isST/amount/turnover非空全齐
  ✓ G2生效日口径: date_semantics=effective_date
  ✓ G3源标注isST_source: 逐行非空
  ✓ G4齐全期对账: anchor=2026-12-08 冲突0 缺码0
  ✗ G5 fail-closed: policy=fill_false 未知填False=22336行 fail-open, 须fail-closed
  ✓ G6 provenance: 字段['fetched_at', 'manifest_hash', 'query', 'row_count_declared', 'source'] 声明行数22336
  ✓ G7 403/429停手: statuses=[200] 部分入账0行
  → REJECT: 不入账; HOLD不变

[⑦抓取中出现429] 判定=STOP (期望STOP)
  ✓ G1覆盖漏斗: 天数7/7 总行22336/22336 逐日行数与isST/amount/turnover非空全齐
  ✓ G2生效日口径: date_semantics=effective_date
  ✓ G3源标注isST_source: 逐行非空
  ✓ G4齐全期对账: anchor=2026-12-08 冲突0 缺码0
  ✓ G5 fail-closed: policy=fail_closed 未知填False=0行
  ✓ G6 provenance: 字段['fetched_at', 'manifest_hash', 'query', 'row_count_declared', 'source'] 声明行数22336
  ✗ G7 403/429停手: statuses=[200, 429] 部分入账0行 限流:停手不重试不部分入账, 记录待下轮
  → 停手: 不重试、不部分入账、记录; HOLD不变

汇总:
  ①合格合成源: PASS (期望PASS) 一致
  ②公告日冒充生效日(cninfo型): REJECT (期望REJECT) 一致
  ③覆盖缺1天且行数不足: REJECT (期望REJECT) 一致
  ④isST_source缺失: REJECT (期望REJECT) 一致
  ⑤与齐全期12-08对账冲突17处: REJECT (期望REJECT) 一致
  ⑥未知填False(fail-open): REJECT (期望REJECT) 一致
  ⑦抓取中出现429: STOP (期望STOP) 一致

验收清单冻结版 (2824, 全过才解除HOLD):
  G1覆盖漏斗 7天逐日行数==期望且isST/amount/turnover逐行非空, 打印漏斗
  G2生效日口径 date_semantics=effective_date, 公告日(announcementTime)不采
  G3源标注 isST_source逐行非空
  G4齐全期对账 锚2026-12-08冲突0缺码0
  G5 fail-closed 未知=None/剔除, 未知填False=0行
  G6 provenance 来源/抓取时点/查询/清单哈希齐, 声明行数=22336
  G7 403/429停手 出现即STOP不重试不部分入账并记录
  重开规则: 全过→自次一信号日起记62/632/W4纸面, gap hold行永不回填

结论: 合成验证只证清单可判定(1 PASS/5 REJECT/1 STOP与期望全一致); 真源仍不存在(cninfo公告日不采/Tencent全量限流未核实/supplement不存在), 62/632/W4维持fail-closed HOLD 0/30不变. formal_pass=0
```
