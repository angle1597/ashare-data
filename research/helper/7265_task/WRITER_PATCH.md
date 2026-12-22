# 7265 给 17:40 写者的可粘贴指令（结算接入落点）

把下面一段原样写进 17:40 写者（daily-gap-fill-paper-append）定义，位置在
gap-fill 与 formal_append 追加当日信号之后；或由 12-23 17:40 当轮写者显式执行。

> 追加当日信号后（无论 formal_append 当日是正常追加、FORMAL_GUARD_BLOCKED
> 还是 BURST_DAY，都必须执行，不得因当日无新腿跳过存量结算），串行跑：
> `python3 ~/workspace/goals/goal-4/hidden_files/helper-loop/7263_task/settle.py --apply`
> 随后不带 --apply 再跑一遍同命令，验收第二遍 `changed_rows=0`；
> 两遍 SETTLE 行（stats/status_counts/changed_rows）入日志。
> hold>0 或 inconsistent>0 只记录不手工改账。settle 只改六结算字段、
> 只结算 62 行；548/632 不得套用 62 口径。

为什么不能把 settle 塞进 formal_append.py 的 main 尾部：formal_append 有两处
早退（第73行 FORMAL_GUARD_BLOCKED、第76行 BURST_DAY，均 return 且退出码0），
塞尾部会在爆量日/守卫拦截日跳过存量腿结算，入场/离场价继续冻结。
settle 必须是 formal_append 进程之后的无条件独立步。
本地可执行路径只有上面 helper-loop/7263_task/settle.py 一处
（仓库 research/helper/7263_task/settle.py 是存档副本，本地无此路径）。
