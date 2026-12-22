# WRITER_PATCH_V5（7282，路径增补，规则不变）

7281 WRITER_BODY_V4.md 粘贴时三处命令换加锁版（flock 串行化账本
写者，防 17:40/人工重跑/09:10 runner 重叠丢腿），其余逐字不变：

- 2.1：`python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/formal_append_v3.py <今日上海日期> --apply`
- 2.3：`python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/formal_append_548_632_v4.py --candidates /tmp/cand548.csv --apply`
- 2.4：`python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/settle_all_v4.py --apply`，第二遍干跑同路径无 --apply。

632 两条定时（20:30/09:10）runner 命令须加：
`--append /home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/formal_append_548_632_v4.py`
（runner 默认 --append 指向其目录旧 v3 无锁版，不得省略）。
