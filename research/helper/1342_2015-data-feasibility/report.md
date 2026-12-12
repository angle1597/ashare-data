# 1342 2015压力数据可行性：本地/仓库已有源能否拼2015主板日线+ST口径（只读盘点，不爬取/不推送/不改TODO）

建议仓库目录名：`1342_2015-data-feasibility`（本项只本地交付）。

## P2 固定表（数字原样复制 output.txt；本项为数据盘点非回测，不适用格写 n.a.＋理由）

| 项 | 内容 |
|---|---|
| 样本数（笔数／独立周数） | n.a.（非回测）：盘点源见下表；2015段本地行数=0（所有日线源起始≥2018-01-02） |
| 区间 | 已有最长回溯 daily_bs/9y面板 2018-01-02..2026-12-08/09；目标2015段与已有源之间还有2016–2017两年空档（若只补2015单年则与2018面板不连续） |
| 宇宙与ST/退市口径 | meta.csv rows=3397、ipoDate 1990-12-10..2026-11-03、outDate非空203（2018-07-13..2026-11-13）；2015年在市（按meta推）2313只；2015前/2015–2017退市股不在meta内，未核实缺多少 |
| 入场与离场时点 | n.a.（无交易信号） |
| 成本0.25%/0.5%/1%三列 | n.a.（无回测） |
| 终值中位p10p90 | n.a.（同上） |
| 最大回撤 | n.a.（同上） |
| 两段2021–23／2024–26 | n.a.（同上；覆盖分段见下表） |
| 逐年 | n.a.（同上） |
| 按周等权t值 | n.a.（无收益序列） |
| 对照组（主板等权＋同期随机）及差值t | n.a.（无策略收益可对照） |
| 滚动样本外 | n.a.（非参数/策略验证） |
| 结论一句 | 本地拼不出2015：OHLCV/isST/退市名单/财报四样全缺（最长只到2018-01-02）；但最小补源路径现成——把已有 baostock 流水线 `fetch-daily.yml` 的 START 从2018-01-01改到2015-01-01在 Actions 分片跑一遍即可同口径补齐（含isST/preclose/turn/amount），唯一未核实是 baostock 对2015–2017退市股与2015年isST字段的实际返回完整性，须先小闭环5只验证再全量。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0507-1213/1342_2015-data-feasibility && python3 -u run.py > output.txt 2>&1`（只读本地 npz/parquet/csv/脚本清单，不联网；实测约27秒）

## 各源覆盖表（数字源自 output.txt）

| 源 | 位置 | 覆盖起止 | 规模/字段 | 到2015差多少 |
|---|---|---|---|---|
| 9y日线面板 | `18w-work/data/cache_full5_9y.npz` | **2018-01-02..2026-12-08**，2167日×3446只 | O/H/L/C/V（不复权口径，未在本项核实） | 差2015-01-01..2017-12-31整3年 |
| daily_bs 长表 | `18w-work/data/daily_bs.parquet` | **2018-01-02..2026-12-09** | rows=6648798；date/code/open/high/low/close/preclose/volume/amount/turn/tradestatus/isST/pctChg；isST_true=285107 | 同上3年；但字段最全，是补源目标格式 |
| 6y面板族 | `18w-work/data/cache_full5{,_v2,_stfiltered}.npz` | 2020-09-28..2026-12-08，1500日×3446（stfiltered 3223） | O/H/L/C/V | 差5年+ |
| v3_ext面板+对齐 | `helper942/cache_full5_v3_ext.npz`+`bs_aligned_v3_ext.npz`(isST/amt)+`turn_aligned_v3_ext.npz` | 2020-09-28..2026-12-11，1503日×3446 | OHLCV+isST+amt+turn | 差5年+ |
| data-3y合并表 | `~/workspace/data-3y/` summary.json自报 | 2023-12-12..2026-12-11，727日 | total_rows=2313238；prev_close非官方preclose（manifest自报） | 差8年 |
| 财报 fin_bs | `18w-work/data/fin_bs.parquet`＝`ashare-data/research/data/cache_fin_bs.parquet` | statDate 2018-03-31..2026-09-30；pubDate 2018-04-04..2026-11-02 | rows=110761；roeAvg/epsTTM等 | 2015财报全缺（若策略用eps/ROE过滤需另补，`fetch_fin.py`+`fetch-fin.yml`现成，未核实其START参数） |
| meta 上市/退市 | `18w-work/data/meta.csv` | ipoDate 1990-12-10..2026-11-03；outDate非空203，2018-07-13..2026-11-13 | rows=3397，字段 code/name/ipoDate/outDate/type/status——**有上市日期字段** | 2015年在市2313只可推；但2018-07-13前退市股不在表内（outDate最小值即证据），2015宇宙会系统性漏掉2015–2018退市股，漏多少未核实 |
| 仓库 data/ 清单 | `ashare-data/research/data/` | cache_full5.npz.part00–04（6y面板分片）、cache_fin_bs、cyq5(1500×3223)、events/bkflow/gdhs pkl、债券/基金/margin_sse/zt_pool两日 | 见output.txt E段 | 无2015日线；pkl类覆盖未逐个打开，未核实（按命名为2020起面板的派生，估算） |
| HF分钟数据集 | `crawl_draft/hf_backfill.py` 脚本头自报 | vessel888/china-a-share-1min-ohlcv，**2010-01-04..2026-08-06/07**（脚本注释，本轮未联网核实） | 1分钟OHLCV，可聚合日线；现脚本 START默认2021-01-01、只抽竞价+5分钟 | 覆盖含2015，但无isST/amount/turn/preclose，且全量约35GB（既有记录，未核实）；只作OHLCV交叉校验备选 |

## 缺口清单（拼2015主板日线缺什么）

1. **OHLCV**：全缺。本地最早2018-01-02，2015年0行。
2. **isST（点时）**：全缺。bs_aligned/daily_bs的isST都始于2018/2020；2015年ST名单无任何本地源，**严禁用现名推历史ST**（幸存者偏差，老2.363x即因此作废）。
3. **退市名单/2015宇宙**：半缺。meta可推2015年在市2313只，但2015–2018-07退市股不在meta（outDate最小2018-07-13），直接用meta建2015宇宙=幸存者偏差，偏差大小未核实。
4. **复权**：现有面板为不复权+preclose可自算后复权（fetch_bs.py头注释）；2015段同口径补即可，不需单独复权因子源；除权日preclose口径与现有段一致性未核实（同源同字段，风险低，估算）。
5. **amount/turn/tradestatus/pctChg**：全缺（随日线一并补，baostock同接口字段）。
6. **财报（statDate/pubDate）**：2015全缺；仅当被测策略含eps/ROE/亏损过滤时才必需。
7. **2016–2017连续性**：若2015段要与2018面板拼成连续序列做滚动/动量预热，必须连2016–2017一起补；只补2015单年则只能做独立压力段（预热窗口需另留2014尾或接受冷启动，未核实各策略预热需求）。

## 最小补源路径（已有脚本只读盘点，research/下crawl相关）

| 步 | 路径 | 做法 | 未核实项 |
|---|---|---|---|
| 1 小闭环验证 | `ashare-data/fetch_bs.py`（baostock，FIELDS含isST/preclose/turn/amount，adjustflag="3"不复权，START环境变量默认2018-01-01，宇宙过滤 outDate==""或>=START） | START=2015-01-01先跑5只（含1只2015年ST股、1只2016–2017退市股、1只2015新股），核对行数/isST非空/preclose | baostock在沙箱连通性未核实（既有记录TDX/push2受阻，baostock未测）；2015年isST字段是否真实点时未核实；query_all_stock是否返回2015–2017退市股未核实（meta现状暗示当前宇宙查询只含2018后退市） |
| 2 全量回填 | `.github/workflows/fetch-daily.yml`（workflow_dispatch带start输入，10分片矩阵，timeout 340min/片，merge后发Release data-latest） | dispatch时 start=2015-01-01（建议连2016–2017一起，即START=2015-01-01、END保持至今，整表重拉同口径，避免拼接缝）；产物daily_bs.parquet+meta.csv | 单片时长/ baostock限流未核实（403/429按纪律停并记录）；重拉后与现daily_bs在2018重叠段逐值一致性须核对，未核实前不替换现有面板 |
| 3 宇宙修正 | 同上meta.csv（START前移后outDate>=2015-01-01的退市股应被纳入，脚本第22行逻辑） | 核对新meta行数>3397、outDate最小值<2018-07-13、2015年在市数≥2313 | 若baostock股票列表本身不含早期退市股，此步无效，须另找退市名单源（未核实有无现成源）——这是整条路径最大风险点 |
| 4 财报（可选） | `fetch_fin.py`+`.github/workflows/fetch-fin.yml` | 同法前移起始年到2015 | fetch_fin.py参数形式本轮未读，未核实 |
| 5 备选校验 | `crawl_draft/hf_backfill.py`（HF 2010起1分钟） | 仅当baostock 2015段OHLCV存疑时，抽样聚合日线交叉核对；改START=2015-01-01 | HF数据集2015段完整性/退市股覆盖未核实；无isST，不能替代主路径 |
| 不用 | crawl_draft其余16脚本（ann/zt/hot/margin/lhb/north/holders/fflow/board/auction/bigorder/emdc/daily_zt_pool/realtime_*） | 均为事件/快照类，无2015日线回填能力（按文件名+既有盘点，逐个未读，未核实） | — |

注：本项不执行以上任何一步（不爬取不绕限）；Actions跑法为既有workflow的既定用法，dispatch需父级/用户批准后另行执行。

## 2015段可跑的最小数据规格

- 字段（与daily_bs同构，13列）：`date,code,open,high,low,close,preclose,volume,amount,turn,tradestatus,isST,pctChg`；面板化后另需 `days`（交易日历）+`syms`（含2015–2017退市股的宇宙）+isST/amt/turn对齐矩阵，与helper942三件套同形。
- 行数量级（**估算**，output.txt G段）：2015年在市2313只（meta推，漏早期退市股故为下限）×约244交易日（估算，未核实2015实际交易日数）≈ **564372行（估算）**；240–250日区间555120–578250行（估算）。连2016–2017三年合计约170万行量级（估算），仍小于现daily_bs的6648798行，存储/分片无压力（估算）。
- 验收门（补源后、跑回测前）：①2015段每交易日行数与在市数对账；②isST_true>0且逐月变动（防占位全False）；③退市股末日行存在（防幸存者偏差）；④2018重叠段与现daily_bs逐值一致；⑤停牌日tradestatus=0占比合理。五门未过，2015压力结果不报。

## 判定

**有条件可行**：本地现拼不可行（四缺），但补源路径是现成流水线改一个START参数+Actions分片跑，不需新爬虫；成败押在baostock的2015年isST真实性与早期退市股覆盖两项未核实上，小闭环5只先行验证即可定性。
