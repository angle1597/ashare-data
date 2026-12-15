# 4108 北向持股季度版与冷门池交叉重做（未做：北向仍0行）

| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% 三列 | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组（主板等权＋同期随机）及差值的 t 值 | 滚动样本外（前 3 年定参测下一年） | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 未做：北向数据文件0个/0行，交叉笔数0、独立周数0（output.txt） | 未核实（无北向数据，无区间） | 未核实（未构造信号；62候选冷门池未交叉） | 不适用（未做） | 不适用/不适用/不适用 | 不适用（未核实） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 北向季度快照本地仍0文件0行，4108未做、与62候选交叉计数0，formal_pass=0。 |

可复跑命令：`python3 run.py`（同目录，输出存 `output.txt`，表内数字从该输出复制）

## 卡点证据（数字引自 output.txt）

- 全 workspace（排除 venv/.git）按文件名含 north/hsgt/mutual_stock/北向 扫描：`north_named_files_total=7`，全为脚本/日志/报告（north.py×2、north*.log×3、17_north.md、51_north_cold.md），`north_data_files=0`、`north_data_rows_csv_sum=0`、`quarterly_snapshot_files=0`。
- 三个北向落盘目录均存在但空：`.crawl-tmp/run/north/data files=0`、`.crawl-tmp/fixes/run/north_q/data files=0`（季度版）、`.crawl-tmp/fixes/run/north_day/data files=0`（日频版）。
- 失败日志：`north.log busy_count=5`、`north_q.log busy_count=5`（源站「服务器繁忙」，RPT_MUTUAL_STOCK_NORTHSTA）；与 4017 真缺口一致：北向日频0行、2024-08-19后仅季度披露且季度快照本地亦0行（4017/1347，1347 亦记 LOCAL_NORTH_FILES n=0）。
- 本轮未爬新源、未绕 403/429，未做与62候选的交叉计数（`cross_with_62=未做(北向0行)`）；即使补到季度快照，1347 已判季度版过薄（每季冷门候选中位1-3只、信息年龄中位35日），1352 已关闭入账，重开条件见 1352。
- formal_pass=0（未做，无策略候选，不触发分半验证门槛）。
