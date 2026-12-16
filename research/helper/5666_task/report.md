# 5666 632 补数快照前置清单：5661 E01/E10 双闸的现有 16,643 行快照/hash/回滚清单已核（只清单不执行）

| P2 固定表 | 内容 |
|---|---|
| 样本数（笔数/独立周数） | 管道清单项，不新增回测样本。本地只读实核 15 项（S01–S11/R01–R04）全过（output.txt `checks_gap=[]`）；快照清单 6 条（E01-1~6）、E10 闸＋回滚清单 7 条（E10-1~2/RB-1~5）；纸面 0/30，独立周 n/a |
| 区间 | 本地 12 月 raw notice_date 2026-12-07~12-17（11 个有数日，12-01~06 逐日 0 行）；核查日 2026-12-17；未执行回填、未 dispatch |
| 宇宙与 ST/退市口径 | 沿 632 冻结口径，不筛股、不改定义；全 16,643 行 code 均为主板前缀（600/601/603/605/000/001/002/003，非主板 0 行）；PIT isST/amount 缺失沿 5640、fail-closed |
| 入场与离场时点 | n/a（只列快照/回滚清单，不执行回填、不 dispatch workflow） |
| 成本 0.25%/0.5%/1% | n/a（清单项，不跑回测） |
| 终值中位 p10 p90 | n/a（纸面 0/30，无新样本） |
| 最大回撤 | n/a（未核实） |
| 两段 2021–23/2024–26 | n/a（无新样本） |
| 逐年 | n/a（无新样本） |
| 按周等权 t | n/a（无收益序列，未核实） |
| 对照组及差值 t | n/a（未核实） |
| 滚动样本外 | 无真 OOS；632 纸面 HOLD 0/30 不变 |
| 结论一句 | 本地 16,643 行基准已实核定版（文件 sha256 `96661292…a873f`、键集 hash `dc9c5ca6…6799a`、逐日×双源表闭合），E01 快照 6 条与 E10 闸＋回滚 7 条清单齐备；但本地副本与 Release 线上资产是否一致未核实，E01 必须以 dispatch 前线上下载件为准对账、无快照不 dispatch，publish `--clobber` 无历史版、回滚唯一源是 E01 快照；本项只清单未执行，formal_pass=0 |

可复跑命令：`cd ~/workspace/5666_task && python3 run.py > output.txt`（exit=0，复跑逐字一致已验；纯本地只读，源文件哈希前后不变）。

formal_pass=0（管道清单项，不涉及过线候选，不跑五线/分半，不改冻结定义；未推仓库、未改 HELPER_TODO/DAILY、未执行回填、未 dispatch、未联网、未动真钱/未下单）。

## 现有 16,643 行实核（output.txt S01–S11，本地基准）

- **文件定位**：全 workspace 仅一处 `~/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet`（532,819 B，mtime 2026-12-16 08:34:35），无 `ann_raw_202612` 副本；文件 sha256=`96661292dd4141d62c5e00611e55503846c337d690b170933bb3212569aa873f`（与 5661 前 16 位 `96661292dd4141d6` 一致，未漂移）。
- **行数/schema**：16,643 行、10 列（art_code/code/name/title/type_name/type_code/notice_date/display_time/ei_time/source，全 object），与 11 月 raw（15,914 行，sha256 `513ff782…655b`）列名/顺序全等。
- **键与 hash（E06/E10 对账锚）**：去重键 [art_code,code] 重复 0；unique art_code 16,643、unique code 1,939；键集 sha256（排序 `art_code|code` LF 连接）=`dc9c5ca6c5e7f6f73ac0bc590919938b45ceab83673fb803cb9208028936799a`；全行内容 sha256（按键排序、字段 US 连接）=`3138da3ece23a4d77d9328d6b94ca4d30675f1d00aaedd50ac33d9b400e7c3aa`。两 hash 算法固定在 run.py，线上快照与回滚复验同法重算即可逐字对账，不依赖 parquet 字节一致。
- **日期覆盖**：notice_date 2026-12-07~12-17、11 个有数日、12 月外 0 行；12-01~06 逐日 0（缺口沿 5655/5661）；逐日合计闭合 16,643。逐日×双源（em/cninfo/total）：12-07 59/47/106、12-08 996/1000/1996、12-09 1017/1015/2032、12-10 1044/1030/2074、12-11 876/880/1756、12-12 1482/1483/2965、12-13 1/0/1、12-14 98/91/189、12-15 1662/1657/3319、12-16 978/977/1955、12-17 127/123/250。此表即 E08「12-08~17 逐日与快照一致」的本地基准（线上快照后以线上为准）。
- **双源与字段不对称**：em 8,340 / cninfo 8,303；除 ei_time 外空值 0，ei_time 空 8,303 恰=cninfo 行数（cninfo 无 ei_time、type_name 全空 8,303；em 仅 type_name/type_code 各空 2）——快照对账须按此口径，ei_time/type_name 空不是数据丢失，勿误判 E07。
- **主板前缀**：600:4450、002:4158、603:3166、000:2346、601:989、001:826、605:490、003:218，合计 16,643，非主板 0。

