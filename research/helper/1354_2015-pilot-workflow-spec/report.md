# 1354 2015 pilot workflow 规格稿：专用 workflow yaml 草案＋门4路径参数化方案（只交规格稿，未推 workflow、未 dispatch）

建议仓库目录名：`1354_2015-pilot-workflow-spec`（本项只本地交付：`report.md`＋`run.py`＋`output.txt`＋`pilot_workflow_draft.yml` 草案；草案未放入 `.github/workflows`、未推 GitHub、未改 HELPER_TODO、未 dispatch 任何 workflow）。

## P2 固定表（数字原样复制 output.txt；本项为规格稿非回测，不适用格写未核实/n=0＋理由）

| 项 | 内容 |
|---|---|
| 样本数（笔数／独立周数） | n=0笔（非回测）；规格对象=1个workflow草案（bytes=5132，jobs=['pilot']，steps=8），输入codes默认5只（sh.600000,sz.000001,sh.601021,sh.600432,sz.000511）；结构校验checks_pass=23/23 |
| 区间 | inputs start_default=2015-01-01、end_default=2018-08-31（1343计划区间）；实际抓取n=0行，未核实（未dispatch） |
| 宇宙与ST/退市口径 | 输入校验限定恰好5只主板前缀（sh.60/sz.000-003）、跨度≤1461天防误跑全量；isST点时真实性仍未核实（1343五门未过，本项不改变） |
| 入场与离场时点 | 未核实/n=0（无交易信号） |
| 成本0.25%/0.5%/1%三列 | 未核实/n=0（无回测） |
| 终值中位p10p90 | 未核实/n=0（同上） |
| 最大回撤 | 未核实/n=0（同上） |
| 两段2021–23／2024–26 | 未核实/n=0（同上） |
| 逐年 | 未核实/n=0（同上） |
| 按周等权t值 | 未核实/n=0（无收益序列） |
| 对照组（主板等权＋同期随机）及差值t | 未核实/n=0（无策略收益可对照） |
| 滚动样本外 | 未核实/n=0（非参数/策略验证） |
| 结论一句 | 按1351提案写成专用pilot workflow草案并本地结构校验23/23全过：仅workflow_dispatch、codes五只/start/end输入、产物仅artifact、contents:read绝不写data-latest、门4走DAILY_BS env参数化＋只读download、门1-5独立完整性检查、403/429停机不重试；落地仍须先给1343脚本加env覆盖补丁并经批准推入.github/workflows，本项未推未dispatch、Actions实跑未核实。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0617-1213/1354_2015-pilot-workflow-spec && python3 -u run.py > output.txt 2>&1`（只读本地草案 yaml 做结构校验，不联网、不 dispatch）。

## 规格稿内容（pilot_workflow_draft.yml，8步，单 job pilot，timeout-minutes=30）

| 面 | 规格 | 对应校验（output.txt） |
|---|---|---|
| 触发 | 仅 `workflow_dispatch`，无 schedule/push/pull_request——不会被定时或推送误触发，与 fetch-daily 的 cron 全量路径隔离（1351提案） | trigger_only_workflow_dispatch=True |
| 输入 | 恰三项且 required string：`codes`（默认1343五只）、`start`=2015-01-01、`end`=2018-08-31；经 env `PILOT_CODES/PILOT_START/PILOT_END` 透传脚本，不写死在 run 命令 | inputs_exactly_codes_start_end / codes_default_5_stocks_1343 / start_default_2015_01_01 / end_default_2018_08_31 / env_passes_codes_start_end 均=True |
| 输入防全量校验步 | codes 恰好5只、无重复、主板前缀正则 `^(sh\.60\d{4}\|sz\.00[0-3]\d{3})$`、start<end、跨度≤1461天；任一不过 assert 停——dispatch 时改输入也跑不成全量 | input_guard_5_mainboard_span=True |
| 权限/红线 | `permissions: contents: read`；无 release upload/create、无 --clobber、无 git push/commit——**绝不写 data-latest、不覆盖任何资产**（fetch-daily merge 的 clobber 风险在此结构性不存在） | permissions_contents_read_only / no_release_upload / no_clobber / no_git_push_or_commit 均=True |
| 环境 | checkout→setup-python 3.11→`pip install -q baostock pandas pyarrow`，与 fetch-daily shard job 对齐（1351核实口径）；无 matrix 分片、不调 fetch_bs.py | python311_baostock_pandas_pyarrow / no_matrix_no_fetch_bs_fullpath 均=True |
| 产物 | 唯一产物通道 `actions/upload-artifact@v4`：name=`pilot-2015-${{ github.run_id }}`、path=`pilot-output.txt`、retention-days=3、`if: always()` 失败也留证、`if-no-files-found: error` | artifact_upload_pilot_output_retention3=True |
| 并发 | concurrency group=`pilot-2015`、cancel-in-progress=false，防两次 dispatch 叠跑打 baostock | single_job_timeout30_concurrency=True |

## 门1-5检查步骤规格

1. **pilot 步**：`set -o pipefail; python research/helper/1343_2015-backfill-pilot/run.py --live 2>&1 | tee pilot-output.txt`。五门判定在1343脚本内（门1行数对账/门2 isST真实性/门3退市覆盖/门4 2018重叠一致/门5停牌占比，标准见1343 GATES 与1342验收门），stdout 含 `[gate1]`…`[gate5]` 标记行。不设 continue-on-error，pipefail 保证 tee 不吞脚本退出码。
2. **完整性检查步**（`if: always()`）：逐门 grep `[gate1]`…`[gate5]`，缺一即标 MISSING 并 exit 1——「没跑出标记」不得报过门，只能报未核实；同时 grep `STOP|403|429`，命中即失败并记录。
3. **403/429停**：1343脚本已实现请求间隔≥1s、error_code≠0 或含403/429 打印 STOP 并 exit 2、不重试不绕限（沙箱 login reset 时已实际触发，error_code=10002007）；workflow 层无 retry 动作、无 continue-on-error 掩盖，停机即 job 失败、artifact 照常上传留证。校验 stop_403_429_pipefail_and_grep / no_retry_no_continue_on_error 均=True。

## 门4路径参数化方案（1351提案(a)细化，本项只写方案不改脚本）

问题：1343 `run.py` 的 `DAILY_BS` 硬编码 `~/workspace/18w-work/data/daily_bs.parquet`，Actions runner 上不存在，门4会在 try/except 里报 ERR 未核实（1351核实）；`SAMPLE/START/END` 同样硬编码，与本草案 codes/start/end 输入对不上。

方案（最小补丁，向后兼容，本地跑法不变）：

1. **workflow 侧（已在草案）**：只读下载比对源 `gh release download data-latest -p daily_bs.parquet -D pilot_ref`（download only，contents:read 权限下可读；绝不 upload/覆盖），env `DAILY_BS=${{ github.workspace }}/pilot_ref/daily_bs.parquet` 指向它。校验 gate4_daily_bs_env_param / gate4_release_download_readonly 均=True。
2. **脚本侧补丁规格（落地前做，本项未做）**：1343 `run.py` 顶部改为 env 覆盖、缺省回退现值：
   - `SAMPLE = os.environ.get("PILOT_CODES", ",".join(现五只)).split(",")`
   - `START = os.environ.get("PILOT_START", "2015-01-01")`；`END = os.environ.get("PILOT_END", "2018-08-31")`
   - `DAILY_BS = os.environ.get("DAILY_BS", f"{H}/workspace/18w-work/data/daily_bs.parquet")`
   - 补丁后本地 dry-run 与 `--live` 行为不变（env 未设）；Actions 上五只/区间/门4源全由 workflow 输入决定。补丁须单独验证（dry-run 输出与补丁前一致）后随 workflow 一并推，**未核实**补丁后脚本（本项未改未跑）。
3. **备选(b)（不推荐，1351已述）**：不改脚本、接受门4未核实只判门1/2/3/5——但1343 `--live` 只打印汇总不落原始行，本地事后比对缺2018-01原始行，未核实是否够用；故取(a)。

## 落地清单（需父级/用户批准，本项一步未执行）

1. 给仓库 `research/helper/1343_2015-backfill-pilot/run.py` 加上节 env 覆盖补丁并本地 dry-run 回归。
2. 把草案改名为 `.github/workflows/pilot-2015.yml` 推入仓库（草案文件头 DRAFT 注释届时删除）。
3. dispatch 一次（默认输入即可）→ 下载 artifact `pilot-output.txt` → 按1343五门标准判定；五门全过才议 fetch-daily dispatch start=2015-01-01，且 dispatch 前备份现 data-latest 资产（1351提醒，备份状态未核实）。

## 未核实清单

- Actions 环境 baostock 对2015区间的连通性、五只耗时、artifact 可下载性：未核实（未推未 dispatch）。
- 草案 yaml 在 GitHub Actions 的真实解析/运行（本地 pyyaml 结构校验23/23≠Actions 实跑通过）：未核实。
- 1343 脚本 env 覆盖补丁：未写未验证（仅规格）。
- `gh release download` 在 contents:read 下取 data-latest 资产是否足够（仓库公开、1351未查 release）：未核实。
- data-latest 现资产备份状态：未核实（沿1351）。
