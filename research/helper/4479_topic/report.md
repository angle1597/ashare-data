# 4479 滚动样本外（伪OOS审计）：训练前3年→测试下1年逐年表（62爆发日变体＋548季报epsTTM负转正×低位冷票）

机制一句：若规则真有边际，训练期选出的参数在紧随的未参与选参年份应仍>1且不输冻结规则太多；只在训练期好＝过拟合。本项 formal_pass=0，不报过线、不升级、不改冻结规则。

**诚实边界（先读）**：62/548 的规则族与参数网格本身由全样本（2021–2026，含全部测试年）发现/选参，本项无法抹除该层泄漏。(a) 冻结规则逐年段＝全样本选定规则的逐年描述，**不是样本外**；(b) 滚动重选＝仅在预定候选集（4471 的 OAT 邻域格：62 共15格、548 共9格）内，每折只用训练3年扣0.5%终值中位（30种子）选最高格、测试年只执行不调参，但候选集/规则族源于全样本，故 (b) 亦为**伪OOS**（walk-forward within discovered family）。真OOS 须规则＋网格在测试期之前冻结并前向 paper，本数据内无法补造。

| 样本数 | 区间 | 宇宙与ST退市口径 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 周t | 对照组差值t | 滚动样本外 | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3折（训练21-23→测2024、22-24→2025、23-25→2026部分年）；62候选集15格、548候选集9格，30种子/格；新试72个格-折训练评估＋6次选参，全格训练/测试值全报；548测试年事件18/15/34、交易中位仅5/3/6笔（极薄） | 全窗2021-01-04~2026-11-30（1431日）；面板2020-09-28~2026-12-08；测试年2024/2025/2026（2026至11-30） | 主板前缀600/601/603/605/000/001/002/003，点时isST<0.5剔真实ST，含面板内退市股（3446股）；62另上市≥120日、bad60=0 | 62：信号t-1、t收盘入场、持10日T+1、8槽、爆发日候选>20不进槽、封涨停不买/跌停顺延卖（近似）；548：pubDate后首交易日开盘买、持5日、单只1万整手顺序不重叠、开盘封死不买/跌停顺延卖；每窗资金重置1.0，62窗末强制平仓（截断持有）、548入场限窗内且离场≤窗末（防训练选参用测试年价格） | 冻结与重选逐折0.25%/0.5%/1%三档（见下表test_c025/c05/c10）；选参只用扣0.5%训练终值中位 | 测试2024-26逐年重启链式（扣0.5%）：62冻结1.5292 p10 1.3583 p90 1.8555、重选1.7662 p10 1.4840 p90 1.9666；548冻结1.4856 p10 1.3549 p90 1.5513、重选1.3323 p10 1.2403 p90 1.3784（基线全样本assert复现62=2.7307/548=1.9259） | 62链式回撤中位冻结-0.2781/重选-0.2748；548逐折回撤中位冻结-0.0152/-0.0265/-0.0713、重选-0.0152/-0.0282/-0.0849 | 不另造两段，以逐折训练3年/测试1年替代（见下表）；全样本两段见4471，不混读 | 62冻结测2024/25/26：1.1387/1.5600/0.8476，重选1.2183/1.5616/0.9066（2026双双<1）；548冻结1.0953/1.1063/1.2011，重选1.0953/1.1650/1.0441（重启口径≠4471连续逐年比） | 62链式中位曲线周t冻结0.994/重选1.386（150周）；548事件周等权t冻结2.100/重选2.357（19周，事件67/66） | 62无随机对照（沿4471），重选-冻结同种子配对t=3.789；548逐折同信号日全场随机对照中位冻结1.0961/0.9771/1.0010、差t -0.444/7.690/5.903，重选差t 1.809/10.506/-2.870；548重选-冻结配对t=-8.420（均为种子配对t，非抽样不确定性） | 本项即滚动审计，但为伪OOS：规则族/网格源于全样本含测试年，(a)冻结逐年非OOS、(b)重选亦不升级；冻结参数在6折训练中从未排第一（62名次5/6/8 of 15，548名次7/6/6 of 9） | 滚动重选不稳定且救不了近期衰减：62重选链式1.7662>冻结1.5292但2026测年双双<1，548重选链式1.3323<冻结1.4856，两候选维持paper-only、formal_pass=0。 | `cd ~/workspace/goals/goal-4/hidden_files/helper-1927-1215/4479_topic && python3 run.py > output.txt`（已实跑exit=0，约39秒；只读本地18w-work面板+fin_bs） |

