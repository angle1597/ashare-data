# 1361 1343脚本DAILY_BS env覆盖补丁稿：按1354规格写补丁稿＋本地dry-run校验（只交helper目录，未改原脚本、未推workflow/GitHub）

建议仓库目录名：`1361_1343-env-patch-draft`（本项只本地交付：`report.md`＋`run.py`＋`output.txt`＋`1343_env_override.patch`＋`run_patched_draft.py`；未改1343原脚本、未改HELPER_TODO、未推GitHub、未推workflow）。

## P2 固定表（数字原样复制 output.txt；本项为补丁稿非回测，不适用格写未核实/n=0＋理由）

| 项 | 内容 |
|---|---|
| 样本数（笔数／独立周数） | n=0笔（非回测）；补丁对象=1个脚本（1343 run.py bytes=8317，sha256=ba6a8a8b7562fd40fca479327cfec1fd5c382bbe5f761f53e2dd50a5c86ac61d），3处替换、diff_minus_lines=3/diff_plus_lines=4，patch bytes=968、draft bytes=8433，校验checks_pass=28/28 |
| 区间 | 默认START=2015-01-01、END=2018-08-31（env PILOT_START/PILOT_END覆盖）；dry-run自定义验证区间2016-01-01..2016-12-31生效；实际抓取n=0行，未核实（未跑--live） |
| 宇宙与ST/退市口径 | 默认SAMPLE五只不变（sh.600000,sz.000001,sh.601021,sh.600432,sz.000511，env PILOT_CODES覆盖）；isST点时真实性仍未核实（1343五门未过，本项不改变） |
| 入场与离场时点 | 未核实/n=0（无交易信号） |
| 成本0.25%/0.5%/1%三列 | 未核实/n=0（无回测） |
| 终值中位p10p90 | 未核实/n=0（同上） |
| 最大回撤 | 未核实/n=0（同上） |
| 两段2021–23／2024–26 | 未核实/n=0（同上） |
| 逐年 | 未核实/n=0（同上） |
| 按周等权t值 | 未核实/n=0（无收益序列） |
| 对照组（主板等权＋同期随机）及差值t | 未核实/n=0（无策略收益可对照；本项对照为原版脚本dry-run stdout，见下） |
| 滚动样本外 | 未核实/n=0（非参数/策略验证） |
| 结论一句 | 按1354规格写成1343 env覆盖补丁稿（PILOT_CODES/PILOT_START/PILOT_END/DAILY_BS，缺省回退现硬编码）并本地校验28/28全过：仅3行改4行、env未设时四常量与dry-run stdout（1794 bytes）与原版逐字一致、env显式设默认值亦一致、env改值确实生效、patch可git apply且结果与draft逐字一致、原脚本sha256不变；落地仍须批准后把补丁apply到仓库1343脚本并与1354 workflow一并推，Actions实跑与--live五门仍未核实。 |

可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-0617-1213/1361_1343-env-patch-draft && python3 -u run.py > output.txt 2>&1`（只读1343原脚本生成补丁稿并做静态＋dry-run校验，不联网、不跑--live、不改原脚本）。

## 补丁稿内容（1343_env_override.patch，3处替换，与1354规格逐字对应）

```diff
-START, END = "2015-01-01", "2018-08-31"
-SAMPLE = ["sh.600000", "sz.000001", "sh.601021", "sh.600432", "sz.000511"]
+START = os.environ.get("PILOT_START", "2015-01-01")
+END = os.environ.get("PILOT_END", "2018-08-31")
+SAMPLE = os.environ.get("PILOT_CODES", "sh.600000,sz.000001,sh.601021,sh.600432,sz.000511").split(",")
 META = f"{H}/workspace/18w-work/data/meta.csv"
