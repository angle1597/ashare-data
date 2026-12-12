# 1351 2015小闭环Actions路径核实：现有workflow跑不了五只小样本，fetch-daily dispatch即全量（只核实未dispatch）

建议仓库目录名：`1351_2015-actions-path`（本项只本地交付，不推仓库、不改HELPER_TODO、未dispatch任何workflow）。

## P2 固定表（数字原样复制 output.txt；本项为路径核实非回测，不适用格写未核实/n=0＋理由）

| 项 | 内容 |
|---|---|
| 样本数（笔数／独立周数） | n=0笔（非回测）；核查对象=1343五只（sh.600000、sz.000001、sh.601021、sh.600432、sz.000511）能否在Actions跑`--live`；仓库workflow共11个，引用1343的0个 |
| 区间 | 1343计划2015-01-01..2018-08-31；fetch_bs.py的END=运行当天（`dt.date.today()`），START由env注入、无end输入；实际取回n=0行，未核实 |
| 宇宙与ST/退市口径 | fetch_bs.py：主板前缀+type=1、outDate为空或≥START的全部股票按`codes[i::n]`分片，无codes/limit/sample参数；isST点时真实性仍未核实（1343五门未过） |
| 入场与离场时点 | 未核实/n=0（无交易信号） |
| 成本0.25%/0.5%/1%三列 | 未核实/n=0（无回测） |
| 终值中位p10p90 | 未核实/n=0（同上） |
| 最大回撤 | 未核实/n=0（同上） |
| 两段2021–23／2024–26 | 未核实/n=0（同上） |
| 逐年 | 未核实/n=0（同上） |
| 按周等权t值 | 未核实/n=0（无收益序列） |
| 对照组（主板等权＋同期随机）及差值t | 未核实/n=0（无策略收益可对照） |
| 滚动样本外 | 未核实/n=0（非参数/策略验证） |
| 结论一句 | 现有11个workflow无一能跑1343五只小闭环（无1343引用、无codes输入），fetch-daily以start=2015-01-01 dispatch是10分片全量回填且merge会`--clobber`覆盖data-latest的daily_bs.parquet/meta.csv、不是小闭环，过五门前不可dispatch，须先新增专用pilot workflow。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0557-1213/1351_2015-actions-path && python3 -u run.py > output.txt 2>&1`（只调PAT helper get-file/list-runs，不dispatch）。

## 核实证据（output.txt，2026-12-13本轮）

| 对象 | 触发 | 输入 | 产物 | 能否跑五只 |
|---|---|---|---|---|
| fetch-daily.yml（sha c6d704bece9b） | workflow_dispatch＋schedule cron `30 10 * * 1-5`（北京18:30周一至五） | 仅`start`（默认2018-01-01），无codes/limit/end | shard job：matrix 0–9、timeout 340min/片、max-parallel 4，artifact `shard-{i}`=out/（retention 3天）；merge job（if: always）：download-artifact→`fetch_bs.py --merge`→`gh release upload data-latest daily_bs.parquet meta.csv --clobber` | 否：start前移只改起始日，仍是全宇宙10分片+覆盖release |
| fetch_bs.py（sha 6cd8adae64c5） | 被fetch-daily调用 | argparse仅`--shard/--n/--merge`；START env、END=当天；BUDGET默认300min/片 | out/shard_{i}.parquet、out/meta.csv、out/missing_{i}.csv；merge出daily_bs.parquet+meta.csv | 否：无小样本入口，改start=2015还会把END拉到当天、区间与1343的2018-08-31不一致 |
| 其余10个workflow | 均含workflow_dispatch（auction-0930/crawl-ann/crawl-auction/crawl-zt另有schedule） | date/years/shards/limit/start/end等（backfill-hf、backfill-auction-tdx有limit但跑的是hf_backfill.py/auction.py，非baostock日线五只） | crawl-draft-test、realtime-akshare-test有upload-artifact（retention 3天）；fetch-fin同fetch-daily式分片+release clobber fin_bs.parquet | 否：11个workflow引用1343的0个（checks any_workflow_refs_1343=False） |
| 1343脚本在仓库 | — | `research/helper/1343_2015-backfill-pilot/run.py`已在仓库（status 200，sha e43bdd1d2188，7767字节），`--live`开关与五只SAMPLE齐全 | 只打印stdout，无写文件 | 脚本就绪但无workflow调用它；live不读本地meta（仅dry读），但门4的DAILY_BS硬编码`~/workspace/18w-work/data/daily_bs.parquet`，Actions runner上不存在→门4在try/except里报ERR未核实，其余四门不受影响 |
| list-runs | total_count=21，本轮返回最近5条 | — | fetch-daily最近一次2026-12-12T03:39:00Z schedule success（id 48926292728）；crawl-ann/crawl-auction/crawl-zt同日schedule success | 只能说明Actions+baostock全量路径2026-12-12跑通过（默认start=2018口径）；2015年查询在Actions是否通、五只耗时，未核实 |

## 最小可行路径（提案，未执行、未推仓库）

1. 新增专用workflow（如`.github/workflows/pilot-2015.yml`）：仅workflow_dispatch、无输入（或固定start/end写死在脚本），checkout→setup-python 3.11→`pip install -q baostock pandas pyarrow`→`python research/helper/1343_2015-backfill-pilot/run.py --live | tee pilot-output.txt`→upload-artifact（pilot-output.txt，retention-days 3）。不给contents:write、不碰release，与全量路径隔离。
2. 门4二选一：(a) workflow内`gh release download data-latest -p daily_bs.parquet`并给1343脚本加env覆盖DAILY_BS路径（小改）；(b) 不改则接受门4未核实、只判门1/2/3/5，门4留本地用artifact数据比对——但1343 --live只打印汇总不落原始行，本地比对需脚本另存五只2018-01行，未核实是否够用，建议(a)。
3. 五门全过后才议fetch-daily dispatch start=2015-01-01；注意届时merge会clobber现daily_bs.parquet/meta.csv（1342既定：2018重叠逐值一致前不替换面板），dispatch前须先备份现release资产，未核实备份是否已做。
4. 替代方案（不推荐）：给fetch_bs.py加`--codes`并让fetch-daily透传——会改动每日全量主线脚本与workflow，风险面大于新增独立pilot workflow。

## 未核实清单

- Actions环境baostock对2015年区间的实际连通性与五只查询耗时：未核实（本项只核实不dispatch；沙箱login被reset的1343结论不变）。
- 新增pilot workflow的YAML正确性、artifact可下载性：未核实（未创建、未运行）。
- data-latest现release资产备份状态：未核实（本项未查release）。