## 口径与试次（写死，不用测试年调参）

- 候选集＝4471 预定 OAT 邻域格原样：62 基线＋价格2.4/3.6、爆发16/24、涨幅分位0.48/0.72、成交额分位0.16/0.24、回撤分位0.16/0.24、持8/12、槽6/10（15格）；548 基线＋pos60 0.32/0.48、价格2.4/3.6、持4/6、去重144/216（9格）。选参准则预定：训练3年扣0.5%终值跨30种子中位最高，并列取先列。代码顺序上先算训练选格、再算测试；全格测试值一并全报只为防挑，不回头改选。
- 无更早折：需3年训练且窗口2021年起，首个测试年只能是2024；2026为部分年（至2026-11-30）。
- 窗口重启与4471口径差异：每窗资金重置、62窗末强制平仓扣成本（4471期末盯市不扣未平仓成本，复现assert用4471口径）、548离场≤窗末且不重叠状态逐窗重置。故本项逐年数（如548冻结2024=1.0953、2026=1.2011）与4471连续逐年比（1.1193、1.1661）不可混读；链式终值亦非全样本终值的子段。
- 试次计数：新试72个格-折训练评估（62:15×3＋548:9×3）＋6次选参决策；继承试次（62全样本筛选、548累计548）不因本项清零，多重检验折扣不消失。

## 结果（output.txt原样节选）

