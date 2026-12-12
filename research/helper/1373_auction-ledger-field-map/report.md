# 1373 竞价脚本与台账字段对接校验（1368输出→1345 signals/daily竞价字段，合成3例全链路）

## P2 固定表（数字原样复制 output.txt；本项是字段对接校验非回测，0联网、0真实抓取、0成交）

| 项 | 值 |
|---|---|
| 样本数 | 合成3例（落带/带外/缺失no_open_price）+全缺失daily子校验，13/13 PASS（output.txt `SUMMARY1373 checks=13/13 PASS cases=3 map_rows=16 gaps=7 network=0 backtest=0`）；真纸面样本仍0日/0笔 |
| 区间 | 无回测区间，不适用；合成日2026-12-14、竞价时点09:25:03（照1368规格） |
| 宇宙与 ST/退市口径 | 不适用（合成代码600000/000001/600001、合成价prev_close=10.00，非真实行情）；实盘宇宙/ST口径照1345/1358，本项未核实 |
| 入场与离场时点 | 不适用（不下单）；判定照1368：ratio=auction_price/模板prev_close∈[0.960,0.970]含端点 |
| 成本 0.25%/0.5%/1% 终值中位 | 不适用（非回测），未核实 |
| 终值中位 p10 p90（0.5%） | 不适用，未核实 |
| 最大回撤中位（0.5%） | 不适用，未核实 |
| 两段 2021–23/2024–26（0.5%） | 不适用，未核实 |
| 逐年 2021–2026（0.5%） | 不适用，未核实 |
| 按周 t 中位（0.5%） | 不适用（0周），未核实 |
| 对照组及差值 t | 不适用，未核实 |
| 滚动样本外 | 不适用；真纸面竞价抓取尚未实跑，本项为对接前置校验 |
| 结论一句 | 1368行级字段16行映射到signals(30字段)/daily(45字段)竞价段，合成3例全链路13/13 PASS：缺失全留空不填0、reject=no_open_price、daily聚合一致、全缺失时band/signal留空非0；7处无专列须折叠登记（见下），无过线候选。 |

可复跑命令：`cd research/helper/1373_auction-ledger-field-map && python3 run.py > output.txt 2>&1`（纯本地合成样本，不联网，退出码0=PASS；输出原样见 output.txt）

交付文件：`report.md`、`run.py`、`output.txt`。未改 HELPER_TODO.md，未做真实竞价抓取。

## 1. 字段来源（PAT get-file 已核）

- `research/helper/1368_auction-fetch-draft/report.md`+`run.py`+`output.txt`：行级输出，成功行11字段 `code/auction_price/auction_time/auction_volume/volume_unit/open_ratio/pass_open_band/reject_reason/data_status/source/notes`；缺失行只有7字段（无 auction_time/auction_volume/source 键），`auction_price/open_ratio/pass_open_band=None`、`reject_reason=no_open_price`、`data_status=missing_auction`。
- `research/helper/1371_eps-ledger-day1-generator/report.md`+`signals.csv`（30字段）+`daily.csv`（45字段）：表头逐字抄入 run.py。signals 竞价段为 `open_price/prev_close/open_ratio/pass_open_band/selected/reject_reason/source_snapshot/notes`；daily W4段为 `w4_candidates_today/w4_band_events_today/w4_signal_day/w4_position_code_eod`，另 `data_status/data_source/data_asof/notes`。

## 2. 映射表（16行，output.txt MAP 行原样）

直映：`auction_price→open_price`、`open_ratio→open_ratio`、`pass_open_band True/False/None→1/0/留空`、`reject_reason→reject_reason`（''留空）、`notes→notes`；`code` 裸6位→`sh/sz`前缀（1371 用 sz001234 式）；`prev_close` 取模板值非源值（1368 mismatch 时保留模板）。
daily 聚合：`w4_candidates_today=行数`、`w4_band_events_today=count(pass=1)`、`w4_signal_day=any(pass=1)`；全缺失时后两项留空非0（1358 经1368 转述）。

无专列、须折叠登记的7处（gaps=7）：①1368行不带 prev_close，映射器须另收 template_prev；②source、③auction_time 折进 `source_snapshot=source@date time`；④auction_volume+volume_unit 折进 notes（量纲 unit_unverified）；⑤signals 无 data_status 列，行级折进 notes 标签、daily 级写 data_status/notes；⑥selected 非1368决定，映射器留空待选择步；⑦daily 无竞价专属 source 列，批次源/尝试日志折进 data_source/data_asof/notes。

## 3. 合成3例全链路（output.txt）

- 落带 sh600000：open_price=9.65、open_ratio=0.965000、pass_open_band=1、reject_reason留空、source_snapshot=`sina_hq@2026-12-14 09:25:03`。
- 带外 sz000001：open_price=9.90、open_ratio=0.990000、pass_open_band=0、reject_reason=outside_band。
- 缺失 sh600001：open_price/open_ratio/pass_open_band/selected/source_snapshot 全留空（不填0），reject_reason=no_open_price，notes 含 `data_status=missing_auction;missing_row;partial_missing_1/3`，prev_close 仍登记模板10.00。
- daily 聚合：w4_candidates_today=3、w4_band_events_today=1、w4_signal_day=1、data_status=partial_missing_auction（提议枚举，未核实）、notes=`auction_judged=2/3;auction_missing=1`；计数与 signals 逐行核对一致，CSV 回读表头逐字一致、空值不丢。
- 全缺失子校验（单行缺失）：w4_candidates_today=1、w4_band_events_today/w4_signal_day 留空、data_status=missing_auction——缺失登记与「0个落带」可区分。

## 未核实清单

真实竞价值与抓取、volume 量纲、selected 选择步规则、daily data_status 枚举（partial_missing_auction 为本项提议，1345/1371 未见）、line 名 w4_auction（提议，1371 首日为 eps_cold）、stage_reached=auction 取值——均未核实，已标注未编。试次：0新参数、0搜索、0回测、0联网。纸面only，不下单；只新增 research/helper/1373_auction-ledger-field-map/，未改 HELPER_TODO.md 与 research/ 已有文件。
