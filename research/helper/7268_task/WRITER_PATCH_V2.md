# 7268 给 17:40 写者的可粘贴指令 V2（取代 7265 版）

7265 版指令指向 7263 settle.py（只结算 62、非 62 行 skip），与 7267 三线版
settle_all.py 冲突：若 17:40 写者照 7265 版接入，548/632 腿入账后永不结算。
本版取代 7265 版，接入位置约束不变。

把下面一段原样写进 17:40 写者（daily-gap-fill-paper-append）定义，位置在
gap-fill 与 formal_append 追加当日信号之后；或由 12-23 17:40 当轮写者显式执行。

> 追加当日信号后（无论 formal_append 当日是正常追加、FORMAL_GUARD_BLOCKED
> 还是 BURST_DAY，都必须执行，不得因当日无新腿跳过存量结算），串行跑：
> `python3 ~/workspace/goals/goal-4/hidden_files/helper-loop/7267_task/settle_all.py --apply`
> 随后不带 --apply 再跑一遍同命令，验收第二遍 `changed_rows=0`；
> 两遍 SETTLE 行（stats/status_counts/changed_rows）入日志。
> hold>0、inconsistent>0 或 skipped_unknown_line>0 只记录不手工改账。
> settle_all 只改六结算字段（entry_date/entry_price/exit_date/exit_price/
> net_ret/status），按冻结口径结算 62/548/632 三线，成本 0.5%，缺行 HOLD
> 不顶替。禁止改用 7263_task/settle.py（只结算 62）。

为什么不能把结算塞进 formal_append.py 的 main 尾部：formal_append 有两处
早退（第73行 FORMAL_GUARD_BLOCKED、第76行 BURST_DAY，均 return 且退出码0），
塞尾部会在爆量日/守卫拦截日跳过存量腿结算。结算必须是 formal_append
进程之后的无条件独立步。
本地可执行路径只有上面 helper-loop/7267_task/settle_all.py 一处
（仓库 research/helper/7267_task/settle_all.py 是存档副本，本地无此路径）。
系统 python3 与 ~/workspace/.venv-realtime/bin/python 均已实测可导入 pandas。