```
REPLICA_OK 62 baseline=2.7307
FOLD62 test=2024 train=2021-2023 frozen cell=baseline train_med_c05=1.5175 frozen_train_rank=5/15 test_c025=1.1912 test_c05=1.1387 test_c10=1.0402 p10=1.0697 p90=1.2697 dd_med=-0.2315 entries_med=147
FOLD62 test=2024 train=2021-2023 reselected cell=price2.4 train_med_c05=1.6872 frozen_train_rank=5/15 test_c025=1.2736 test_c05=1.2183 test_c10=1.1147 p10=1.1087 p90=1.3350 dd_med=-0.1943 entries_med=147
ALLCELLS62 test=2024 baseline:train1.5175/test1.1387 price2.4:train1.6872/test1.2183 price3.6:train1.5133/test1.1632 burst16:train1.4751/test1.3035 burst24:train1.5119/test1.1674 qr0.48:train1.1978/test0.9277 qr0.72:train1.2748/test0.9706 qa0.16:train1.4174/test1.2602 qa0.24:train1.2661/test1.0607 qo0.16:train1.5642/test1.1477 qo0.24:train1.4297/test1.1616 hold8:train1.3154/test1.1252 hold12:train1.6744/test1.1015 slots6:train1.5821/test1.0585 slots10:train1.4786/test1.1168
FOLD62 test=2025 train=2022-2024 frozen cell=baseline train_med_c05=1.4702 frozen_train_rank=6/15 test_c025=1.6502 test_c05=1.5600 test_c10=1.3940 p10=1.4334 p90=1.8738 dd_med=-0.1489 entries_med=183
FOLD62 test=2025 train=2022-2024 reselected cell=price2.4 train_med_c05=1.7043 frozen_train_rank=6/15 test_c025=1.6501 test_c05=1.5616 test_c10=1.4026 p10=1.3926 p90=1.7541 dd_med=-0.1313 entries_med=173
ALLCELLS62 test=2025 baseline:train1.4702/test1.5600 price2.4:train1.7043/test1.5616 price3.6:train1.4040/test1.6050 burst16:train1.5720/test1.6634 burst24:train1.5864/test1.5600 qr0.48:train0.9162/test1.4646 qr0.72:train1.1747/test1.1871 qa0.16:train1.5955/test1.5379 qa0.24:train1.0837/test1.5589 qo0.16:train1.4709/test1.6626 qo0.24:train1.3607/test1.5650 hold8:train1.2932/test1.5479 hold12:train1.4656/test1.5829 slots6:train1.3627/test1.5904 slots10:train1.4220/test1.6330
FOLD62 test=2026 train=2023-2025 frozen cell=baseline train_med_c05=1.9353 frozen_train_rank=8/15 test_c025=0.8853 test_c05=0.8476 test_c10=0.7768 p10=0.7906 p90=0.8879 dd_med=-0.2773 entries_med=135
FOLD62 test=2026 train=2023-2025 reselected cell=burst16 train_med_c05=2.3223 frozen_train_rank=8/15 test_c025=0.9460 test_c05=0.9066 test_c10=0.8323 p10=0.8516 p90=0.9618 dd_med=-0.2748 entries_med=134
ALLCELLS62 test=2026 baseline:train1.9353/test0.8476 price2.4:train2.0966/test0.8905 price3.6:train1.8782/test0.8944 burst16:train2.3223/test0.9066 burst24:train2.0053/test0.8476 qr0.48:train1.4897/test0.8462 qr0.72:train1.2511/test1.1347 qa0.16:train2.0735/test0.8786 qa0.24:train1.5875/test0.8814 qo0.16:train2.0360/test1.1009 qo0.24:train2.1697/test0.8606 hold8:train1.7874/test0.9912 hold12:train1.9145/test0.9659 slots6:train1.9887/test0.8306 slots10:train1.8281/test0.9081
CHAIN62 frozen test2024-26 chained_med=1.5292 p10=1.3583 p90=1.8555 dd_med=-0.2781 week_t=0.994 nweeks=150
CHAIN62 reselected test2024-26 chained_med=1.7662 p10=1.4840 p90=1.9666 dd_med=-0.2748 week_t=1.386 nweeks=150
CHAIN62 diff_reselected_minus_frozen_paired_t=3.789 (same seeds; no random-market control for 62, as in 4471)
REPLICA_OK 548 baseline=1.9259
FOLD548 test=2024 train=2021-2023 frozen cell=baseline train_med_c05=1.3065 frozen_train_rank=7/9 test_events=18 test_days=12 trades_med=5 test_c025=1.1082 test_c05=1.0953 test_c10=1.0700 p10=1.0953 p90=1.1193 dd_med=-0.0152 ctrl_med=1.0961 diff_vs_ctrl_paired_t=-0.444
FOLD548 test=2024 train=2021-2023 reselected cell=price3.6 train_med_c05=1.4780 frozen_train_rank=7/9 test_events=17 test_days=12 trades_med=5 test_c025=1.1082 test_c05=1.0953 test_c10=1.0700 p10=1.0953 p90=1.1193 dd_med=-0.0152 ctrl_med=1.0310 diff_vs_ctrl_paired_t=1.809
ALLCELLS548 test=2024 baseline:train1.3065/test1.0953 pos0.32:train1.3355/test1.0502 pos0.48:train1.4377/test1.0953 price2.4:train1.3122/test1.0953 price3.6:train1.4780/test1.0953 hold4:train1.4180/test1.1037 hold6:train1.3537/test1.0928 dedup144:train1.3065/test1.0953 dedup216:train1.3065/test1.0953
FOLD548 test=2025 train=2022-2024 frozen cell=baseline train_med_c05=1.2220 frozen_train_rank=6/9 test_events=15 test_days=9 trades_med=3 test_c025=1.1141 test_c05=1.1063 test_c10=1.0909 p10=1.1063 p90=1.1128 dd_med=-0.0265 ctrl_med=0.9771 diff_vs_ctrl_paired_t=7.690
FOLD548 test=2025 train=2022-2024 reselected cell=hold4 train_med_c05=1.4753 frozen_train_rank=6/9 test_events=15 test_days=9 trades_med=4 test_c025=1.1759 test_c05=1.1650 test_c10=1.1433 p10=1.1402 p90=1.1745 dd_med=-0.0282 ctrl_med=1.0041 diff_vs_ctrl_paired_t=10.506
ALLCELLS548 test=2025 baseline:train1.2220/test1.1063 pos0.32:train1.1773/test1.0851 pos0.48:train1.3552/test1.1063 price2.4:train1.2291/test1.1063 price3.6:train1.3806/test1.1063 hold4:train1.4753/test1.1650 hold6:train1.4036/test1.1156 dedup144:train1.2220/test1.1063 dedup216:train1.2220/test1.1063
FOLD548 test=2026 train=2023-2025 frozen cell=baseline train_med_c05=1.2388 frozen_train_rank=6/9 test_events=34 test_days=13 trades_med=6 test_c025=1.2173 test_c05=1.2011 test_c10=1.1692 p10=1.1071 p90=1.2802 dd_med=-0.0713 ctrl_med=1.0010 diff_vs_ctrl_paired_t=5.903
FOLD548 test=2026 train=2023-2025 reselected cell=hold4 train_med_c05=1.4856 frozen_train_rank=6/9 test_events=34 test_days=13 trades_med=7 test_c025=1.0612 test_c05=1.0441 test_c10=1.0107 p10=0.9929 p90=1.0653 dd_med=-0.0849 ctrl_med=1.0964 diff_vs_ctrl_paired_t=-2.870
ALLCELLS548 test=2026 baseline:train1.2388/test1.2011 pos0.32:train1.1753/test1.1601 pos0.48:train1.2897/test1.0307 price2.4:train1.2691/test1.2011 price3.6:train1.2478/test1.2011 hold4:train1.4856/test1.0441 hold6:train1.3987/test1.2949 dedup144:train1.2126/test1.2011 dedup216:train1.2388/test1.2011
CHAIN548 frozen test2024-26 chained_med=1.4856 p10=1.3549 p90=1.5513 week_t=2.100 nweeks=19 events=67
CHAIN548 reselected test2024-26 chained_med=1.3323 p10=1.2403 p90=1.3784 week_t=2.357 nweeks=19 events=66
CHAIN548 diff_reselected_minus_frozen_paired_t=-8.420 (same seeds)
NOTE (a)frozen yearly = full-sample-selected rule description, not OOS; (b)rolling reselection within full-sample-derived grid = pseudo-OOS, cannot upgrade; true OOS requires rule+grid frozen before test period / forward paper
formal_pass=0 (rolling pseudo-OOS audit only; no test-year tuning, paper-only candidates unchanged)
```

