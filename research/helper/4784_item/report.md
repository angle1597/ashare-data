# 4784 评分板首采记录文件命名与归档规格预注册（续4779）

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本0.25/0.5/1% | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 合成三件套/0周，无交易 | 合成时点；真实台账0行 | 主板、点时isST缺失fail-closed；评分只排除 | 09:25截止/09:27选股 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 未测 | 命名与sha256清单冻结、篡改整日拒绝，formal_pass=0 |

## 冻结规格
- 原始榜单：`scoreboard_raw_YYYYMMDD_HHMMSS.<ext>`（ext 按原样，如 html/json/csv/png，不转码不改名内容）。
- 台账：`score_ledger_YYYYMMDD.csv`；拒绝记录：`score_reject_YYYYMMDD.json`；清单：`score_manifest_YYYYMMDD.json`。
- manifest 每条字段：filename,sha256,bytes,rows,board_ts,ledger_ts（rows：csv 数据行/json 条数/raw 为 null）。
- 归档：`scoreboard/YYYY/MM/`，写入后不可覆盖、不可回改；迟到（续4779）或校验失败整日拒绝、paper-empty 不替补。
- 评分只作排除（<60 排除），不作买信号。

## 结果（抄output.txt）
- 合成三件套：ledger 128B/1行、reject 59B/1条、raw 38B，manifest entries=3，字段齐。
- verify_clean：matched=3/3 PASS；改 score_reject 一字节后 matched=2/3 FAIL_AS_EXPECTED。
- 坏命名拒绝 4/4。
- 真实：score_named_paths=7（旧研究目录/文件，非台账），score_ledger_files_found=0，score_manifest_files_found=0，首采窗2026-12-16 09:00-09:25本轮未到。

可复跑：`python3 research/helper/4784_item/run.py`
未核实：真实榜单到达时点、原始格式 ext 与字段。无过线候选，formal_pass=0。
