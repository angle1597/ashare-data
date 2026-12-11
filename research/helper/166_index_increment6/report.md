# 166 00_index增量核查六：161–165目录存在性与索引过期量核对

| 项目 | 内容 |
|---|---|
| 样本数（笔数／独立周数） | 不适用（非回测，目录存在性核查） |
| 区间 | 不适用 |
| 宇宙与 ST/退市口径 | 不适用 |
| 入场与离场时点 | 不适用 |
| 成本 0.25%/0.5%/1% | 不适用 |
| 终值中位 p10 p90 | 不适用 |
| 最大回撤 | 不适用 |
| 两段（2021–23／2024–26） | 不适用 |
| 逐年 | 不适用 |
| 按周等权 t 值 | 不适用 |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用 |
| 滚动样本外（前 3 年定参测下一年） | 不适用 |
| 结论一句 | 161-165五目录report全存在5/5，00_index覆盖161-165为0/5，索引总数行131仍过期、确切总量未核实 |

可复跑命令：`python3 research/helper/166_index_increment6/run.py`（输出存同目录 output.txt；脚本经 PAT helper 逐个拉取仓库文件）

## 方法

目录名取自 HELPER_TODO.md 第161–165项打勾括号内：161_daily_landing、162_index_increment5、163_summary4_draft、164_daily_20261212、165_paper_day1_risk。用 PAT helper `get-file angle1597 ashare-data <path>` 逐个拉 `research/helper/<目录>/report.md` 与 `research/helper/00_index.md`，只核存在性（status/字符数/sha 前12位）与索引提及次数，不跑回测，缺失标未核实不猜。数字均源于脚本输出 output.txt。

## 结果（源于 output.txt）

| 路径 | status | 字符数 | sha前12位 |
|---|---|---|---|
| research/helper/161_daily_landing/report.md | 200 | 2493 | 66f67a88a08e |
| research/helper/162_index_increment5/report.md | 200 | 1750 | 51ff7e3832a2 |
| research/helper/163_summary4_draft/report.md | 200 | 7719 | 8bb30892103f |
| research/helper/164_daily_20261212/report.md | 200 | 1172 | cde977f9a996 |
| research/helper/165_paper_day1_risk/report.md | 200 | 4209 | 7c09c9dd48ee |

- 目录存在：5/5。
- 00_index.md：status=200，2188 字符，46 行，sha前12位 f6e8e97b3490。
- 索引对 161–165 五目录名提及次数均为 0，覆盖 0/5。注：索引原文自述「各编号目录即对应工单交付，不在此重复列」，故 0/5 与其设计一致，不单独构成缺失证据。
- 索引含 131 的行 1 行：「共 37 个根目录文件；research/helper/ 下共 131 个条目（目录+文件），各编号目录即对应工单交付，不在此重复列。」该总数行仍过期（161–165 等后续目录已新增）；当前确切总量未核实（未全量列目录，不猜），过期量确切值未核实。

## 结论

161-165五目录report全存在5/5，00_index覆盖161-165为0/5（与其不重复列编号目录的设计一致），索引总数行131仍过期、确切总量未核实。无过线候选（非回测项）。
