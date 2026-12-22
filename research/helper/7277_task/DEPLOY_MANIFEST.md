# 部署清单（7277，取代 7276 WRITER_PATCH_V3 的命令路径；规则不变）

7276 V3 命令写仓库相对路径 `research/helper/727x_task/...`，本机无该目录，
17:40 写者/632 定时照抄即文件不存在；runner v4 默认 `--funnel ../7271_task/...`
在本机亦不存在（7271 与 7275 不在同一父目录）。执行命令一律用下表绝对路径，
仓库内文件只作存档/复跑参考。

| 组件 | 本机绝对路径 | sha256 前12 |
|---|---|---|
| settle_all_v2.py (7270) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop/7270_task/settle_all_v2.py | 8206f116e963 |
| funnel632_provisional.py (7271) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0117/7271_task/funnel632_provisional.py | e23829f55a6f |
| runner632_schedule_v4.py (7275) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/runner632_schedule_v4.py | 60a8a4538ef5 |
| formal_append_548_632_v3.py (7275) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py | 4331029d5776 |
| trading_calendar.py (7275) | /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/trading_calendar.py | 4321bd29b934 |

## 17:40 写者命令（V3 规则不变，仅路径换绝对）
- 548 守卫追加：`python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py --candidates <csv> --apply`
- 第 3.5 步结算（无条件）：
  `python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop/7270_task/settle_all_v2.py --apply`
  第二遍干跑同命令去 `--apply`，验收 changed_rows=0。
- 632 在 17:40 仍禁追加（V3 不变）。

## 632 两条定时（Asia/Shanghai 20:30 / 09:10，须带 --funnel 绝对路径）
`python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/runner632_schedule_v4.py --funnel /home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0117/7271_task/funnel632_provisional.py --apply`

验收（7277 run.py 16/16）：V3 三路径本机不存在实锤、runner 默认漏斗兄弟路径
不存在实锤、五组件绝对路径存在且哈希如上、settle 干跑 changed_rows=18
（12-21 信号 18 只待填入场价）账本 sha 未变、runner evening/preopen 干跑
带 --funnel 均通。真实账未触碰。
