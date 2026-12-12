# 665 数据落地复查十八（完整日线未落地＋notice≤2026-12-07可测106条清单与类别分布）

| 样本数 | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 复查仓库+4本地源；公告全表8503条实读，notice≤2026-12-07共106条/38只 | 面板2018-01-02..2026-12-08；daily_bs至2026-12-09；公告notice 2026-12-07..12-12 | 主板3446；12-09~11仅价格，amount/isST/turnover非空=0（实扫），ST过滤不可用 | 不适用（复查，未真复跑） | 不适用/不适用/不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 12-10/11完整日线仍未落地、新增可回测0天不空跑；106条清单已列csv，类别以空47（cninfo无type_name）与「其他」17为最大两类。 |

可复跑命令: `cd ~/workspace/goals/goal-4/hidden_files/helper-1207/665_recheck18 && python3 run.py`（数字原样自 output.txt；公告parquet需pyarrow，沙箱无系统pyarrow，脚本自动用 /tmp/pyarrow_pkg 的 pyarrow 14.0.2，缺失时该段打印未核实；含PAT查仓库+data-3y全扫，约17秒）

试验计数：复查1次（仓库+4本地源）+公告106条清单/类别/完整性核对1份，0参数扫描，**0新参数格**。纸面研究，无过线候选，不下单；未推送GitHub、未改HELPER_TODO（父级统一推）。

## 数据落地证据（原样自output.txt）
- 仓库 angle1597/ashare-data（PAT API）：pushed_at=2026-12-12T04:00:40Z（660时为03:53:59Z，有新推送），但 research/data/v2/README.md 仍载 cache_full5_9y 2018-01-02→2026-12-08（2167×3446）、cache_full5_v2 至2026-12-08——新推送未带来越过12-08的面板。
- 本地面板 cache_full5_9y 2167天止2026-12-08；daily_bs.parquet footer date max=2026-12-09（7个row group）。12-10/11完整日线（含isST/amount）未落地，新增可回测0天，按任务原文不真复跑冷门+R2（复跑=空跑）。
- data-3y实扫：12-08行3192、amount/isST/turnover非空3191/3192/3191；12-09/10各3192行、12-11 3191行，三天amount/isST/turnover非空均为0、仅close有值，PARTIAL_PRICE_ONLY与660一致、零变化。

## 公告106条清单与类别分布（增量：660只计数分档，本次实读parquet逐条列单+类别+完整性）
- 全表实读8503行（660时parquet行数未核实、日志逐日和8504差1条）：逐日106/1996/2032/2074/1735/560，差在12-12日志561 vs 实表560（upsert去重1条，与ann.py按art_code+code去重口径一致，推断标注）；来源 em 4274 / cninfo 4229。抓取后公告齐全性未核实。
- notice≤2026-12-07：106条，全部notice=2026-12-07，em 59 / cninfo 47，涉及38只股票；清单见 `ann_notice_le_20261207_106.csv`（notice_date/code/name/type_name/type_code/title/display_time/source/art_code）。
- 完整性：art_code/code/name/title/type_code/notice_date/display_time缺失均为0；type_name缺失47条，恰为cninfo的47条（cninfo源不填type_name，见crawl/ann.py，属源口径非丢数）；(art_code,code)重复0，code非6位0。
- display_date分布：2026-12-06共36、12-07共69、12-09共1（该1条notice记12-07但display在12-09，T+1入场时点需按display核，清单已保留display_time）。
- 类别分布（type_name全串45种；按`|`拆标签共124个标签、45种）：(空)47、「其他」17、关联交易4、高管人员任职变动4、股东/实际控制人股份增持3、收购出售资产/股权3、摘牌公告2、深主板再融资审核注册结果通知2、董事会决议公告2、借贷2、分配方案实施2、沪主板再融资问询与回复2、获得认证2，其余32种各1（全表见output.txt ANN106_CAT行）。即106条里可直接按类别测的em子集仅59条、且「其他」占17，类别信号密度低；持有/离场窗越12-09仍无完整日线，无完整收益窗，不立新规则。

## 结论
完整日线未落地（面板止12-08、daily_bs止12-09、12-09~11仅价格），不空跑；公告106条清单+类别+完整性已交付，待12-10/11完整日线落地后再真复跑。