## 回滚机制实核（output.txt R01–R04，common.py 只读复核）

- `fetch_asset` 下载旧资产 `gh release download --clobber` 且 `gh()` 默认 `check=False` 不查返回码：下载失败→old=None→upsert 只写新抓行（5661 最高风险，本项复核仍在）。
- `publish` 为 `gh release upload --clobber` 无版本：线上资产一被覆盖无历史版可回滚，回滚唯一源是 E01 快照件。
- upsert 日志打印 `ann_202612.parquet: {N} rows`，是 E10 闸的日志判读锚：N<基准即疑下载合并失败已被 clobber。
- 本地跑不 publish（`local run, skip publish`）：本地 16,643 副本不能证明与 Release 线上资产一致，线上现状未核实（本项不联网）。

## E01 快照清单（只清单，未执行；output.txt E01-1~6）

1. dispatch 前从 Release `ann` 下载 `ann_202612.parquet` 到独立留档路径（不覆盖 .crawl-tmp 本地副本），记下载时刻/字节数/文件 sha256。
2. 对下载件同法重算：行数/10 列 schema/逐日×双源表/去重键重复/键集 hash/全行内容 hash（算法同本项 run.py）。
3. 与本地基准对账（16,643 行/逐日表/键集 hash `dc9c5ca6…`）；不一致以线上为准更新 E06/E08/E10 基准并记录差异，未解释不 dispatch。
4. 快照件只读留档（改名带日期后缀、hash 可复算、parquet 可打开确认）后才允许 dispatch；无快照不 dispatch。
5. 同时留档线上 `ann_202611.parquet` 行数/hash，防 em 跨月 notice_date 溢出改写 11 月（5661 E09）；线上 11 月现状未核实。
6. 记录 dispatch inputs（start=2026-12-01/end=2026-12-07/date=''/force='0'，走 crawl-ann 非 backfill-ann）与执行窗无并发（E11），供回滚定位。

## E10 闸＋回滚清单（只清单，未执行；output.txt E10-1~2/RB-1~5）

1. **E10 闸**：dispatch 后先看 upsert 日志 `ann_202612.parquet: N rows`，N≥16,643（或 E01 线上基准）才继续 E02–E09 验收；N<基准立停。
2. N<基准、或 E06 旧键集非新键集子集、或 E08 逐日减少：立即停后续步骤（搬运/classify），不在被覆盖资产上叠加操作。
3. **回滚**（须另行批准，本项不执行）：以 E01 快照件同名 `ann_202612.parquet` 重新 `upload --clobber` 到 Release `ann`；回滚源唯一即该快照。
4. **回滚复验**：重新下载线上资产，行数/逐日表/键集 hash/全行内容 hash 与 E01 快照逐项全等才算恢复成功。
5. 11 月若被改写（E09 触发）：同法用 E01-5 的 11 月快照恢复并复验；无 11 月快照则该月恢复不可证（未核实）。
6. 回滚只恢复 raw 资产，不动 classified/纸面账本，632 HOLD 0/30 不变；回滚事件与日志 `fail:`/`retry:` 行一并记录。
7. 回滚后禁止直接重试 dispatch：先查 fetch_asset 下载失败原因（日志/权限/资产名），原因未明不重跑，防二次覆盖。

## 未核实与边界

- Release 线上 `ann_202612`/`ann_202611` 现状（行数/hash/与本地副本差异）、回填实际产出、快照下载与回滚上传的实际耗时与权限：未核实（本项不联网、未 dispatch）。
- 本项纯本地只读：12 月 raw/11 月 raw/common.py 三文件 sha256 前后不变（output.txt），未执行回填、未 dispatch、未推仓库、未改 HELPER_TODO/DAILY、未下单。

## 结论

5666 完成：16,643 行本地基准实核定版（文件/键集/全行三 hash＋逐日×双源表），E01 快照 6 条、E10 闸＋回滚 7 条清单齐备，关键边界是本地副本≠线上已证一致、E01 须以线上下载为准且无快照不 dispatch、clobber 无历史版使快照为唯一回滚源；只清单未执行，632 HOLD 0/30，formal_pass=0，不报过线。
