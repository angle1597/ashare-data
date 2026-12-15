# 4198 premLT20 面板写入器定位

| 编号 | 题目 | 日期 | 口径 | 漏斗 | 结论 | formal_pass | 可复跑命令 |
|---|---|---|---|---|---|---|---|
| 4198 | premLT20面板写入器定位：4193未核实项，本地搜面板npz写入脚本/入口与可复跑性，只核查不写面板不造数 | 2026-12-15 | 4193冻结：12块面板npz最大日全2026-12-08、增量写入器未核实；本项只读本地文件系统搜索、不联网不写面板；premLT20只排除非买入 | 扫4922个.py→字面写入命中13行+变量路径3处→12/12面板写入器定位→增量追加器0个 | 写入器全定位但全是全量重建/对齐/拷贝、网格被daily_bs.parquet或旧面板钉死在2026-12-08，重跑不能延长面板；无增量追加器，4193的HOLD与日线渠道结论不变 | formal_pass=0 | `cd 4198_topic && python3 run.py > output.txt` |

## 方法

- 先读 4193 三件套学口径；面板清单沿 4193 的 12 个 npz（cache_full5 系列 4、bs_aligned 系列 4、turn_aligned 系列 3、top30_panel 1）。
- `run.py` 真实遍历 `~/workspace` 全部 .py（剪 venv/.git/node_modules/site-packages、跳本目录、单文件>2MB 跳过），找同时含 `savez|copyfile` 与面板文件名的行；变量路径写入（字面搜索看不见）逐个读源码人工核实后硬编码进脚本并标注 VAR。
- 再核：面板文件 bytes/mtime、写入器输入（daily_bs.parquet/meta.csv/part 分片/k5 目录/日线 csv.gz）是否存在与 mtime、写入器有无追加新日逻辑（vstack/concatenate 等词计数＋读源码）、16:30 增量脚本是否写 npz。
- 只核查：未运行任何写入器、未写任何面板、未联网；新测收益 0 次。

## 关键计数（复制自 output.txt）

```
FUNNEL py_files_scanned=4922 literal_panel_write_hits=13 variable_path_writes_manual=3
WRITE_HIT file=18w-work/03_align_bs.py:37 np.savez_compressed(f'{WORK}/bs_aligned.npz', ...
WRITE_HIT file=18w-work/10_build_panel.py:194 np.savez_compressed(f'{WORK}/top30_panel.npz',
WRITE_HIT file=18w-work/27_c3_filters.py:42 np.savez_compressed(f'{WORK}/turn_aligned.npz', ...
WRITE_HIT file=18w-work/27_rebuild_universe.py:146/178/180 cache_full5_stfiltered备份+bs_aligned+turn_aligned
WRITE_HIT file=18w-work/28a_rebuild.py:131/132/134/141/142 cache_full5_v2拷贝+bs/turn_v2+修复live bs/turn
WRITE_HIT file=18w-work/29_ten_year.py:141/143 cache_full5_9y+bs_aligned_9y
WRITE_HIT_VAR file=18w-work/27_rebuild_universe.py:149 target=cache_full5.npz savez_compressed(old_path,...)
WRITE_HIT_VAR file=18w-work/27_rebuild_universe.py:156 target=*_stfiltered.npz copyfile循环(bs/turn备份)
WRITE_HIT_VAR file=ashare-data/research/scripts/build5.py:21 target=cache/full5.npz 上游源头(k5 JSON)
FUNNEL panels_total=12 panels_with_writer_located=12 uncovered=[]
INPUT daily_bs.parquet exists=True bytes=194997967 mtime=2026-12-10; meta.csv exists=True mtime=2026-12-10
INPUT cache_full5.npz.part00/part04 exists=True mtime=2026-12-10; k5_json_dirs_local=[]
INPUT data-3y日线csv.gz exists=True mtime=2026-12-14
INCREMENT_SCRIPT reads_panel_syms_only=True writes_npz=False writes_gap_csv=True
VERDICT writers_located=all_12_panels kind=full_rebuild_or_align_or_copy incremental_appender=none_found rerun_extends_panel=False
CHECKS {'all_panels_covered': True, 'no_uncovered': True, 'increment_writes_no_npz': True} all_pass=True
```

## 判定读法

- 逐面板写入器：cache_full5←`27_rebuild_universe.py:149`（旧3223列原样+223列由 daily_bs.parquet 补，上游源头是仓库 `build5.py` 从 cache/k5/*.json 建、本地无 k5 目录、原文件由 research/data 的 5 个 part 分片重组）；cache_full5_v2←`28a_rebuild.py:131` 拷贝；cache_full5_stfiltered/bs_aligned_stfiltered/turn_aligned_stfiltered←27 号备份拷贝；cache_full5_9y+bs_aligned_9y←`29_ten_year.py:141/143`；bs_aligned←`03_align_bs.py:37`（后被 27/28a 覆盖修复）；bs_aligned_v2/turn_aligned_v2←28a；turn_aligned←`27_c3_filters.py:42`（后被 27/28a 覆盖）；top30_panel←`10_build_panel.py:194`。
- 可复跑性：脚本都在、输入都在（daily_bs.parquet 195MB、meta.csv、part 分片），但**重跑不能延长面板**——03/27/28a/10 的 days 网格直接取自旧 cache_full5（最大日 2026-12-08），29 号网格取自 daily_bs.parquet（其 docstring 记 2018-01-02..2026-12-09，mtime 2026-12-10，内部最大日本项未核实）；没有任何脚本把新交易日行追加到既有面板（27 号的 concatenate 5 处是拼 223 列股票、非拼日；其余写入器追加词计数全 0）。29 号 network=True 只是 docstring 提及 AKShare 探针，脚本本体声明 No network。
- 16:30 增量脚本只读 cache_full5_v2 的 syms 名单、写 gap csv、不写 npz，与 4193「唯一已实证渠道是日线 csv.gz」一致。
- **结论：4193 未核实项已定位——写入器存在且 12/12 全覆盖，但全是全量重建/对齐/拷贝，无增量追加器；要让面板过 2026-12-15 门槛须先更新 daily_bs.parquet（或新写追加器，含 isST/amount/turnover 来源问题）再全量重跑，本项不写面板。HOLD 维持，解除仍走 4193 的日线渠道四判据。**

## 未核实

- daily_bs.parquet 内部最大日（沿 29 号 docstring 转述 2026-12-09，本项未读 parquet）、part 分片重组脚本（本地未找到）、仓库侧 build5 的 k5 数据新鲜度、baostock 更新 daily_bs 的本地入口：未核实。
- premLT20 仍为排雷假设、非买入信号，formal_pass=0，未过线只写文件。

## 可复跑命令

`cd 4198_topic && python3 run.py > output.txt`（只读遍历 `~/workspace` 的 .py 与面板/输入文件元数据；确定性，已实跑 exit=0，约 8 秒）
