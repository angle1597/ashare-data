# 4084 回购三格900篇字段质量审计（4076合理性异常全量扫描与miss分类，只审计不改数不测收益）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 已解析900篇公告字段（4026+4036+4076三格各300；无交易笔数/独立周数，本项只审计） | announce_date 2021-01-04~2026-11-28，标准方案/报告书子集2101篇中已解析900篇 | 本地04公告分类表 category=buyback & stage=plan 的沪深主板公告；ST/退市口径不适用（不构造信号、不测收益） | 不适用（无入场/离场） | 不适用/不适用/不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益；miss逐年见下） | 见下表（miss逐年计数） | 不适用（不测收益） | 不适用（不测收益） | 不适用（不测收益） | 900篇全量扫描仅1篇硬合理性异常（4076精达股份600577金额下限10000万>上限15万），其余20条为极端值/口径复核标记，miss57篇中污染类占24篇、keep真解析miss28篇，formal_pass=0。 |

可复跑命令：`python3 run.py > output.txt`（在 4084_task 目录内；只读依赖 `../4041_task/merged_fields_600.csv` 与同目录 `parsed_fields3_4076.csv`，后者以 PAT get-file 拉自仓库 `research/helper/4076_回购第三格解析/parsed_fields3.csv`，路径在 run.py 中写明；副产物 anomalies.csv 为异常/复核标记清单21条；表内数字从 output.txt 复制；已实跑且复跑输出一致）

## 审计口径

- 合并：4041两格合并表600篇（source_grid 4026/4036）＋4076第三格300篇，字段统一为 grid/date/code/name/art/title/cat/group/http/body/amt_low_wan/amt_high_wan/amt_rule/cap_yuan/cap_rule。只审计、不改任何数值、不测收益。
- 合理性带沿用4026/4036/4041/4076：金额上限100万~200亿元（amt_high_wan∈[100,2000000]）、价上限0.5~2000元；另加复核标记（非判错）：金额上限≥50亿元、价上限>200元或<2元、金额区间比1<上限/下限<1.1、下限=上限。
- 全量检查项：下限>上限、下限/上限/价上限≤0、金额/价上限越带与极端、区间比>10、日期解析与2021–2026范围、art_code格式及内嵌日期与announce_date差（<-1或>30天）、code六位与主板前缀、name/title空、http≠200、body_chars≤200、数值解析错、amt_rule/cap_rule与字段有无一致性、both_fields一致性（前600篇）、art_code/同日同码同题重复、三格交集、miss分类（按类型/格/组/类/年/规则）。

## 覆盖率对平（output.txt 原样）

```
COVERAGE all900_uncleaned n=900 amt_high=861/900 cap=854/900 both=843/900=0.9367
COVERAGE all900_main_excl_pollution n=875 amt_high=858/875 cap=853/875 both=842/875=0.9623
COVERAGE all900_strict_keep_only n=867 amt_high=853/867 cap=847/867 both=839/867=0.9677
COMPLETENESS low=792/900 high=861/900 cap=854/900 low_and_high=790/900 only_high_no_low=71 only_low_no_high=2
```

主口径双字段842/875=0.9623与任务背景/4076算术合并一致。金额下限非空792/900低于上限861/900：71篇只有上限无下限（amt_rule only_high_capword 56篇＋only_high 15篇），2篇只有下限无上限（only_low，见下）；分档若需区间宽度须注意。

## 异常扫描结果（output.txt 原样）

```
ANOMALY total_flags=21 distinct_rows=20 by_check={'amt_high_ge50yi_wan500000': 2, 'amt_high_outside_100wan_200yi': 1, 'amt_low_eq_high': 2, 'amt_low_gt_high': 1, 'amt_range_narrow_ratio_lt1.1': 3, 'amt_rule_nonmiss_but_high_missing': 2, 'body_chars_le200': 1, 'cap_gt200': 3, 'cap_lt2': 6}
```

| 检查 | 计数 | 明细（output.txt/anomalies.csv） |
|---|---|---|
| 金额下限>上限（硬异常） | 1 | 4076精达股份600577（2022-11-19，AN202211181580369789）low=10000.0万 high=15.0万 cap=6.73，amt_rule=range_budi_buchao；同时触发金额上限越带（15万<100万）1条，同一篇双标记。疑单位/版式解析问题，原因未核实；照计覆盖率分子未改数，使用该篇金额字段前须人工核对原文 |
| 金额下限/上限≤0、价上限≤0、价上限越带0.5~2000 | 0/0/0/0 | cap分布 n=854 min=1.6 p1=2.01 median=18.0 p95=80.4 p99=160.0 max=390.0 |
| 金额上限≥50亿元（复核标记） | 2 | 中国平安601318 high=1000000.0万（100亿元，4036）；海尔智家600690 high=600000.0万（60亿元，4026）。是否与原文一致未核实，不判错 |
| 价上限>200元（复核标记） | 3 | 吉比特603444 cap=390.0、东山精密002384 cap=367.04、凯莱英002821 cap=290.0，均在4076格；次高为长春高新000661 cap=200.0。与原文一致性未核实，不判错 |
| 价上限<2元（复核标记） | 6 | 亚泰集团600881/跨境通002640/山子高科000981 cap=1.6、广田集团002482 cap=1.7、美邦服饰002269 cap=1.75、华联股份000882 cap=1.83。与原文一致性未核实，不判错 |
| 下限=上限 | 2 | 均为 amt_rule=fixed：跨境通002640 low=high=24007.68万（4076）、广联达002410 low=high=10500.0万（4026），固定金额口径自洽，非异常 |
| 区间比1<上限/下限<1.1 | 3 | 宁波华翔002048 ratio=1.0500、龙泉股份002671 ratio=1.0690、TCL中环002129 ratio=1.0769；区间比分布 n=790 median=2.0 p95=2.0 max=2.3333，>10为0篇（精达倒挂ratio=0.0015单列） |
| amt_rule非miss但上限缺失 | 2 | 均为 only_low 语义（只抓到下限）：劲仔食品003000 low=4000.0万（first_buyback/hetero）、国轩高科002074 low=30000.0万（keep）；计入金额miss。反向（rule=miss但值存在）金额/价上限均为0，cap_rule非miss但cap缺失0 |
| body_chars≤200 | 1 | 国电电力600795（4036）body=0、双miss，已知例外；body分布 median=6729.0 max=12238，http_status 900篇全200 |
| 日期/art_code/code/空字段/解析错 | 全0 | date parse_err=0、范围2021-01-04~2026-11-28；art_code格式错0、内嵌日期差异常0；code非六位/非主板前缀0；name/title空0；数值解析错0；cap小数位>2为0；前600篇 both_fields 不一致0 |

