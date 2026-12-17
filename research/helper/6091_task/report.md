# HELPER 6091 548 fin_bs双格式一致性

机制：季报epsTTM负转正披露后重定价买盘（548冻结口径）；本项只查双格式一致性，不触发纸面。

| P2 固定表 | 内容 |
|---|---|
| csv.gz | 110,761行、11列、3,397股；pubDate 2018-04-04..2026-11-02；statDate最大2026-09-30；sha256[:16]=a53db26c2335563c |
| parquet | footer解码num_rows=110,761、row_groups=1、schema同11列（另__index_level_0__）；footer统计pubDate 2018-04-04..2026-11-02、statDate 2018-03-31..2026-09-30；sha256[:16]=7804ad7bdcd08cd1 |
| 一致性 | 行数一致、pubDate/statDate极值一致；逐单元格相等未核实（本环境无pyarrow/fastparquet/duckdb，未全量解码parquet） |
| 纸面触发 | pubDate最大2026-11-02无新鲜披露，不触发，548纸面HOLD 0/30 |
| 结论一句 | fin_bs双格式行数与日期极值一致（逐格未核实），无新鲜披露，HOLD 0/30，formal_pass=0 |

可复跑：`python3 ~/workspace/6091_task/run.py`（exit=0）。
formal_pass=0（只查一致性，不新报过线）。
