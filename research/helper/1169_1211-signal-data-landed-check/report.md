# 第1169项：12-11信号数据落地核对

| P2 固定表 | 值 |
|---|---|
| 类型 | 数据落地只读核对（非回测，不抓新数据、不改规则、不下单、不改TODO） |
| 样本数（笔数／独立周数） | 不适用（核对项，无回测）；日线文件总行2,313,238、2026-12-11行3,191 |
| 区间 | 核对日2026-12-11（1165未核实项）；文件区间2023-12-12~2026-12-11，max_date=2026-12-11 |
| 宇宙与 ST/退市口径 | 文件为3446主板v2宇宙（manifest口径，未改）；但12-11行isST全空（3191/3191），点时ST口径在12-11未落地 |
| 入场与离场时点 | 不适用（核对项）；12-14入场/真实9:25竞价未核实（本项未查，沿1165） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（无回测终值） |
| 终值中位 p10 p90 | 不适用（无回测） |
| 最大回撤 | 不适用（无回测） |
| 两段（2021–23／2024–26） | 不适用 |
| 逐年 | 不适用 |
| 按周等权 t 值 | 不适用 |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用 |
| 滚动样本外（前3年定参测下一年） | 不适用 |
| 试了多少组参数 | 0组（未调参、未改规则） |
| 结论一句 | 12-11日线本地已落地（3191行，OHLCV齐）但amount/isST/turnover全空且未入仓库，cold_2026-12-11.json本地与仓库均无（404证据）——1165的4项未核实只解除「日线有无」一半，信号生成仍阻塞。 |

可复跑命令：`python3 run.py`（本目录；只读扫本地csv.gz+cold目录、PAT get-file探仓库5路径，stdout原样存output.txt）

## 证据（output.txt原样数字）

- 12-11日线本地落地：`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`（87,988,796字节），total_rows=2313238，max_date=2026-12-11，per_day 12-09=3192/12-10=3192/12-11=3191，与summary.json一致。1165时「daily_bs max 2026-12-09、12-10/11不在本地」已被此文件（2026-12-12收集） supersede——仅就本地日线有无而言。
- 字段完整性（12-11行）：header=date,code,symbol,open,high,low,close,volume,amount,prev_close,isST,turnover,source；空值 amount=3191、isST=3191、turnover=3191（全空），其余字段无空；source全为sina_kline。manifest亦载明新浪补数段此三字段留空、prev_close为上一交易日close非官方preclose。63漏斗含amt与eligible（ST/价格）过滤，凭此文件单独生成12-11信号时amt/isST口径未核实，不得用旧值冒充。
- 仓库未落地：`research/data/ashare_mainboard_daily_20231212_20261211.csv.gz` get-file status=404（manifest亦写「本地落盘，未推仓库」）。
- cold json未落地：本地63目录（helper-63/paper）只有cold_2026-12-09.json，60目录最新2026-12-09，helper861/src最新cold为2026-12-09；local_cold_1210_or_1211_found=[]。仓库`research/helper/paper/cold_2026-12-11.json`=404、cold_2026-12-10.json=404、2026-12-11.json=404；对照cold_2026-12-09.json=200（1676字符），探针路径有效、404为真缺失证据。
- 1165其余两项本项未查、仍未核实：真实9:25竞价、触发责任人/时点。

## 判定

`summary daily_1211_local_landed=True rows1211=3191 cold_1211_landed=False repo_cold1211_status=404`
`verdict item1169 daily1211=LANDED_LOCAL_ONLY cold1211=NOT_LANDED_EVIDENCED auction0925=unverified trigger=unverified no_new_data_fetched=True no_rule_change=True`

无过线候选（核对项不产生候选）；未联网抓新数据冒充落地，未改HELPER_TODO，不下单不动真钱。
