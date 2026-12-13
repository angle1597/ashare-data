# 1663 12-14六源补齐执行检查脚本：1658清单逐源可达性/字段dry-run（2026-12-13）

只记录，不判定。依据1658六源清单（isST/amount/官方preclose/name/竞价/首分钟）+1648/1653缺字段口径。run.py为**本地dry-run**：实读data-3y csv.gz全量2313238行、三npz字段、本地脚本字段token（grep不执行）、本地竞价/分钟产物存在性；**不联网抓新数据**（避免403/429与周末无数据误判），故六源外部可达性一律记未核实，12-14当日值均为未来时点、本地必然缺失。

## P2固定表（本项无回测）

| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | 成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | 最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | 按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用（数据dry-run，新增试次0） | 检查日2026-12-13；本地数据至2026-12-11、面板至2026-12-08 | 主板3446 v2；isST末非空2026-12-08、12-09~11全空白（run.py实测），退市覆盖未核实 | 不适用（只记录，12-14四时点沿1648） | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 不适用/未核实 | 未核实 | 六源本地均有缺口（见下表），脚本字段证据存在但外部可达性未核实，12-14补不齐只记录不判定 |

可复跑命令：`cd ~/workspace/1663_task && python3 run.py > output.txt 2>&1`（stdlib+numpy，约15秒，不联网）

## 六源逐源记录（output.txt SOURCE行）

| 源 | 本地数据覆盖（实测） | 本地脚本字段证据（grep，未执行） | 缺口 | 可达性 |
|---|---|---|---|---|
| isST | csv末非空2026-12-08；12-09/10/11空白3192/3192、3192/3192、3191/3191；bs_aligned_v2.npz含isST、days末2026-12-08 | `ashare-data/fetch_bs.py` FIELDS含isST（baostock）；collect_3y新浪段留空 | 12-09~11及12-14逐日值本地缺 | 未核实（未联网） |
| amount | csv末非空2026-12-08（12-08仅1/3192空白）；12-09~11全空白；bs npz含amt末2026-12-08 | fetch_bs FIELDS含amount；helper-02新浪spot有amount_at_snapshot（快照额，非日amount） | 12-09~11日amount本地缺 | 未核实 |
| 官方preclose | csv无preclose字段（HAS_OFFICIAL_PRECLOSE_FIELD=False）；prev_close末非空2026-12-11、空白0，系上一交易日close推导（1658 mismatch=0） | fetch_bs FIELDS含preclose；helper-02把新浪昨收标preclose（`preclose=df["昨收"]`），官方性未核实 | 无本地官方preclose序列，12-14值缺；除权日差异未核实 | 未核实 |
| name | csv无name字段；本地无meta.csv/daily_bs.parquet/out（exists=False） | fetch_bs query_stock_basic含name；helper-02名称→name；zt.py涨停池n→name、ann.py short_name/secName（均为部分宇宙） | 无本地全宇宙name表 | 未核实 |
| 竞价 | helper-02测试产物2026-12-11 test_mode=True、snapshot 13:29:15、主板3191行（非09:25快照，parquet 174087字节、本机无pyarrow列未核实）；.crawl-tmp/run/auction/data条目0；本地hf_auc/hf_m5 parquet计数0 | crawl/auction.py通达信opening_match_history→auc_price；helper-02新浪spot今开；hf_backfill抽09:30 bar（docstring称历史至2026-08，未核实） | 12-14 09:25快照为未来时点、本地无；三条脚本路线均未在本项验证可达 | 未核实 |
| 首分钟 | 本地无首分钟产物（上行计数0） | hf_backfill为1min源+5min resample，grep命中3均为1min/resample token，**无09:31/first_min显式抽取**；helper-02该token命中0 | 09:31首分钟价无本地数据、无显式抽取脚本（1648/1653记missing_first_min） | 未核实 |

## 执行检查要点（12-14照此逐源核，只记录）

1. isST/amount：先看补齐文件末日是否≥2026-12-11且12-09~11空白归零（本脚本CSV_DATE/CSV_LAST_NONBLANK口径复跑比对）；候选源脚本fetch_bs.py（baostock，一次含preclose/amount/isST/name-meta），但本地无其产物、可达性未核实，403/429停采记录不绕过。
2. 官方preclose/name：本地两表皆无字段；helper-02新浪spot脚本同时含name/昨收/今开/成交额，09:25~09:30一次快照可覆盖name+preclose口径+竞价开盘三项，但昨收官方性、快照时点偏差均未核实，须标注来源不冒充官方。
3. 竞价：三路线（通达信auction.py/新浪spot helper-02/HF 09:30历史bar）字段口径不同（auc_price vs 今开 vs 09:30 bar），12-14用哪条须在记录中写明source，缺失记missing不插补（1648）。
4. 首分钟：现无抽取脚本，12-14前若不补脚本则轨B只记missing_first_min（1648/1653），不用日线价冒充。
5. 面板npz三件末日均为2026-12-08，12-09~11行未补（gate精确口径待复核，沿1658）。

## 未核实

六源外部可达性（本项未联网）、baostock/通达信7709/新浪spot在12-14的可用性与限速、昨收与官方preclose除权日差异、helper-02测试parquet列内容（无pyarrow）、HF 1min数据集末日、isST在12-09~11的变化——均未核实。

## 结论

dry-run完成：六源本地覆盖与脚本字段证据逐源记录如上——isST/amount止于2026-12-08、官方preclose与name本地无字段无表、竞价仅有12-11测试快照（非09:25）、首分钟无数据无抽取脚本；fetch_bs.py与helper-02脚本字段上可覆盖前五源但可达性未核实，12-14逐源补齐后复跑本脚本比对，补不齐只记录不判定。