-DAILY_BS = f"{H}/workspace/18w-work/data/daily_bs.parquet"
+DAILY_BS = os.environ.get("DAILY_BS", f"{H}/workspace/18w-work/data/daily_bs.parquet")
```

- env名与1354 workflow草案透传一致：`PILOT_CODES/PILOT_START/PILOT_END`来自inputs，`DAILY_BS=${{ github.workspace }}/pilot_ref/daily_bs.parquet`指向只读下载的门4比对源。
- 缺省值全部为现硬编码原样（五只逗号串/2015-01-01/2018-08-31/本地daily_bs f-string），env未设时本地跑法不变；`os`原脚本已import，无新增依赖。
- patch路径头为`a/research/helper/1343_2015-backfill-pilot/run.py`→`b/...`，批准后在仓库根`git apply`即可；`run_patched_draft.py`为apply后全文预览（8433 bytes）。

## 本地校验（run.py实际运行，output.txt，checks_pass=28/28，exit=0）

| 面 | 校验 | 结果（output.txt原样） |
|---|---|---|
| 静态-替换定位 | 3处旧行各恰出现1次、新行各恰1次 | replace1/2/3_old_occurs_exactly_once=True（count=1）、new_present_once=True |
| 静态-默认不变 | 五只串/两日期/DAILY_BS f-string/4个env名均在补丁版中 | default_or_env_token_present[*]=True（8项） |
| 静态-只改目标行 | 补丁逆替换回原样与原文逐字相等；diff行数 | only_target_lines_changed_revert_equals_orig=True；diff_minus_lines=3、diff_plus_lines=4 |
| 静态-可编译 | 原版与补丁版compile | orig_compiles=True、patched_compiles=True |
| 常量-env未设 | 导入两版比SAMPLE/START/END/DAILY_BS | constants_no_env_identical=True，四常量逐项相等（DAILY_BS=/home/hatch/workspace/18w-work/data/daily_bs.parquet） |
| dry-run-env未设 | 两版默认dry-run（不联网）stdout/stderr逐字比 | dry_no_env_stdout_identical=True、stderr_identical=True；dry_orig_rc=0、stdout_bytes=1794、stderr_bytes=0，补丁版同 |
| dry-run-env=默认值 | 显式设四env为默认值（模拟workflow默认输入） | dry_env_equals_defaults_stdout_identical=True，stdout_bytes=1794 |
| dry-run-env改值 | PILOT_CODES=sh.600000,sz.000001、区间2016全年、DAILY_BS=/tmp/pilot_ref/daily_bs.parquet | plan行变为`2x query_history_k_data_plus 2016-01-01..2016-12-31`、daily_bs行指向新路径且exists=False、constants_env_custom_applied=True |
| patch可apply | 临时目录副本上git apply --check＋apply后与draft逐字比 | patch_git_apply_check_ok=True、patch_applied_equals_draft=True |
| 原脚本未改 | 运行前后sha256 | orig_file_unchanged_sha256=True，sha256_after=ba6a8a8b7562fd40fca479327cfec1fd5c382bbe5f761f53e2dd50a5c86ac61d |

## 残余与未核实清单

- `META`仍硬编码本地路径（1354规格未含此项，本补丁不扩围）：仅`dry()`读它，`--live`不用META，1354 workflow跑`--live`不受影响；在runner上跑dry-run会因meta.csv不存在报错，未核实（未在Actions实跑）。
- `PILOT_CODES`带空格/空串时`.split(",")`不清洗（按1354规格原样）：靠1354 workflow输入校验步先行拦截（恰5只/无重复/主板前缀正则/跨度≤1461天）；本地手动设env时须自律无空格，未核实空格输入的下游行为。
- Actions上env注入、门4只读下载daily_bs.parquet、baostock连通与五门判定：未核实（未推workflow、未dispatch、未跑--live，沿1354）。
- 仓库内1343脚本与本地副本是否逐字一致：未核实（本项只读本地helper-0557-1213副本，未拉仓库比对）；apply前建议先对仓库版跑`git apply --check`，不过则按同一3行规格手改。

## 落地清单（需批准，本项一步未执行）

1. 仓库根对`research/helper/1343_2015-backfill-pilot/run.py` apply本补丁（或手改3行），本地dry-run回归须与补丁前一致（本项已证本地副本成立）。
2. 与1354 workflow草案（改名`.github/workflows/pilot-2015.yml`）一并推入，再dispatch默认输入跑五门。