金额分布（output.txt 原样）：`DIST high_n n=861 min=15.0 p1=1500.0 p5=3000.0 median=12000.0 p95=100000.0 p99=200000.0 max=1000000.0 missing=39`；`DIST low_n n=792 min=480.0 p1=1000.0 p5=1500.0 median=7000.0 p95=50000.0 p99=100000.0 max=500000.0 missing=108`。除精达15万外，金额上限次小为烽火电子000561 high=960.0万，无其他贴近下带边界者。

## 重复（output.txt 原样）

```
DUP art_code dup_keys=0 dup_rows=0
DUP date_code_title dup_keys=0 dup_rows=0
DUP date_code dup_keys=11 dup_rows=22
DUP intersection 4026&4036=0 4026&4076=0 4036&4076=0 unique_art=900 unique_code=659 empty_art=0
```

三格两两零交集、900篇 art_code 全唯一，涉及659个股票代码。同日同公司11组22篇（art_code/标题不同，如新奥股份600803于2025-08-28两篇、诺普信002215于2023-06-17与2026-05-30各两篇），按两篇计；是否为同内容重复公告未核实。

## miss 分类（output.txt 原样）

```
MISS total=57/900 by_type={'amt_only_miss': 11, 'both_miss': 28, 'cap_only_miss': 18}
MISS by_grid={'4026': 24, '4036': 16, '4076': 17}
MISS by_group={'hetero': 5, 'keep': 28, 'pollution': 24}
MISS by_cat={'correction': 5, 'dividend_subst': 1, 'first_buyback': 3, 'keep': 28, 'perf_comp': 1, 'restricted_stock': 15, 'supplement': 4}
MISS by_year={'2021': 13, '2022': 9, '2023': 11, '2024': 12, '2025': 7, '2026': 5}
MISS main_excl_pollution=33 strict_keep=28 pollution=24 hetero=5
RULES amt={'fixed': 2, 'miss': 37, 'only_high': 15, 'only_high_capword': 56, 'only_low': 2, 'range_budi_buchao': 762, 'range_dash': 3, 'range_zhi': 23}
RULES cap={'adj_cap': 4, 'any_buchao_per_share': 32, 'cap_is': 5, 'miss': 46, 'price_buchao': 813}
```

- 账目闭合：未清洗miss 57 = 污染类24 ＋ 主口径miss 33；主口径33 = 异类5 ＋ keep真解析miss 28。污染类共25篇中24篇miss（both=1/25，仅4076更正公告601686双成功），标题剔除口径在900篇上继续成立；限制性股票15篇全双miss。
- keep真解析miss 28篇：金额单miss 8、价上限单miss 14、双miss 6（output.txt by_group_type）。逐篇清单见 output.txt `MISS_LIST`（57篇全列，含 art_code 可回溯原文）。
- 按格 miss 类型：4026格金额单miss 6/价单miss 8/双miss 10；4036格4/4/8；4076格1/6/10。4076金额解析miss最少、双miss占比最高（污染类10篇中9篇miss）。
- amt_rule=miss 37篇但金额上限缺失39篇，差2篇即 only_low；cap_rule=miss 46篇与价上限缺失46篇一致。
- 逐年 miss 2021年13篇最多、2026年5篇最少，与4041「早期覆盖率偏低」一致；等距抽样下逐年数不可直接当年度全量 miss 率引用（未核实）。

## 未核实与边界

- 只审计字段表内部一致性与合理性带，未重新抓正文、未逐篇人工核对：解析值与公告原文逐字一致性未核实，极端值标记（金额≥50亿2篇、价上限>200元3篇、<2元6篇）不判错、亦未证实正确。
- 唯一硬异常精达股份600577未改数、未剔除：主口径842/875分子含该篇（双字段非空），后续分档使用金额字段时须先人工核对该篇或事前写死剔除规则，不得事后看结果增删。
- 标准子集2101篇已解析900篇（约43%），剩余1201篇未解析；全量子集字段质量未核实，不得把本审计异常率当全量引用。
- 金额占市值/价上限溢价分档收益未测，不在本项结论内。
- formal_pass=0（字段质量审计，无策略过线候选，不触发分半验证门槛）。