读法：①冻结参数在6折训练中从未被选中（62名次5/6/8、548名次7/6/6），即全样本选出的参数不是任一时点滚动训练会选的参数——全样本选参痕迹明确，(a)逐年段不得称OOS。②62重选（price2.4、price2.4、burst16）链式1.7662>冻结1.5292，但训练最优与测试最优脱节（2024训练选price2.4测1.2183、测试最高burst16=1.3035；2026训练选burst16测0.9066、测试最高qr0.72=1.1347），且2026冻结/重选双双<1，近期衰减滚动选参也救不回。③548重选（price3.6、hold4、hold4）链式1.3323<冻结1.4856，2026重选hold4测1.0441远低于冻结1.2011且对照差t=-2.870；测试年交易中位仅3~7笔，逐折数字极薄、种子配对t大只反映种子间方差小而非证据强。④成本三档下结论方向不变（62测2026冻结0.8853/0.8476/0.7768、重选0.9460/0.9066/0.8323）。

## 未核实与边界

- 伪OOS不升级：规则族/网格含测试年信息，真OOS未核实、只能靠冻结后前向paper积累；本项任何数字不得用于改冻结参数（如不得因重选链式更高就换price2.4/burst16）。
- 沿用4471边界：财报当前快照重述回写泄露未核实、pubDate无盘中时刻、面板日收益连乘（|日收益|>25%置0）精确复权/分红未核实、封涨/跌停近似真封单未核实、真实滑点未核实（两候选纸面均0样本推进中）。
- 548对照为4471式重实现采样（逐日全场随机抽一），与原548对照RNG不同，只作折内描述；62无随机对照。
- 仅3折、2026部分年、548逐折交易极薄；选参准则只用训练终值中位（未做训练内风险调整），换准则等于新增试验，本项不换。任一格/折未经五线＋代码末位奇偶分半，按报告门槛不得报过线。正式主线仍0，两候选paper-only不变。

formal_pass=0
